"""V4-8 Step 1: Zero-train Counterfactual Phase Diagnostic on frozen V4-7c over Pilot Val (N=560).

Checks:
  1) Exact parity between decomposed V4-7c branch synthesis and model.forward_track (< 1e-4).
  2) Experiment 1A: Phase-lock loss sweep over g_ph in {0.0, 0.25, 0.50, 0.75, 1.0} + default_7c
     measuring Wav L1, Compressed STFT L1, MR-STFT, ModSpec, Mel-SSIM, and Mel-KL.
  3) Experiment 1B: Post-iSTFT counterfactual phase-utility audit comparing y_phP (g_ph=0) vs y_phS (g_ph=1)
     on 5 non-PQ signal distances and their within-clip 0.5s temporal spread.

Strictly reads Pilot Val (80 sources / 560 clips); never touches Dev or Locked Confirm, and never uses Audiobox PQ.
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
from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_losses import ModSpecLoss, MultiResSTFTLoss  # noqa: E402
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

SR = 44100
REVERB_SET = {"small", "big", "mix", "real"}
BANDS_4 = (
    ("0-1k", 0.0, 1000.0),
    ("1-4k", 1000.0, 4000.0),
    ("4-12k", 4000.0, 12000.0),
    ("12-22k", 12000.0, 22050.0),
)
GP_SWEEP = (0.0, 0.25, 0.50, 0.75, 1.0)


def res(p: str | Path) -> Path:
    dp = ROOT / p
    if dp.is_file():
        return dp
    gp = GDRIVE / p
    if gp.is_file():
        return gp
    raise FileNotFoundError(f"Missing required file on both D: and G: -> {p}")


def exact_auroc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    from scipy.stats import rankdata

    y_b = y_true.astype(bool)
    n_pos = int(y_b.sum())
    n_neg = int((~y_b).sum())
    if n_pos == 0 or n_neg == 0:
        return 0.5
    ranks = rankdata(y_score)
    return float((ranks[y_b].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))


def compute_flat2(x_np: np.ndarray) -> float:
    """Peak-guarded consecutive flat plateau fraction (robust to 16-bit low-volume quantization)."""
    peak = float(np.max(np.abs(x_np)))
    if peak <= 0.05 or x_np.shape[-1] < 2:
        return 0.0
    dx = np.abs(x_np[:, 1:] - x_np[:, :-1])
    near_peak = (np.abs(x_np[:, 1:]) > 0.5 * peak) & (np.abs(x_np[:, :-1]) > 0.5 * peak)
    return float(np.mean((dx < 1e-5) & near_peak))


def load_source_bundle(src_rows: list[dict]) -> list[dict]:
    """Load clean track once per source and all 7 variant (x, s) crops with teacher alignment."""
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
def extract_7c_components(model: HybridV4Net, x_t: torch.Tensor, s_t: torch.Tensor) -> dict[str, torch.Tensor]:
    """Extract frozen V4-7c magnitude, unit-phase, default g_ph_eff, residual, and scale."""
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
        if dec.use_additive_residual:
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
    g_ph = g_ph_band[:, :, dec.band_map, :]

    cues = dec.mod_cue_extractor(z_x_c, z_s_c)
    p_rev = torch.sigmoid(dec.reverb_head(h, cues))
    p_rev_4d = p_rev[:, None, None, None]
    g_ph_eff = 1.0 - (1.0 - g_ph) * (1.0 - p_rev_4d)
    gamma_bins = (0.90 * torch.sigmoid(dec.gamma_band_logits))[dec.band_map]
    g_m_eff = g_ms + p_rev_4d * gamma_bins[None, None, :, None] * (1.0 - g_ms)

    ex_pow_m = z_x_c[:, 0].real**2 + z_x_c[:, 0].imag**2
    es_pow_m = z_s_c[:, 0].real**2 + z_s_c[:, 0].imag**2
    ex_hf_r = ex_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (ex_pow_m.sum(dim=(-2, -1)) + 1e-8)
    es_hf_r = es_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (es_pow_m.sum(dim=(-2, -1)) + 1e-8)
    lhr_hf = torch.log((es_hf_r + 1e-5) / (ex_hf_r + 1e-5))
    p_hf_def = torch.sigmoid(dec.hf_def_slope * (lhr_hf - dec.hf_def_tau))[:, None, None, None]
    alpha_hf = torch.sigmoid(dec.hf_def_alpha_logit)
    w_hf = alpha_hf * p_hf_def * dec.hf_band_mask[None, None, :, None].to(dtype=g_m_eff.dtype)
    g_m_eff = g_m_eff + w_hf * (1.0 - g_m_eff)

    mag_fused = (1.0 - g_m_eff) * mag_p + g_m_eff * mag_s
    r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)
    r_gate = (1.0 - p_rev_4d) * (1.0 - w_hf)
    r_term = dec.residual_scale * r_gate * r_ms

    return {
        "mag_fused": mag_fused,
        "u_p": u_p,
        "u_s": u_s,
        "g_ph_eff": g_ph_eff,
        "r_term": r_term,
        "p_rev": p_rev,
        "scale": scale,
        "n_samples": torch.tensor(n_samples, device=x_t.device),
    }


@torch.no_grad()
def synthesize_from_components(
    model: HybridV4Net,
    comps: dict[str, torch.Tensor],
    g_ph_override: float | None = None,
) -> torch.Tensor:
    """Synthesize L/R waveform keeping frozen V4-7c mag_fused & r_term fixed, sweeping only phase gate."""
    gp = comps["g_ph_eff"] if g_ph_override is None else float(g_ph_override)
    u_mix = (1.0 - gp) * comps["u_p"] + gp * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    u_out = u_mix / u_norm
    z_hat = comps["mag_fused"] * u_out + comps["r_term"]
    y_ms = istft_ms(z_hat, length=int(comps["n_samples"].item()), n_fft=model.n_fft, hop=model.hop)
    y_in = ms_to_lr(y_ms)
    return y_in * comps["scale"]


class PostISTFTMetrics(torch.nn.Module):
    """4 post-iSTFT window-resolved counterfactual phase metrics (zero Audiobox PQ dependency)."""

    def __init__(self, sr: int = SR, win_samples: int = 22050) -> None:
        super().__init__()
        self.sr = sr
        self.win_samples = win_samples
        for n_fft in (128, 256, 512, 2048):
            self.register_buffer(f"hann_{n_fft}", torch.hann_window(n_fft, periodic=True), persistent=False)
        freqs256 = torch.linspace(0.0, sr / 2.0, 256 // 2 + 1)
        freqs2048 = torch.linspace(0.0, sr / 2.0, 2048 // 2)  # diff along freq gives 1024 steps
        self.band_slices_256 = [
            torch.where((freqs256 >= lo) & (freqs256 < hi))[0] for _, lo, hi in BANDS_4
        ]
        self.band_slices_2048d = [
            torch.where((freqs2048 >= lo) & (freqs2048 < hi))[0] for _, lo, hi in BANDS_4
        ]

    @torch.no_grad()
    def window_distances(self, y: torch.Tensor, c: torch.Tensor) -> dict[str, np.ndarray]:
        """Compute per-0.5s-window distances d(y, c) for (1, 2, N) waveforms."""
        ym = 0.5 * (y[0, 0] + y[0, 1]).float()
        cm = 0.5 * (c[0, 0] + c[0, 1]).float()
        n = min(ym.numel(), cm.numel())
        n_win = max(1, n // self.win_samples)
        w_len = min(self.win_samples, n)
        ys = ym[: n_win * w_len].reshape(n_win, w_len)  # (W, L)
        cs = cm[: n_win * w_len].reshape(n_win, w_len)  # (W, L)

        # 1. shift_short_stft: max lag +/-88 samples via hop=16 RMS envelope cross-correlation
        # Compute hop=16 RMS envelopes on inner region and center-normalize for correlation over lags -5..+5 frames (+/-80 samples)
        max_env_lag = 88 // 16  # 5 frames -> 80 samples <= 88
        pad_samp = max_env_lag * 16 + 8  # 88 samples margin on both sides
        ey = torch.sqrt(F.avg_pool1d((ys**2).unsqueeze(1), kernel_size=32, stride=16).squeeze(1) + 1e-8)
        ec = torch.sqrt(F.avg_pool1d((cs**2).unsqueeze(1), kernel_size=32, stride=16).squeeze(1) + 1e-8)
        ec_ref = ec[:, max_env_lag : ec.shape[1] - max_env_lag]
        ec_ref_c = ec_ref - ec_ref.mean(dim=1, keepdim=True)
        ec_ref_n = torch.sqrt(ec_ref_c.square().sum(dim=1, keepdim=True) + 1e-10)
        corrs = []
        lags_samp = [k * 16 for k in range(-max_env_lag, max_env_lag + 1)]
        for k in range(-max_env_lag, max_env_lag + 1):
            st_e = max_env_lag + k
            en_e = st_e + ec_ref.shape[1]
            ey_k = ey[:, st_e:en_e]
            ey_kc = ey_k - ey_k.mean(dim=1, keepdim=True)
            denom = torch.sqrt(ey_kc.square().sum(dim=1) + 1e-10) * ec_ref_n.squeeze(1)
            corrs.append((ey_kc * ec_ref_c).sum(dim=1) / torch.clamp(denom, min=1e-10))
        best_idx = torch.stack(corrs, dim=1).argmax(dim=1)  # (W,)

        # Build shifted y aligned to inner slice [pad_samp : w_len - pad_samp] of cs
        inner_len = max(512, w_len - 2 * pad_samp)
        c_inner = cs[:, pad_samp : pad_samp + inner_len]
        y_inner = torch.empty_like(c_inner)
        for wi in range(n_win):
            lag = lags_samp[int(best_idx[wi].item())]
            y_inner[wi] = ys[wi, pad_samp + lag : pad_samp + lag + inner_len]

        shift_stft_d = torch.zeros(n_win, device=y.device, dtype=torch.float32)
        for n_fft in (128, 256, 512):
            win_t = getattr(self, f"hann_{n_fft}")
            hop = n_fft // 4
            zy = torch.stft(y_inner, n_fft=n_fft, hop_length=hop, win_length=n_fft, window=win_t, center=True, return_complex=True)
            zc = torch.stft(c_inner, n_fft=n_fft, hop_length=hop, win_length=n_fft, window=win_t, center=True, return_complex=True)
            ly = torch.log(torch.sqrt(zy.real**2 + zy.imag**2 + 1e-10))
            lc = torch.log(torch.sqrt(zc.real**2 + zc.imag**2 + 1e-10))
            shift_stft_d = shift_stft_d + torch.abs(ly - lc).mean(dim=(1, 2))
        shift_stft_d = shift_stft_d / 3.0

        # 2 & 3. subband_crest & high_mod on n_fft=256, hop=64 envelopes across 4 bands
        w256 = getattr(self, "hann_256")
        zy256 = torch.stft(ys, n_fft=256, hop_length=64, win_length=256, window=w256, center=True, return_complex=True)
        zc256 = torch.stft(cs, n_fft=256, hop_length=64, win_length=256, window=w256, center=True, return_complex=True)
        py256 = zy256.real**2 + zy256.imag**2
        pc256 = zc256.real**2 + zc256.imag**2

        t256 = py256.shape[-1]
        mod_w = torch.hann_window(t256, periodic=True, device=y.device, dtype=torch.float32).view(1, 1, t256)
        fs_mod = float(self.sr) / 64.0
        mod_freqs = torch.arange(t256 // 2 + 1, device=y.device, dtype=torch.float32) * (fs_mod / float(t256))
        hi_mod_mask = (mod_freqs >= 10.0) & (mod_freqs <= 80.0)

        crest_acc = torch.zeros(n_win, device=y.device, dtype=torch.float32)
        himod_acc = torch.zeros(n_win, device=y.device, dtype=torch.float32)
        for b_idx_t in self.band_slices_256:
            idx_b = b_idx_t.to(y.device)
            ey_b = torch.sqrt(py256[:, idx_b, :].mean(dim=1) + 1e-12)  # (W, T)
            ec_b = torch.sqrt(pc256[:, idx_b, :].mean(dim=1) + 1e-12)
            active = (ec_b.square().mean(dim=1).sqrt() > 1e-6).float()

            rms_y = torch.sqrt(ey_b.square().mean(dim=1) + 1e-12)
            rms_c = torch.sqrt(ec_b.square().mean(dim=1) + 1e-12)
            crest_y = 20.0 * torch.log10((ey_b.max(dim=1).values + 1e-7) / (rms_y + 1e-7))
            crest_c = 20.0 * torch.log10((ec_b.max(dim=1).values + 1e-7) / (rms_c + 1e-7))

            dy_b = ey_b - ey_b.mean(dim=1, keepdim=True)
            dc_b = ec_b - ec_b.mean(dim=1, keepdim=True)
            ky = torch.clamp((dy_b**4).mean(dim=1) / torch.clamp((dy_b**2).mean(dim=1) ** 2, min=1e-12), min=1.0)
            kc = torch.clamp((dc_b**4).mean(dim=1) / torch.clamp((dc_b**2).mean(dim=1) ** 2, min=1e-12), min=1.0)
            crest_acc = crest_acc + active * (torch.abs(crest_y - crest_c) + torch.abs(torch.log(ky) - torch.log(kc)))

            sy_m = torch.fft.rfft(dy_b * mod_w.squeeze(1), dim=1).abs()[:, hi_mod_mask]
            sc_m = torch.fft.rfft(dc_b * mod_w.squeeze(1), dim=1).abs()[:, hi_mod_mask]
            sy_mn = sy_m / (torch.linalg.norm(sy_m, dim=1, keepdim=True) + 1e-8)
            sc_mn = sc_m / (torch.linalg.norm(sc_m, dim=1, keepdim=True) + 1e-8)
            himod_acc = himod_acc + active * torch.linalg.norm(sy_mn - sc_mn, dim=1)

        subband_crest_d = crest_acc / 4.0
        high_mod_d = himod_acc / 4.0

        # 4. gd_disp: frequency-axis phase-difference circular dispersion on n_fft=2048, hop=512
        w2048 = getattr(self, "hann_2048")
        zy2048 = torch.stft(ys, n_fft=2048, hop_length=512, win_length=2048, window=w2048, center=True, return_complex=True)
        zc2048 = torch.stft(cs, n_fft=2048, hop_length=512, win_length=2048, window=w2048, center=True, return_complex=True)
        uy = zy2048 / torch.clamp(zy2048.abs(), min=1e-8)
        uc = zc2048 / torch.clamp(zc2048.abs(), min=1e-8)
        duy = uy[:, 1:, :] * torch.conj(uy[:, :-1, :])  # (W, 1024, T)
        duc = uc[:, 1:, :] * torch.conj(uc[:, :-1, :])
        gd_acc = torch.zeros(n_win, device=y.device, dtype=torch.float32)
        for idx_d in self.band_slices_2048d:
            ib = idx_d.to(y.device)
            disp_y = 1.0 - duy[:, ib, :].mean(dim=1).abs().mean(dim=1)
            disp_c = 1.0 - duc[:, ib, :].mean(dim=1).abs().mean(dim=1)
            gd_acc = gd_acc + torch.abs(disp_y - disp_c)
        gd_disp_d = gd_acc / 4.0

        return {
            "shift_short_stft": shift_stft_d.cpu().numpy(),
            "subband_crest": subband_crest_d.cpu().numpy(),
            "high_mod": high_mod_d.cpu().numpy(),
            "gd_disp": gd_disp_d.cpu().numpy(),
        }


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
    ap.add_argument("--ckpt", type=Path, default=ROOT / "artifacts/10_extension/v4/kaggle_out_v4_7c/out/v4_7c/best.pt")
    ap.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step1_phase_probe")
    ap.add_argument("--max-sources", type=int, default=0, help="0 = all 80 Pilot Val sources (560 clips)")
    args = ap.parse_args()

    t0 = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"V4-8 Step 1 Phase Probe starting on {device}", flush=True)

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
    n_expected = sum(len(v) for v in src_lists)
    print(f"Loaded manifest: {len(val_srcs)} sources, {n_expected} clips", flush=True)

    ckpt = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    cfg = checkpoint_inference_config(ckpt, "v4_7c")
    model = HybridV4Net("v4_7c", hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"]).to(device)
    model.load_state_dict(ckpt["model"])
    model.eval()

    mrstft_fn = MultiResSTFTLoss().to(device)
    modspec_fn = ModSpecLoss().to(device)
    post_metrics_fn = PostISTFTMetrics().to(device)

    records: list[dict] = []
    parity_diffs: list[float] = []
    nan_count = 0

    arm_names = ["default_7c"] + [f"gp_{a:.2f}" for a in GP_SWEEP]
    metric_1b_names = ["shift_short_stft", "subband_crest", "high_mod", "gd_disp", "mod_spec"]

    with ThreadPoolExecutor(max_workers=6) as pool:
        for s_idx, bundle in enumerate(pool.map(load_source_bundle, src_lists)):
            for item in bundle:
                x_np, s_np, c_np = item["x_np"], item["s_np"], item["c_np"]
                x_t = torch.from_numpy(x_np).unsqueeze(0).to(device)
                s_t = torch.from_numpy(s_np).unsqueeze(0).to(device)
                c_t = torch.from_numpy(c_np).unsqueeze(0).to(device)
                mc = logmel(c_np.mean(axis=0))

                comps = extract_7c_components(model, x_t, s_t)
                y_default = synthesize_from_components(model, comps, None)

                # Mandatory parity verification against model.forward_track on first 5 clips
                if len(records) < 5:
                    with torch.no_grad():
                        y_ref, _ = model.forward_track(x_t, s_t, chunk_sec=cfg["chunk_sec"], overlap_ratio=0.5)
                    diff = float(torch.max(torch.abs(y_default - y_ref)).item())
                    parity_diffs.append(diff)
                    if diff >= 1e-4:
                        raise RuntimeError(f"Parity check FAILED on {item['sample_id']}: max_abs_diff={diff:.3e} >= 1e-4")

                # Experiment 1A: Phase-lock sweep
                losses_1a: dict[str, dict[str, float]] = {}
                y_arms: dict[str, torch.Tensor] = {}
                for arm_name, gp_val in [("default_7c", None)] + [(f"gp_{a:.2f}", a) for a in GP_SWEEP]:
                    y_arm = y_default if gp_val is None else synthesize_from_components(model, comps, gp_val)
                    y_arms[arm_name] = y_arm
                    with torch.no_grad():
                        wav_l1 = float(F.l1_loss(y_arm, c_t).item())
                        zh_c = compress_stft(stft_ms(lr_to_ms(y_arm), n_fft=2048, hop=512))
                        zt_c = compress_stft(stft_ms(lr_to_ms(c_t), n_fft=2048, hop=512))
                        comp_l1 = float((F.l1_loss(zh_c.real, zt_c.real) + F.l1_loss(zh_c.imag, zt_c.imag)).item())
                        mr_s = float(mrstft_fn(y_arm, c_t).item())
                        ms_d = float(modspec_fn(y_arm, c_t).item())
                    ssim_v, kl_v = spectral_scores(mc, y_arm.squeeze(0).cpu().numpy())
                    vals = {"wav_l1": wav_l1, "comp_stft_l1": comp_l1, "mr_stft": mr_s, "mod_spec": ms_d, "mel_ssim": ssim_v, "kl1000": kl_v}
                    for v in vals.values():
                        if not np.isfinite(v):
                            nan_count += 1
                    losses_1a[arm_name] = vals

                # Experiment 1B: Post-iSTFT metrics on y_phP (gp_0.00) vs y_phS (gp_1.00)
                w_p = post_metrics_fn.window_distances(y_arms["gp_0.00"], c_t)
                w_s = post_metrics_fn.window_distances(y_arms["gp_1.00"], c_t)
                metrics_1b: dict[str, dict[str, float]] = {}
                for mname in ("shift_short_stft", "subband_crest", "high_mod", "gd_disp"):
                    dp_w = w_p[mname]
                    ds_w = w_s[mname]
                    if not (np.all(np.isfinite(dp_w)) and np.all(np.isfinite(ds_w))):
                        nan_count += 1
                    pref_w = (ds_w < dp_w).astype(np.float64)
                    metrics_1b[mname] = {
                        "d_P": float(np.mean(dp_w)),
                        "d_S": float(np.mean(ds_w)),
                        "delta": float(np.mean(dp_w - ds_w)),
                        "win_prefer_S_frac": float(np.mean(pref_w)),
                        "win_prefer_S_std": float(np.std(pref_w)),
                    }
                # mod_spec reference from 1A (clip-level)
                dp_mod = losses_1a["gp_0.00"]["mod_spec"]
                ds_mod = losses_1a["gp_1.00"]["mod_spec"]
                metrics_1b["mod_spec"] = {
                    "d_P": dp_mod,
                    "d_S": ds_mod,
                    "delta": dp_mod - ds_mod,
                    "win_prefer_S_frac": float(ds_mod < dp_mod),
                    "win_prefer_S_std": 0.0,
                }

                records.append({
                    "sample_id": item["sample_id"],
                    "source_id": item["source_id"],
                    "degs": item["degs"],
                    "degs_str": "|".join(item["degs"]),
                    "n_deg": item["n_deg"],
                    "p_rev": float(comps["p_rev"].item()),
                    "g_ph_7c_mean": float(comps["g_ph_eff"].mean().item()),
                    "flat2": item["flat2"],
                    "losses_1a": losses_1a,
                    "metrics_1b": metrics_1b,
                })

            if (s_idx + 1) % 10 == 0 or (s_idx + 1) == len(src_lists):
                print(f"  Processed {s_idx + 1}/{len(src_lists)} sources ({len(records)} clips) in {time.time() - t0:.1f}s", flush=True)

    masks = build_group_masks(records)
    group_counts = {g: int(m.sum()) for g, m in masks.items()}

    # Aggregate 1A
    summary_1a: dict[str, dict[str, dict[str, float]]] = {}
    for gname, m in masks.items():
        if not m.any():
            continue
        summary_1a[gname] = {}
        idxs = np.where(m)[0]
        for arm in arm_names:
            summary_1a[gname][arm] = {
                k: float(np.mean([records[i]["losses_1a"][arm][k] for i in idxs]))
                for k in ("wav_l1", "comp_stft_l1", "mr_stft", "mod_spec", "mel_ssim", "kl1000")
            }

    # Aggregate 1B
    summary_1b: dict[str, dict] = {}
    rev_nr_mask = masks["reverb_all"] | masks["nonreverb_linear"]
    y_rev_nr = masks["reverb_all"][rev_nr_mask].astype(np.int32)
    sev_nr_mask = masks["nonreverb_clip_severe"] | masks["nonreverb_linear"]
    y_sev_nr = masks["nonreverb_clip_severe"][sev_nr_mask].astype(np.int32)
    clip_nr_mask = masks["nonreverb_clip_all"] | masks["nonreverb_linear"]
    y_clip_nr = masks["nonreverb_clip_all"][clip_nr_mask].astype(np.int32)

    for mname in metric_1b_names:
        deltas = np.array([r["metrics_1b"][mname]["delta"] for r in records], dtype=np.float64)
        by_group = {}
        for gname, gm in masks.items():
            if not gm.any():
                by_group[gname] = {"n": 0}
                continue
            idxs = np.where(gm)[0]
            g_deltas = deltas[idxs]
            by_group[gname] = {
                "n": int(gm.sum()),
                "prefer_S_rate": float(np.mean(g_deltas > 0.0)),
                "mean_delta": float(np.mean(g_deltas)),
                "mean_d_P": float(np.mean([records[i]["metrics_1b"][mname]["d_P"] for i in idxs])),
                "mean_d_S": float(np.mean([records[i]["metrics_1b"][mname]["d_S"] for i in idxs])),
                "win_prefer_S_frac": float(np.mean([records[i]["metrics_1b"][mname]["win_prefer_S_frac"] for i in idxs])),
                "win_prefer_S_std": float(np.mean([records[i]["metrics_1b"][mname]["win_prefer_S_std"] for i in idxs])),
            }
        summary_1b[mname] = {
            "auroc_rev_vs_nrlin": exact_auroc(y_rev_nr, deltas[rev_nr_mask]),
            "auroc_sevclip_vs_nrlin": exact_auroc(y_sev_nr, deltas[sev_nr_mask]) if masks["nonreverb_clip_severe"].any() else None,
            "auroc_clipall_vs_nrlin": exact_auroc(y_clip_nr, deltas[clip_nr_mask]) if masks["nonreverb_clip_all"].any() else None,
            "by_group": by_group,
        }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "elapsed_sec": round(time.time() - t0, 1),
        "n_clips": len(records),
        "n_sources": len(val_srcs),
        "parity_max_abs_diff": max(parity_diffs) if parity_diffs else None,
        "nan_count": nan_count,
        "group_counts": group_counts,
        "exp_1a_phase_sweep": summary_1a,
        "exp_1b_post_istft_metrics": summary_1b,
    }
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Save flat per_clip.csv
    fieldnames = [
        "sample_id", "source_id", "n_deg", "degs", "p_rev", "g_ph_7c_mean", "flat2",
        "wav_l1_0", "wav_l1_1", "comp_l1_0", "comp_l1_1", "mr_stft_0", "mr_stft_1",
        "ssim_0", "ssim_1", "kl_0", "kl_1",
    ]
    for mname in metric_1b_names:
        fieldnames.extend([f"{mname}_dP", f"{mname}_dS", f"{mname}_delta", f"{mname}_winFrac", f"{mname}_winStd"])
    with (args.output_dir / "per_clip.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            row = {
                "sample_id": r["sample_id"],
                "source_id": r["source_id"],
                "n_deg": r["n_deg"],
                "degs": r["degs_str"],
                "p_rev": r["p_rev"],
                "g_ph_7c_mean": r["g_ph_7c_mean"],
                "flat2": r["flat2"],
                "wav_l1_0": r["losses_1a"]["gp_0.00"]["wav_l1"],
                "wav_l1_1": r["losses_1a"]["gp_1.00"]["wav_l1"],
                "comp_l1_0": r["losses_1a"]["gp_0.00"]["comp_stft_l1"],
                "comp_l1_1": r["losses_1a"]["gp_1.00"]["comp_stft_l1"],
                "mr_stft_0": r["losses_1a"]["gp_0.00"]["mr_stft"],
                "mr_stft_1": r["losses_1a"]["gp_1.00"]["mr_stft"],
                "ssim_0": r["losses_1a"]["gp_0.00"]["mel_ssim"],
                "ssim_1": r["losses_1a"]["gp_1.00"]["mel_ssim"],
                "kl_0": r["losses_1a"]["gp_0.00"]["kl1000"],
                "kl_1": r["losses_1a"]["gp_1.00"]["kl1000"],
            }
            for mname in metric_1b_names:
                mobj = r["metrics_1b"][mname]
                row[f"{mname}_dP"] = mobj["d_P"]
                row[f"{mname}_dS"] = mobj["d_S"]
                row[f"{mname}_delta"] = mobj["delta"]
                row[f"{mname}_winFrac"] = mobj["win_prefer_S_frac"]
                row[f"{mname}_winStd"] = mobj["win_prefer_S_std"]
            w.writerow(row)

    print(f"\nDONE in {summary['elapsed_sec']}s | clips={len(records)} | parity_max_diff={summary['parity_max_abs_diff']:.3e} | nan={nan_count}")
    print("\n=== Experiment 1B AUROC (d_P - d_S separating degraded vs nonreverb_linear) ===")
    for mname in metric_1b_names:
        obj = summary_1b[mname]
        g = obj["by_group"]
        r_rate = g["reverb_all"]["prefer_S_rate"] if g["reverb_all"]["n"] else float("nan")
        nl_rate = g["nonreverb_linear"]["prefer_S_rate"] if g["nonreverb_linear"]["n"] else float("nan")
        sc_rate = g["nonreverb_clip_severe"]["prefer_S_rate"] if g["nonreverb_clip_severe"]["n"] else float("nan")
        print(
            f"  {mname:18s}: AUROC(rev)={obj['auroc_rev_vs_nrlin']:.4f} | "
            f"AUROC(sevclip)={str(round(obj['auroc_sevclip_vs_nrlin'],4)) if obj['auroc_sevclip_vs_nrlin'] is not None else 'N/A':>6s} | "
            f"prefS(rev)={r_rate:.3f} | prefS(nr_lin)={nl_rate:.3f} | prefS(sevclip)={sc_rate:.3f}"
        )


if __name__ == "__main__":
    main()
