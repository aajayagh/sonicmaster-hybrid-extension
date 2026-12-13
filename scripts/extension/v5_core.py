"""V5 Core Module: Label-free counterfactual utility, standalone blind features, multi-band EQ loss, and Complex TF Fusion baseline."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from scripts.extension.v4_8_phase_utility import (
    BANDS_4,
    MACRO_TO_PSY,
    N_BANDS_4,
    WIN_SAMPLES,
    _band_slices_256,
    _stft256_band_envelopes,
    build_band_map_4,
    compute_high_mod_targets,
    upsample_gate_to_stft,
)
from scripts.extension.v4_models import (
    BAND_WIDTHS,
    HybridV4Net,
    compress_stft,
    istft_ms,
    lr_to_ms,
    ms_to_lr,
    stft_ms,
)

SR = 44100
EQ_BANDS_6: tuple[tuple[float, float], ...] = (
    (0.0, 250.0),
    (250.0, 1000.0),
    (1000.0, 3000.0),
    (3000.0, 6000.0),
    (6000.0, 12000.0),
    (12000.0, 22050.0),
)


def _band_masks_513(sr: int = SR, device: torch.device | None = None) -> list[torch.Tensor]:
    freqs = torch.linspace(0.0, float(sr) / 2.0, 1024 // 2 + 1, device=device)
    masks: list[torch.Tensor] = []
    for b_idx, (_, lo, hi) in enumerate(BANDS_4):
        if b_idx == len(BANDS_4) - 1:
            masks.append(freqs >= lo)
        else:
            masks.append((freqs >= lo) & (freqs < hi))
    return masks


class MultiBandSpectralRatioLoss(nn.Module):
    """Symmetric 6-band spectral energy-ratio loss balanced across all frequency bands."""

    def __init__(self, sr: int = SR, n_fft: int = 2048, hop: int = 512, eps: float = 1e-8) -> None:
        super().__init__()
        self.n_fft = n_fft
        self.hop = hop
        self.eps = eps
        freqs = torch.linspace(0.0, float(sr) / 2.0, n_fft // 2 + 1)
        masks = []
        for k_idx, (lo, hi) in enumerate(EQ_BANDS_6):
            if k_idx == len(EQ_BANDS_6) - 1:
                masks.append((freqs >= lo).float())
            else:
                masks.append(((freqs >= lo) & (freqs < hi)).float())
        self.register_buffer("band_masks", torch.stack(masks, dim=0), persistent=False)  # (6, 1025)

    def _band_ratios(self, y: torch.Tensor) -> torch.Tensor:
        y_m = 0.5 * (y[:, 0] + y[:, 1]).float()
        win = torch.hann_window(self.n_fft, periodic=True, device=y.device, dtype=torch.float32)
        z = torch.stft(y_m, n_fft=self.n_fft, hop_length=self.hop, win_length=self.n_fft, window=win, center=True, return_complex=True)
        pw = z.real**2 + z.imag**2  # (B, F, T)
        tot = pw.sum(dim=(-2, -1)).clamp(min=self.eps)  # (B,)
        band_e = torch.einsum("kf,bft->bk", self.band_masks.to(device=pw.device), pw)  # (B, 6)
        return band_e / tot.unsqueeze(-1)

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        ry = self._band_ratios(y_hat)
        rc = self._band_ratios(target)
        l_lin = 5.0 * torch.abs(ry - rc).sum(dim=-1).mean()
        l_log = 0.5 * torch.abs(torch.log(ry + 1e-4) - torch.log(rc + 1e-4)).mean()
        return l_lin + l_log


class LocalUtilityComplexLoss(nn.Module):
    """Local TF utility-weighted compressed complex STFT L1 loss."""

    def __init__(self, n_fft: int = 2048, hop: int = 512, eta: float = 0.8, eps: float = 1e-8, *, uniform: bool = False) -> None:
        super().__init__()
        self.n_fft = n_fft
        self.hop = hop
        self.eta = float(eta)
        self.eps = eps
        self.uniform = uniform

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor, u_eff_tf: torch.Tensor) -> torch.Tensor:
        zh_c = compress_stft(stft_ms(lr_to_ms(y_hat.float()), n_fft=self.n_fft, hop=self.hop))
        zt_c = compress_stft(stft_ms(lr_to_ms(target.float()), n_fft=self.n_fft, hop=self.hop))
        diff = torch.abs(zh_c.real - zt_c.real) + torch.abs(zh_c.imag - zt_c.imag)
        u_w = u_eff_tf.detach().to(device=diff.device, dtype=diff.dtype)
        if u_w.ndim == 3:
            u_w = u_w.unsqueeze(1)
        if u_w.shape[-2:] != diff.shape[-2:]:
            u_w = F.interpolate(u_w, size=diff.shape[-2:], mode="bilinear", align_corners=False)
        w = torch.clamp(1.0 - self.eta * u_w, min=0.0, max=1.0)
        if w.shape[1] == 1 and diff.shape[1] > 1:
            w = w.expand(-1, diff.shape[1], -1, -1)
        if self.uniform:
            w = w.mean(dim=(1, 2, 3), keepdim=True)
        return (w * diff).mean()


@torch.no_grad()
def compute_low_mod_2s_targets(
    y_p: torch.Tensor,
    y_s: torch.Tensor,
    c: torch.Tensor,
    n_win: int | None = None,
    w_len: int = WIN_SAMPLES,
) -> dict[str, torch.Tensor]:
    """Localized 0.5-10.0 Hz modulation distances (B, W, 4) over 2.0s centered context windows."""
    bsz = y_p.shape[0]
    n = min(y_p.shape[-1], y_s.shape[-1], c.shape[-1])
    eff_n_win = max(1, n // w_len) if n_win is None else int(n_win)
    eff_w = min(w_len, max(1, n // eff_n_win)) if n >= eff_n_win else n
    device = y_p.device

    y_all = torch.cat([y_p[:, :, :n], y_s[:, :, :n], c[:, :, :n]], dim=0)  # (3*B, 2, n)
    ym = 0.5 * (y_all[:, 0] + y_all[:, 1]).float()  # (3*B, n)

    ctx_len = max(1024, 4 * eff_w)
    pad_l = (ctx_len - eff_w) // 2
    pad_r = (ctx_len - eff_w) - pad_l
    pad_mode = "reflect" if ym.shape[-1] > max(pad_l, pad_r) else "constant"
    ym_pad = F.pad(ym.unsqueeze(1), (pad_l, pad_r), mode=pad_mode).squeeze(1)

    wins = ym_pad.unfold(dimension=-1, size=ctx_len, step=eff_w)[:, :eff_n_win, :].contiguous()  # (3*B, W, ctx_len)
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
    pw = z.real**2 + z.imag**2  # (3*B*W, 513, T1024)
    t1024 = pw.shape[-1]

    b_masks = _band_masks_513(sr=SR, device=device)
    envs = [torch.sqrt(pw[:, mb, :].mean(dim=1) + 1e-12) for mb in b_masks]
    env_all = torch.stack(envs, dim=1).reshape(3, bsz, eff_n_win, N_BANDS_4, t1024)

    rms_c = torch.sqrt(env_all[2].square().mean(dim=-1) + 1e-12)  # (B, W, 4)
    mod_w = torch.hann_window(t1024, periodic=True, device=device, dtype=torch.float32).view(1, 1, 1, 1, t1024)
    d_env = (env_all - env_all.mean(dim=-1, keepdim=True)) * mod_w

    mod_freqs = torch.arange(t1024 // 2 + 1, device=device, dtype=torch.float32) * (float(SR) / 512.0 / float(t1024))
    lo_mask = (mod_freqs >= 0.5) & (mod_freqs <= 10.0)
    spec = torch.fft.rfft(d_env, dim=-1).abs()[..., lo_mask]
    spec_n = spec / (torch.linalg.norm(spec, dim=-1, keepdim=True) + 1e-8)

    active = (rms_c > 3e-6).float()
    d_p = active * torch.linalg.norm(spec_n[0] - spec_n[2], dim=-1)
    d_s = active * torch.linalg.norm(spec_n[1] - spec_n[2], dim=-1)
    return {"d_p": d_p, "d_s": d_s, "rms_c": rms_c}


@torch.no_grad()
def compute_v5_counterfactual_targets(
    y_p: torch.Tensor,
    y_s: torch.Tensor,
    c: torch.Tensor,
    w_low: float = 0.5,
    offset_b0: float = 0.0,
    temp_tau: float = 0.08,
    win_samples: int = WIN_SAMPLES,
) -> dict[str, torch.Tensor]:
    """Strictly label-free zero-crossing counterfactual utility target combining high_mod + w_low * low_mod."""
    hm = compute_high_mod_targets(y_p, y_s, c, offset_b0=offset_b0, temp_tau=temp_tau, win_samples=win_samples)
    n_win = hm["d_p"].shape[1]
    lm = compute_low_mod_2s_targets(y_p, y_s, c, n_win=n_win, w_len=win_samples)

    rms_c = hm["rms_c"]
    active = (rms_c > 3e-6).float()
    d_p_comb = hm["d_p"] + float(w_low) * lm["d_p"]
    d_s_comb = hm["d_s"] + float(w_low) * lm["d_s"]

    s_rel = active * (d_p_comb - d_s_comb) / (d_p_comb + d_s_comb + 1e-8)
    u_star = torch.sigmoid((s_rel - float(offset_b0)) / float(temp_tau))

    w_e = torch.sigmoid((torch.log10(rms_c + 1e-8) + 4.0) * 4.0)
    w_m = torch.clamp(torch.abs(s_rel - float(offset_b0)) / 0.05, min=0.2, max=1.0)
    weights = active * w_e * w_m

    return {
        "d_hm_p": hm["d_p"],
        "d_hm_s": hm["d_s"],
        "d_lm_p": lm["d_p"],
        "d_lm_s": lm["d_s"],
        "hm_s_rel": hm["s_rel"],
        "s_rel": s_rel,
        "u_star": u_star,
        "weights": weights,
        "rms_c": rms_c,
    }


@torch.no_grad()
def compute_v5_action_targets(
    y_a1: torch.Tensor,
    y_a3: torch.Tensor,
    y_a4: torch.Tensor,
    c: torch.Tensor,
    w_low: float = 0.5,
    w_eq: float = 0.25,
    b0_route: float = 0.03,
    tau_route: float = 0.08,
    tau_mag: float = 0.10,
    win_samples: int = WIN_SAMPLES,
) -> dict[str, torch.Tensor]:
    """Label-free & PQ-free counterfactual utility targets over complete rendered actions (A1, A3, A4)."""
    bsz = y_a1.shape[0]
    n = min(y_a1.shape[-1], y_a3.shape[-1], y_a4.shape[-1], c.shape[-1])
    n_win = max(1, n // win_samples)
    w_len = min(win_samples, n)
    device = y_a1.device

    hm_13 = compute_high_mod_targets(y_a1, y_a3, c, offset_b0=b0_route, temp_tau=tau_route, win_samples=win_samples)
    hm_34 = compute_high_mod_targets(y_a3, y_a4, c, offset_b0=0.0, temp_tau=tau_mag, win_samples=win_samples)
    lm_13 = compute_low_mod_2s_targets(y_a1, y_a3, c, n_win=n_win, w_len=win_samples)
    lm_34 = compute_low_mod_2s_targets(y_a3, y_a4, c, n_win=n_win, w_len=win_samples)

    win_256 = torch.hann_window(256, periodic=True, device=device, dtype=torch.float32)
    b_slices = _band_slices_256()
    y_cat = torch.cat([y_a1[:, :, :n], y_a3[:, :, :n], y_a4[:, :, :n], c[:, :, :n]], dim=0)
    _, rms_cat, _ = _stft256_band_envelopes(y_cat, n_win, w_len, win_256, b_slices)
    rms_cat = rms_cat.reshape(4, bsz, n_win, N_BANDS_4)
    pow_cat = rms_cat.square()
    e_frac = pow_cat / pow_cat.sum(dim=-1, keepdim=True).clamp(min=1e-12)
    log_ef = torch.log(e_frac + 1e-6)
    d_eq = torch.abs(log_ef[:3] - log_ef[3:4])  # (3, B, W, 4)

    rms_c = hm_13["rms_c"]
    active = (rms_c > 3e-6).float()
    d_a1 = active * (hm_13["d_p"] + float(w_low) * lm_13["d_p"] + float(w_eq) * d_eq[0])
    d_a3 = active * (hm_13["d_s"] + float(w_low) * lm_13["d_s"] + float(w_eq) * d_eq[1])
    d_a4 = active * (hm_34["d_s"] + float(w_low) * lm_34["d_s"] + float(w_eq) * d_eq[2])

    s_route = active * (d_a1 - d_a3) / (d_a1 + d_a3 + 1e-8)
    u_act = torch.sigmoid((s_route - float(b0_route)) / float(tau_route))
    s_mag = active * (d_a3 - d_a4) / (d_a3 + d_a4 + 1e-8)
    g_act = torch.sigmoid(s_mag / float(tau_mag))

    w_e = torch.sigmoid((torch.log10(rms_c + 1e-8) + 4.0) * 4.0)
    w_route = active * w_e * torch.clamp(torch.abs(s_route - float(b0_route)) / 0.05, min=0.2, max=1.0)
    w_mag = active * w_e * (0.2 + 0.8 * u_act) * torch.clamp(torch.abs(s_mag) / 0.05, min=0.2, max=1.0)

    return {
        "u_act": u_act,
        "g_act": g_act,
        "s_route": s_route,
        "s_mag": s_mag,
        "w_route": w_route,
        "w_mag": w_mag,
        "D_a1": d_a1,
        "D_a3": d_a3,
        "D_a4": d_a4,
        "rms_c": rms_c,
    }


@torch.no_grad()
def extract_standalone_blind_features(
    x_in: torch.Tensor,
    s_in: torch.Tensor,
    z_x: torch.Tensor,
    z_s: torch.Tensor,
    rms_x_raw: torch.Tensor | None = None,
    win_samples: int = WIN_SAMPLES,
) -> torch.Tensor:
    """Strictly blind (B, W, 4, 28) standalone features with ZERO backbone hidden state h."""
    bsz, _, n_avail = x_in.shape
    n = min(n_avail, s_in.shape[-1])
    n_win = max(1, n // win_samples)
    w_len = min(win_samples, n)
    device = x_in.device

    # --- 1. High modulation & crest (256-FFT on 0.5s windows) ---
    win_256 = torch.hann_window(256, periodic=True, device=device, dtype=torch.float32)
    b_slices_256 = _band_slices_256()
    env_x, rms_x_b, mod_freqs_hi = _stft256_band_envelopes(x_in, n_win, w_len, win_256, b_slices_256)
    env_s, rms_s_b, _ = _stft256_band_envelopes(s_in, n_win, w_len, win_256, b_slices_256)

    t256 = env_x.shape[-1]
    mod_w_hi = torch.hann_window(t256, periodic=True, device=device, dtype=torch.float32).view(1, 1, 1, t256)
    hi_mask = (mod_freqs_hi >= 10.0) & (mod_freqs_hi <= 80.0)
    dx_hi = (env_x - env_x.mean(dim=-1, keepdim=True)) * mod_w_hi
    ds_hi = (env_s - env_s.mean(dim=-1, keepdim=True)) * mod_w_hi
    sx_hi = torch.fft.rfft(dx_hi, dim=-1).abs()[..., hi_mask]
    ss_hi = torch.fft.rfft(ds_hi, dim=-1).abs()[..., hi_mask]
    sx_hi_n = sx_hi / (torch.linalg.norm(sx_hi, dim=-1, keepdim=True) + 1e-8)
    ss_hi_n = ss_hi / (torch.linalg.norm(ss_hi, dim=-1, keepdim=True) + 1e-8)

    active_xs = ((rms_x_b > 3e-6) | (rms_s_b > 3e-6)).float()
    high_mod_xs = active_xs * torch.linalg.norm(sx_hi_n - ss_hi_n, dim=-1)

    crest_x = 20.0 * torch.log10((env_x.max(dim=-1).values + 1e-7) / (rms_x_b + 1e-7))
    crest_s = 20.0 * torch.log10((env_s.max(dim=-1).values + 1e-7) / (rms_s_b + 1e-7))
    crest_diff_xs = active_xs * torch.clamp((crest_s - crest_x) / 10.0, -3.0, 3.0)
    log_rms_x_b = torch.clamp(torch.log10(rms_x_b + 1e-6), -6.0, 2.0)

    # --- 2. Low modulation 0.5-10.0 Hz over 2.0s centered window ---
    lm_xs = compute_low_mod_2s_targets(x_in, s_in, s_in, n_win=n_win, w_len=w_len)
    low_mod_2s_xs = active_xs * lm_xs["d_p"]

    # --- 3. STFT-2048 macro-band cues & flatness / flux / M-S ---
    zx_c = z_x.to(torch.complex64)
    zs_c = z_s.to(torch.complex64)
    t2048 = zx_c.shape[-1]
    edges_f = torch.linspace(0.0, float(t2048), steps=n_win + 1, device=device)
    f_starts = [int(round(edges_f[w].item())) for w in range(n_win)]
    f_ends = [max(f_starts[w] + 1, int(round(edges_f[w + 1].item()))) for w in range(n_win)]

    def _pool_wt(x_bt: torch.Tensor) -> torch.Tensor:
        return torch.stack([x_bt[:, s:e].mean(dim=1) for s, e in zip(f_starts, f_ends)], dim=1)

    # 24 psychoacoustic band slices from BAND_WIDTHS
    psy_slices: list[tuple[int, int]] = []
    cur_f = 0
    for bw in BAND_WIDTHS:
        psy_slices.append((cur_f, cur_f + bw))
        cur_f += bw

    log_mx_24, log_ms_24, log_diff_24, std_x_24, std_s_24, cos_24 = [], [], [], [], [], []
    # Also compute macro-band cues over 4 macro bands
    ex_4, es_4, sf_diff_4, flux_diff_4, ms_diff_4, cos_4 = [], [], [], [], [], []

    mag_x_all = torch.sqrt(zx_c.real**2 + zx_c.imag**2 + 1e-12)
    mag_s_all = torch.sqrt(zs_c.real**2 + zs_c.imag**2 + 1e-12)
    log_mag_x_all = torch.log(mag_x_all + 1e-4)
    log_mag_s_all = torch.log(mag_s_all + 1e-4)

    for s_f, e_f in psy_slices:
        xb = zx_c[:, :, s_f:e_f, :]
        sb = zs_c[:, :, s_f:e_f, :]
        lmx_b = log_mag_x_all[:, :, s_f:e_f, :]
        lms_b = log_mag_s_all[:, :, s_f:e_f, :]

        dot_t = torch.real(xb * torch.conj(sb)).sum(dim=(1, 2))
        nrm_t = (mag_x_all[:, :, s_f:e_f, :] * mag_s_all[:, :, s_f:e_f, :]).sum(dim=(1, 2))

        mx_w, ms_w, md_w, sx_w, ss_w, cw_w = [], [], [], [], [], []
        for sf_w, ef_w in zip(f_starts, f_ends):
            lx = lmx_b[:, :, :, sf_w:ef_w]
            ls = lms_b[:, :, :, sf_w:ef_w]
            mx_m = lx.mean(dim=(1, 2, 3))
            ms_m = ls.mean(dim=(1, 2, 3))
            mx_w.append(torch.clamp(mx_m, -9.3, 4.0))
            ms_w.append(torch.clamp(ms_m, -9.3, 4.0))
            md_w.append(torch.clamp(ms_m - mx_m, -4.0, 4.0))
            sx_w.append(torch.clamp(lx.std(dim=(1, 2, 3), unbiased=False), 0.0, 4.0))
            ss_w.append(torch.clamp(ls.std(dim=(1, 2, 3), unbiased=False), 0.0, 4.0))
            dw = dot_t[:, sf_w:ef_w].sum(dim=1)
            nw = nrm_t[:, sf_w:ef_w].sum(dim=1)
            cw_w.append(torch.clamp(torch.where(nw > 1e-9, dw / torch.clamp(nw, min=1e-9), torch.ones_like(dw)), -1.0, 1.0))

        log_mx_24.append(torch.stack(mx_w, dim=1))
        log_ms_24.append(torch.stack(ms_w, dim=1))
        log_diff_24.append(torch.stack(md_w, dim=1))
        std_x_24.append(torch.stack(sx_w, dim=1))
        std_s_24.append(torch.stack(ss_w, dim=1))
        cos_24.append(torch.stack(cw_w, dim=1))

    # Macro-band cues on 4 bands
    macro_slices = [(psy_slices[sl.start][0], psy_slices[sl.stop - 1][1]) for sl in MACRO_TO_PSY]
    for s_f, e_f in macro_slices:
        xb = zx_c[:, :, s_f:e_f, :]
        sb = zs_c[:, :, s_f:e_f, :]
        px_m = (xb.real**2 + xb.imag**2).mean(dim=1) + 1e-9  # (B, F_b, T)
        ps_m = (sb.real**2 + sb.imag**2).mean(dim=1) + 1e-9

        ex_w_b = _pool_wt(px_m.mean(dim=1))
        es_w_b = _pool_wt(ps_m.mean(dim=1))
        ex_4.append(ex_w_b)
        es_4.append(es_w_b)

        # Spectral flatness per frame then pooled
        sfx_t = torch.exp(torch.log(px_m).mean(dim=1)) / px_m.mean(dim=1)
        sfs_t = torch.exp(torch.log(ps_m).mean(dim=1)) / ps_m.mean(dim=1)
        sf_diff_4.append(torch.clamp(_pool_wt(sfs_t - sfx_t), -1.0, 1.0))

        # Temporal spectral flux difference
        mx_sub = mag_x_all[:, 0, s_f:e_f, :]
        ms_sub = mag_s_all[:, 0, s_f:e_f, :]
        mx_norm = mx_sub / (mx_sub.mean(dim=(1, 2), keepdim=True) + 1e-6)
        ms_norm = ms_sub / (ms_sub.mean(dim=(1, 2), keepdim=True) + 1e-6)
        fx_t = torch.sqrt(((mx_norm[:, :, 1:] - mx_norm[:, :, :-1]) ** 2).mean(dim=1) + 1e-9)
        fs_t = torch.sqrt(((ms_norm[:, :, 1:] - ms_norm[:, :, :-1]) ** 2).mean(dim=1) + 1e-9)
        if t2048 > 1:
            fx_t = F.pad(fx_t, (1, 0), mode="replicate")
            fs_t = F.pad(fs_t, (1, 0), mode="replicate")
        else:
            fx_t = torch.zeros_like(px_m[:, 0, :])
            fs_t = torch.zeros_like(ps_m[:, 0, :])
        flux_diff_4.append(torch.clamp(_pool_wt(fs_t - fx_t), -2.0, 2.0))

        # Side/Mid RMS ratio per window
        ms_w_list = []
        cos_w_list = []
        dot_b = torch.real(xb * torch.conj(sb)).sum(dim=(1, 2))
        nrm_b = (mag_x_all[:, :, s_f:e_f, :] * mag_s_all[:, :, s_f:e_f, :]).sum(dim=(1, 2))
        for sf_w, ef_w in zip(f_starts, f_ends):
            x_pw = xb[:, :, :, sf_w:ef_w].real**2 + xb[:, :, :, sf_w:ef_w].imag**2
            s_pw = sb[:, :, :, sf_w:ef_w].real**2 + sb[:, :, :, sf_w:ef_w].imag**2
            rx_ms = torch.sqrt(x_pw[:, 1].mean(dim=(1, 2)) + 1e-9) / (torch.sqrt(x_pw[:, 0].mean(dim=(1, 2)) + 1e-9) + 1e-4)
            rs_ms = torch.sqrt(s_pw[:, 1].mean(dim=(1, 2)) + 1e-9) / (torch.sqrt(s_pw[:, 0].mean(dim=(1, 2)) + 1e-9) + 1e-4)
            ms_w_list.append(torch.clamp(rs_ms - rx_ms, -2.0, 2.0))
            dw = dot_b[:, sf_w:ef_w].sum(dim=1)
            nw = nrm_b[:, sf_w:ef_w].sum(dim=1)
            cos_w_list.append(torch.clamp(torch.where(nw > 1e-9, dw / torch.clamp(nw, min=1e-9), torch.ones_like(dw)), -1.0, 1.0))
        ms_diff_4.append(torch.stack(ms_w_list, dim=1))
        cos_4.append(torch.stack(cos_w_list, dim=1))

    ex_w = torch.stack(ex_4, dim=-1)  # (B, W, 4)
    es_w = torch.stack(es_4, dim=-1)
    log_e_ratio_xs = torch.clamp(torch.log((es_w + 1e-6) / (ex_w + 1e-6)), -4.0, 4.0)
    phase_decorr_xs = 1.0 - torch.stack(cos_4, dim=-1)
    spec_flatness_diff_xs = torch.stack(sf_diff_4, dim=-1)
    flux_diff_xs = torch.stack(flux_diff_4, dim=-1)
    ms_ratio_diff_xs = torch.stack(ms_diff_4, dim=-1)

    # --- 4. Peak-guarded local consecutive flat plateau fraction ---
    xw = x_in[:, :, : n_win * w_len].float().reshape(bsz, 2, n_win, w_len)
    g_peak = x_in.abs().amax(dim=(-2, -1)).clamp(min=1e-8)
    dx_samp = torch.abs(xw[..., 1:] - xw[..., :-1])
    near_peak = (xw[..., 1:].abs() > 0.5 * g_peak[:, None, None, None]) & (
        xw[..., :-1].abs() > 0.5 * g_peak[:, None, None, None]
    )
    diff_thr = (1e-5 * g_peak)[:, None, None, None]
    flat2_w = ((dx_samp < diff_thr) & near_peak).float().mean(dim=(1, 3))
    if rms_x_raw is not None:
        raw_ok = (rms_x_raw > 0.015).float().view(bsz, 1)
    else:
        raw_ok = (x_in.abs().amax(dim=(-2, -1)) > 0.05).float().view(bsz, 1)
    flat2_cue = torch.clamp(flat2_w * raw_ok * 10.0, 0.0, 5.0).unsqueeze(-1).expand(bsz, n_win, N_BANDS_4)

    cues_10 = torch.stack(
        [
            high_mod_xs,
            low_mod_2s_xs,
            crest_diff_xs,
            log_e_ratio_xs,
            phase_decorr_xs,
            flat2_cue,
            spec_flatness_diff_xs,
            flux_diff_xs,
            ms_ratio_diff_xs,
            log_rms_x_b,
        ],
        dim=-1,
    )  # (B, W, 4, 10)

    # --- 5. Pool 24-band stats to 3 sub-bands per macro-band -> (B, W, 4, 18) ---
    stats_6_24 = torch.stack(
        [
            torch.stack(log_mx_24, dim=-1),
            torch.stack(log_ms_24, dim=-1),
            torch.stack(log_diff_24, dim=-1),
            torch.stack(std_x_24, dim=-1),
            torch.stack(std_s_24, dim=-1),
            torch.stack(cos_24, dim=-1),
        ],
        dim=2,
    )  # (B, W, 6, 24)
    flat_bw = stats_6_24.reshape(bsz * n_win, 6, 24)
    pooled_4 = [
        F.adaptive_avg_pool1d(flat_bw[:, :, sl], 3).reshape(bsz, n_win, 18) for sl in MACRO_TO_PSY
    ]
    sub_18 = torch.stack(pooled_4, dim=2)  # (B, W, 4, 18)

    feats = torch.cat([cues_10, sub_18], dim=-1)  # (B, W, 4, 28)
    return torch.nan_to_num(feats, nan=0.0, posinf=5.0, neginf=-5.0)


class StandaloneBlindUtilityNet(nn.Module):
    """Standalone label-free utility predictor (zero backbone h, dilated multi-scale 1D temporal context)."""

    def __init__(self, in_dim: int = 28, hid: int = 64, n_bands: int = N_BANDS_4) -> None:
        super().__init__()
        self.n_bands = n_bands
        self.in_norm = nn.LayerNorm(in_dim)
        self.in_proj = nn.Linear(in_dim, hid)
        self.conv1 = nn.Conv1d(hid, hid, kernel_size=3, padding=1, dilation=1)
        self.conv2 = nn.Conv1d(hid, hid, kernel_size=3, padding=2, dilation=2)
        self.band_mix = nn.Linear(n_bands * hid, n_bands * hid)
        self.drop = nn.Dropout(0.1)
        self.out_proj = nn.Linear(hid, 1)
        nn.init.zeros_(self.out_proj.weight)
        nn.init.constant_(self.out_proj.bias, -2.0)

    def _encode_trunk(self, feats: torch.Tensor) -> torch.Tensor:
        bsz, n_win, n_b, _ = feats.shape
        x = F.gelu(self.in_proj(self.in_norm(feats)))  # (B, W, 4, H)
        hid = x.shape[-1]
        xt = x.permute(0, 2, 3, 1).reshape(bsz * n_b, hid, n_win)
        xt = xt + F.gelu(self.conv1(xt))
        xt = xt + F.gelu(self.conv2(xt))
        x = xt.reshape(bsz, n_b, hid, n_win).permute(0, 3, 1, 2)
        xb = self.band_mix(self.drop(x).reshape(bsz, n_win, n_b * hid))
        return x + F.gelu(xb).reshape(bsz, n_win, n_b, hid)

    def forward(self, feats: torch.Tensor) -> torch.Tensor:
        """feats: (B, W, 4, 28) -> logits (B, W, 4)."""
        return self.out_proj(self._encode_trunk(feats)).squeeze(-1)


class V5IterUtilityNet(StandaloneBlindUtilityNet):
    """Dual-head standalone blind utility predictor outputting routing u_logits and magnitude delta g_logits."""

    def __init__(self, in_dim: int = 28, hid: int = 64, n_bands: int = N_BANDS_4) -> None:
        super().__init__(in_dim=in_dim, hid=hid, n_bands=n_bands)
        self.gamma_proj = nn.Linear(hid, 1)
        nn.init.zeros_(self.gamma_proj.weight)
        nn.init.zeros_(self.gamma_proj.bias)

    def forward_dual(self, feats: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """feats: (B, W, 4, 28) -> (u_logits, g_logits) each (B, W, 4)."""
        h = self._encode_trunk(feats)
        return self.out_proj(h).squeeze(-1), self.gamma_proj(h).squeeze(-1)


class V5BaseCTFNet(HybridV4Net):
    """Peer baseline: Learned Complex Time-Frequency Fusion (~1.95M) without decoupled routing or reverb/HF heads."""

    def __init__(
        self,
        embed_dim: int = 64,
        n_blocks: int = 4,
        n_fft: int = 2048,
        hop: int = 512,
        gate_bias_init: float = -3.5,
    ) -> None:
        super().__init__(
            variant="v4_4",
            embed_dim=embed_dim,
            n_blocks=n_blocks,
            n_fft=n_fft,
            hop=hop,
            gate_bias_init=gate_bias_init,
        )
        self.decoder.residual_scale = 0.5
        # Use custom variant identifier so forward_track skips legacy v4_4 post-RMS rescaling
        # and stays exact (parity < 1e-6) with forward_normalized.
        self.variant = "v5_base_ctf"


class V5BlindRouteNet(HybridV4Net):
    """Label-free & PQ-free Hybrid-V5 network with frozen StandaloneBlindUtilityNet decoupled routing."""

    def __init__(
        self,
        embed_dim: int = 64,
        n_blocks: int = 4,
        n_fft: int = 2048,
        hop: int = 512,
        gate_bias_init: float = -3.5,
        u_deadzone_lo: float = 0.25,
        u_deadzone_hi: float = 0.75,
        gamma_init_hi: float = 0.0,
        use_iter_gamma: bool = False,
        fixed_gamma_one: bool = False,
    ) -> None:
        super().__init__(
            variant="v4_4",
            embed_dim=embed_dim,
            n_blocks=n_blocks,
            n_fft=n_fft,
            hop=hop,
            gate_bias_init=gate_bias_init,
        )
        self.decoder.residual_scale = 0.5
        self.variant = "v5_blind_route"
        self.u_deadzone_lo = float(u_deadzone_lo)
        self.u_deadzone_hi = float(u_deadzone_hi)
        self.use_iter_gamma = bool(use_iter_gamma)
        self.fixed_gamma_one = bool(fixed_gamma_one)
        self.infer_gamma_override: float | None = None
        if self.fixed_gamma_one and self.use_iter_gamma:
            raise ValueError("Fixed gamma and conditional gamma are mutually exclusive")

        self.utility_net = V5IterUtilityNet(in_dim=28, hid=64) if self.use_iter_gamma else StandaloneBlindUtilityNet(in_dim=28, hid=64)
        self.utility_net.requires_grad_(False)
        self.utility_net.eval()

        self.register_buffer("band_map_4", build_band_map_4(n_freqs=n_fft // 2 + 1), persistent=False)
        if not self.fixed_gamma_one:
            gamma_init = torch.tensor([0.0] * 8 + [float(gamma_init_hi)] * (len(BAND_WIDTHS) - 8), dtype=torch.float32)
            self.gamma_band_logits = nn.Parameter(gamma_init)
        if self.use_iter_gamma:
            self.gamma_cond_scale = nn.Parameter(torch.tensor(1.0, dtype=torch.float32))

    def train(self, mode: bool = True) -> V5BlindRouteNet:
        super().train(mode)
        self.utility_net.eval()
        return self

    def load_utility_checkpoint(self, ckpt_or_path: object) -> None:
        """Load trained Stage-1 StandaloneBlindUtilityNet checkpoint, freeze params, and enforce eval mode."""
        if isinstance(ckpt_or_path, dict):
            ckpt = ckpt_or_path
        else:
            ckpt = torch.load(ckpt_or_path, map_location="cpu", weights_only=False)
        if isinstance(ckpt, dict) and "state_dict" in ckpt:
            sd = ckpt["state_dict"]
        elif isinstance(ckpt, dict) and "model" in ckpt:
            sd = ckpt["model"]
        else:
            sd = ckpt
        self.utility_net.load_state_dict(sd, strict=True)
        self.utility_net.requires_grad_(False)
        self.utility_net.eval()

    @torch.amp.autocast("cuda", enabled=False)
    def _decode_blind_route(
        self,
        h: torch.Tensor,
        z_x: torch.Tensor,
        z_s: torch.Tensor,
        x_in: torch.Tensor,
        s_in: torch.Tensor,
        raw_stats: torch.Tensor,
    ) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
        n_samples = x_in.shape[-1]
        dec = self.decoder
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

        with torch.no_grad():
            rms_x_raw = torch.exp(raw_stats[:, 0].float())
            feats = extract_standalone_blind_features(x_in.float(), s_in.float(), z_x_c, z_s_c, rms_x_raw=rms_x_raw)
            self.utility_net.eval()
            if self.use_iter_gamma:
                u_logits, g_logits = self.utility_net.forward_dual(feats)
                u_wb = torch.sigmoid(u_logits)
                g_delta_wb = 2.0 * torch.sigmoid(g_logits) - 1.0
                g_delta_tf = upsample_gate_to_stft(g_delta_wb, n_frames=n_frames, band_map_4=self.band_map_4)
            else:
                u_wb = torch.sigmoid(self.utility_net(feats))
                g_delta_tf = None
            u_loc = upsample_gate_to_stft(u_wb, n_frames=n_frames, band_map_4=self.band_map_4)
            dz_span = max(self.u_deadzone_hi - self.u_deadzone_lo, 1e-4)
            u_eff = torch.clamp((u_loc - self.u_deadzone_lo) / dz_span, 0.0, 1.0)

        mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
        mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
        u_p = f_w / mag_p
        u_s = z_s_c / mag_s

        if self.fixed_gamma_one or (not self.training and self.infer_gamma_override is not None):
            value = 1.0 if self.fixed_gamma_one else self.infer_gamma_override
            gamma_bins = g_ms.new_full((1, 1, g_ms.shape[-2], 1), value)
        elif self.use_iter_gamma:
            base_logits = self.gamma_band_logits[dec.band_map][None, None, :, None]
            gamma_bins = 0.90 * torch.sigmoid(base_logits + self.gamma_cond_scale * g_delta_tf)
        else:
            gamma_band = 0.90 * torch.sigmoid(self.gamma_band_logits)
            gamma_bins = gamma_band[dec.band_map][None, None, :, None]
        gm_eff = g_ms + u_eff * gamma_bins * (1.0 - g_ms)
        gp = u_eff
        rg = 1.0 - u_eff

        mag_fused = (1.0 - gm_eff) * mag_p + gm_eff * mag_s
        u_mix = (1.0 - gp) * u_p + gp * u_s
        u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
        z_hat = mag_fused * (u_mix / u_norm) + dec.residual_scale * rg * r_ms
        y_hat = ms_to_lr(istft_ms(z_hat, length=n_samples, n_fft=self.n_fft, hop=self.hop))

        diag = {
            "g_mean_M": g_ms[:, 0].mean(),
            "g_mean_S": g_ms[:, 1].mean(),
            "gm_eff_mean": gm_eff.mean().detach(),
            "u_loc_mean": u_loc.mean().detach(),
            "u_eff_mean": u_eff.mean().detach(),
            "gamma_mean": gamma_bins.mean().detach(),
            "dw0_rms": torch.sqrt(torch.mean(dw0**2) + 1e-12),
            "dwk_rms": torch.sqrt(torch.mean(dwk_bins**2) + 1e-12),
            "res_rms": torch.sqrt(torch.mean(r_ms.abs() ** 2) + 1e-12).detach(),
            "u_eff_clip": u_eff.mean(dim=(1, 2, 3)).detach(),
            "u_eff_tf": u_eff.detach(),
        }
        if self.use_iter_gamma:
            diag["gamma_cond_scale"] = self.gamma_cond_scale.detach()
        return y_hat, diag

    def forward_normalized(
        self,
        x_in: torch.Tensor,
        s_in: torch.Tensor | None,
        raw_stats: torch.Tensor,
        force_identity: bool = False,
    ) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
        assert s_in is not None
        if force_identity:
            zero_t = x_in.new_zeros((), dtype=torch.float32)
            return x_in, {
                "g_mean_M": zero_t,
                "g_mean_S": zero_t,
                "gm_eff_mean": zero_t,
                "u_loc_mean": zero_t,
                "u_eff_mean": zero_t,
                "gamma_mean": zero_t,
                "dw0_rms": zero_t,
                "dwk_rms": zero_t,
                "res_rms": zero_t,
                "u_eff_clip": x_in.new_zeros((x_in.shape[0],), dtype=torch.float32),
                "u_eff_tf": x_in.new_zeros((x_in.shape[0], 1, 1, 1), dtype=torch.float32),
            }

        z_x = stft_ms(lr_to_ms(x_in), n_fft=self.n_fft, hop=self.hop)
        z_s = stft_ms(lr_to_ms(s_in), n_fft=self.n_fft, hop=self.hop)
        zc_x = compress_stft(z_x)
        zc_s = compress_stft(z_s)

        h = self.encoder(zc_x, zc_s, raw_stats)
        for blk in self.blocks:
            h = blk(h)

        return self._decode_blind_route(h, z_x, z_s, x_in, s_in, raw_stats)

    def forward_track(
        self,
        x: torch.Tensor,
        s: torch.Tensor | None = None,
        chunk_sec: float = 8.0,
        overlap_ratio: float = 0.5,
        sr: int = SR,
        force_identity: bool = False,
    ) -> tuple[torch.Tensor, dict[str, float]]:
        y_out, diag = super().forward_track(
            x,
            s=s,
            chunk_sec=chunk_sec,
            overlap_ratio=overlap_ratio,
            sr=sr,
            force_identity=force_identity,
        )
        if s is not None and not force_identity:
            rms_s = torch.sqrt(torch.mean(s.float() ** 2) + 1e-12)
            rms_y = torch.sqrt(torch.mean(y_out.float() ** 2) + 1e-12)
            if rms_s > 1e-6 and rms_y > 1e-6:
                y_out = y_out * (rms_s / rms_y).to(y_out.dtype)
        return y_out, diag
