"""Phase 0 (V4-9c-v2): Joint Counterfactual Action Oracle with localized 0.5-10 Hz low_mod (2.0s context).

Tests on Pilot Val (N=560, 80 sources) whether adding localized low-modulation (reverb tail) cost
prevents the joint oracle from over-selecting act1_keep_p and worsening ModSpec (MSD) on Reverb.
Never touches Dev 280 or Locked Confirm.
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
import torch
import torch.nn.functional as F

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.eval_dev import logmel  # noqa: E402
from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    BANDS_4,
    N_BANDS_4,
    WIN_SAMPLES,
    LocalPhaseUtilityHead,
    _macro_slices_1025,
    build_band_map_4,
    compute_high_mod_targets,
    extract_blind_window_features,
    upsample_gate_to_stft,
)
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
from scripts.extension.v4_9_pilot_val_audit import (  # noqa: E402
    ACTION_NAMES,
    REVERB_SET,
    build_group_masks,
    extract_attr_errors,
    load_source_bundle,
    render_from_gates,
    res,
)
from scripts.extension.v4_runtime import checkpoint_inference_config, spectral_scores  # noqa: E402
from scripts.neural_codec_bypass.fallback_attributes import evaluator  # noqa: E402

SR = 44100
EVAL_ARMS = ("a1_deadzone", "oracle_lm1_m03", "oracle_lm2_m03", "oracle_lm1_no_m", "oracle_5act_m03")
ORACLE_ARMS = ("oracle_lm1_m03", "oracle_lm2_m03", "oracle_lm1_no_m", "oracle_5act_m03")


def _band_masks_513(sr: int = SR, device: torch.device | None = None) -> list[torch.Tensor]:
    freqs = torch.linspace(0.0, float(sr) / 2.0, 1024 // 2 + 1, device=device)
    masks: list[torch.Tensor] = []
    for b_idx, (_, lo, hi) in enumerate(BANDS_4):
        if b_idx == len(BANDS_4) - 1:
            masks.append(freqs >= lo)
        else:
            masks.append((freqs >= lo) & (freqs < hi))
    return masks


@torch.no_grad()
def compute_low_mod_2s_cost(
    y_actions: torch.Tensor,
    c_t: torch.Tensor,
    n_win: int = 10,
    w_len: int = WIN_SAMPLES,
) -> torch.Tensor:
    """Compute localized 0.5-10.0 Hz modulation distance (6, W, 4) over 2.0s centered context windows."""
    y_both = torch.cat([y_actions, c_t], dim=0)  # (7, 2, N)
    ym = 0.5 * (y_both[:, 0] + y_both[:, 1]).float()  # (7, N)
    device = y_actions.device

    ctx_len = 4 * w_len
    pad_l = (ctx_len - w_len) // 2
    pad_r = (ctx_len - w_len) - pad_l
    pad_mode = "reflect" if ym.shape[-1] > max(pad_l, pad_r) else "constant"
    ym_pad = F.pad(ym.unsqueeze(1), (pad_l, pad_r), mode=pad_mode).squeeze(1)

    wins = ym_pad.unfold(dimension=-1, size=ctx_len, step=w_len)[:, :n_win, :].contiguous()  # (7, W, ctx_len)
    win_1024 = torch.hann_window(1024, periodic=True, device=device, dtype=torch.float32)
    z = torch.stft(
        wins.reshape(-1, ctx_len),
        n_fft=1024,
        hop_length=512,
        win_length=1024,
        window=win_1024,
        center=True,
        return_complex=True,
    )
    pw = z.real**2 + z.imag**2  # (7*W, 513, T1024)
    t1024 = pw.shape[-1]

    b_masks = _band_masks_513(sr=SR, device=device)
    envs = [torch.sqrt(pw[:, mb, :].mean(dim=1) + 1e-12) for mb in b_masks]
    env_all = torch.stack(envs, dim=1).reshape(7, n_win, N_BANDS_4, t1024)

    rms_c = torch.sqrt(env_all[6:7].square().mean(dim=-1) + 1e-12)  # (1, W, 4)
    mod_w = torch.hann_window(t1024, periodic=True, device=device, dtype=torch.float32).view(1, 1, 1, t1024)
    d_env = (env_all - env_all.mean(dim=-1, keepdim=True)) * mod_w

    mod_freqs = torch.arange(t1024 // 2 + 1, device=device, dtype=torch.float32) * (float(SR) / 512.0 / float(t1024))
    lo_mask = (mod_freqs >= 0.5) & (mod_freqs <= 10.0)
    spec = torch.fft.rfft(d_env, dim=-1).abs()[..., lo_mask]
    spec_n = spec / (torch.linalg.norm(spec, dim=-1, keepdim=True) + 1e-8)

    active = (rms_c > 3e-6).float()
    return active * torch.linalg.norm(spec_n[:6] - spec_n[6:7], dim=-1)


@torch.no_grad()
def extract_v49c2_components(
    model: HybridV4Net,
    local_head: LocalPhaseUtilityHead,
    band_map_4: torch.Tensor,
    x_t: torch.Tensor,
    s_t: torch.Tensor,
) -> dict[str, torch.Tensor | int]:
    """Extract frozen V4-7c pre-routing tensors + local phase utility map."""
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
    u_loc_stft = upsample_gate_to_stft(torch.sigmoid(local_head(feats)), n_frames=n_frames, band_map_4=band_map_4)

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
        "scale": scale,
        "n_samples": int(n_samples),
        "n_frames": int(n_frames),
        "n_win": int(feats.shape[1]),
    }


@torch.no_grad()
def synthesize_lowmod_oracles(
    model: HybridV4Net,
    comps: dict[str, torch.Tensor | int],
    c_t: torch.Tensor,
    band_map_4: torch.Tensor,
    macro_slices: list[tuple[int, int]],
) -> dict[str, dict]:
    """Render 6 complete actions once, compute J1/J2 with localized low_mod, and synthesize 4 oracle arms."""
    g_ms = comps["g_ms"]
    w_hf = comps["w_hf"]
    gamma = comps["gamma_bins"]
    u_ph_dz = torch.clamp((comps["u_loc_stft"] - 0.25) / 0.50, 0.0, 1.0)

    gm0 = g_ms + u_ph_dz * gamma * (1.0 - g_ms)
    gm0 = gm0 + w_hf * (1.0 - gm0)
    gp0 = u_ph_dz.expand_as(g_ms)
    rg0 = ((1.0 - u_ph_dz) * (1.0 - w_hf)).expand_as(g_ms)

    ones = torch.ones_like(g_ms)
    zeros = torch.zeros_like(g_ms)
    w_hf_2 = w_hf.expand_as(g_ms)
    r_keep = (1.0 - w_hf).expand_as(g_ms)
    gm_p = g_ms + w_hf_2 * (1.0 - g_ms)
    gm_mid_base = 0.5 * (g_ms + 1.0)
    gm_mid = gm_mid_base + w_hf_2 * (1.0 - gm_mid_base)

    gm_6 = torch.cat([gm0, gm_p, gm_p, ones, ones, gm_mid], dim=0)
    gp_6 = torch.cat([gp0, zeros, ones, zeros, ones, ones], dim=0)
    rg_6 = torch.cat([rg0, r_keep, zeros, zeros, zeros, zeros], dim=0)

    mag_fused = (1.0 - gm_6) * comps["mag_p"] + gm_6 * comps["mag_s"]
    u_mix = (1.0 - gp_6) * comps["u_p"] + gp_6 * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat_6 = mag_fused * (u_mix / u_norm) + comps["residual_scale"] * rg_6 * comps["r_ms"]

    n_samples = int(comps["n_samples"])
    n_frames = int(comps["n_frames"])
    n_win = int(comps["n_win"])
    w_len = min(WIN_SAMPLES, n_samples)

    y_ms_6 = istft_ms(z_hat_6, length=n_samples, n_fft=model.n_fft, hop=model.hop)
    y_actions = ms_to_lr(y_ms_6) * comps["scale"]  # (6, 2, N)

    d_hm = compute_high_mod_targets(y_actions, y_actions, c_t.expand(6, -1, -1))["d_p"]  # (6, W, 4)
    d_lm = compute_low_mod_2s_cost(y_actions, c_t, n_win=n_win, w_len=w_len)  # (6, W, 4)

    scale = comps["scale"]
    c_in = c_t / scale
    z_c_in = stft_ms(lr_to_ms(c_in), n_fft=model.n_fft, hop=model.hop)
    log_c = torch.log(z_c_in.abs().float() + 1e-4)
    z_a_re = stft_ms(lr_to_ms(y_actions / scale), n_fft=model.n_fft, hop=model.hop)
    log_a = torch.log(z_a_re.abs().float() + 1e-4)

    mag_errs = []
    for s_f, e_f in macro_slices:
        mag_errs.append(torch.abs(log_a[:, :, s_f:e_f, :] - log_c[:, :, s_f:e_f, :]).mean(dim=(1, 2)))
    d_mag = F.adaptive_avg_pool1d(torch.stack(mag_errs, dim=1), n_win).transpose(1, 2)  # (6, W, 4)

    j1 = d_hm + 1.0 * d_lm + 0.5 * d_mag
    j2 = d_hm + 2.0 * d_lm + 0.5 * d_mag
    j1_no1 = j1.clone()
    j1_no1[1] = float("inf")

    def _select_and_render(j_mat: torch.Tensor, margin: float) -> dict:
        best_a = j_mat.argmin(dim=0)
        if margin > 0.0:
            j_min = j_mat.min(dim=0).values
            amap = torch.where((j_mat[0] - j_min) <= margin, torch.zeros_like(best_a), best_a)
        else:
            amap = best_a
        oh = F.one_hot(amap, num_classes=6).permute(2, 0, 1).float()
        w_stft = upsample_gate_to_stft(oh, n_frames=n_frames, band_map_4=band_map_4)
        w_stft = w_stft / torch.clamp(w_stft.sum(dim=0, keepdim=True), min=1e-8)
        gm_o = (w_stft * gm_6).sum(dim=0, keepdim=True)
        gp_o = (w_stft * gp_6).sum(dim=0, keepdim=True)
        rg_o = (w_stft * rg_6).sum(dim=0, keepdim=True)
        y_o, _, _, _ = render_from_gates(model, comps, gm_o, gp_o, rg_o)
        return {
            "y": y_o,
            "g_ph_mean": float(gp_o.mean().item()),
            "g_mag_mean": float(gm_o.mean().item()),
            "hist": oh.mean(dim=(1, 2)).cpu().numpy(),
        }

    return {
        "a1_gates": (gm0, gp0, rg0),
        "oracle_lm1_m03": _select_and_render(j1, margin=0.03),
        "oracle_lm2_m03": _select_and_render(j2, margin=0.03),
        "oracle_lm1_no_m": _select_and_render(j1, margin=0.0),
        "oracle_5act_m03": _select_and_render(j1_no1, margin=0.03),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt-7c", type=Path, default=ROOT / "artifacts/10_extension/v4/kaggle_out_v4_7c/out/v4_7c/best.pt")
    ap.add_argument("--local-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/local_head.pt")
    ap.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_9c_v2_lowmod_oracle")
    ap.add_argument("--max-sources", type=int, default=0, help="0 = all 80 Pilot Val sources (560 clips)")
    args = ap.parse_args()

    t0 = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Phase 0 (V4-9c-v2) Low-Modulation Joint Action Oracle starting on {device}", flush=True)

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

    band_map_4 = build_band_map_4(n_freqs=1025, sr=SR).to(device)
    macro_slices = _macro_slices_1025(n_freqs=1025, sr=SR)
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

                comps = extract_v49c2_components(model, local_head, band_map_4, x_t, s_t)
                active_degs = [d for d in item["degs"] if d not in REVERB_SET]

                if len(records) < 5:
                    p_rev_4d = comps["p_rev"][:, None, None, None]
                    gm_7c = comps["g_ms"] + p_rev_4d * comps["gamma_bins"] * (1.0 - comps["g_ms"])
                    gm_7c = gm_7c + comps["w_hf"] * (1.0 - gm_7c)
                    gp_7c = 1.0 - (1.0 - comps["g_ph_raw"]) * (1.0 - p_rev_4d)
                    rg_7c = ((1.0 - p_rev_4d) * (1.0 - comps["w_hf"])).expand_as(comps["g_ms"])
                    y_7c, _, _, _ = render_from_gates(model, comps, gm_7c, gp_7c, rg_7c)
                    with torch.no_grad():
                        y_ref, _ = model.forward_track(x_t, s_t, chunk_sec=cfg["chunk_sec"], overlap_ratio=0.5)
                    diff = float(torch.max(torch.abs(y_7c - y_ref)).item())
                    parity_diffs.append(diff)
                    if diff >= 1e-4:
                        raise RuntimeError(f"Parity check FAILED on {item['sample_id']}: {diff:.3e}")

                orcs = synthesize_lowmod_oracles(model, comps, c_t, band_map_4, macro_slices)
                gm0, gp0, rg0 = orcs["a1_gates"]
                y_a1, _, _, _ = render_from_gates(model, comps, gm0, gp0, rg0)

                arm_inputs = {
                    "a1_deadzone": {
                        "y": y_a1,
                        "g_ph_mean": float(gp0.mean().item()),
                        "g_mag_mean": float(gm0.mean().item()),
                    }
                }
                for o_arm in ORACLE_ARMS:
                    arm_inputs[o_arm] = orcs[o_arm]

                arm_out: dict[str, dict] = {}
                for arm in EVAL_ARMS:
                    d_in = arm_inputs[arm]
                    y_arm = d_in["y"]
                    hm_val = float(compute_high_mod_targets(y_arm, y_arm, c_t)["d_p"].mean().item())
                    ms_val = float(modspec_fn(y_arm, c_t).item())
                    y_np = y_arm.squeeze(0).cpu().numpy()
                    ssim_v, kl_v = spectral_scores(mc, y_np)
                    err_inp, err_a0, err_cand = extract_attr_errors(evaluate_fn, c_np, x_np, s_np, y_np, active_degs)
                    for v in (hm_val, ms_val, ssim_v, kl_v, d_in["g_ph_mean"], d_in["g_mag_mean"]):
                        if not np.isfinite(v):
                            nan_count += 1
                    arm_out[arm] = {
                        "mel_ssim": ssim_v,
                        "kl1000": kl_v,
                        "high_mod": hm_val,
                        "mod_spec": ms_val,
                        "g_ph_mean": d_in["g_ph_mean"],
                        "g_mag_mean": d_in["g_mag_mean"],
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
                    "hists": {o_arm: orcs[o_arm]["hist"] for o_arm in ORACLE_ARMS},
                })

            if (s_idx + 1) % 10 == 0 or (s_idx + 1) == len(src_lists):
                print(f"  Processed {s_idx + 1}/{len(src_lists)} sources ({len(records)} clips) in {time.time() - t0:.1f}s", flush=True)

    masks = build_group_masks(records)
    group_counts = {g: int(m.sum()) for g, m in masks.items()}

    groups_summary: dict[str, dict] = {}
    action_hists: dict[str, dict] = {}
    for gname, m in masks.items():
        if not m.any():
            continue
        idxs = np.where(m)[0]
        groups_summary[gname] = {"n": int(m.sum())}
        for arm in EVAL_ARMS:
            groups_summary[gname][arm] = {
                mk: float(np.mean([records[i]["arms"][arm][mk] for i in idxs]))
                for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean")
            }
        action_hists[gname] = {
            o_arm: {
                aname: float(np.mean([records[i]["hists"][o_arm][a_idx] for i in idxs]) * 100.0)
                for a_idx, aname in enumerate(ACTION_NAMES)
            }
            for o_arm in ORACLE_ARMS
        }

    all_attrs = sorted({d for r in records for d in r["arms"]["a1_deadzone"]["err_cand"].keys()})
    guards_summary: dict[str, dict] = {}
    for attr in all_attrs:
        idxs = [i for i, r in enumerate(records) if attr in r["arms"]["a1_deadzone"]["err_cand"]]
        inp_e = float(np.mean([records[i]["arms"]["a1_deadzone"]["err_inp"][attr] for i in idxs]))
        a0_e = float(np.mean([records[i]["arms"]["a1_deadzone"]["err_a0"][attr] for i in idxs]))
        eligible = len(idxs) >= 10 and inp_e > 1e-12
        per_arm = {}
        for arm in EVAL_ARMS:
            ce = float(np.mean([records[i]["arms"][arm]["err_cand"][attr] for i in idxs]))
            norm = (ce - a0_e) / inp_e if inp_e > 1e-12 else 0.0
            per_arm[arm] = {"err": ce, "norm": norm, "ok": (not eligible) or (norm <= 0.05)}
        guards_summary[attr] = {"n": len(idxs), "eligible": eligible, "input_err": inp_e, "a0_err": a0_e, "arms": per_arm}

    violations_by_arm = {
        arm: [a for a, g in guards_summary.items() if g["eligible"] and not g["arms"][arm]["ok"]]
        for arm in EVAL_ARMS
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
        "action_histograms_pct": action_hists,
        "guards": guards_summary,
        "violations": violations_by_arm,
    }
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fieldnames = ["sample_id", "source_id", "degs", "p_rev", "flat2"]
    for arm in EVAL_ARMS:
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
            for arm in EVAL_ARMS:
                for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean"):
                    row[f"{arm}_{mk}"] = r["arms"][arm][mk]
            w.writerow(row)

    print(f"\nDONE V4-9c-v2 in {summary['elapsed_sec']}s | clips={len(records)} | parity={summary['parity_max_abs_diff']:.3e} | nan={nan_count}")
    print("Guard violations on Pilot Val:", violations_by_arm)
    for gname in ("all", "reverb_det", "reverb_miss", "nonreverb_linear", "nonreverb_clip_light", "nonreverb_clip_severe"):
        if gname not in groups_summary:
            continue
        print(f"\n[{gname}] n={groups_summary[gname]['n']}")
        for arm in EVAL_ARMS:
            d = groups_summary[gname][arm]
            print(
                f"  {arm:16s}: SSIM={d['mel_ssim']:.4f} | KL={d['kl1000']:.4f} | "
                f"high_mod={d['high_mod']:.4f} | MSD={d['mod_spec']:.4f} | g_ph={d['g_ph_mean']:.3f} g_mag={d['g_mag_mean']:.3f}"
            )

    for o_arm in ("oracle_lm1_m03", "oracle_lm2_m03", "oracle_5act_m03"):
        print(f"\n=== Action Usage (%) — {o_arm} ===")
        for gname in ("all", "reverb_det", "reverb_miss", "nonreverb_linear", "nonreverb_clip_severe"):
            if gname not in action_hists:
                continue
            hd = action_hists[gname][o_arm]
            s_pct = " | ".join(f"{an}={hd[an]:.1f}%" for an in ACTION_NAMES)
            print(f"  {gname:22s}: {s_pct}")

    for attr in ("stereo", "bright"):
        if attr in guards_summary:
            ga = guards_summary[attr]
            print(f"\nGuard [{attr}] (n={ga['n']}):")
            for arm in EVAL_ARMS:
                print(f"  {arm:16s}: err={ga['arms'][arm]['err']:.4f} | norm={ga['arms'][arm]['norm']:+.4f} | ok={ga['arms'][arm]['ok']}")


if __name__ == "__main__":
    main()
