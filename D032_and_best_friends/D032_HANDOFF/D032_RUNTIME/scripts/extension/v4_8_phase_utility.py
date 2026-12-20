"""V4-8 Phase-Utility Core Module: counterfactual high_mod target, blind cues, local/global heads, and smooth STFT upsampling."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

SR = 44100
WIN_SAMPLES = 22050  # 0.5s window at 44.1 kHz (W = 10 per 5.0s clip)
N_BANDS_4 = 4
BANDS_4: tuple[tuple[str, float, float], ...] = (
    ("0-1k", 0.0, 1000.0),
    ("1-4k", 1000.0, 4000.0),
    ("4-12k", 4000.0, 12000.0),
    ("12-22k", 12000.0, 22050.0),
)
# Exact partition of v4_models.BAND_WIDTHS (24 psychoacoustic bands -> 4 macro-bands)
MACRO_TO_PSY: tuple[slice, ...] = (
    slice(0, 8),
    slice(8, 16),
    slice(16, 21),
    slice(21, 24),
)
# Calibrated on Pilot Val (Step 1 high_mod NR-Lin 97% operating point)
OFFSET_B0 = -0.0730
TEMP_TAU = 0.05


def build_band_map_4(n_freqs: int = 1025, sr: int = SR) -> torch.Tensor:
    """Map n_fft=2048 frequency bins (1025) to 4 macro-bands matching BAND_WIDTHS."""
    freqs = torch.linspace(0.0, float(sr) / 2.0, n_freqs)
    bmap = torch.zeros(n_freqs, dtype=torch.long)
    for b_idx, (_, lo, hi) in enumerate(BANDS_4):
        if b_idx == len(BANDS_4) - 1:
            bmap[freqs >= lo] = b_idx
        else:
            bmap[(freqs >= lo) & (freqs < hi)] = b_idx
    return bmap


def _band_slices_256(sr: int = SR) -> list[tuple[int, int]]:
    freqs = torch.linspace(0.0, float(sr) / 2.0, 256 // 2 + 1)
    slices: list[tuple[int, int]] = []
    for b_idx, (_, lo, hi) in enumerate(BANDS_4):
        if b_idx == len(BANDS_4) - 1:
            idx = torch.where(freqs >= lo)[0]
        else:
            idx = torch.where((freqs >= lo) & (freqs < hi))[0]
        slices.append((int(idx[0].item()), int(idx[-1].item()) + 1))
    return slices


def _macro_slices_1025(n_freqs: int = 1025, sr: int = SR) -> list[tuple[int, int]]:
    bmap = build_band_map_4(n_freqs=n_freqs, sr=sr)
    slices: list[tuple[int, int]] = []
    for b_idx in range(N_BANDS_4):
        idx = torch.where(bmap == b_idx)[0]
        slices.append((int(idx[0].item()), int(idx[-1].item()) + 1))
    return slices


def _stft256_band_envelopes(
    y: torch.Tensor,
    n_win: int,
    w_len: int,
    win_256: torch.Tensor,
    band_slices_256: list[tuple[int, int]],
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Compute per-(B, W, 4, T256) amplitude envelopes, RMS (B, W, 4), and T256."""
    bsz = y.shape[0]
    ym = 0.5 * (y[:, 0] + y[:, 1]).float()
    ys = ym[:, : n_win * w_len].reshape(bsz * n_win, w_len)
    z = torch.stft(ys, n_fft=256, hop_length=64, win_length=256, window=win_256, center=True, return_complex=True)
    pw = z.real**2 + z.imag**2
    t256 = pw.shape[-1]
    envs = []
    for s_b, e_b in band_slices_256:
        eb = torch.sqrt(pw[:, s_b:e_b, :].mean(dim=1) + 1e-12)  # (B*W, T256)
        envs.append(eb)
    env_all = torch.stack(envs, dim=1).reshape(bsz, n_win, N_BANDS_4, t256)
    rms_all = torch.sqrt(env_all.square().mean(dim=-1) + 1e-12)  # (B, W, 4)
    return env_all, rms_all, torch.arange(t256 // 2 + 1, device=y.device, dtype=torch.float32) * (float(SR) / 64.0 / float(t256))


@torch.no_grad()
def compute_high_mod_targets(
    y_p: torch.Tensor,
    y_s: torch.Tensor,
    c: torch.Tensor,
    offset_b0: float = OFFSET_B0,
    temp_tau: float = TEMP_TAU,
    win_samples: int = WIN_SAMPLES,
) -> dict[str, torch.Tensor]:
    """Offline training/eval target extractor (clean c never enters inference).

    Returns dict of (B, W, 4) float32 tensors: d_p, d_s, s_rel, u_star, weights, rms_c.
    """
    bsz, _, n_samples = y_p.shape
    n = min(n_samples, y_s.shape[-1], c.shape[-1])
    n_win = max(1, n // win_samples)
    w_len = min(win_samples, n)
    device = y_p.device

    win_256 = torch.hann_window(256, periodic=True, device=device, dtype=torch.float32)
    b_slices = _band_slices_256()

    env_p, _, mod_freqs = _stft256_band_envelopes(y_p, n_win, w_len, win_256, b_slices)
    env_s, _, _ = _stft256_band_envelopes(y_s, n_win, w_len, win_256, b_slices)
    env_c, rms_c, _ = _stft256_band_envelopes(c, n_win, w_len, win_256, b_slices)

    t256 = env_p.shape[-1]
    mod_w = torch.hann_window(t256, periodic=True, device=device, dtype=torch.float32).view(1, 1, 1, t256)
    hi_mask = (mod_freqs >= 10.0) & (mod_freqs <= 80.0)

    def _norm_hi_mod(env: torch.Tensor) -> torch.Tensor:
        d_env = (env - env.mean(dim=-1, keepdim=True)) * mod_w
        spec = torch.fft.rfft(d_env, dim=-1).abs()[..., hi_mask]
        return spec / (torch.linalg.norm(spec, dim=-1, keepdim=True) + 1e-8)

    sp_n = _norm_hi_mod(env_p)
    ss_n = _norm_hi_mod(env_s)
    sc_n = _norm_hi_mod(env_c)

    active = (rms_c > 3e-6).float()
    d_p = active * torch.linalg.norm(sp_n - sc_n, dim=-1)
    d_s = active * torch.linalg.norm(ss_n - sc_n, dim=-1)

    s_rel = (d_p - d_s) / (d_p + d_s + 1e-8)
    u_star = torch.sigmoid((s_rel - float(offset_b0)) / float(temp_tau))

    w_e = torch.sigmoid((torch.log10(rms_c + 1e-8) + 4.0) * 4.0)
    w_m = torch.clamp(torch.abs(s_rel - float(offset_b0)) / 0.05, min=0.2, max=1.0)
    weights = active * w_e * w_m

    return {
        "d_p": d_p,
        "d_s": d_s,
        "s_rel": s_rel,
        "u_star": u_star,
        "weights": weights,
        "rms_c": rms_c,
    }


@torch.no_grad()
def compute_mag_targets(
    mag_p: torch.Tensor,
    mag_s: torch.Tensor,
    mag_c: torch.Tensor,
    n_win: int = 10,
    offset_b0: float = 0.0,
    temp_tau: float = 0.05,
) -> dict[str, torch.Tensor]:
    """Offline counterfactual magnitude-replacement target extractor on STFT magnitudes (B, 2, 1025, T).

    Returns dict of (B, W, 4) float32 tensors: d_p, d_s, s_rel, u_star, weights, rms_c.
    """
    macro_slices = _macro_slices_1025(n_freqs=mag_c.shape[2])
    log_p = torch.log(mag_p.float() + 1e-4)
    log_s = torch.log(mag_s.float() + 1e-4)
    log_c = torch.log(mag_c.float() + 1e-4)
    pow_c = mag_c.float().square()

    lp_bands, ls_bands, ec_bands = [], [], []
    for s_f, e_f in macro_slices:
        lp_bands.append(torch.abs(log_p[:, :, s_f:e_f, :] - log_c[:, :, s_f:e_f, :]).mean(dim=(1, 2)))
        ls_bands.append(torch.abs(log_s[:, :, s_f:e_f, :] - log_c[:, :, s_f:e_f, :]).mean(dim=(1, 2)))
        ec_bands.append(pow_c[:, :, s_f:e_f, :].mean(dim=(1, 2)))

    lp_w = F.adaptive_avg_pool1d(torch.stack(lp_bands, dim=1), n_win).transpose(1, 2)  # (B, W, 4)
    ls_w = F.adaptive_avg_pool1d(torch.stack(ls_bands, dim=1), n_win).transpose(1, 2)
    ec_w = F.adaptive_avg_pool1d(torch.stack(ec_bands, dim=1), n_win).transpose(1, 2)

    rms_c = torch.sqrt(ec_w + 1e-12)
    active = (rms_c > 3e-6).float()
    d_p = active * lp_w
    d_s = active * ls_w

    s_rel = (d_p - d_s) / (d_p + d_s + 1e-8)
    u_star = torch.sigmoid((s_rel - float(offset_b0)) / float(temp_tau))

    w_e = torch.sigmoid((torch.log10(rms_c + 1e-8) + 4.0) * 4.0)
    w_m = torch.clamp(torch.abs(s_rel - float(offset_b0)) / 0.05, min=0.2, max=1.0)
    weights = active * w_e * w_m

    return {
        "d_p": d_p,
        "d_s": d_s,
        "s_rel": s_rel,
        "u_star": u_star,
        "weights": weights,
        "rms_c": rms_c,
    }


@torch.no_grad()
def extract_blind_window_features(
    x_in: torch.Tensor,
    s_in: torch.Tensor,
    z_x: torch.Tensor,
    z_s: torch.Tensor,
    h: torch.Tensor,
    win_samples: int = WIN_SAMPLES,
    rms_x_raw: torch.Tensor | None = None,
) -> torch.Tensor:
    """Strictly blind (B, W, 4, 70) feature tensor from (x, s) and frozen V4-7c backbone h."""
    bsz, _, n_avail = x_in.shape
    n = min(n_avail, s_in.shape[-1])
    n_win = max(1, n // win_samples)
    w_len = min(win_samples, n)
    device = x_in.device

    # 1. Pool frozen backbone h: (B, T, 24, 64) -> (B, W, 4, 64)
    h_b4 = torch.stack([h[:, :, sl, :].float().mean(dim=2) for sl in MACRO_TO_PSY], dim=2)  # (B, T, 4, 64)
    t_frames = h_b4.shape[1]
    h_pool = F.adaptive_avg_pool1d(h_b4.permute(0, 2, 3, 1).reshape(bsz, N_BANDS_4 * 64, t_frames), n_win)
    h_w = h_pool.reshape(bsz, N_BANDS_4, 64, n_win).permute(0, 3, 1, 2)  # (B, W, 4, 64)

    # 2. STFT-256 physical cues (high_mod_xs, low_mod_xs, crest_diff_xs)
    win_256 = torch.hann_window(256, periodic=True, device=device, dtype=torch.float32)
    b_slices = _band_slices_256()
    env_x, rms_x_b, mod_freqs = _stft256_band_envelopes(x_in, n_win, w_len, win_256, b_slices)
    env_s, rms_s_b, _ = _stft256_band_envelopes(s_in, n_win, w_len, win_256, b_slices)

    t256 = env_x.shape[-1]
    mod_w = torch.hann_window(t256, periodic=True, device=device, dtype=torch.float32).view(1, 1, 1, t256)
    hi_mask = (mod_freqs >= 10.0) & (mod_freqs <= 80.0)
    lo_mask = (mod_freqs >= 1.5) & (mod_freqs < 10.0)

    dx = (env_x - env_x.mean(dim=-1, keepdim=True)) * mod_w
    ds = (env_s - env_s.mean(dim=-1, keepdim=True)) * mod_w
    spec_x = torch.fft.rfft(dx, dim=-1).abs()
    spec_s = torch.fft.rfft(ds, dim=-1).abs()

    active_xs = ((rms_x_b > 3e-6) | (rms_s_b > 3e-6)).float()

    def _band_l2(mask: torch.Tensor) -> torch.Tensor:
        sx = spec_x[..., mask]
        ss = spec_s[..., mask]
        sx_n = sx / (torch.linalg.norm(sx, dim=-1, keepdim=True) + 1e-8)
        ss_n = ss / (torch.linalg.norm(ss, dim=-1, keepdim=True) + 1e-8)
        return active_xs * torch.linalg.norm(sx_n - ss_n, dim=-1)

    high_mod_xs = _band_l2(hi_mask)
    low_mod_xs = _band_l2(lo_mask)

    crest_x = 20.0 * torch.log10((env_x.max(dim=-1).values + 1e-7) / (rms_x_b + 1e-7))
    crest_s = 20.0 * torch.log10((env_s.max(dim=-1).values + 1e-7) / (rms_s_b + 1e-7))
    crest_diff_xs = active_xs * torch.clamp((crest_s - crest_x) / 10.0, -3.0, 3.0)

    # 3. STFT-2048 pooled cues (log_e_ratio_xs, phase_decorr_xs)
    zx_c = z_x.to(torch.complex64)
    zs_c = z_s.to(torch.complex64)
    macro_slices = _macro_slices_1025(n_freqs=zx_c.shape[2])

    ex_bands, es_bands, dot_bands, norm_bands = [], [], [], []
    for s_f, e_f in macro_slices:
        xb = zx_c[:, :, s_f:e_f, :]
        sb = zs_c[:, :, s_f:e_f, :]
        ex_bands.append((xb.real**2 + xb.imag**2).mean(dim=(1, 2)))
        es_bands.append((sb.real**2 + sb.imag**2).mean(dim=(1, 2)))
        dot_bands.append(torch.real(xb * torch.conj(sb)).sum(dim=(1, 2)))
        norm_bands.append((xb.abs() * sb.abs()).sum(dim=(1, 2)))

    t2048 = zx_c.shape[-1]
    ex_w = F.adaptive_avg_pool1d(torch.stack(ex_bands, dim=1), n_win).transpose(1, 2)  # (B, W, 4)
    es_w = F.adaptive_avg_pool1d(torch.stack(es_bands, dim=1), n_win).transpose(1, 2)
    dot_w = F.adaptive_avg_pool1d(torch.stack(dot_bands, dim=1), n_win).transpose(1, 2) * (float(t2048) / float(n_win))
    nrm_w = F.adaptive_avg_pool1d(torch.stack(norm_bands, dim=1), n_win).transpose(1, 2) * (float(t2048) / float(n_win))

    log_e_ratio_xs = torch.clamp(torch.log((es_w + 1e-6) / (ex_w + 1e-6)), -4.0, 4.0)
    cos_w = torch.where(nrm_w > 1e-9, dot_w / torch.clamp(nrm_w, min=1e-9), torch.ones_like(dot_w))
    phase_decorr_xs = 1.0 - torch.clamp(cos_w, -1.0, 1.0)

    # 4. Peak-guarded local consecutive flat plateau fraction (scaled & broadcast across 4 bands)
    xw = x_in[:, :, : n_win * w_len].float().reshape(bsz, 2, n_win, w_len)
    g_peak = x_in.abs().amax(dim=(-2, -1)).clamp(min=1e-8)  # (B,)
    dx_samp = torch.abs(xw[..., 1:] - xw[..., :-1])
    near_peak = (xw[..., 1:].abs() > 0.5 * g_peak[:, None, None, None]) & (
        xw[..., :-1].abs() > 0.5 * g_peak[:, None, None, None]
    )
    diff_thr = (1e-5 * g_peak)[:, None, None, None]
    flat2_w = ((dx_samp < diff_thr) & near_peak).float().mean(dim=(1, 3))  # (B, W)
    if rms_x_raw is not None:
        raw_ok = (rms_x_raw > 0.015).float().view(bsz, 1)
    else:
        raw_ok = (x_in.abs().amax(dim=(-2, -1)) > 0.05).float().view(bsz, 1)
    flat2_cue = torch.clamp(flat2_w * raw_ok * 10.0, 0.0, 5.0).unsqueeze(-1).expand(bsz, n_win, N_BANDS_4)

    cues_w = torch.stack(
        [high_mod_xs, low_mod_xs, crest_diff_xs, log_e_ratio_xs, phase_decorr_xs, flat2_cue],
        dim=-1,
    )  # (B, W, 4, 6)
    return torch.cat([h_w, cues_w], dim=-1)


class LocalPhaseUtilityHead(nn.Module):
    """Lightweight TF-local head predicting phase-replacement utility logits u_ph(w, b)."""

    def __init__(self, in_dim: int = 70, hid: int = 64, n_bands: int = N_BANDS_4) -> None:
        super().__init__()
        self.n_bands = n_bands
        self.in_norm = nn.LayerNorm(in_dim)
        self.in_proj = nn.Linear(in_dim, hid)
        self.time_conv = nn.Conv1d(hid, hid, kernel_size=3, padding=1)
        self.band_mix = nn.Linear(n_bands * hid, n_bands * hid)
        self.drop = nn.Dropout(0.1)
        self.out_proj = nn.Linear(hid, 1)
        nn.init.zeros_(self.out_proj.weight)
        nn.init.constant_(self.out_proj.bias, -2.0)

    def forward(self, feats: torch.Tensor) -> torch.Tensor:
        """feats: (B, W, 4, 70) -> logits (B, W, 4)."""
        bsz, n_win, n_b, _ = feats.shape
        x = F.gelu(self.in_proj(self.in_norm(feats)))  # (B, W, 4, H)
        xt = x.permute(0, 2, 3, 1).reshape(bsz * n_b, x.shape[-1], n_win)
        x = x + F.gelu(self.time_conv(xt)).reshape(bsz, n_b, x.shape[-1], n_win).permute(0, 3, 1, 2)
        xb = self.band_mix(self.drop(x).reshape(bsz, n_win, n_b * x.shape[-1]))
        x = x + F.gelu(xb).reshape(bsz, n_win, n_b, -1)
        return self.out_proj(x).squeeze(-1)


class GlobalClipPhaseHead(nn.Module):
    """Clip-level scalar baseline predicting one constant phase-utility logit broadcast across (W, 4)."""

    def __init__(self, in_dim: int = 70, hid: int = 64) -> None:
        super().__init__()
        self.in_norm = nn.LayerNorm(in_dim * 2)
        self.fc1 = nn.Linear(in_dim * 2, hid)
        self.drop = nn.Dropout(0.1)
        self.fc2 = nn.Linear(hid, 1)
        nn.init.zeros_(self.fc2.weight)
        nn.init.constant_(self.fc2.bias, -2.0)

    def forward(self, feats: torch.Tensor) -> torch.Tensor:
        """feats: (B, W, 4, 70) -> logits (B, W, 4) constant per clip."""
        mean_p = feats.mean(dim=(1, 2))
        max_p = feats.amax(dim=(1, 2))
        x = torch.cat([mean_p, max_p], dim=-1)
        x = self.drop(F.gelu(self.fc1(self.in_norm(x))))
        logit = self.fc2(x)  # (B, 1)
        return logit.unsqueeze(1).expand(-1, feats.shape[1], feats.shape[2])


def upsample_gate_to_stft(
    u_wb: torch.Tensor,
    n_frames: int,
    band_map_4: torch.Tensor,
) -> torch.Tensor:
    """Smoothly interpolate (B, W, 4) probabilities in [0, 1] to STFT grid (B, 1, 1025, T)."""
    u_b4_t = F.interpolate(u_wb.permute(0, 2, 1).float(), size=n_frames, mode="linear", align_corners=False)
    u_b4_t = torch.clamp(u_b4_t, 0.0, 1.0)
    bmap = band_map_4.to(u_b4_t.device)
    return u_b4_t[:, bmap, :].unsqueeze(1)
