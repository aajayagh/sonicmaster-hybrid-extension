"""Step A Audit on Pilot Val (N=560, 80 sources): Counterfactual Target Mismatch & Rendered-Action Evaluation.

Measures strictly without degradation labels or Audiobox PQ during inference:
  1. Correlation & calibration of frozen Stage-1 utility_net (u_wb) against:
     - t_x_s: original Stage-1 target (x vs S)
     - t_pv2_s: updated P_v2 vs S target (Section 2.2)
     - t_a1_a3: rendered keep-P (A1) vs full V2-routed-S (A3) target (Sections 2.3 & 4)
     - t_a1_a2: rendered keep-P (A1) vs S-phase+P-mag (A2) target
  2. Cross-target shifts between t_x_s, t_pv2_s, and t_a1_a3.
  3. STFT inconsistency and composite label-free/PQ-free objective D_comb for rendered actions A0..A4.
Never touches Dev 280 or Locked Confirm 280.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torch.nn.functional as F
from scipy.stats import rankdata, spearmanr

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    _band_slices_256,
    _stft256_band_envelopes,
    compute_high_mod_targets,
    upsample_gate_to_stft,
)
from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_models import (  # noqa: E402
    compress_stft,
    compute_track_norm,
    istft_ms,
    lr_to_ms,
    ms_to_lr,
    stft_ms,
)
from scripts.extension.v5_core import (  # noqa: E402
    MultiBandSpectralRatioLoss,
    V5BlindRouteNet,
    compute_low_mod_2s_targets,
    compute_v5_counterfactual_targets,
    extract_standalone_blind_features,
)

SR = 44100
N_CLIP_SAMPLES = 220500
REVERB_SET = {"small", "big", "mix", "real"}
ACTIONS = ("A0_v2", "A1_keepP", "A2_SphPmag", "A3_V2routeS", "A4_fullS")


def res(p: str | Path) -> Path:
    dp = ROOT / p
    if dp.is_file():
        return dp
    gp = GDRIVE / p
    if gp.is_file():
        return gp
    raise FileNotFoundError(f"Missing required file on both D: and G: -> {p}")


def compute_flat2(x_np: np.ndarray) -> float:
    peak = float(np.max(np.abs(x_np)))
    if peak <= 0.05 or x_np.shape[-1] < 2:
        return 0.0
    dx = np.abs(x_np[:, 1:] - x_np[:, :-1])
    near = (np.abs(x_np[:, 1:]) > 0.5 * peak) & (np.abs(x_np[:, :-1]) > 0.5 * peak)
    return float(np.mean((dx < 1e-5) & near))


def exact_auroc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    yb = y_true.astype(bool)
    npos = int(yb.sum())
    nneg = int((~yb).sum())
    if npos == 0 or nneg == 0:
        return 0.5
    ranks = rankdata(y_score)
    return float((ranks[yb].sum() - npos * (npos + 1) / 2.0) / (npos * nneg))


def load_source_bundle(src_rows: list[dict]) -> list[dict]:
    clean_path = res(src_rows[0]["path_clean"])
    yc_full, sr_c = sf.read(str(clean_path), stop=1320960, dtype="float32", always_2d=True)
    if sr_c != SR:
        raise ValueError(f"Unexpected SR {sr_c} in {clean_path}")
    if yc_full.shape[1] == 1:
        yc_full = np.repeat(yc_full, 2, axis=1)
    c_full_lr = yc_full.T.copy()

    bundle: list[dict] = []
    for r in src_rows:
        px = res(r["path_x"])
        ps = res(r["path_s"])
        info_x = sf.info(str(px))
        info_s = sf.info(str(ps))
        n_avail = min(info_x.frames, info_s.frames, c_full_lr.shape[-1], 1320960)
        start = N_CLIP_SAMPLES if n_avail >= 2 * N_CLIP_SAMPLES else 0
        frames = min(N_CLIP_SAMPLES, n_avail - start)

        yx, sr_x = sf.read(str(px), start=start, frames=frames, dtype="float32", always_2d=True)
        ys, sr_s = sf.read(str(ps), start=start, frames=frames, dtype="float32", always_2d=True)
        if sr_x != SR or sr_s != SR:
            raise ValueError(f"Unexpected SR {(sr_x, sr_s)} for {r['sample_id']}")
        if yx.shape[1] == 1:
            yx = np.repeat(yx, 2, axis=1)
        if ys.shape[1] == 1:
            ys = np.repeat(ys, 2, axis=1)

        x_np = yx.T.copy()
        s_np = align_teacher_to_input(x_np, ys.T.copy())
        c_np = c_full_lr[:, start : start + frames].copy()
        n = min(x_np.shape[-1], s_np.shape[-1], c_np.shape[-1], N_CLIP_SAMPLES)
        x_np, s_np, c_np = x_np[:, :n], s_np[:, :n], c_np[:, :n]
        if n < N_CLIP_SAMPLES:
            pad = N_CLIP_SAMPLES - n
            x_np = np.pad(x_np, ((0, 0), (0, pad)))
            s_np = np.pad(s_np, ((0, 0), (0, pad)))
            c_np = np.pad(c_np, ((0, 0), (0, pad)))

        degs = [d.strip() for d in r["degradation_types"].split("|") if d.strip()]
        bundle.append(
            {
                "sample_id": r["sample_id"],
                "source_id": r["source_id"],
                "degs": degs,
                "n_deg": int(r["n_degradations"]),
                "x_np": x_np,
                "s_np": s_np,
                "c_np": c_np,
                "flat2": compute_flat2(x_np),
            }
        )
    return bundle


@torch.no_grad()
def extract_v5_components(model: V5BlindRouteNet, x_t: torch.Tensor, s_t: torch.Tensor) -> dict[str, torch.Tensor]:
    rms_x_raw = torch.sqrt(torch.mean(x_t.float() ** 2, dim=(-2, -1)) + 1e-8)
    x_in, s_in, sc, raw_stats = compute_track_norm(x_t, s_t)
    assert s_in is not None
    n_samples = x_in.shape[-1]

    z_x = stft_ms(lr_to_ms(x_in), n_fft=model.n_fft, hop=model.hop)
    z_s = stft_ms(lr_to_ms(s_in), n_fft=model.n_fft, hop=model.hop)
    zc_x = compress_stft(z_x)
    zc_s = compress_stft(z_s)

    h = model.encoder(zc_x, zc_s, raw_stats)
    for blk in model.blocks:
        h = blk(h)

    dec = model.decoder
    bsz, n_frames, _, _ = h.shape
    hs = dec.shared_mlp(h.float())
    z_x_c = z_x.to(torch.complex64)
    z_s_c = z_s.to(torch.complex64)

    dw0_list, g_m_list, g_s_list, r_m_list, r_s_list = [], [], [], [], []
    for b_idx, (s_b, e_b) in enumerate(dec.band_slices):
        w_b = e_b - s_b
        out_b = dec.per_bin_heads[b_idx](hs[:, :, b_idx, :])
        dw0_b = 2.0 * torch.tanh(out_b[:, :, : 8 * w_b]).reshape(bsz, n_frames, w_b, 8)
        g_raw = out_b[:, :, 8 * w_b : 10 * w_b].reshape(bsz, n_frames, w_b, 2)
        g_b = torch.sigmoid(g_raw + dec.gate_bias_init)
        dw0_list.append(dw0_b)
        g_m_list.append(g_b[..., 0].transpose(1, 2))
        g_s_list.append(g_b[..., 1].transpose(1, 2))

        r_raw = 2.0 * torch.tanh(out_b[:, :, 10 * w_b : 14 * w_b]).reshape(bsz, n_frames, w_b, 4)
        zx_b = z_x_c[:, :, s_b:e_b, :]
        zs_b = z_s_c[:, :, s_b:e_b, :]
        band_rms = torch.sqrt(
            torch.maximum(
                zx_b.abs().square().mean(dim=(1, 2), keepdim=True),
                zs_b.abs().square().mean(dim=(1, 2), keepdim=True),
            )
            + 1e-6
        )
        r_m_b = torch.complex(r_raw[..., 0].transpose(1, 2), r_raw[..., 1].transpose(1, 2)) * band_rms.squeeze(1)
        r_s_b = torch.complex(r_raw[..., 2].transpose(1, 2), r_raw[..., 3].transpose(1, 2)) * band_rms.squeeze(1)
        r_m_list.append(r_m_b)
        r_s_list.append(r_s_b)

    dw0 = torch.cat(dw0_list, dim=2)
    g_ms = torch.stack([torch.cat(g_m_list, dim=1), torch.cat(g_s_list, dim=1)], dim=1)
    r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)

    f_w = z_x_c + dec._apply_2x2_complex(dw0, z_x_c)
    mf_raw = 2.0 * torch.tanh(dec.mf_head(hs))
    mf_sub = mf_raw.reshape(bsz, n_frames, 96, dec.n_taps_other, 8)
    dwk_bins = mf_sub[:, :, dec.subband_map, :, :]
    for tap_idx, k_off in enumerate(dec.mf_offsets):
        if abs(k_off) >= n_frames:
            continue
        if k_off < 0:
            pad_l = -k_off
            z_shifted = F.pad(z_x_c[..., : n_frames - pad_l], (pad_l, 0))
        else:
            pad_r = k_off
            z_shifted = F.pad(z_x_c[..., pad_r:], (0, pad_r))
        f_w = f_w + dec._apply_2x2_complex(dwk_bins[:, :, :, tap_idx, :], z_shifted)

    feats = extract_standalone_blind_features(x_in.float(), s_in.float(), z_x_c, z_s_c, rms_x_raw=rms_x_raw)
    u_wb = torch.sigmoid(model.utility_net(feats))
    u_loc = upsample_gate_to_stft(u_wb, n_frames=n_frames, band_map_4=model.band_map_4)
    dz_span = max(model.u_deadzone_hi - model.u_deadzone_lo, 1e-4)
    u_eff = torch.clamp((u_loc - model.u_deadzone_lo) / dz_span, 0.0, 1.0)

    mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
    mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
    u_p = f_w / mag_p
    u_s = z_s_c / mag_s

    gamma_band = 0.90 * torch.sigmoid(model.gamma_band_logits)
    gamma_bins = gamma_band[dec.band_map][None, None, :, None]

    return {
        "x_in": x_in,
        "s_in": s_in,
        "sc": sc,
        "raw_stats": raw_stats,
        "f_w": f_w,
        "z_s_c": z_s_c,
        "mag_p": mag_p,
        "mag_s": mag_s,
        "u_p": u_p,
        "u_s": u_s,
        "g_ms": g_ms,
        "r_ms": r_ms,
        "gamma_bins": gamma_bins,
        "residual_scale": float(dec.residual_scale),
        "u_wb": u_wb,
        "u_loc": u_loc,
        "u_eff": u_eff,
        "n_samples": int(n_samples),
    }


@torch.no_grad()
def render_from_route(
    comp: dict[str, torch.Tensor | float | int],
    model: V5BlindRouteNet,
    gp: torch.Tensor | float,
    gm: torch.Tensor,
    rg: torch.Tensor | float,
) -> tuple[torch.Tensor, torch.Tensor, float]:
    mag_fused = (1.0 - gm) * comp["mag_p"] + gm * comp["mag_s"]
    u_mix = (1.0 - gp) * comp["u_p"] + gp * comp["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat = mag_fused * (u_mix / u_norm) + float(comp["residual_scale"]) * rg * comp["r_ms"]
    y_ms = istft_ms(z_hat, length=int(comp["n_samples"]), n_fft=model.n_fft, hop=model.hop)
    z_re = stft_ms(y_ms, n_fft=model.n_fft, hop=model.hop).to(torch.complex64)
    stft_incons = float((torch.linalg.norm(z_hat - z_re) / (torch.linalg.norm(z_hat) + 1e-8)).item())
    y_lr = ms_to_lr(y_ms)
    return y_lr, z_hat, stft_incons


@torch.no_grad()
def d_comb_single(y: torch.Tensor, c: torch.Tensor, eq_fn: MultiBandSpectralRatioLoss) -> float:
    hm = compute_high_mod_targets(y, y, c, offset_b0=0.0, temp_tau=0.08)
    lm = compute_low_mod_2s_targets(y, y, c, n_win=hm["d_p"].shape[1])
    d_mod = float((hm["d_p"] + 0.5 * lm["d_p"]).mean().item())
    l_eq = float(eq_fn(y.float(), c.float()).item())
    return d_mod + 0.40 * l_eq


def spearman_and_wmae(pred: np.ndarray, targ: np.ndarray, weights: np.ndarray, mask: np.ndarray | None = None) -> dict[str, float]:
    if mask is not None:
        p = pred[mask].reshape(-1)
        t = targ[mask].reshape(-1)
        w = weights[mask].reshape(-1)
    else:
        p = pred.reshape(-1)
        t = targ.reshape(-1)
        w = weights.reshape(-1)
    act = w > 1e-6
    rho_all = float(spearmanr(p, t).statistic) if len(p) > 2 else float("nan")
    rho_act = float(spearmanr(p[act], t[act]).statistic) if int(act.sum()) > 2 else float("nan")
    w_mae = float(np.sum(w * np.abs(p - t)) / max(float(np.sum(w)), 1e-8))
    return {
        "n_cells": int(len(p)),
        "n_active": int(act.sum()),
        "spearman_all": round(rho_all, 4),
        "spearman_active": round(rho_act, 4),
        "wmae": round(w_mae, 4),
        "pred_mean": round(float(np.mean(p)), 4),
        "targ_mean": round(float(np.mean(t)), 4),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--ckpt",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/v5_blind_route_v2/out/v5_blind_route_v2/best.pt",
    )
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/v5_pilot_val_mismatch_audit",
    )
    ap.add_argument("--max-sources", type=int, default=0)
    ap.add_argument("--extended", action="store_true", help="Measure independent log-magnitude loss and render oracle routes.")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    t0 = time.time()
    print(f"Step A Pilot Val Mismatch Audit starting on {device} | ckpt={args.ckpt}", flush=True)

    splits = json.loads((ROOT / "artifacts/10_extension/v4/pilot_splits.json").read_text(encoding="utf-8"))
    val_srcs = list(splits["pilot"]["val_sources"])
    if args.max_sources > 0:
        val_srcs = val_srcs[: args.max_sources]
    val_set = set(val_srcs)

    manifest_path = res("artifacts/10_extension/inputs_manifest.csv")
    by_src: dict[str, list[dict]] = {s: [] for s in val_srcs}
    with manifest_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["source_id"] in val_set:
                by_src[r["source_id"]].append(r)
    src_lists = [by_src[s] for s in val_srcs]
    if any(len(rows) != 7 or len({r["sample_id"] for r in rows}) != 7 for rows in src_lists):
        raise ValueError("Expected seven distinct clips per Pilot Val source")

    ckpt = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    cfg = ckpt.get("inference_config", {})
    model = V5BlindRouteNet(
        hop=int(cfg.get("hop", 512)),
        gate_bias_init=float(cfg.get("gate_bias_init", -5.0)),
        u_deadzone_lo=float(cfg.get("u_deadzone_lo", 0.25)),
        u_deadzone_hi=float(cfg.get("u_deadzone_hi", 0.75)),
        gamma_init_hi=float(cfg.get("gamma_init_hi", 1.2657)),
    ).to(device)
    model.load_state_dict(ckpt["model"], strict=True)
    model.eval()

    eq_fn = MultiBandSpectralRatioLoss().to(device)

    u_pred_list: list[np.ndarray] = []
    targ_store: dict[str, list[np.ndarray]] = {k: [] for k in ("t_x_s", "t_pv2_s", "t_a1_a3", "t_a1_a2")}
    w_store: dict[str, list[np.ndarray]] = {k: [] for k in ("t_x_s", "t_pv2_s", "t_a1_a3", "t_a1_a2")}
    clip_rows: list[dict] = []
    nan_count = 0
    parity_max = 0.0
    extended_cells: list[np.ndarray] = []

    with ThreadPoolExecutor(max_workers=6) as pool:
        for s_idx, bundle in enumerate(pool.map(load_source_bundle, src_lists)):
            for c_idx, item in enumerate(bundle):
                x_t = torch.from_numpy(item["x_np"]).unsqueeze(0).to(device)
                s_t = torch.from_numpy(item["s_np"]).unsqueeze(0).to(device)
                c_t = torch.from_numpy(item["c_np"]).unsqueeze(0).to(device)

                comp = extract_v5_components(model, x_t, s_t)
                c_in = c_t / comp["sc"]

                z_pv2 = comp["f_w"] + comp["residual_scale"] * comp["r_ms"]
                y_pv2 = ms_to_lr(istft_ms(z_pv2, length=int(comp["n_samples"]), n_fft=model.n_fft, hop=model.hop))

                gm_a0 = comp["g_ms"] + comp["u_eff"] * comp["gamma_bins"] * (1.0 - comp["g_ms"])
                y_a0, _, inc_a0 = render_from_route(comp, model, gp=comp["u_eff"], gm=gm_a0, rg=1.0 - comp["u_eff"])
                y_a1, _, inc_a1 = render_from_route(comp, model, gp=0.0, gm=comp["g_ms"], rg=1.0)
                y_a2, _, inc_a2 = render_from_route(comp, model, gp=1.0, gm=comp["g_ms"], rg=0.0)
                gm_a3 = comp["g_ms"] + comp["gamma_bins"] * (1.0 - comp["g_ms"])
                y_a3, _, inc_a3 = render_from_route(comp, model, gp=1.0, gm=gm_a3, rg=0.0)
                y_a4 = comp["s_in"]

                if s_idx == 0 and c_idx == 0:
                    y_ref, _ = model.forward_normalized(comp["x_in"], comp["s_in"], comp["raw_stats"])
                    parity_max = float(torch.max(torch.abs(y_a0 - y_ref)).item())
                    assert parity_max < 1e-5, f"A0 reconstruction parity failed: {parity_max}"

                t_x_s = compute_v5_counterfactual_targets(comp["x_in"], comp["s_in"], c_in, w_low=0.5, offset_b0=0.0, temp_tau=0.08)
                t_pv2_s = compute_v5_counterfactual_targets(y_pv2, comp["s_in"], c_in, w_low=0.5, offset_b0=0.0, temp_tau=0.08)
                t_a1_a3 = compute_v5_counterfactual_targets(y_a1, y_a3, c_in, w_low=0.5, offset_b0=0.0, temp_tau=0.08)
                t_a1_a2 = compute_v5_counterfactual_targets(y_a1, y_a2, c_in, w_low=0.5, offset_b0=0.0, temp_tau=0.08)

                u_pred_np = comp["u_wb"].squeeze(0).cpu().numpy()
                u_pred_list.append(u_pred_np)
                for key, tdict in [("t_x_s", t_x_s), ("t_pv2_s", t_pv2_s), ("t_a1_a3", t_a1_a3), ("t_a1_a2", t_a1_a2)]:
                    unp = tdict["u_star"].squeeze(0).cpu().numpy()
                    wnp = tdict["weights"].squeeze(0).cpu().numpy()
                    if not np.isfinite(unp).all() or not np.isfinite(wnp).all():
                        nan_count += 1
                    targ_store[key].append(unp)
                    w_store[key].append(wnp)

                d_vals = {
                    "A0_v2": d_comb_single(y_a0, c_in, eq_fn),
                    "A1_keepP": d_comb_single(y_a1, c_in, eq_fn),
                    "A2_SphPmag": d_comb_single(y_a2, c_in, eq_fn),
                    "A3_V2routeS": d_comb_single(y_a3, c_in, eq_fn),
                    "A4_fullS": d_comb_single(y_a4, c_in, eq_fn),
                }
                best_act = min(ACTIONS, key=lambda a: d_vals[a])
                extra = {}
                if args.extended:
                    dc = torch.log1p(stft_ms(lr_to_ms(c_in), n_fft=model.n_fft, hop=model.hop).abs())

                    def mag_error(wave):
                        z = stft_ms(lr_to_ms(wave), n_fft=model.n_fft, hop=model.hop)
                        return float((torch.log1p(z.abs()) - dc).abs().mean())

                    waves = {"v3": y_a0, "P": y_pv2, "keepP": y_a1, "routeS": y_a3, "S": y_a4}
                    dz_span = model.u_deadzone_hi - model.u_deadzone_lo
                    for name, target in (("x_s", t_x_s), ("p_s", t_pv2_s), ("actions", t_a1_a3)):
                        oracle = upsample_gate_to_stft(target["u_star"], n_frames=comp["u_eff"].shape[-1],
                                                        band_map_4=model.band_map_4)
                        gate = ((oracle - model.u_deadzone_lo) / dz_span).clamp(0, 1)
                        gm = comp["g_ms"] + gate * comp["gamma_bins"] * (1 - comp["g_ms"])
                        waves[f"oracle_{name}"] = render_from_route(comp, model, gate, gm, 1 - gate)[0]
                    extra = {f"logmag_{name}": mag_error(wave) for name, wave in waves.items()}
                    extra["delta_logmag"] = extra["logmag_keepP"] - extra["logmag_routeS"]
                    gain = (t_a1_a3["d_hm_p"] - t_a1_a3["d_hm_s"]
                            + 0.5 * (t_a1_a3["d_lm_p"] - t_a1_a3["d_lm_s"]))
                    gain_np = gain.squeeze(0).cpu().numpy()
                    extra["delta_modulation"] = float(gain_np.mean())
                    extra["routeS_wins_modulation"] = int(extra["delta_modulation"] > 0)
                    extra["routeS_wins_logmag"] = int(extra["delta_logmag"] > 0)
                    extended_cells.append(np.stack([u_pred_np, gain_np, t_a1_a3["weights"].squeeze(0).cpu().numpy()]))
                    if not all(np.isfinite(value) for value in extra.values()):
                        raise ValueError(f"Nonfinite action metric for {item['sample_id']}")

                degs = item["degs"]
                is_rev = int(bool(set(degs) & REVERB_SET))
                is_clip = int("clip" in degs)
                is_sevclip = int(is_clip and item["flat2"] > 0.0)
                is_nr_noclip = int((not is_rev) and (not is_clip))

                clip_rows.append(
                    {
                        "sample_id": item["sample_id"],
                        "source_id": item["source_id"],
                        "degs": "|".join(degs),
                        "is_rev": is_rev,
                        "is_clip": is_clip,
                        "is_sevclip": is_sevclip,
                        "is_nr_noclip": is_nr_noclip,
                        "u_wb_mean": round(float(u_pred_np.mean()), 5),
                        "u_eff_mean": round(float(comp["u_eff"].mean().item()), 5),
                        "t_x_s_mean": round(float(t_x_s["u_star"].mean().item()), 5),
                        "t_pv2_s_mean": round(float(t_pv2_s["u_star"].mean().item()), 5),
                        "t_a1_a3_mean": round(float(t_a1_a3["u_star"].mean().item()), 5),
                        "t_a1_a2_mean": round(float(t_a1_a2["u_star"].mean().item()), 5),
                        "inc_A0": round(inc_a0, 5),
                        "inc_A1": round(inc_a1, 5),
                        "inc_A2": round(inc_a2, 5),
                        "inc_A3": round(inc_a3, 5),
                        "D_A0": round(d_vals["A0_v2"], 5),
                        "D_A1": round(d_vals["A1_keepP"], 5),
                        "D_A2": round(d_vals["A2_SphPmag"], 5),
                        "D_A3": round(d_vals["A3_V2routeS"], 5),
                        "D_A4": round(d_vals["A4_fullS"], 5),
                        "best_act": best_act,
                        **extra,
                    }
                )
            if (s_idx + 1) % 20 == 0 or (s_idx + 1) == len(src_lists):
                print(f"  Audited {len(clip_rows)}/560 clips in {time.time() - t0:.1f}s", flush=True)

    u_pred_arr = np.stack(u_pred_list, axis=0)  # (560, W, 4)
    rev_m = np.array([bool(r["is_rev"]) for r in clip_rows])
    clip_m = np.array([bool(r["is_clip"]) for r in clip_rows])
    sevclip_m = np.array([bool(r["is_sevclip"]) for r in clip_rows])
    nrnc_m = np.array([bool(r["is_nr_noclip"]) for r in clip_rows])
    buckets = {"all": np.ones(len(clip_rows), dtype=bool), "reverb": rev_m, "clip": clip_m, "nr_noclip": nrnc_m}

    u_wb_vs_targets: dict[str, dict] = {}
    target_auroc: dict[str, dict] = {}
    for key in ("t_x_s", "t_pv2_s", "t_a1_a3", "t_a1_a2"):
        t_arr = np.stack(targ_store[key], axis=0)
        w_arr = np.stack(w_store[key], axis=0)
        u_wb_vs_targets[key] = {bname: spearman_and_wmae(u_pred_arr, t_arr, w_arr, bmask) for bname, bmask in buckets.items()}
        t_clip = t_arr.mean(axis=(1, 2))
        sev_sub = sevclip_m | nrnc_m
        target_auroc[key] = {
            "auroc_rev_vs_nr": round(exact_auroc(rev_m, t_clip), 4),
            "auroc_sevclip_vs_nr_noclip": round(exact_auroc(sevclip_m[sev_sub], t_clip[sev_sub]), 4),
            "mean_rev": round(float(t_clip[rev_m].mean()), 4),
            "mean_clip": round(float(t_clip[clip_m].mean()), 4),
            "mean_nr_noclip": round(float(t_clip[nrnc_m].mean()), 4),
        }

    u_clip_pred = u_pred_arr.mean(axis=(1, 2))
    sev_sub = sevclip_m | nrnc_m
    target_auroc["u_wb_pred"] = {
        "auroc_rev_vs_nr": round(exact_auroc(rev_m, u_clip_pred), 4),
        "auroc_sevclip_vs_nr_noclip": round(exact_auroc(sevclip_m[sev_sub], u_clip_pred[sev_sub]), 4),
        "mean_rev": round(float(u_clip_pred[rev_m].mean()), 4),
        "mean_clip": round(float(u_clip_pred[clip_m].mean()), 4),
        "mean_nr_noclip": round(float(u_clip_pred[nrnc_m].mean()), 4),
    }

    cross_target_shift: dict[str, dict[str, float]] = {}
    for name, a_k, b_k in [
        ("t_x_s__vs__t_pv2_s", "t_x_s", "t_pv2_s"),
        ("t_x_s__vs__t_a1_a3", "t_x_s", "t_a1_a3"),
        ("t_pv2_s__vs__t_a1_a3", "t_pv2_s", "t_a1_a3"),
    ]:
        ta = np.stack(targ_store[a_k], axis=0)
        tb = np.stack(targ_store[b_k], axis=0)
        wa = np.stack(w_store[a_k], axis=0)
        cross_target_shift[name] = spearman_and_wmae(ta, tb, wa, None)

    action_stats: dict[str, dict] = {}
    for bname, bmask in buckets.items():
        sub = [r for r, flag in zip(clip_rows, bmask) if flag]
        n_sub = len(sub)
        action_stats[bname] = {
            "n": n_sub,
            "mean_D": {a: round(sum(r[f"D_{a.split('_')[0]}"] for r in sub) / n_sub, 4) for a in ACTIONS},
            "win_rate": {a: round(sum(1 for r in sub if r["best_act"] == a) / n_sub, 4) for a in ACTIONS},
            "mean_stft_incons": {
                k: round(sum(r[f"inc_{k}"] for r in sub) / n_sub, 4) for k in ("A0", "A1", "A2", "A3")
            },
        }

    with (args.out_dir / "per_clip.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(clip_rows[0].keys()))
        w.writeheader()
        w.writerows(clip_rows)
    if args.extended:
        np.savez_compressed(args.out_dir / "action_cells.npz", values=np.stack(extended_cells),
                            ids=np.array([r["sample_id"] for r in clip_rows]))

    summary = {
        "n_clips": len(clip_rows),
        "n_sources": len(src_lists),
        "elapsed_sec": round(time.time() - t0, 1),
        "nan_count": nan_count,
        "a0_reconstruction_parity_max": parity_max,
        "ckpt": str(args.ckpt),
        "u_wb_vs_targets": u_wb_vs_targets,
        "cross_target_shift": cross_target_shift,
        "target_auroc_and_means": target_auroc,
        "rendered_actions": action_stats,
    }
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"DONE Step A Audit ({len(clip_rows)} clips) in {summary['elapsed_sec']}s | nan={nan_count}", flush=True)


if __name__ == "__main__":
    main()
