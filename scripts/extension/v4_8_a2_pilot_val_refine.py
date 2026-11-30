"""V4-8 Hướng A2: Zero-train refinement & ablation on Pilot Val (N=560, 80 sources).

Keeps r_gate = (1 - u_ph_dz) * (1 - w_hf) driven strictly by u_ph_dz to preserve the
clean `bright` guard balance from A1, while comparing clean zero-train magnitude-gate
formulations built from LocalMagUtilityHead (u_mag) and LocalPhaseUtilityHead (u_ph)
against frozen V4-7c and V4-8 A1 Deadzone.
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

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.eval_dev import logmel  # noqa: E402
from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    LocalPhaseUtilityHead,
    build_band_map_4,
    compute_high_mod_targets,
    extract_blind_window_features,
    upsample_gate_to_stft,
)
from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_losses import ModSpecLoss  # noqa: E402
from scripts.extension.v4_models import (  # noqa: E402
    HybridV4Net,
    compress_stft,
    compute_track_norm,
    istft_ms,
    lr_to_ms,
    ms_to_lr,
    stft_ms,
)
from scripts.extension.v4_runtime import checkpoint_inference_config, spectral_scores  # noqa: E402
from scripts.neural_codec_bypass.fallback_attributes import evaluator  # noqa: E402

SR = 44100
REVERB_SET = {"small", "big", "mix", "real"}
ARMS = ("baseline_7c", "a1_deadzone", "a2_rph_direct", "a2_rph_floor15", "a2_rph_hybrid_max")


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
        start = 220500 if n_avail >= 441000 else 0
        frames = min(220500, n_avail - start)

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
        n = min(x_np.shape[-1], s_np.shape[-1], c_np.shape[-1])
        x_np, s_np, c_np = x_np[:, :n], s_np[:, :n], c_np[:, :n]

        degs = [d.strip() for d in r["degradation_types"].split("|") if d.strip()]
        bundle.append({
            "sample_id": r["sample_id"],
            "source_id": r["source_id"],
            "degs": degs,
            "n_deg": int(r["n_degradations"]),
            "x_np": x_np,
            "s_np": s_np,
            "c_np": c_np,
            "flat2": compute_flat2(x_np),
        })
    return bundle


@torch.no_grad()
def extract_raw_routing_components(
    model: HybridV4Net,
    local_head: LocalPhaseUtilityHead,
    local_mag_head: LocalPhaseUtilityHead,
    band_map_4: torch.Tensor,
    x_t: torch.Tensor,
    s_t: torch.Tensor,
) -> dict[str, torch.Tensor]:
    """Extract frozen V4-7c pre-routing tensors + local phase and magnitude utility maps."""
    rms_x_raw = torch.sqrt(torch.mean(x_t.float() ** 2, dim=(-2, -1)) + 1e-8)
    x_in, s_in, scale, raw_stats = compute_track_norm(x_t, s_t)
    assert s_in is not None
    n_samples = x_in.shape[-1]
    z_x = stft_ms(lr_to_ms(x_in), n_fft=model.n_fft, hop=model.hop)
    zc_x = compress_stft(z_x)
    z_s = stft_ms(lr_to_ms(s_in), n_fft=model.n_fft, hop=model.hop)
    zc_s = compress_stft(z_s)

    h = model.encoder(zc_x, zc_s, raw_stats)
    for blk in model.blocks:
        h = blk(h)

    dec = model.decoder
    bsz, n_frames, n_bands, _ = h.shape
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

    mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
    mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
    u_p = f_w / mag_p
    u_s = z_s_c / mag_s

    ph_logits = dec.phase_gate_head(hs)
    ph_seq = ph_logits.permute(0, 2, 3, 1).reshape(bsz * n_bands, 2, n_frames)
    k_sm = min(9, n_frames if n_frames % 2 == 1 else max(1, n_frames - 1))
    ph_sm = F.avg_pool1d(ph_seq, kernel_size=k_sm, stride=1, padding=k_sm // 2, count_include_pad=False)
    g_ph_band = torch.sigmoid(ph_sm.reshape(bsz, n_bands, 2, n_frames).permute(0, 2, 1, 3) + dec.gate_bias_init)
    g_ph_raw = g_ph_band[:, :, dec.band_map, :]

    cues = dec.mod_cue_extractor(z_x_c, z_s_c)
    p_rev = torch.sigmoid(dec.reverb_head(h, cues))
    gamma_bins = (0.90 * torch.sigmoid(dec.gamma_band_logits))[dec.band_map]

    ex_pow_m = z_x_c[:, 0].real**2 + z_x_c[:, 0].imag**2
    es_pow_m = z_s_c[:, 0].real**2 + z_s_c[:, 0].imag**2
    ex_hf_r = ex_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (ex_pow_m.sum(dim=(-2, -1)) + 1e-8)
    es_hf_r = es_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (es_pow_m.sum(dim=(-2, -1)) + 1e-8)
    lhr_hf = torch.log((es_hf_r + 1e-5) / (ex_hf_r + 1e-5))
    p_hf_def = torch.sigmoid(dec.hf_def_slope * (lhr_hf - dec.hf_def_tau))[:, None, None, None]
    alpha_hf = torch.sigmoid(dec.hf_def_alpha_logit)
    w_hf = alpha_hf * p_hf_def * dec.hf_band_mask[None, None, :, None].to(dtype=g_ms.dtype)

    r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)

    feats = extract_blind_window_features(x_in, s_in, z_x_c, z_s_c, h, rms_x_raw=rms_x_raw)
    u_loc_wb = torch.sigmoid(local_head(feats))
    u_loc_stft = upsample_gate_to_stft(u_loc_wb, n_frames=n_frames, band_map_4=band_map_4)
    u_mag_wb = torch.sigmoid(local_mag_head(feats))
    u_mag_stft = upsample_gate_to_stft(u_mag_wb, n_frames=n_frames, band_map_4=band_map_4)

    return {
        "mag_p": mag_p,
        "mag_s": mag_s,
        "u_p": u_p,
        "u_s": u_s,
        "g_ms": g_ms,
        "g_ph_raw": g_ph_raw,
        "p_rev": p_rev,
        "gamma_bins": gamma_bins[None, None, :, None],
        "w_hf": w_hf,
        "r_ms": r_ms,
        "residual_scale": dec.residual_scale,
        "u_loc_stft": u_loc_stft,
        "u_mag_stft": u_mag_stft,
        "scale": scale,
        "n_samples": torch.tensor(n_samples, device=x_t.device),
    }


@torch.no_grad()
def synthesize_arm(model: HybridV4Net, comps: dict[str, torch.Tensor], arm: str) -> tuple[torch.Tensor, float, float]:
    p_rev_4d = comps["p_rev"][:, None, None, None]
    w_hf = comps["w_hf"]
    g_ms = comps["g_ms"]
    gamma = comps["gamma_bins"]
    u_loc = comps["u_loc_stft"]
    u_mag = comps["u_mag_stft"]
    u_ph_dz = torch.clamp((u_loc - 0.25) / 0.50, 0.0, 1.0)
    u_mag_f = torch.clamp((u_mag - 0.15) / 0.65, 0.0, 1.0)

    if arm == "baseline_7c":
        g_ph_eff = 1.0 - (1.0 - comps["g_ph_raw"]) * (1.0 - p_rev_4d)
        g_m_base = g_ms + p_rev_4d * gamma * (1.0 - g_ms)
        g_m_eff = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - p_rev_4d) * (1.0 - w_hf)
    elif arm == "a1_deadzone":
        g_ph_eff = u_ph_dz
        g_m_base = g_ms + u_ph_dz * gamma * (1.0 - g_ms)
        g_m_eff = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - u_ph_dz) * (1.0 - w_hf)
    elif arm == "a2_rph_direct":
        g_ph_eff = u_ph_dz
        g_m_base = g_ms + u_mag * (1.0 - g_ms)
        g_m_eff = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - u_ph_dz) * (1.0 - w_hf)
    elif arm == "a2_rph_floor15":
        g_ph_eff = u_ph_dz
        g_m_base = g_ms + u_mag_f * (1.0 - g_ms)
        g_m_eff = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - u_ph_dz) * (1.0 - w_hf)
    elif arm == "a2_rph_hybrid_max":
        g_ph_eff = u_ph_dz
        m_drive = torch.maximum(u_ph_dz * gamma, u_mag_f)
        g_m_base = g_ms + m_drive * (1.0 - g_ms)
        g_m_eff = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - u_ph_dz) * (1.0 - w_hf)
    else:
        raise ValueError(f"Unknown arm: {arm}")

    mag_fused = (1.0 - g_m_eff) * comps["mag_p"] + g_m_eff * comps["mag_s"]
    u_mix = (1.0 - g_ph_eff) * comps["u_p"] + g_ph_eff * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    u_out = u_mix / u_norm
    z_hat = mag_fused * u_out + comps["residual_scale"] * r_gate * comps["r_ms"]
    y_ms = istft_ms(z_hat, length=int(comps["n_samples"].item()), n_fft=model.n_fft, hop=model.hop)
    y_out = ms_to_lr(y_ms) * comps["scale"]
    return y_out, float(g_ph_eff.mean().item()), float(g_m_eff.mean().item())


def extract_attr_errors(evaluate_fn, c_np, x_np, s_np, y_np, active_degs: list[str]) -> tuple[dict[str, float], dict[str, float], dict[str, float]]:
    """Compute official input_err, a0_err (using teacher s), and cand_err for active non-reverb degs."""
    if not active_degs:
        return {}, {}, {}
    c = c_np.T
    x = x_np.T
    s = s_np.T
    y = y_np.T
    cm, xm, sm, ym = c.mean(axis=1), x.mean(axis=1), s.mean(axis=1), y.mean(axis=1)
    det_cand = evaluate_fn(cm, xm, ym, active_degs, c, x, y)
    det_s = evaluate_fn(cm, xm, sm, active_degs, c, x, s)
    err_inp, err_a0, err_cand = {}, {}, {}
    for deg in active_degs:
        fc = det_cand.get(deg, {})
        fs = det_s.get(deg, {})
        vi = fc.get("abs_error_before", fc.get("cosine_abs_error_before"))
        vc = fc.get("abs_error_after", fc.get("cosine_abs_error_after"))
        va = fs.get("abs_error_after", fs.get("cosine_abs_error_after"))
        if vi is not None and vc is not None and va is not None and np.isfinite(vi) and np.isfinite(vc) and np.isfinite(va):
            err_inp[deg] = float(vi)
            err_cand[deg] = float(vc)
            err_a0[deg] = float(va)
    return err_inp, err_a0, err_cand


def build_group_masks(records: list[dict]) -> dict[str, np.ndarray]:
    is_rev = np.array([bool(set(r["degs"]) & REVERB_SET) for r in records], dtype=bool)
    p_rev = np.array([r["p_rev"] for r in records], dtype=np.float64)
    has_clip = np.array(["clip" in r["degs"] for r in records], dtype=bool)
    flat2 = np.array([r["flat2"] for r in records], dtype=np.float64)
    nr = ~is_rev
    return {
        "all": np.ones(len(records), dtype=bool),
        "reverb_all": is_rev,
        "reverb_det": is_rev & (p_rev >= 0.5),
        "reverb_miss": is_rev & (p_rev < 0.5),
        "nonreverb_linear": nr & (~has_clip),
        "nonreverb_clip_all": nr & has_clip,
        "nonreverb_clip_light": nr & has_clip & (flat2 < 0.05),
        "nonreverb_clip_severe": nr & has_clip & (flat2 >= 0.05),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt-7c", type=Path, default=ROOT / "artifacts/10_extension/v4/kaggle_out_v4_7c/out/v4_7c/best.pt")
    ap.add_argument("--local-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/local_head.pt")
    ap.add_argument("--local-mag-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_a2_pilot/out/v4_8_a2/local_mag_head.pt")
    ap.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_a2_pilot_val_refine")
    ap.add_argument("--max-sources", type=int, default=0, help="0 = all 80 Pilot Val sources (560 clips)")
    args = ap.parse_args()

    t0 = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"V4-8 A2 Pilot Val Refine starting on {device}", flush=True)

    splits = json.loads((ROOT / "artifacts/10_extension/v4/pilot_splits.json").read_text(encoding="utf-8"))
    val_srcs = sorted(splits["pilot"]["val_sources"])
    if args.max_sources > 0:
        val_srcs = val_srcs[: args.max_sources]
    val_src_set = set(val_srcs)

    manifest_path = res("artifacts/10_extension/inputs_manifest.csv")
    by_src: dict[str, list[dict]] = {s: [] for s in val_srcs}
    with manifest_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["source_id"] in val_src_set:
                by_src[r["source_id"]].append(r)
    src_lists = [by_src[s] for s in val_srcs]

    ckpt7c = torch.load(args.ckpt_7c, map_location="cpu", weights_only=False)
    cfg = checkpoint_inference_config(ckpt7c, "v4_7c")
    model = HybridV4Net("v4_7c", hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"]).to(device)
    model.load_state_dict(ckpt7c["model"])
    model.eval()

    local_head = LocalPhaseUtilityHead().to(device)
    local_head.load_state_dict(torch.load(args.local_head, map_location="cpu", weights_only=False)["state_dict"])
    local_head.eval()

    local_mag_head = LocalPhaseUtilityHead().to(device)
    local_mag_head.load_state_dict(torch.load(args.local_mag_head, map_location="cpu", weights_only=False)["state_dict"])
    local_mag_head.eval()

    band_map_4 = build_band_map_4(n_freqs=1025, sr=SR).to(device)
    modspec_fn = ModSpecLoss().to(device)
    evaluate_fn = evaluator()

    records: list[dict] = []
    parity_diffs: list[float] = []
    nan_count = 0

    with ThreadPoolExecutor(max_workers=6) as pool:
        for s_idx, bundle in enumerate(pool.map(load_source_bundle, src_lists)):
            for item in bundle:
                x_np, s_np, c_np = item["x_np"], item["s_np"], item["c_np"]
                x_t = torch.from_numpy(x_np).unsqueeze(0).to(device)
                s_t = torch.from_numpy(s_np).unsqueeze(0).to(device)
                c_t = torch.from_numpy(c_np).unsqueeze(0).to(device)
                mc = logmel(c_np.mean(axis=0))

                comps = extract_raw_routing_components(model, local_head, local_mag_head, band_map_4, x_t, s_t)
                active_degs = [d for d in item["degs"] if d not in REVERB_SET]

                arm_out: dict[str, dict] = {}
                for arm in ARMS:
                    y_arm, g_ph_m, g_mag_m = synthesize_arm(model, comps, arm)
                    if arm == "baseline_7c" and len(records) < 5:
                        with torch.no_grad():
                            y_ref, _ = model.forward_track(x_t, s_t, chunk_sec=cfg["chunk_sec"], overlap_ratio=0.5)
                        diff = float(torch.max(torch.abs(y_arm - y_ref)).item())
                        parity_diffs.append(diff)
                        if diff >= 1e-4:
                            raise RuntimeError(f"Parity check FAILED on {item['sample_id']}: {diff:.3e}")

                    hm_val = float(compute_high_mod_targets(y_arm, y_arm, c_t)["d_p"].mean().item())
                    ms_val = float(modspec_fn(y_arm, c_t).item())
                    y_np = y_arm.squeeze(0).cpu().numpy()
                    ssim_v, kl_v = spectral_scores(mc, y_np)
                    err_inp, err_a0, err_cand = extract_attr_errors(evaluate_fn, c_np, x_np, s_np, y_np, active_degs)

                    for v in (hm_val, ms_val, ssim_v, kl_v, g_ph_m, g_mag_m):
                        if not np.isfinite(v):
                            nan_count += 1
                    arm_out[arm] = {
                        "mel_ssim": ssim_v,
                        "kl1000": kl_v,
                        "high_mod": hm_val,
                        "mod_spec": ms_val,
                        "g_ph_mean": g_ph_m,
                        "g_mag_mean": g_mag_m,
                        "err_inp": err_inp,
                        "err_a0": err_a0,
                        "err_cand": err_cand,
                    }

                records.append({
                    "sample_id": item["sample_id"],
                    "source_id": item["source_id"],
                    "degs": item["degs"],
                    "degs_str": "|".join(item["degs"]),
                    "p_rev": float(comps["p_rev"].item()),
                    "flat2": item["flat2"],
                    "arms": arm_out,
                })

            if (s_idx + 1) % 10 == 0 or (s_idx + 1) == len(src_lists):
                print(f"  Processed {s_idx + 1}/{len(src_lists)} sources ({len(records)} clips) in {time.time() - t0:.1f}s", flush=True)

    masks = build_group_masks(records)
    group_counts = {g: int(m.sum()) for g, m in masks.items()}

    groups_summary: dict[str, dict] = {}
    for gname, m in masks.items():
        if not m.any():
            continue
        idxs = np.where(m)[0]
        groups_summary[gname] = {"n": int(m.sum())}
        for arm in ARMS:
            groups_summary[gname][arm] = {
                mk: float(np.mean([records[i]["arms"][arm][mk] for i in idxs]))
                for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean")
            }

    all_attrs = sorted({d for r in records for d in r["arms"]["baseline_7c"]["err_cand"].keys()})
    guards_summary: dict[str, dict] = {}
    for attr in all_attrs:
        idxs = [i for i, r in enumerate(records) if attr in r["arms"]["baseline_7c"]["err_cand"]]
        inp_e = float(np.mean([records[i]["arms"]["baseline_7c"]["err_inp"][attr] for i in idxs]))
        a0_e = float(np.mean([records[i]["arms"]["baseline_7c"]["err_a0"][attr] for i in idxs]))
        eligible = len(idxs) >= 10 and inp_e > 1e-12
        per_arm = {}
        for arm in ARMS:
            ce = float(np.mean([records[i]["arms"][arm]["err_cand"][attr] for i in idxs]))
            norm = (ce - a0_e) / inp_e if inp_e > 1e-12 else 0.0
            per_arm[arm] = {"err": ce, "norm": norm, "ok": (not eligible) or (norm <= 0.05)}
        guards_summary[attr] = {"n": len(idxs), "eligible": eligible, "input_err": inp_e, "a0_err": a0_e, "arms": per_arm}

    violations_by_arm = {
        arm: [a for a, g in guards_summary.items() if g["eligible"] and not g["arms"][arm]["ok"]]
        for arm in ARMS
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "elapsed_sec": round(time.time() - t0, 1),
        "n_clips": len(records),
        "n_sources": len(val_srcs),
        "parity_max_abs_diff": max(parity_diffs) if parity_diffs else None,
        "nan_count": nan_count,
        "group_counts": group_counts,
        "groups": groups_summary,
        "guards": guards_summary,
        "violations": violations_by_arm,
    }
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fieldnames = ["sample_id", "source_id", "degs", "p_rev", "flat2"]
    for arm in ARMS:
        for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean"):
            fieldnames.append(f"{arm}_{mk}")
    with (args.output_dir / "per_clip.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            row = {
                "sample_id": r["sample_id"],
                "source_id": r["source_id"],
                "degs": r["degs_str"],
                "p_rev": r["p_rev"],
                "flat2": r["flat2"],
            }
            for arm in ARMS:
                for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean"):
                    row[f"{arm}_{mk}"] = r["arms"][arm][mk]
            w.writerow(row)

    print(f"\nDONE A2 Pilot Val Refine in {summary['elapsed_sec']}s | clips={len(records)} | parity={summary['parity_max_abs_diff']:.3e} | nan={nan_count}")
    print("Guard violations on Pilot Val:", violations_by_arm)
    for gname in ("all", "reverb_det", "reverb_miss", "nonreverb_linear", "nonreverb_clip_light", "nonreverb_clip_severe"):
        if gname not in groups_summary:
            continue
        print(f"\n[{gname}] n={groups_summary[gname]['n']}")
        for arm in ARMS:
            d = groups_summary[gname][arm]
            print(
                f"  {arm:18s}: SSIM={d['mel_ssim']:.4f} | KL={d['kl1000']:.4f} | "
                f"high_mod={d['high_mod']:.4f} | MSD={d['mod_spec']:.4f} | g_ph={d['g_ph_mean']:.3f} g_mag={d['g_mag_mean']:.3f}"
            )
    for attr in ("stereo", "bright"):
        if attr in guards_summary:
            ga = guards_summary[attr]
            print(f"\nGuard [{attr}] (n={ga['n']}):")
            for arm in ARMS:
                print(f"  {arm:18s}: err={ga['arms'][arm]['err']:.4f} | norm={ga['arms'][arm]['norm']:+.4f} | ok={ga['arms'][arm]['ok']}")


if __name__ == "__main__":
    main()
