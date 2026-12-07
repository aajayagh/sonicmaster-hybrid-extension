"""Path A Step 1 Loss Suite (all STFT/spectral losses strictly computed in fp32)."""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from models import EQ_BANDS_6, SR


def slaney_mel_filterbank(
    sr: int = SR,
    n_fft: int = 2048,
    n_mels: int = 128,
    fmin: float = 0.0,
    fmax: float | None = None,
) -> torch.Tensor:
    """Pure PyTorch Slaney Mel filterbank matching librosa.filters.mel(..., htk=False, norm='slaney')."""
    if fmax is None:
        fmax = float(sr) / 2.0

    def hz_to_mel(hz: torch.Tensor) -> torch.Tensor:
        f_sp = 200.0 / 3.0
        min_log_hz = 1000.0
        min_log_mel = min_log_hz / f_sp
        logstep = math.log(6.4) / 27.0
        return torch.where(
            hz >= min_log_hz,
            min_log_mel + torch.log(torch.clamp(hz, min=1e-12) / min_log_hz) / logstep,
            hz / f_sp,
        )

    def mel_to_hz(mel: torch.Tensor) -> torch.Tensor:
        f_sp = 200.0 / 3.0
        min_log_hz = 1000.0
        min_log_mel = min_log_hz / f_sp
        logstep = math.log(6.4) / 27.0
        return torch.where(
            mel >= min_log_mel,
            min_log_hz * torch.exp(logstep * (mel - min_log_mel)),
            f_sp * mel,
        )

    n_freqs = n_fft // 2 + 1
    fftfreqs = torch.linspace(0.0, float(sr) / 2.0, n_freqs, dtype=torch.float64)
    min_mel = hz_to_mel(torch.tensor(fmin, dtype=torch.float64))
    max_mel = hz_to_mel(torch.tensor(fmax, dtype=torch.float64))
    mels = torch.linspace(min_mel, max_mel, n_mels + 2, dtype=torch.float64)
    mel_f = mel_to_hz(mels)

    fdiff = mel_f[1:] - mel_f[:-1]
    ramps = mel_f.unsqueeze(-1) - fftfreqs.unsqueeze(0)  # (n_mels+2, n_freqs)
    weights = torch.zeros((n_mels, n_freqs), dtype=torch.float64)
    for i in range(n_mels):
        lower = -ramps[i] / fdiff[i]
        upper = ramps[i + 2] / fdiff[i + 1]
        weights[i] = torch.maximum(torch.zeros_like(lower), torch.minimum(lower, upper))
    enorm = 2.0 / (mel_f[2 : n_mels + 2] - mel_f[:n_mels])
    weights *= enorm.unsqueeze(-1)
    return weights.float()


class MRSTFTLoss(nn.Module):
    """Multi-resolution STFT linear magnitude + log-magnitude L1 loss in fp32."""

    def __init__(self, fft_sizes: tuple[int, ...] = (512, 1024, 2048), log_floor: float = 1e-5) -> None:
        super().__init__()
        self.fft_sizes = fft_sizes
        self.log_floor = float(log_floor)

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        y_f = y_hat.float()
        t_f = target.float()
        bsz, ch, length = y_f.shape
        yf_flat = y_f.reshape(bsz * ch, length)
        tf_flat = t_f.reshape(bsz * ch, length)
        losses = []
        for n_fft in self.fft_sizes:
            win = torch.hann_window(n_fft, periodic=True, device=y_f.device, dtype=torch.float32)
            zy = torch.stft(yf_flat, n_fft, n_fft // 4, win_length=n_fft, window=win, center=True, return_complex=True)
            zt = torch.stft(tf_flat, n_fft, n_fft // 4, win_length=n_fft, window=win, center=True, return_complex=True)
            my = torch.sqrt(zy.real**2 + zy.imag**2 + 1e-8)
            mt = torch.sqrt(zt.real**2 + zt.imag**2 + 1e-8)
            l_mag = F.l1_loss(my, mt, reduction="none").mean(dim=(-2, -1)).reshape(bsz, ch).mean(dim=-1)
            l_log = (
                F.l1_loss(torch.log(my + self.log_floor), torch.log(mt + self.log_floor), reduction="none")
                .mean(dim=(-2, -1))
                .reshape(bsz, ch)
                .mean(dim=-1)
            )
            losses.append(l_mag + l_log)
        return torch.stack(losses, dim=0).mean(dim=0)  # (B,)


class MelKLLoss(nn.Module):
    """Mono 44.1 kHz 128-bin log-Mel forward KL matching SonicMaster/evaluation/extract_kl_ssim_mass.py."""

    def __init__(
        self,
        sr: int = SR,
        n_fft: int = 2048,
        hop: int = 512,
        n_mels: int = 128,
        amin: float = 1e-10,
        top_db: float = 80.0,
        eps_kl: float = 1e-10,
    ) -> None:
        super().__init__()
        self.n_fft = n_fft
        self.hop = hop
        self.amin = float(amin)
        self.top_db = float(top_db)
        self.eps_kl = float(eps_kl)
        self.register_buffer("mel_fb", slaney_mel_filterbank(sr=sr, n_fft=n_fft, n_mels=n_mels), persistent=False)

    def _log_mel_db(self, wav_bct: torch.Tensor) -> torch.Tensor:
        mono = 0.5 * (wav_bct[:, 0] + wav_bct[:, 1]).float()  # (B, L)
        win = torch.hann_window(self.n_fft, periodic=True, device=mono.device, dtype=torch.float32)
        z = torch.stft(mono, n_fft=self.n_fft, hop_length=self.hop, win_length=self.n_fft, window=win, center=True, return_complex=True)
        pw = z.real**2 + z.imag**2  # (B, F, T)
        mel = torch.einsum("mf,bft->bmt", self.mel_fb.to(device=pw.device), pw)  # (B, 128, T)
        ref = mel.amax(dim=(-2, -1), keepdim=True).clamp(min=self.amin)
        log_spec = 10.0 * torch.log10(mel.clamp(min=self.amin) / ref)
        max_spec = log_spec.amax(dim=(-2, -1), keepdim=True)
        return torch.maximum(log_spec, max_spec - self.top_db)

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        # Both inputs (B, 2, L); forward KL(target || y_hat) matching compute_kl(mel_gt, mel_est)
        m_gt = self._log_mel_db(target)
        m_est = self._log_mel_db(y_hat)
        # m_gt <= 0 and m_est <= 0; negate before normalizing so probabilities stay strictly non-negative
        p_raw = (-m_gt).mean(dim=-1)
        q_raw = (-m_est).mean(dim=-1)
        p = p_raw / (p_raw.sum(dim=-1, keepdim=True) + self.eps_kl)
        q = q_raw / (q_raw.sum(dim=-1, keepdim=True) + self.eps_kl)
        return (p * torch.log((p + self.eps_kl) / (q + self.eps_kl))).sum(dim=-1)  # (B,)


class ModSpecLoss(nn.Module):
    """Two-scale (0.5s, 2.0s) modulation-spectrum log-magnitude L1 loss computed strictly in fp32."""

    def __init__(self, win_secs: tuple[float, ...] = (0.5, 2.0), eps_log: float = 1e-5) -> None:
        super().__init__()
        self.win_secs = win_secs
        self.eps_log = float(eps_log)

    def _single_scale(self, y_mono: torch.Tensor, t_mono: torch.Tensor, win_sec: float) -> torch.Tensor:
        n_fft_m, hop_m = 256, 64
        win_m = torch.hann_window(n_fft_m, periodic=True, device=y_mono.device, dtype=torch.float32)
        zy = torch.stft(y_mono, n_fft_m, hop_m, win_length=n_fft_m, window=win_m, center=True, return_complex=True)
        zt = torch.stft(t_mono, n_fft_m, hop_m, win_length=n_fft_m, window=win_m, center=True, return_complex=True)
        ey = torch.sqrt(zy.real**2 + zy.imag**2 + 1e-12).mean(dim=1)  # (B, T_env)
        et = torch.sqrt(zt.real**2 + zt.imag**2 + 1e-12).mean(dim=1)
        w_len = min(ey.shape[-1], max(16, int(round(win_sec * SR / hop_m))))
        w_hop = max(8, w_len // 2)
        ey_u = ey.unfold(-1, w_len, w_hop)
        et_u = et.unfold(-1, w_len, w_hop)
        hw = torch.hann_window(w_len, periodic=True, device=y_mono.device, dtype=torch.float32).view(1, 1, -1)
        sy = torch.fft.rfft((ey_u - ey_u.mean(dim=-1, keepdim=True)) * hw, dim=-1)
        st = torch.fft.rfft((et_u - et_u.mean(dim=-1, keepdim=True)) * hw, dim=-1)
        my = torch.log(torch.sqrt(sy.real**2 + sy.imag**2 + 1e-8) + self.eps_log)
        mt = torch.log(torch.sqrt(st.real**2 + st.imag**2 + 1e-8) + self.eps_log)
        return F.l1_loss(my, mt, reduction="none").mean(dim=(-2, -1))  # (B,)

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        ym = 0.5 * (y_hat[:, 0] + y_hat[:, 1]).float()
        tm = 0.5 * (target[:, 0] + target[:, 1]).float()
        return torch.stack([self._single_scale(ym, tm, ws) for ws in self.win_secs], dim=0).sum(dim=0)


class SixBandRatioLoss(nn.Module):
    """6-band spectral energy-ratio loss matching EQ_BANDS_6 and v5_core.py."""

    def __init__(self, sr: int = SR, n_fft: int = 2048, hop: int = 512, eps: float = 1e-8) -> None:
        super().__init__()
        self.n_fft = n_fft
        self.hop = hop
        self.eps = float(eps)
        freqs = torch.linspace(0.0, float(sr) / 2.0, n_fft // 2 + 1)
        masks = []
        for k_idx, (lo, hi) in enumerate(EQ_BANDS_6):
            if k_idx == len(EQ_BANDS_6) - 1:
                masks.append((freqs >= lo).float())
            else:
                masks.append(((freqs >= lo) & (freqs < hi)).float())
        self.register_buffer("band_masks", torch.stack(masks, dim=0), persistent=False)

    def _band_ratios(self, wav_bct: torch.Tensor) -> torch.Tensor:
        mono = 0.5 * (wav_bct[:, 0] + wav_bct[:, 1]).float()
        win = torch.hann_window(self.n_fft, periodic=True, device=mono.device, dtype=torch.float32)
        z = torch.stft(mono, n_fft=self.n_fft, hop_length=self.hop, win_length=self.n_fft, window=win, center=True, return_complex=True)
        pw = z.real**2 + z.imag**2
        tot = pw.sum(dim=(-2, -1)).clamp(min=self.eps)
        band_e = torch.einsum("kf,bft->bk", self.band_masks.to(device=pw.device), pw)
        return band_e / tot.unsqueeze(-1)

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        ry = self._band_ratios(y_hat)
        rc = self._band_ratios(target)
        l_lin = 5.0 * torch.abs(ry - rc).sum(dim=-1)
        l_log = 0.5 * torch.abs(torch.log(ry + 1e-4) - torch.log(rc + 1e-4)).mean(dim=-1)
        return l_lin + l_log


class MidSideRMSRatioLoss(nn.Module):
    """Per-clip RMS(side) / RMS(mid) L1 loss matching SonicMaster/evaluation/metrics_stereo.py."""

    def __init__(self, eps: float = 1e-6) -> None:
        super().__init__()
        self.eps = float(eps)

    @staticmethod
    def _ms_ratio(wav_bct: torch.Tensor, eps: float) -> torch.Tensor:
        w = wav_bct.float()
        mid = 0.5 * (w[:, 0] + w[:, 1])
        side = 0.5 * (w[:, 0] - w[:, 1])
        rms_m = torch.sqrt(mid.square().mean(dim=-1) + 1e-12)
        rms_s = torch.sqrt(side.square().mean(dim=-1) + 1e-12)
        return rms_s / (rms_m + eps)

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        return torch.abs(self._ms_ratio(y_hat, self.eps) - self._ms_ratio(target, self.eps))


class IdentityLoss(nn.Module):
    """Identity-batch loss: 0.5 * (Waveform L1 + compressed complex STFT L1)."""

    def __init__(self, n_fft: int = 2048, hop: int = 512, power: float = 0.3, eps: float = 1e-7) -> None:
        super().__init__()
        self.n_fft = n_fft
        self.hop = hop
        self.power = float(power)
        self.eps = float(eps)

    def _compress_stft(self, wav_bct: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        bsz, ch, length = wav_bct.shape
        w = wav_bct.float().reshape(bsz * ch, length)
        win = torch.hann_window(self.n_fft, periodic=True, device=w.device, dtype=torch.float32)
        z = torch.stft(w, n_fft=self.n_fft, hop_length=self.hop, win_length=self.n_fft, window=win, center=True, return_complex=True)
        mag = torch.sqrt(z.real**2 + z.imag**2 + self.eps)
        scale = mag ** (self.power - 1.0)
        return (z.real * scale).reshape(bsz, ch, z.shape[-2], z.shape[-1]), (z.imag * scale).reshape(
            bsz, ch, z.shape[-2], z.shape[-1]
        )

    def forward(self, y_hat: torch.Tensor, target: torch.Tensor) -> dict[str, torch.Tensor]:
        l_wav = F.l1_loss(y_hat.float(), target.float(), reduction="none").mean(dim=(-2, -1))  # (B,)
        ry, iy = self._compress_stft(y_hat)
        rt, it = self._compress_stft(target)
        l_cstft = (torch.abs(ry - rt) + torch.abs(iy - it)).mean(dim=(-3, -2, -1))
        total = 0.5 * (l_wav + l_cstft)
        return {"id_total": total, "id_wav_l1": l_wav, "id_cstft_l1": l_cstft}


class PathALoss(nn.Module):
    """Strict per-example routed training loss for degraded vs. identity samples."""

    def __init__(
        self,
        w_mrstft: float = 1.0,
        w_melkl: float = 0.25,
        w_modspec: float = 0.25,
        w_bandratio: float = 0.40,
        w_msratio: float = 0.75,
        w_identity: float = 1.0,
    ) -> None:
        super().__init__()
        self.weights = {
            "mrstft": float(w_mrstft),
            "melkl": float(w_melkl),
            "modspec": float(w_modspec),
            "bandratio": float(w_bandratio),
            "msratio": float(w_msratio),
            "identity": float(w_identity),
        }
        self.mrstft = MRSTFTLoss()
        self.melkl = MelKLLoss()
        self.modspec = ModSpecLoss()
        self.bandratio = SixBandRatioLoss()
        self.msratio = MidSideRMSRatioLoss()
        self.identity = IdentityLoss()

    def forward(
        self,
        y_hat: torch.Tensor,
        target: torch.Tensor,
        is_identity: torch.Tensor,
    ) -> tuple[torch.Tensor, dict[str, float]]:
        mask_id = is_identity.to(device=y_hat.device, dtype=torch.bool).view(-1)
        mask_deg = ~mask_id
        bsz = y_hat.shape[0]
        assert mask_id.shape[0] == bsz

        per_sample_loss = torch.zeros(bsz, device=y_hat.device, dtype=torch.float32)
        metrics: dict[str, float] = {
            "n_deg": float(mask_deg.sum().item()),
            "n_id": float(mask_id.sum().item()),
            "degraded_id_leak": 0.0,
        }

        if mask_deg.any():
            yd = y_hat[mask_deg]
            td = target[mask_deg]
            l_mr = self.mrstft(yd, td)
            l_kl = self.melkl(yd, td)
            l_ms = self.modspec(yd, td)
            l_br = self.bandratio(yd, td)
            l_sr = self.msratio(yd, td)
            deg_vec = (
                self.weights["mrstft"] * l_mr
                + self.weights["melkl"] * l_kl
                + self.weights["modspec"] * l_ms
                + self.weights["bandratio"] * l_br
                + self.weights["msratio"] * l_sr
            )
            per_sample_loss[mask_deg] = deg_vec
            metrics["raw_mrstft"] = float(l_mr.mean().item())
            metrics["raw_melkl"] = float(l_kl.mean().item())
            metrics["raw_modspec"] = float(l_ms.mean().item())
            metrics["raw_bandratio"] = float(l_br.mean().item())
            metrics["raw_msratio"] = float(l_sr.mean().item())
            metrics["deg_loss"] = float(deg_vec.mean().item())

        if mask_id.any():
            id_out = self.identity(y_hat[mask_id], target[mask_id])
            id_vec = self.weights["identity"] * id_out["id_total"]
            per_sample_loss[mask_id] = id_vec
            metrics["raw_id_wav_l1"] = float(id_out["id_wav_l1"].mean().item())
            metrics["raw_id_cstft_l1"] = float(id_out["id_cstft_l1"].mean().item())
            metrics["id_loss"] = float(id_vec.mean().item())

        total = per_sample_loss.mean()
        metrics["total_loss"] = float(total.item())
        return total, metrics
