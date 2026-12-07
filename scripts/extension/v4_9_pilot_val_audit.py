"""V4-9 Pilot Val Zero-Train Audit (N=560, 80 sources):
  - V4-9a: STFT Consistency Audit across raw S, raw P, V4-7c, A1, and A2 arms.
  - V4-9b: Zero-train Hierarchical Global + Local routing (z_L + 0.35 * z_G).
  - V4-9c: Joint Counterfactual Action Oracle across 6 complete (mag, phase, residual) actions.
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
import soundfile as sf
import torch
import torch.nn.functional as F

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.eval_dev import logmel  # noqa: E402
from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    GlobalClipPhaseHead,
    LocalPhaseUtilityHead,
    _macro_slices_1025,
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
CONS_ARMS = ("s_raw", "p_raw", "baseline_7c", "a1_deadzone", "a2_rph_direct", "a2_rph_hybrid_max")
ACTION_NAMES = ("act0_a1", "act1_keep_p", "act2_pmag_sph", "act3_smag_pph", "act4_full_s", "act5_mid_sph")
EVAL_ARMS = ("baseline_7c", "a1_deadzone", "v4_9b_hier_a1", "oracle_clip", "oracle_local", "oracle_local_m03")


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
def stft_consistency_metrics(z_hat: torch.Tensor, model: HybridV4Net, n_samples: int) -> tuple[float, float, torch.Tensor]:
    """Measure STFT inconsistency ||Z_hat - STFT(iSTFT(Z_hat))|| / ||Z_hat|| and reuse y_ms."""
    y_ms = istft_ms(z_hat, length=n_samples, n_fft=model.n_fft, hop=model.hop)
    z_re = stft_ms(y_ms, n_fft=model.n_fft, hop=model.hop).to(torch.complex64)
    cons_rel = float((torch.linalg.norm(z_hat - z_re) / (torch.linalg.norm(z_hat) + 1e-8)).item())
    cons_mag_rel = float((torch.linalg.norm(z_hat.abs() - z_re.abs()) / (torch.linalg.norm(z_hat.abs()) + 1e-8)).item())
    return cons_rel, cons_mag_rel, y_ms


@torch.no_grad()
def extract_raw_routing_components(
    model: HybridV4Net,
    local_head: LocalPhaseUtilityHead,
    global_head: GlobalClipPhaseHead,
    local_mag_head: LocalPhaseUtilityHead,
    band_map_4: torch.Tensor,
    x_t: torch.Tensor,
    s_t: torch.Tensor,
) -> dict[str, torch.Tensor | int]:
    """Extract frozen V4-7c pre-routing tensors + local, hierarchical global+local, and mag utility maps."""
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
    z_l = local_head(feats)
    z_g = global_head(feats)
    u_loc_stft = upsample_gate_to_stft(torch.sigmoid(z_l), n_frames=n_frames, band_map_4=band_map_4)
    u_hier_stft = upsample_gate_to_stft(torch.sigmoid(z_l + 0.35 * z_g), n_frames=n_frames, band_map_4=band_map_4)
    u_mag_stft = upsample_gate_to_stft(torch.sigmoid(local_mag_head(feats)), n_frames=n_frames, band_map_4=band_map_4)

    return {
        "z_s_c": z_s_c,
        "f_w": f_w,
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
        "u_hier_stft": u_hier_stft,
        "u_mag_stft": u_mag_stft,
        "scale": scale,
        "n_samples": int(n_samples),
        "n_frames": int(n_frames),
        "n_win": int(feats.shape[1]),
    }


@torch.no_grad()
def render_from_gates(
    model: HybridV4Net,
    comps: dict[str, torch.Tensor | int],
    g_m_eff: torch.Tensor,
    g_ph_eff: torch.Tensor,
    r_gate: torch.Tensor,
) -> tuple[torch.Tensor, float, float, torch.Tensor]:
    """Synthesize waveform (B, 2, N) and consistency metrics from batched or single gates."""
    mag_fused = (1.0 - g_m_eff) * comps["mag_p"] + g_m_eff * comps["mag_s"]
    u_mix = (1.0 - g_ph_eff) * comps["u_p"] + g_ph_eff * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat = mag_fused * (u_mix / u_norm) + comps["residual_scale"] * r_gate * comps["r_ms"]
    cons_rel, cons_mag_rel, y_ms = stft_consistency_metrics(z_hat, model, int(comps["n_samples"]))
    y_out = ms_to_lr(y_ms) * comps["scale"]
    return y_out, cons_rel, cons_mag_rel, z_hat


@torch.no_grad()
def compute_gates_for_routing_arm(comps: dict[str, torch.Tensor | int], arm: str) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Return (g_m_eff, g_ph_eff, r_gate) with explicit shape (1, 2, F, T)."""
    g_ms = comps["g_ms"]
    w_hf = comps["w_hf"]
    gamma = comps["gamma_bins"]
    u_ph_dz = torch.clamp((comps["u_loc_stft"] - 0.25) / 0.50, 0.0, 1.0)

    if arm == "baseline_7c":
        p_rev_4d = comps["p_rev"][:, None, None, None]
        g_ph = 1.0 - (1.0 - comps["g_ph_raw"]) * (1.0 - p_rev_4d)
        g_m_base = g_ms + p_rev_4d * gamma * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_g = ((1.0 - p_rev_4d) * (1.0 - w_hf)).expand_as(g_ms)
        return g_m, g_ph, r_g
    if arm == "a1_deadzone":
        g_ph = u_ph_dz.expand_as(g_ms)
        g_m_base = g_ms + u_ph_dz * gamma * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_g = ((1.0 - u_ph_dz) * (1.0 - w_hf)).expand_as(g_ms)
        return g_m, g_ph, r_g
    if arm == "v4_9b_hier_a1":
        u_eff = torch.clamp((comps["u_hier_stft"] - 0.25) / 0.50, 0.0, 1.0)
        g_ph = u_eff.expand_as(g_ms)
        g_m_base = g_ms + u_eff * gamma * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_g = ((1.0 - u_eff) * (1.0 - w_hf)).expand_as(g_ms)
        return g_m, g_ph, r_g
    if arm == "a2_rph_direct":
        u_mag = comps["u_mag_stft"]
        g_ph = u_ph_dz.expand_as(g_ms)
        g_m_base = g_ms + u_mag * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_g = ((1.0 - u_ph_dz) * (1.0 - w_hf)).expand_as(g_ms)
        return g_m, g_ph, r_g
    if arm == "a2_rph_hybrid_max":
        u_mag_f = torch.clamp((comps["u_mag_stft"] - 0.15) / 0.65, 0.0, 1.0)
        g_ph = u_ph_dz.expand_as(g_ms)
        m_drive = torch.maximum(u_ph_dz * gamma, u_mag_f)
        g_m_base = g_ms + m_drive * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_g = ((1.0 - u_ph_dz) * (1.0 - w_hf)).expand_as(g_ms)
        return g_m, g_ph, r_g
    raise ValueError(f"Unknown routing arm: {arm}")


@torch.no_grad()
def build_six_action_gates(comps: dict[str, torch.Tensor | int]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Return stacked (6, 2, F, T) tensors (g_m_6, g_ph_6, r_g_6) for ACTION_NAMES."""
    g_ms = comps["g_ms"]
    w_hf = comps["w_hf"]

    gm0, gp0, rg0 = compute_gates_for_routing_arm(comps, "a1_deadzone")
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
    return gm_6, gp_6, rg_6


@torch.no_grad()
def synthesize_joint_action_oracles(
    model: HybridV4Net,
    comps: dict[str, torch.Tensor | int],
    c_t: torch.Tensor,
    band_map_4: torch.Tensor,
    macro_slices: list[tuple[int, int]],
) -> dict[str, dict]:
    """Render all 6 complete actions in batch, score post-iSTFT J, and synthesize 3 oracle arms."""
    gm_6, gp_6, rg_6 = build_six_action_gates(comps)
    mag_fused = (1.0 - gm_6) * comps["mag_p"] + gm_6 * comps["mag_s"]
    u_mix = (1.0 - gp_6) * comps["u_p"] + gp_6 * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat_6 = mag_fused * (u_mix / u_norm) + comps["residual_scale"] * rg_6 * comps["r_ms"]
    n_samples = int(comps["n_samples"])
    n_frames = int(comps["n_frames"])
    n_win = int(comps["n_win"])

    y_ms_6 = istft_ms(z_hat_6, length=n_samples, n_fft=model.n_fft, hop=model.hop)
    y_actions = ms_to_lr(y_ms_6) * comps["scale"]  # (6, 2, N)

    d_hm = compute_high_mod_targets(y_actions, y_actions, c_t.expand(6, -1, -1))["d_p"]  # (6, W, 4)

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

    j_cost = d_hm + 0.5 * d_mag  # (6, W, 4)
    best_clip_act = int(j_cost.mean(dim=(1, 2)).argmin().item())
    y_clip = y_actions[best_clip_act : best_clip_act + 1]
    cons_clip, _, _ = stft_consistency_metrics(z_hat_6[best_clip_act : best_clip_act + 1], model, n_samples)

    a_star = j_cost.argmin(dim=0)  # (W, 4)
    j_min = j_cost.min(dim=0).values
    a_star_m03 = torch.where((j_cost[0] - j_min) <= 0.03, torch.zeros_like(a_star), a_star)

    def _blend_from_map(amap: torch.Tensor) -> tuple[torch.Tensor, float, float, float, np.ndarray]:
        oh = F.one_hot(amap, num_classes=6).permute(2, 0, 1).float()  # (6, W, 4)
        w_stft = upsample_gate_to_stft(oh, n_frames=n_frames, band_map_4=band_map_4)  # (6, 1, F, T)
        w_stft = w_stft / torch.clamp(w_stft.sum(dim=0, keepdim=True), min=1e-8)
        gm_o = (w_stft * gm_6).sum(dim=0, keepdim=True)
        gp_o = (w_stft * gp_6).sum(dim=0, keepdim=True)
        rg_o = (w_stft * rg_6).sum(dim=0, keepdim=True)
        y_o, crel, _, _ = render_from_gates(model, comps, gm_o, gp_o, rg_o)
        hist = oh.mean(dim=(1, 2)).cpu().numpy()
        return y_o, float(gp_o.mean().item()), float(gm_o.mean().item()), crel, hist

    y_loc, gp_loc, gm_loc, crel_loc, hist_loc = _blend_from_map(a_star)
    y_m03, gp_m03, gm_m03, crel_m03, hist_m03 = _blend_from_map(a_star_m03)

    hist_clip = np.zeros(6, dtype=np.float64)
    hist_clip[best_clip_act] = 1.0

    return {
        "oracle_clip": {
            "y": y_clip,
            "g_ph_mean": float(gp_6[best_clip_act].mean().item()),
            "g_mag_mean": float(gm_6[best_clip_act].mean().item()),
            "cons_rel": cons_clip,
            "hist": hist_clip,
        },
        "oracle_local": {
            "y": y_loc,
            "g_ph_mean": gp_loc,
            "g_mag_mean": gm_loc,
            "cons_rel": crel_loc,
            "hist": hist_loc,
        },
        "oracle_local_m03": {
            "y": y_m03,
            "g_ph_mean": gp_m03,
            "g_mag_mean": gm_m03,
            "cons_rel": crel_m03,
            "hist": hist_m03,
        },
    }


def extract_attr_errors(evaluate_fn, c_np, x_np, s_np, y_np, active_degs: list[str]) -> tuple[dict[str, float], dict[str, float], dict[str, float]]:
    """Compute official input_err, a0_err (using teacher s), and cand_err for active non-reverb degs."""
    if not active_degs:
        return {}, {}, {}
    c, x, s, y = c_np.T, x_np.T, s_np.T, y_np.T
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
    has_bright = np.array(["bright" in r["degs"] for r in records], dtype=bool)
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
        "bright_subset": has_bright,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt-7c", type=Path, default=ROOT / "artifacts/10_extension/v4/kaggle_out_v4_7c/out/v4_7c/best.pt")
    ap.add_argument("--local-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/local_head.pt")
    ap.add_argument("--global-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/global_head.pt")
    ap.add_argument("--local-mag-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_a2_pilot/out/v4_8_a2/local_mag_head.pt")
    ap.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_9_pilot_val_audit")
    ap.add_argument("--max-sources", type=int, default=0, help="0 = all 80 Pilot Val sources (560 clips)")
    args = ap.parse_args()

    t0 = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"V4-9 Pilot Val Audit (9a Consistency + 9b Hier + 9c Joint Oracle) on {device}", flush=True)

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

    global_head = GlobalClipPhaseHead().to(device)
    global_head.load_state_dict(torch.load(args.global_head, map_location="cpu", weights_only=False)["state_dict"])
    global_head.eval()

    local_mag_head = LocalPhaseUtilityHead().to(device)
    local_mag_head.load_state_dict(torch.load(args.local_mag_head, map_location="cpu", weights_only=False)["state_dict"])
    local_mag_head.eval()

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

                comps = extract_raw_routing_components(
                    model, local_head, global_head, local_mag_head, band_map_4, x_t, s_t
                )
                active_degs = [d for d in item["degs"] if d not in REVERB_SET]
                n_samples = int(comps["n_samples"])

                # --- Part A: V4-9a STFT Consistency Audit ---
                cons_out: dict[str, dict[str, float]] = {}
                c_s_rel, c_s_mag, _ = stft_consistency_metrics(comps["z_s_c"], model, n_samples)
                c_p_rel, c_p_mag, _ = stft_consistency_metrics(comps["f_w"], model, n_samples)
                cons_out["s_raw"] = {"cons_rel": c_s_rel, "cons_mag_rel": c_s_mag}
                cons_out["p_raw"] = {"cons_rel": c_p_rel, "cons_mag_rel": c_p_mag}

                arm_out: dict[str, dict] = {}
                routing_arms = ("baseline_7c", "a1_deadzone", "v4_9b_hier_a1", "a2_rph_direct", "a2_rph_hybrid_max")
                for r_arm in routing_arms:
                    gm, gp, rg = compute_gates_for_routing_arm(comps, r_arm)
                    y_arm, c_rel, c_mrel, _ = render_from_gates(model, comps, gm, gp, rg)
                    if r_arm in CONS_ARMS:
                        cons_out[r_arm] = {"cons_rel": c_rel, "cons_mag_rel": c_mrel}
                    if r_arm not in EVAL_ARMS:
                        continue
                    if r_arm == "baseline_7c" and len(records) < 5:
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
                    gp_m, gm_m = float(gp.mean().item()), float(gm.mean().item())
                    for v in (hm_val, ms_val, ssim_v, kl_v, gp_m, gm_m, c_rel, c_mrel):
                        if not np.isfinite(v):
                            nan_count += 1
                    arm_out[r_arm] = {
                        "mel_ssim": ssim_v,
                        "kl1000": kl_v,
                        "high_mod": hm_val,
                        "mod_spec": ms_val,
                        "g_ph_mean": gp_m,
                        "g_mag_mean": gm_m,
                        "cons_rel": c_rel,
                        "err_inp": err_inp,
                        "err_a0": err_a0,
                        "err_cand": err_cand,
                    }

                # --- Part C: V4-9c Joint Counterfactual Action Oracles ---
                orcs = synthesize_joint_action_oracles(model, comps, c_t, band_map_4, macro_slices)
                for o_arm, od in orcs.items():
                    y_arm = od["y"]
                    hm_val = float(compute_high_mod_targets(y_arm, y_arm, c_t)["d_p"].mean().item())
                    ms_val = float(modspec_fn(y_arm, c_t).item())
                    y_np = y_arm.squeeze(0).cpu().numpy()
                    ssim_v, kl_v = spectral_scores(mc, y_np)
                    err_inp, err_a0, err_cand = extract_attr_errors(evaluate_fn, c_np, x_np, s_np, y_np, active_degs)
                    for v in (hm_val, ms_val, ssim_v, kl_v, od["g_ph_mean"], od["g_mag_mean"], od["cons_rel"]):
                        if not np.isfinite(v):
                            nan_count += 1
                    arm_out[o_arm] = {
                        "mel_ssim": ssim_v,
                        "kl1000": kl_v,
                        "high_mod": hm_val,
                        "mod_spec": ms_val,
                        "g_ph_mean": od["g_ph_mean"],
                        "g_mag_mean": od["g_mag_mean"],
                        "cons_rel": od["cons_rel"],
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
                    "cons": cons_out,
                    "arms": arm_out,
                    "hist_clip": orcs["oracle_clip"]["hist"],
                    "hist_local": orcs["oracle_local"]["hist"],
                    "hist_m03": orcs["oracle_local_m03"]["hist"],
                })

            if (s_idx + 1) % 10 == 0 or (s_idx + 1) == len(src_lists):
                print(f"  Processed {s_idx + 1}/{len(src_lists)} sources ({len(records)} clips) in {time.time() - t0:.1f}s", flush=True)

    masks = build_group_masks(records)
    group_counts = {g: int(m.sum()) for g, m in masks.items()}

    cons_summary: dict[str, dict] = {}
    groups_summary: dict[str, dict] = {}
    action_hists: dict[str, dict] = {}

    for gname, m in masks.items():
        if not m.any():
            continue
        idxs = np.where(m)[0]
        cons_summary[gname] = {
            c_arm: {
                "cons_rel": float(np.mean([records[i]["cons"][c_arm]["cons_rel"] for i in idxs])),
                "cons_mag_rel": float(np.mean([records[i]["cons"][c_arm]["cons_mag_rel"] for i in idxs])),
            }
            for c_arm in CONS_ARMS
        }
        groups_summary[gname] = {"n": int(m.sum())}
        for arm in EVAL_ARMS:
            groups_summary[gname][arm] = {
                mk: float(np.mean([records[i]["arms"][arm][mk] for i in idxs]))
                for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "cons_rel", "g_ph_mean", "g_mag_mean")
            }
        action_hists[gname] = {
            hname: {
                aname: float(np.mean([records[i][hname][a_idx] for i in idxs]) * 100.0)
                for a_idx, aname in enumerate(ACTION_NAMES)
            }
            for hname in ("hist_clip", "hist_local", "hist_m03")
        }

    all_attrs = sorted({d for r in records for d in r["arms"]["baseline_7c"]["err_cand"].keys()})
    guards_summary: dict[str, dict] = {}
    for attr in all_attrs:
        idxs = [i for i, r in enumerate(records) if attr in r["arms"]["baseline_7c"]["err_cand"]]
        inp_e = float(np.mean([records[i]["arms"]["baseline_7c"]["err_inp"][attr] for i in idxs]))
        a0_e = float(np.mean([records[i]["arms"]["baseline_7c"]["err_a0"][attr] for i in idxs]))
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
        "consistency": cons_summary,
        "groups": groups_summary,
        "action_histograms_pct": action_hists,
        "guards": guards_summary,
        "violations": violations_by_arm,
    }
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fieldnames = ["sample_id", "source_id", "degs", "p_rev", "flat2"]
    for c_arm in CONS_ARMS:
        fieldnames.append(f"cons_{c_arm}")
    for arm in EVAL_ARMS:
        for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean"):
            fieldnames.append(f"{arm}_{mk}")
    fieldnames.append("oracle_clip_action")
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
                "oracle_clip_action": ACTION_NAMES[int(np.argmax(r["hist_clip"]))],
            }
            for c_arm in CONS_ARMS:
                row[f"cons_{c_arm}"] = r["cons"][c_arm]["cons_rel"]
            for arm in EVAL_ARMS:
                for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean"):
                    row[f"{arm}_{mk}"] = r["arms"][arm][mk]
            w.writerow(row)

    print(f"\nDONE V4-9 Pilot Val Audit in {summary['elapsed_sec']}s | clips={len(records)} | parity={summary['parity_max_abs_diff']:.3e} | nan={nan_count}")
    print("\n=== V4-9a: STFT Consistency (cons_rel / cons_mag_rel) ===")
    for gname in ("all", "reverb_all", "nonreverb_linear", "nonreverb_clip_severe", "bright_subset"):
        if gname not in cons_summary:
            continue
        vals = " | ".join(f"{ca}={cons_summary[gname][ca]['cons_rel']:.4f}" for ca in CONS_ARMS)
        print(f"  {gname:22s}: {vals}")

    print("\n=== V4-9b & V4-9c: Quality & Oracle Comparison ===")
    print("Guard violations on Pilot Val:", violations_by_arm)
    for gname in ("all", "reverb_det", "reverb_miss", "nonreverb_linear", "nonreverb_clip_light", "nonreverb_clip_severe"):
        if gname not in groups_summary:
            continue
        print(f"\n[{gname}] n={groups_summary[gname]['n']}")
        for arm in EVAL_ARMS:
            d = groups_summary[gname][arm]
            print(
                f"  {arm:17s}: SSIM={d['mel_ssim']:.4f} | KL={d['kl1000']:.4f} | "
                f"high_mod={d['high_mod']:.4f} | MSD={d['mod_spec']:.4f} | g_ph={d['g_ph_mean']:.3f} g_mag={d['g_mag_mean']:.3f}"
            )

    print("\n=== Action Usage (%) — oracle_local ===")
    for gname in ("all", "reverb_det", "reverb_miss", "nonreverb_linear", "nonreverb_clip_severe", "bright_subset"):
        if gname not in action_hists:
            continue
        hd = action_hists[gname]["hist_local"]
        s_pct = " | ".join(f"{an}={hd[an]:.1f}%" for an in ACTION_NAMES)
        print(f"  {gname:22s}: {s_pct}")

    for attr in ("stereo", "bright"):
        if attr in guards_summary:
            ga = guards_summary[attr]
            print(f"\nGuard [{attr}] (n={ga['n']}):")
            for arm in EVAL_ARMS:
                print(f"  {arm:17s}: err={ga['arms'][arm]['err']:.4f} | norm={ga['arms'][arm]['norm']:+.4f} | ok={ga['arms'][arm]['ok']}")


if __name__ == "__main__":
    main()
