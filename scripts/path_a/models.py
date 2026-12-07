"""Path A Scale 0b Architectures: LatentEditController and Scale0bAdapter (Arm 1 & Arm 2)."""
from __future__ import annotations

import math
from typing import Literal

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.utils.checkpoint as ckpt_utils

SR = 44100
HOP = 2048
EQ_BANDS_6: tuple[tuple[float, float], ...] = (
    (0.0, 250.0),
    (250.0, 1000.0),
    (1000.0, 3000.0),
    (3000.0, 6000.0),
    (6000.0, 12000.0),
    (12000.0, 22050.0),
)
LOG_SCALE_MAX = math.log(8.0)  # ±ln(8) ≈ ±2.07944


def build_6band_masks(sr: int = SR, n_fft: int = 2048, device: torch.device | str = "cpu") -> torch.Tensor:
    """Partition-of-unity 6-band frequency masks summing to 1.0 across all FFT bins."""
    freqs = torch.linspace(0.0, float(sr) / 2.0, n_fft // 2 + 1, device=device)
    masks = []
    for i, (lo, hi) in enumerate(EQ_BANDS_6):
        if i == len(EQ_BANDS_6) - 1:
            masks.append((freqs >= lo).float())
        else:
            masks.append(((freqs >= lo) & (freqs < hi)).float())
    stack = torch.stack(masks, dim=0)  # (6, F)
    return stack


def stft_6band_pack_even_odd(
    x_bct: torch.Tensor,
    masks: torch.Tensor,
    n_fft: int = 2048,
    hop: int = 512,
) -> torch.Tensor:
    """Analyze stereo x_bct (B, 2, L_even) in fp32 into 6 bands and pack even/odd into (B, 24, L_even//2)."""
    bsz, ch, length = x_bct.shape
    assert ch == 2 and length % 2 == 0, f"Expected even stereo length, got {x_bct.shape}"
    win = torch.hann_window(n_fft, periodic=True, device=x_bct.device, dtype=torch.float32)
    z = torch.stft(
        x_bct.reshape(bsz * ch, length).float(),
        n_fft=n_fft,
        hop_length=hop,
        win_length=n_fft,
        window=win,
        center=True,
        return_complex=True,
    )  # (B*2, F, T_stft)
    zb = z.unsqueeze(1) * masks.to(device=z.device, dtype=torch.float32).view(1, 6, -1, 1)
    ub = torch.istft(
        zb.reshape(bsz * ch * 6, zb.shape[-2], zb.shape[-1]),
        n_fft=n_fft,
        hop_length=hop,
        win_length=n_fft,
        window=win,
        center=True,
        length=length,
    ).reshape(bsz, 2, 6, length)
    even = ub[..., 0::2]
    odd = ub[..., 1::2]
    # Layout: (B, C=2, K=6, EO=2, L/2) -> (B, 24, L/2)
    return torch.stack([even, odd], dim=3).reshape(bsz, 24, length // 2)


def unpack_6band_even_odd(packed: torch.Tensor) -> torch.Tensor:
    """Invert even/odd packing and sum the 6 bands back to stereo waveform (B, 2, L)."""
    bsz, ch24, half_l = packed.shape
    assert ch24 == 24
    reshaped = packed.view(bsz, 2, 6, 2, half_l)
    ub = torch.empty((bsz, 2, 6, half_l * 2), device=packed.device, dtype=packed.dtype)
    ub[..., 0::2] = reshaped[:, :, :, 0, :]
    ub[..., 1::2] = reshaped[:, :, :, 1, :]
    return ub.sum(dim=2)


class LatentEditController(nn.Module):
    """Dilated 1D convolutional controller over [z_x, z_s, z_s - z_x] at latent frame rate."""

    def __init__(self, in_ch: int = 192, hid: int = 128) -> None:
        super().__init__()
        self.in_proj = nn.Conv1d(in_ch, hid, kernel_size=3, padding=1)
        self.blocks = nn.ModuleList(
            [
                nn.Sequential(
                    nn.GroupNorm(8, hid),
                    nn.SiLU(),
                    nn.Conv1d(hid, hid, kernel_size=3, padding=d, dilation=d),
                    nn.GroupNorm(8, hid),
                    nn.SiLU(),
                    nn.Conv1d(hid, hid, kernel_size=3, padding=d, dilation=d),
                )
                for d in (1, 2, 4)
            ]
        )

    def forward(self, z_x: torch.Tensor, z_s: torch.Tensor) -> torch.Tensor:
        ctrl_inp = torch.cat([z_x, z_s, z_s - z_x], dim=1)
        e = F.silu(self.in_proj(ctrl_inp))
        for blk in self.blocks:
            e = e + blk(e)
        return e


class Scale0bAdapter(nn.Module):
    """Scale 0b skip adapter inserted immediately before Oobleck decoder.block[4]."""

    def __init__(
        self,
        arm_type: Literal["arm1_plain", "arm2_shared", "arm2_perband"],
        ctrl_hid: int = 128,
        head_hid: int = 64,
    ) -> None:
        super().__init__()
        if arm_type not in ("arm1_plain", "arm2_shared", "arm2_perband"):
            raise ValueError(f"Unknown arm_type: {arm_type}")
        self.arm_type = arm_type
        self.ctrl = LatentEditController(in_ch=192, hid=ctrl_hid)
        self.h_proj = nn.Conv1d(128, 16, kernel_size=1)

        if arm_type == "arm1_plain":
            self.feat_proj = nn.Conv1d(128, 24, kernel_size=1, bias=False)
            self.k_mod = 24
            stat_ch = 24 + 6 + 16
        else:
            self.feat_proj = None
            self.k_mod = 6
            stat_ch = 6 + 6 + 16

        self.head = nn.Sequential(
            nn.Conv1d(ctrl_hid + stat_ch, head_hid, kernel_size=3, padding=1),
            nn.SiLU(),
            nn.Conv1d(head_hid, 3 * self.k_mod, kernel_size=1),
        )
        # Near alpha=1 (a=0), beta=0 (b=0), g=0.5 (q=0) at init
        nn.init.zeros_(self.head[-1].bias)
        nn.init.normal_(self.head[-1].weight, mean=0.0, std=1e-3)

        self.proj = nn.Conv1d(24, 128, kernel_size=1, bias=False)
        nn.init.zeros_(self.proj.weight)
        self.register_buffer("masks", build_6band_masks(device="cpu"), persistent=False)

    def compute_modulation(
        self,
        x_bct: torch.Tensor,
        s0_bct: torch.Tensor,
        h_bct: torch.Tensor,
        z_x: torch.Tensor,
        z_s: torch.Tensor,
        h_enc0: torch.Tensor | None = None,
        force_gate_zero: bool = False,
        override_abq: tuple[torch.Tensor | float, torch.Tensor | float, torch.Tensor | float] | None = None,
    ) -> dict[str, torch.Tensor]:
        """Compute aligned 24-ch skip features, (alpha, beta, gate), and modulated residual m."""
        bsz = x_bct.shape[0]
        t_half = h_bct.shape[-1]
        e = self.ctrl(z_x, z_s)

        # Hop-512 rate relative to waveform L -> 256 samples at L/2
        t_head = max(1, t_half // 256)
        s0_energy = F.adaptive_avg_pool1d(s0_bct[..., : t_half * 2].square().mean(dim=1, keepdim=True), t_head).expand(
            -1, 6, -1
        )
        h_pool = F.adaptive_avg_pool1d(self.h_proj(h_bct), t_head)
        e_up = F.interpolate(e, size=t_head, mode="linear", align_corners=False)

        if self.arm_type == "arm1_plain":
            assert h_enc0 is not None, "arm1_plain requires encoder.block[0] output h_enc0"
            v = self.feat_proj(h_enc0[..., :t_half])  # (B, 24, t_half)
            v_pool = F.adaptive_avg_pool1d(v.square(), t_head)  # (B, 24, t_head)
        else:
            v = stft_6band_pack_even_odd(x_bct, self.masks.to(x_bct.device))[..., :t_half]  # (B, 24, t_half)
            v_band = v.view(bsz, 2, 6, 2, t_half).square().mean(dim=(1, 3))  # (B, 6, t_half)
            v_pool = F.adaptive_avg_pool1d(v_band, t_head)

        head_in = torch.cat([e_up, torch.log1p(v_pool * 1e4), torch.log1p(s0_energy * 1e4), h_pool], dim=1)
        raw = self.head(head_in)
        a, b, q = raw.chunk(3, dim=1)  # (B, k_mod, t_head)

        if self.arm_type == "arm2_shared":
            # Average raw pre-nonlinearity outputs across the 6 bands, then broadcast back
            a = a.mean(dim=1, keepdim=True).expand(-1, 6, -1)
            b = b.mean(dim=1, keepdim=True).expand(-1, 6, -1)
            q = q.mean(dim=1, keepdim=True).expand(-1, 6, -1)

        if override_abq is not None:
            oa, ob, oq = override_abq
            a = oa if torch.is_tensor(oa) else torch.full_like(a, float(oa))
            b = ob if torch.is_tensor(ob) else torch.full_like(b, float(ob))
            q = oq if torch.is_tensor(oq) else torch.full_like(q, float(oq))

        alpha = torch.exp(torch.clamp(a, -LOG_SCALE_MAX, LOG_SCALE_MAX))
        beta = b
        gate = torch.zeros_like(q) if force_gate_zero else torch.sigmoid(q)

        alpha_up = F.interpolate(alpha, size=t_half, mode="linear", align_corners=False)
        beta_up = F.interpolate(beta, size=t_half, mode="linear", align_corners=False)
        gate_up = F.interpolate(gate, size=t_half, mode="linear", align_corners=False)

        if self.arm_type == "arm1_plain":
            m = gate_up * (alpha_up * v + beta_up)
        else:
            m = (
                gate_up.view(bsz, 1, 6, 1, t_half)
                * (alpha_up.view(bsz, 1, 6, 1, t_half) * v.view(bsz, 2, 6, 2, t_half) + beta_up.view(bsz, 1, 6, 1, t_half))
            ).reshape(bsz, 24, t_half)

        return {"v": v, "m": m, "alpha": alpha, "beta": beta, "gate": gate}

    def forward_tail(
        self,
        x_bct: torch.Tensor,
        s0_bct: torch.Tensor,
        h_bct: torch.Tensor,
        z_x: torch.Tensor,
        z_s: torch.Tensor,
        dec_block4: nn.Module,
        dec_snake1: nn.Module,
        dec_conv2: nn.Module,
        h_enc0: torch.Tensor | None = None,
        force_gate_zero: bool = False,
        override_abq: tuple[torch.Tensor | float, torch.Tensor | float, torch.Tensor | float] | None = None,
        return_aux: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, dict[str, torch.Tensor]]:
        mod = self.compute_modulation(
            x_bct=x_bct,
            s0_bct=s0_bct,
            h_bct=h_bct,
            z_x=z_x,
            z_s=z_s,
            h_enc0=h_enc0,
            force_gate_zero=force_gate_zero,
            override_abq=override_abq,
        )
        h_res = self.proj(mod["m"])
        h_mod = h_bct + h_res
        if torch.is_grad_enabled():
            h4 = ckpt_utils.checkpoint(dec_block4, h_mod, use_reentrant=False)
        else:
            h4 = dec_block4(h_mod)
        y = dec_conv2(dec_snake1(h4))
        if return_aux:
            mod["h_res"] = h_res
            return y, mod
        return y
