"""Step 0.1 & 0.2 Probe for Path A: Single-Clip Parity, Hook Table, 3-Way Lag/Context Audit, and T4 VRAM Profile."""
from __future__ import annotations

import gc
import hashlib
import importlib.metadata
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.utils.checkpoint as ckpt_utils
import yaml

EQ_BANDS_6: tuple[tuple[float, float], ...] = (
    (0.0, 250.0),
    (250.0, 1000.0),
    (1000.0, 3000.0),
    (3000.0, 6000.0),
    (6000.0, 12000.0),
    (12000.0, 22050.0),
)
SR = 44100
HOP = 2048


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def read_stereo(path: Path, expected_frames: int) -> torch.Tensor:
    wav, sr = sf.read(str(path), always_2d=True, dtype="float32")
    assert sr == SR and wav.shape == (expected_frames, 2), (path, sr, wav.shape)
    assert np.isfinite(wav).all()
    return torch.from_numpy(wav.T.copy()).unsqueeze(0)


def quantize_pcm16(wav_bct: torch.Tensor) -> np.ndarray:
    arr = wav_bct.detach().clamp(-1.0, 1.0).squeeze(0).cpu().numpy().T
    return np.rint(arr * 32767.0).clip(-32768, 32767).astype(np.int16)


def pcm16_to_float(pcm: np.ndarray) -> np.ndarray:
    return pcm.astype(np.float32) / 32768.0


def build_6band_masks(sr: int = SR, n_fft: int = 2048, device: torch.device | str = "cpu") -> torch.Tensor:
    freqs = torch.linspace(0.0, float(sr) / 2.0, n_fft // 2 + 1, device=device)
    masks = []
    for i, (lo, hi) in enumerate(EQ_BANDS_6):
        if i == len(EQ_BANDS_6) - 1:
            masks.append((freqs >= lo).float())
        else:
            masks.append(((freqs >= lo) & (freqs < hi)).float())
    stack = torch.stack(masks, dim=0)  # (6, 1025)
    assert torch.allclose(stack.sum(dim=0), torch.ones_like(freqs)), "Partition of unity failed"
    return stack


def stft_6band_pack_even_odd(x_bct: torch.Tensor, masks: torch.Tensor, n_fft: int = 2048, hop: int = 512) -> torch.Tensor:
    """Analyze stereo x_bct (B, 2, L_even) into 6 bands and pack even/odd into (B, 24, L_even//2)."""
    bsz, ch, length = x_bct.shape
    assert ch == 2 and length % 2 == 0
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
    zb = z.unsqueeze(1) * masks.view(1, 6, -1, 1)  # (B*2, 6, F, T_stft)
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
    # Pack [B, 6*2*2=24, L/2] ordered by (band, stereo_ch, even/odd)
    packed = torch.stack([even, odd], dim=3).reshape(bsz, 24, length // 2)
    return packed


def unpack_6band_even_odd(packed: torch.Tensor) -> torch.Tensor:
    """Invert even/odd packing and sum the 6 bands back to stereo waveform (B, 2, L)."""
    bsz, ch24, half_l = packed.shape
    assert ch24 == 24
    reshaped = packed.view(bsz, 2, 6, 2, half_l)
    ub = torch.empty((bsz, 2, 6, half_l * 2), device=packed.device, dtype=packed.dtype)
    ub[..., 0::2] = reshaped[:, :, :, 0, :]
    ub[..., 1::2] = reshaped[:, :, :, 1, :]
    return ub.sum(dim=2)


def logmel_librosa(wav_mono: np.ndarray) -> np.ndarray:
    import librosa

    mel = librosa.feature.melspectrogram(y=wav_mono, sr=SR, n_fft=2048, hop_length=512, n_mels=128)
    return librosa.power_to_db(mel, ref=np.max)


def eval_ssim_kl(ref_bct: torch.Tensor, est_bct: torch.Tensor) -> dict[str, float]:
    from skimage.metrics import structural_similarity as ssim

    ref_m = ref_bct[0].mean(dim=0).cpu().numpy()
    est_m = est_bct[0].mean(dim=0).cpu().numpy()
    n = min(len(ref_m), len(est_m))
    m1 = logmel_librosa(ref_m[:n])
    m2 = logmel_librosa(est_m[:n])
    s0, s1 = min(m1.shape[0], m2.shape[0]), min(m1.shape[1], m2.shape[1])
    m1, m2 = m1[:s0, :s1], m2[:s0, :s1]
    m1n = (m1 - m1.min()) / (m1.max() - m1.min() + 1e-8)
    m2n = (m2 - m2.min()) / (m2.max() - m2.min() + 1e-8)
    mel_ssim = float(ssim(m1n, m2n, data_range=1.0))
    p = np.mean(m1, axis=1)
    q = np.mean(m2, axis=1)
    p = p / (np.sum(p) + 1e-10)
    q = q / (np.sum(q) + 1e-10)
    kl1000 = 1000.0 * float(np.sum(p * np.log((p + 1e-10) / (q + 1e-10))))
    return {"mel_ssim": mel_ssim, "kl1000": kl1000}


def fft_xcorr_lag(ref_1d: np.ndarray, est_1d: np.ndarray, max_lag: int = 2048) -> dict[str, float | int]:
    """Positive lag means est_1d is delayed relative to ref_1d (est[t + lag] aligns with ref[t])."""
    n = min(len(ref_1d), len(est_1d))
    a = ref_1d[:n].astype(np.float64) - float(np.mean(ref_1d[:n]))
    b = est_1d[:n].astype(np.float64) - float(np.mean(est_1d[:n]))
    denom = float(np.sqrt(np.sum(a * a) * np.sum(b * b)))
    if denom < 1e-10:
        return {"lag": 0, "peak": 0.0, "second_peak": 0.0, "margin": 0.0, "low_energy": True}
    nfft = 1 << (2 * n - 1).bit_length()
    cc = np.fft.irfft(np.fft.rfft(b, n=nfft) * np.conj(np.fft.rfft(a, n=nfft)), n=nfft)
    lags = np.arange(-max_lag, max_lag + 1)
    vals = np.array([cc[k % nfft] for k in lags]) / denom
    idx = int(np.argmax(vals))
    best_lag = int(lags[idx])
    best_peak = float(vals[idx])
    mask_other = np.abs(lags - best_lag) >= 2
    second = float(np.max(vals[mask_other]))
    return {
        "lag": best_lag,
        "peak": best_peak,
        "second_peak": second,
        "margin": best_peak - second,
        "low_energy": False,
    }


def bandpass_np(sig: np.ndarray, lo: float, hi: float) -> np.ndarray:
    z = np.fft.rfft(sig.astype(np.float64))
    freqs = np.fft.rfftfreq(len(sig), d=1.0 / SR)
    mask = (freqs >= lo) & (freqs < hi)
    return np.fft.irfft(z * mask, n=len(sig))


class Scale0bPrototype(nn.Module):
    """Minimal Scale 0b Arm-2 prototype for T4 VRAM & gradient profiling."""

    def __init__(self, hid: int = 128) -> None:
        super().__init__()
        self.ctrl_in = nn.Conv1d(192, hid, kernel_size=3, padding=1)
        self.res = nn.ModuleList(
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
        # 128 latent + 12 subband energy stats (6 x, 6 s0) + 16 h summary -> 18 (alpha, beta, gate)
        self.h_proj = nn.Conv1d(128, 16, kernel_size=1)
        self.head = nn.Sequential(
            nn.Conv1d(hid + 12 + 16, 64, kernel_size=3, padding=1),
            nn.SiLU(),
            nn.Conv1d(64, 18, kernel_size=1),
        )
        self.proj = nn.Conv1d(24, 128, kernel_size=1, bias=False)
        nn.init.zeros_(self.proj.weight)
        self.register_buffer("masks", build_6band_masks(device="cpu"), persistent=False)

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
    ) -> torch.Tensor:
        # 1. Controller at latent rate Tz
        ctrl_inp = torch.cat([z_x, z_s, z_s - z_x], dim=1)
        e = F.silu(self.ctrl_in(ctrl_inp))
        for blk in self.res:
            e = e + blk(e)

        # 2. 6-band analysis & even/odd packing at L/2
        v = stft_6band_pack_even_odd(x_bct, self.masks.to(x_bct.device))  # (B, 24, L/2)
        t_half = h_bct.shape[-1]
        v = v[..., :t_half]

        # Frame-rate hop-512 energy stats for head
        # Pool v^2 and s0^2 to STFT hop 512 (256 samples in L/2)
        t_head = max(1, t_half // 256)
        v_band = v.view(v.shape[0], 2, 6, 2, t_half).square().mean(dim=(1, 3))  # (B, 6, L/2)
        v_pool = F.adaptive_avg_pool1d(v_band, t_head)
        s_pool = F.adaptive_avg_pool1d(s0_bct[..., : t_half * 2].square().mean(dim=1, keepdim=True), t_head).expand(-1, 6, -1)
        h_pool = F.adaptive_avg_pool1d(self.h_proj(h_bct), t_head)
        e_up = F.interpolate(e, size=t_head, mode="linear", align_corners=False)

        raw = self.head(torch.cat([e_up, torch.log1p(v_pool * 1e4), torch.log1p(s_pool * 1e4), h_pool], dim=1))
        a, b, q = raw.chunk(3, dim=1)  # (B, 6, t_head)
        alpha = torch.exp(torch.clamp(a, -2.079, 2.079))
        gate = torch.sigmoid(q)
        # Upsample alpha, beta, and gate smoothly to L/2 preserving (B, C=2, K=6, EO=2, t_half)
        bsz = v.shape[0]
        alpha_up = F.interpolate(alpha, size=t_half, mode="linear", align_corners=False).view(bsz, 1, 6, 1, t_half)
        gate_up = F.interpolate(gate, size=t_half, mode="linear", align_corners=False).view(bsz, 1, 6, 1, t_half)
        beta_up = F.interpolate(b, size=t_half, mode="linear", align_corners=False).view(bsz, 1, 6, 1, t_half)
        m = (gate_up * (alpha_up * v.view(bsz, 2, 6, 2, t_half) + beta_up)).reshape(bsz, 24, t_half)
        h_mod = h_bct + self.proj(m)

        if torch.is_grad_enabled():
            h4 = ckpt_utils.checkpoint(dec_block4, h_mod, use_reentrant=False)
        else:
            h4 = dec_block4(h_mod)
        return dec_conv2(dec_snake1(h4))


def _stage_frozen_assets(pinned: dict) -> tuple[dict, Path, Path, Path]:
    """Locate SC203_ASSETS.json and symlink text/vae directories plus return sonicmaster weights path."""
    asset_manifests = list(Path("/kaggle/input").rglob("SC203_ASSETS.json"))
    assert len(asset_manifests) == 1, f"Expected SC203_ASSETS.json, found {asset_manifests}"
    assets_root = asset_manifests[0].parent
    assets_meta = json.loads(asset_manifests[0].read_text(encoding="utf-8"))
    assert assets_meta["models"]["sonicmaster"]["revision"] == pinned["sonicmaster_weights_revision"]
    assert assets_meta["models"]["text"]["revision"] == pinned["text_encoder_revision"]
    assert assets_meta["models"]["vae"]["revision"] == pinned["vae_revision"]

    staged_assets = Path("/kaggle/temp/frozen_assets")
    text_dir = staged_assets / "text"
    vae_dir = staged_assets / "vae"
    text_dir.mkdir(parents=True, exist_ok=True)
    vae_dir.mkdir(parents=True, exist_ok=True)
    weights_path = None
    for entry in assets_meta["files"]:
        src = assets_root / entry["file"]
        assert src.is_file(), f"Missing asset file: {src}"
        if entry["role"] == "text":
            dst = text_dir / entry["path"]
            if not dst.exists():
                dst.symlink_to(src)
        elif entry["role"] == "vae" and entry["path"].startswith("vae/"):
            dst = vae_dir / Path(entry["path"]).name
            if not dst.exists():
                dst.symlink_to(src)
        elif entry["role"] == "sonicmaster" and entry["path"] == "model.safetensors":
            weights_path = src
    assert weights_path is not None
    return assets_meta, text_dir, vae_dir, weights_path


def _modspec_log_loss(y_bct: torch.Tensor, c_bct: torch.Tensor, win_sec: float = 0.5, eps_log: float = 1e-5) -> torch.Tensor:
    ym = 0.5 * (y_bct[:, 0] + y_bct[:, 1]).float()
    cm = 0.5 * (c_bct[:, 0] + c_bct[:, 1]).float()
    n_fft_m, hop_m = 256, 64
    win_m = torch.hann_window(n_fft_m, periodic=True, device=ym.device, dtype=torch.float32)
    zy = torch.stft(ym, n_fft_m, hop_m, window=win_m, center=True, return_complex=True)
    zc = torch.stft(cm, n_fft_m, hop_m, window=win_m, center=True, return_complex=True)
    ey = torch.sqrt(zy.real**2 + zy.imag**2 + 1e-12).mean(dim=1)
    ec = torch.sqrt(zc.real**2 + zc.imag**2 + 1e-12).mean(dim=1)
    w_len = max(16, int(round(win_sec * SR / hop_m)))
    w_hop = max(8, w_len // 2)
    ey_u = ey.unfold(-1, w_len, w_hop)
    ec_u = ec.unfold(-1, w_len, w_hop)
    hw = torch.hann_window(w_len, periodic=True, device=ym.device, dtype=torch.float32).view(1, 1, -1)
    sy = torch.fft.rfft((ey_u - ey_u.mean(dim=-1, keepdim=True)) * hw, dim=-1)
    sc = torch.fft.rfft((ec_u - ec_u.mean(dim=-1, keepdim=True)) * hw, dim=-1)
    my = torch.log(torch.sqrt(sy.real**2 + sy.imag**2 + 1e-8) + eps_log)
    mc = torch.log(torch.sqrt(sc.real**2 + sc.imag**2 + 1e-8) + eps_log)
    return F.l1_loss(my, mc)


def run_step0_3_profile(
    vae: nn.Module,
    x0: torch.Tensor,
    c0: torch.Tensor,
    z_s: torch.Tensor,
    out_dir: Path,
    t_start: float,
) -> tuple[list[dict], dict, dict]:
    """Profile T4 training microbatches, ModSpec AMP stability, and fp32 30s inference."""
    device = x0.device
    l_crop = 108 * HOP  # 221184
    print(
        f"[{time.monotonic() - t_start:.1f}s] [0.3 vram] profiling microbatches "
        f"(alloc={torch.cuda.memory_allocated(device) / (1024**2):.1f} MiB)",
        flush=True,
    )
    proto = Scale0bPrototype().to(device)
    opt = torch.optim.AdamW(proto.parameters(), lr=1e-4)
    scaler = torch.amp.GradScaler("cuda")
    vram_profile: list[dict] = []
    for mb in (1, 2, 4, 8):
        xb = cb = zxb = zsb = hb = s0b = yb = loss = w = zy = zc = my = mc = None
        try:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats(device)
            xb = x0[..., :l_crop].repeat(mb, 1, 1)
            cb = c0[..., :l_crop].repeat(mb, 1, 1)
            t0_s = time.perf_counter()
            with torch.no_grad():
                zxb = vae.encode(xb).latent_dist.mode()
                zsb = z_s[..., :108].repeat(mb, 1, 1)
                hb = vae.decoder.conv1(zsb)
                for bi in range(4):
                    hb = vae.decoder.block[bi](hb)
                s0b = vae.decoder.conv2(vae.decoder.snake1(vae.decoder.block[4](hb)))
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                yb = proto.forward_tail(
                    xb, s0b, hb, zxb, zsb, vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2
                )
            loss = torch.zeros((), device=device, dtype=torch.float32)
            for n_fft in (512, 1024, 2048):
                w = torch.hann_window(n_fft, periodic=True, device=device)
                zy = torch.stft(yb.float().reshape(-1, l_crop), n_fft, n_fft // 4, window=w, return_complex=True)
                zc = torch.stft(cb.float().reshape(-1, l_crop), n_fft, n_fft // 4, window=w, return_complex=True)
                my = torch.sqrt(zy.real**2 + zy.imag**2 + 1e-8)
                mc = torch.sqrt(zc.real**2 + zc.imag**2 + 1e-8)
                loss = loss + F.l1_loss(torch.log(my + 1e-5), torch.log(mc + 1e-5))
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            torch.cuda.synchronize()
            dt = time.perf_counter() - t0_s
            vram_profile.append(
                {
                    "microbatch": mb,
                    "status": "OK",
                    "sec_per_step": round(dt, 4),
                    "peak_alloc_mib": round(torch.cuda.max_memory_allocated(device) / (1024**2), 1),
                    "peak_reserved_mib": round(torch.cuda.max_memory_reserved(device) / (1024**2), 1),
                }
            )
        except RuntimeError as exc:
            if "out of memory" in str(exc).lower():
                vram_profile.append({"microbatch": mb, "status": "OOM", "error": str(exc)[:160]})
                break
            raise
        finally:
            opt.zero_grad(set_to_none=True)
            del xb, cb, zxb, zsb, hb, s0b, yb, loss, w, zy, zc, my, mc
            gc.collect()
            torch.cuda.empty_cache()

    print(f"[{time.monotonic() - t_start:.1f}s] [0.3 modspec] running", flush=True)
    modspec_checks: dict = {}
    t_am = torch.arange(l_crop, device=device, dtype=torch.float32) / SR
    am_tone = (
        0.1 * (1.0 + 0.5 * torch.sin(2 * np.pi * 8.0 * t_am)) * torch.sin(2 * np.pi * 440.0 * t_am)
    ).view(1, 1, -1).repeat(1, 2, 1)
    for m_name, sig_in, sig_tgt in [
        ("silence_self", torch.zeros(1, 2, l_crop, device=device), torch.zeros(1, 2, l_crop, device=device)),
        ("near_silence_self", 1e-6 * torch.ones(1, 2, l_crop, device=device), 1e-6 * torch.ones(1, 2, l_crop, device=device)),
        ("am_tone_8hz_vs_unmod", am_tone, 0.1 * torch.sin(2 * np.pi * 440.0 * t_am).view(1, 1, -1).repeat(1, 2, 1)),
    ]:
        p_sig = sig_in.clone().detach().requires_grad_(True)
        with torch.amp.autocast("cuda", dtype=torch.float16):
            lv = _modspec_log_loss(p_sig, sig_tgt, win_sec=0.5) + _modspec_log_loss(p_sig, sig_tgt, win_sec=2.0)
        lv.backward()
        g = p_sig.grad
        modspec_checks[m_name] = {
            "loss": float(lv.item()),
            "loss_finite": bool(torch.isfinite(lv).item()),
            "grad_finite": bool(torch.isfinite(g).all().item()),
            "grad_max_abs": float(g.abs().max().item()),
        }
        del p_sig, lv, g, sig_in, sig_tgt

    save_json(
        out_dir / "step0_3_profile.json",
        {"step0_3_modspec_amp_checks": modspec_checks, "step0_3_vram_profile": {"train_crop_221184": vram_profile}},
    )

    del opt, scaler, am_tone, t_am
    proto.eval().requires_grad_(False)
    gc.collect()
    torch.cuda.empty_cache()
    alloc_gib = torch.cuda.memory_allocated(device) / (1024**3)
    print(f"[{time.monotonic() - t_start:.1f}s] [0.3 infer_30s] fp32 pre_alloc={alloc_gib:.2f} GiB", flush=True)
    assert alloc_gib < 2.0, f"Expected < 2 GiB before 30s infer, got {alloc_gib:.2f} GiB"
    torch.cuda.reset_peak_memory_stats(device)
    t0_inf = time.perf_counter()
    with torch.no_grad():
        zxi = vae.encode(x0).latent_dist.mode()
        hi = vae.decoder.conv1(z_s)
        for bi in range(4):
            hi = vae.decoder.block[bi](hi)
        s0i = vae.decoder.conv2(vae.decoder.snake1(vae.decoder.block[4](hi)))
        yi = proto.forward_tail(x0, s0i, hi, zxi, z_s, vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2)
    torch.cuda.synchronize()
    inf_dt = time.perf_counter() - t0_inf
    inf_profile = {
        "dtype": "float32",
        "sec_per_30s_decode_with_skip": round(inf_dt, 4),
        "out_shape": list(yi.shape),
        "peak_alloc_mib": round(torch.cuda.max_memory_allocated(device) / (1024**2), 1),
        "peak_reserved_mib": round(torch.cuda.max_memory_reserved(device) / (1024**2), 1),
        "proto_params": int(sum(p.numel() for p in proto.parameters())),
    }
    save_json(
        out_dir / "step0_3_profile.json",
        {
            "step0_3_modspec_amp_checks": modspec_checks,
            "step0_3_vram_profile": {"train_crop_221184": vram_profile, "infer_30s": inf_profile},
        },
    )
    return vram_profile, modspec_checks, inf_profile


def run_probe(bundle_dir: Path, out_dir: Path) -> None:
    t_start = time.monotonic()
    assert torch.cuda.is_available(), "CUDA GPU is required for Step 0 probe"
    out_dir.mkdir(parents=True, exist_ok=True)
    lock = json.loads((bundle_dir / "run_lock.json").read_text(encoding="utf-8"))
    pinned = lock["pinned_assets"]
    print(f"[{time.monotonic() - t_start:.1f}s] [load] GPU={torch.cuda.get_device_name(0)}", flush=True)

    sm_repo = bundle_dir / "SonicMaster"
    assert (sm_repo / "model.py").is_file(), f"Missing bundled SonicMaster/model.py in {sm_repo}"

    from diffusers import AutoencoderOobleck
    from safetensors.torch import load_file

    sys.path.insert(0, str(sm_repo))
    from model import TangoFlux

    assets_meta, text_dir, vae_dir, weights_path = _stage_frozen_assets(pinned)
    staged_assets = Path("/kaggle/temp/frozen_assets")

    cfg = yaml.safe_load((sm_repo / "configs/tangoflux_config.yaml").read_text(encoding="utf-8"))
    model = TangoFlux(cfg["model"], text_encoder_dir=str(text_dir))
    local_weights = staged_assets / "model.safetensors"
    print(f"[{time.monotonic() - t_start:.1f}s] [load] copying model.safetensors to local temp", flush=True)
    if not local_weights.exists():
        shutil.copyfile(weights_path, local_weights)
    print(f"[{time.monotonic() - t_start:.1f}s] [load] loading state dict from local temp", flush=True)
    weights_sha256 = sha256(local_weights)
    state = load_file(str(local_weights))
    res = model.load_state_dict(state, strict=False)
    assert set(res.missing_keys) <= {"text_encoder.encoder.embed_tokens.weight"} and not res.unexpected_keys
    assert model.text_encoder.shared.weight.data_ptr() == model.text_encoder.encoder.embed_tokens.weight.data_ptr()
    del state
    local_weights.unlink(missing_ok=True)
    print(f"[{time.monotonic() - t_start:.1f}s] [load] TangoFlux weights loaded", flush=True)

    device = torch.device("cuda")
    model = model.to(device).eval().requires_grad_(False)
    vae = AutoencoderOobleck.from_pretrained(str(vae_dir), local_files_only=True).to(device).eval().requires_grad_(False)
    print(f"[{time.monotonic() - t_start:.1f}s] [0.1 parity] models loaded", flush=True)

    env_info = {
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "torch": torch.__version__,
        "packages": {p: importlib.metadata.version(p) for p in ("diffusers", "transformers", "accelerate", "safetensors", "librosa", "scikit-image", "soundfile")},
        "sonicmaster_commit": pinned["sonicmaster_commit"],
        "sonicmaster_weights_sha256": weights_sha256,
        "vae_revision": assets_meta["models"]["vae"]["revision"],
    }

    # --- 0.1 Single-Clip Parity + 2 Cross-Source Clips ---
    def run_deterministic(tf32: bool):
        torch.backends.cuda.matmul.allow_tf32 = tf32
        torch.backends.cudnn.allow_tf32 = tf32
        torch.backends.cudnn.deterministic = not tf32

    parity_results = {}
    clip_tensors = {}
    for clip in lock["probe_clips"]:
        sid = clip["sample_id"]
        x = read_stereo(bundle_dir / f"audio/{sid}_input.wav", 1323000).to(device)
        c = read_stereo(bundle_dir / f"audio/{sid}_clean.wav", 1323000).to(device)
        a0_arch_pcm, a0_sr = sf.read(str(bundle_dir / f"audio/{sid}_A0.wav"), always_2d=True, dtype="int16")
        assert a0_sr == SR and a0_arch_pcm.shape == (1320960, 2)
        clip_tensors[sid] = {"x": x, "c": c, "a0_arch_pcm": a0_arch_pcm}

    # Primary parity clip: 1144328_deg1
    p_clip = lock["probe_clips"][0]
    p_sid = p_clip["sample_id"]
    x0 = clip_tensors[p_sid]["x"]
    a0_arch_pcm = clip_tensors[p_sid]["a0_arch_pcm"]
    a0_arch_f = pcm16_to_float(a0_arch_pcm)

    run_deterministic(tf32=False)
    with torch.no_grad():
        z_x = vae.encode(x0).latent_dist.mode()
        z_s = model.inference_flow(
            z_x.transpose(1, 2),
            p_clip["prompt"],
            audiocond_latents=None,
            num_inference_steps=10,
            guidance_scale=1.0,
            duration=30,
            seed=0,
            disable_progress=True,
            solver="Euler",
        ).transpose(2, 1)
        assert z_x.shape == (1, 64, 645) and z_s.shape == (1, 64, 645)
        assert torch.isfinite(z_x).all() and torch.isfinite(z_s).all()

        s0_orig = vae.decode(z_s).sample
        assert s0_orig.shape == (1, 2, 1320960)

        # Path 2: Split Tail at Scale 0b (before decoder.block[4]) with Zero-Init Conv1d(24, 128, 1)
        h = vae.decoder.conv1(z_s)
        for bi in range(4):
            h = vae.decoder.block[bi](h)
        assert h.shape == (1, 128, 660480)
        proj = nn.Conv1d(24, 128, kernel_size=1, bias=False).to(device)
        nn.init.zeros_(proj.weight)
        dummy_m = torch.randn(1, 24, 660480, device=device, dtype=torch.float32)
        y_zero = vae.decoder.conv2(vae.decoder.snake1(vae.decoder.block[4](h + proj(dummy_m))))
        zero_init_max_diff = float((y_zero - s0_orig).abs().max().item())

        # fp16 cache decode error on exact same z_s
        s0_fp16_cache = vae.decode(z_s.half().float()).sample
        fp16_diff = (s0_fp16_cache - s0_orig).float()
        fp16_max_abs = float(fp16_diff.abs().max().item())
        fp16_rms = float(fp16_diff.square().mean().sqrt().item())
        s0_rms = float(s0_orig.square().mean().sqrt().item())
        fp16_snr_db = float(20.0 * np.log10(max(s0_rms, 1e-12) / max(fp16_rms, 1e-12)))

    # Compare vs archived A0 PCM_16 under TF32=False and TF32=True
    pcm_no_tf32 = quantize_pcm16(s0_orig)
    run_deterministic(tf32=True)
    with torch.no_grad():
        z_x_tf32 = vae.encode(x0).latent_dist.mode()
        z_s_tf32 = model.inference_flow(
            z_x_tf32.transpose(1, 2),
            p_clip["prompt"],
            audiocond_latents=None,
            num_inference_steps=10,
            guidance_scale=1.0,
            duration=30,
            seed=0,
            disable_progress=True,
            solver="Euler",
        ).transpose(2, 1)
        s0_tf32 = vae.decode(z_s_tf32).sample
    pcm_tf32 = quantize_pcm16(s0_tf32)
    run_deterministic(tf32=False)

    def cmp_pcm(pcm: np.ndarray) -> dict[str, float | int]:
        f = pcm16_to_float(pcm)
        diff_f = f - a0_arch_f
        lsb_diff = np.abs(pcm.astype(np.int32) - a0_arch_pcm.astype(np.int32))
        return {
            "max_abs_float_diff": float(np.max(np.abs(diff_f))),
            "rms_float_diff": float(np.sqrt(np.mean(diff_f * diff_f))),
            "max_int16_lsb_diff": int(np.max(lsb_diff)),
            "exact_int16_match_rate": float(np.mean(lsb_diff == 0)),
        }

    step0_1_report = {
        "primary_clip": p_sid,
        "z_x_shape": list(z_x.shape),
        "z_s_shape": list(z_s.shape),
        "s0_shape": list(s0_orig.shape),
        "h_scale0b_shape": list(h.shape),
        "zero_init_scale0b_max_abs_diff_fp32_det": zero_init_max_diff,
        "fp16_latent_cache_error": {
            "max_abs_diff": fp16_max_abs,
            "rms_diff": fp16_rms,
            "snr_db": fp16_snr_db,
        },
        "vs_archived_A0_no_tf32": cmp_pcm(pcm_no_tf32),
        "vs_archived_A0_tf32": cmp_pcm(pcm_tf32),
    }

    # --- 0.2 Exact Hook Table (L = 1,323,000 -> 645 frames -> 1,320,960) ---
    print(f"[{time.monotonic() - t_start:.1f}s] [0.2 hooks] running", flush=True)
    hook_records: list[dict] = []
    handles = []

    def make_hook(name: str):
        def _fn(_mod, _inp, out):
            t = out[0] if isinstance(out, tuple) else out
            hook_records.append({"module": name, "dtype": str(t.dtype), "shape": list(t.shape)})

        return _fn

    for name, mod in [
        ("encoder.conv1", vae.encoder.conv1),
        ("encoder.block[0]", vae.encoder.block[0]),
        ("encoder.block[1]", vae.encoder.block[1]),
        ("encoder.block[2]", vae.encoder.block[2]),
        ("encoder.block[3]", vae.encoder.block[3]),
        ("encoder.block[4]", vae.encoder.block[4]),
        ("encoder.conv2", vae.encoder.conv2),
        ("decoder.conv1", vae.decoder.conv1),
        ("decoder.block[0]", vae.decoder.block[0]),
        ("decoder.block[1]", vae.decoder.block[1]),
        ("decoder.block[2]", vae.decoder.block[2]),
        ("decoder.block[3]", vae.decoder.block[3]),
        ("decoder.block[4]", vae.decoder.block[4]),
        ("decoder.snake1", vae.decoder.snake1),
        ("decoder.conv2", vae.decoder.conv2),
    ]:
        handles.append(mod.register_forward_hook(make_hook(name)))
    with torch.no_grad():
        zx_hook = vae.encode(x0).latent_dist.mode()
        _ = vae.decode(zx_hook).sample
    for hnd in handles:
        hnd.remove()

    # --- 0.2 Method 1: Burst & Impulse Delay Probe ---
    print(f"[{time.monotonic() - t_start:.1f}s] [0.2 bursts] running 12 probes", flush=True)
    gen = torch.Generator(device=device).manual_seed(12345)
    bg = 1e-4 * torch.randn(1, 2, 1323000, generator=gen, device=device, dtype=torch.float32)

    def extract_hook_tensors(inp: torch.Tensor) -> dict[str, torch.Tensor]:
        feats: dict[str, torch.Tensor] = {}
        hs = []

        def _cap(k: str):
            def _f(_m, _i, out):
                feats[k] = (out[0] if isinstance(out, tuple) else out).detach().cpu()

            return _f

        for k, m in [
            ("enc.conv1", vae.encoder.conv1),
            ("enc.block[0]", vae.encoder.block[0]),
            ("dec.block[3]", vae.decoder.block[3]),
            ("dec.block[4]", vae.decoder.block[4]),
            ("dec.conv2", vae.decoder.conv2),
        ]:
            hs.append(m.register_forward_hook(_cap(k)))
        with torch.no_grad():
            z = vae.encode(inp).latent_dist.mode()
            _ = vae.decode(z).sample
        for hnd in hs:
            hnd.remove()
        return feats

    bg_feats = extract_hook_tensors(bg)

    def make_burst(kind: str, length: int = 128) -> torch.Tensor:
        if kind == "impulse":
            w = torch.zeros(1, 2, 1, device=device)
            w[..., 0] = 0.25
            return w
        g2 = torch.Generator(device=device).manual_seed(999)
        noise = torch.randn(1, 2, length, generator=g2, device=device)
        if kind == "hf":
            spec = torch.fft.rfft(noise, dim=-1)
            freqs = torch.fft.rfftfreq(length, d=1.0 / SR, device=device)
            spec = spec * ((freqs >= 10000.0) & (freqs <= 18000.0)).float()
            noise = torch.fft.irfft(spec, n=length, dim=-1)
        win_h = torch.hann_window(length, periodic=False, device=device).view(1, 1, -1)
        sig = noise * win_h
        return 0.20 * sig / (sig.abs().max() + 1e-8)

    stride_map = {"enc.conv1": 1, "enc.block[0]": 2, "dec.block[3]": 2, "dec.block[4]": 1, "dec.conv2": 1}
    burst_probe_specs = [
        ("wideband_center_off0", "wb", 320 * HOP + 0),
        ("wideband_center_off1", "wb", 320 * HOP + 1),
        ("wideband_center_off2", "wb", 320 * HOP + 2),
        ("wideband_center_off4", "wb", 320 * HOP + 4),
        ("wideband_center_off512", "wb", 320 * HOP + 512),
        ("wideband_center_off1024", "wb", 320 * HOP + 1024),
        ("wideband_center_off2047", "wb", 320 * HOP + 2047),
        ("hf_center_off0", "hf", 320 * HOP),
        ("impulse_center_off0", "impulse", 320 * HOP),
        ("impulse_center_off1", "impulse", 320 * HOP + 1),
        ("wideband_left_edge", "wb", 16 * HOP),
        ("wideband_right_edge", "wb", 620 * HOP),
    ]
    burst_results = []
    for label, kind, t_pos in burst_probe_specs:
        burst = make_burst(kind)
        inp = bg.clone()
        b_len = burst.shape[-1]
        inp[:, :, t_pos : t_pos + b_len] += burst
        center_in = t_pos + (b_len - 1) / 2.0
        cur_feats = extract_hook_tensors(inp)
        row = {"probe": label, "input_center_sample": center_in}
        for k, st in stride_map.items():
            diff = (cur_feats[k] - bg_feats[k]).squeeze(0).square().sum(dim=0).numpy()
            idx_max = int(np.argmax(diff))
            total = float(np.sum(diff)) + 1e-12
            lo_i = max(0, idx_max - 64)
            hi_i = min(len(diff), idx_max + 65)
            local = diff[lo_i:hi_i]
            coords = np.arange(lo_i, hi_i) * float(st)
            centroid = float(np.sum(local * coords) / (np.sum(local) + 1e-12))
            row[k] = {
                "peak_lag_samples": float(idx_max * st - center_in),
                "centroid_lag_samples": float(centroid - center_in),
                "peak_energy": float(diff[idx_max]),
                "total_energy": total,
            }
        burst_results.append(row)
        print(f"[{time.monotonic() - t_start:.1f}s] [0.2 bursts] {len(burst_results)}/{len(burst_probe_specs)} {label}", flush=True)

    # --- 0.2 Method 2: Real-Music Cross-Correlation (3 clips) ---
    print(f"[{time.monotonic() - t_start:.1f}s] [0.2 xcorr] running 3 clips", flush=True)
    # Sign verification on synthetic +5 sample delay
    sig_test = clip_tensors[p_sid]["x"][0, 0, :1320960].cpu().numpy()
    sig_delayed = np.concatenate([np.zeros(5, dtype=np.float32), sig_test[:-5]])
    sign_check = fft_xcorr_lag(sig_test, sig_delayed, max_lag=2048)
    assert sign_check["lag"] == 5, f"Cross-corr sign check failed: {sign_check}"

    music_xcorr = {}
    clean_vae_roundtrip = {}
    for clip in lock["probe_clips"]:
        sid = clip["sample_id"]
        x = clip_tensors[sid]["x"]
        c = clip_tensors[sid]["c"]
        with torch.no_grad():
            z_x_c = vae.encode(x).latent_dist.mode()
            x_vae = vae.decode(z_x_c).sample
            z_c_c = vae.encode(c).latent_dist.mode()
            c_vae = vae.decode(z_c_c).sample
            z_s_c = model.inference_flow(
                z_x_c.transpose(1, 2),
                clip["prompt"],
                audiocond_latents=None,
                num_inference_steps=10,
                guidance_scale=1.0,
                duration=30,
                seed=0,
                disable_progress=True,
                solver="Euler",
            ).transpose(2, 1)
            s_c = vae.decode(z_s_c).sample

        x_np = x[0, :, :1320960].cpu().numpy()
        xv_np = x_vae[0].cpu().numpy()
        per_ch = {}
        for ch_i, ch_name in enumerate(("L", "R")):
            per_ch[ch_name] = {
                "fullband": fft_xcorr_lag(x_np[ch_i], xv_np[ch_i]),
                "low_0_1k": fft_xcorr_lag(bandpass_np(x_np[ch_i], 0, 1000), bandpass_np(xv_np[ch_i], 0, 1000)),
                "mid_1_6k": fft_xcorr_lag(bandpass_np(x_np[ch_i], 1000, 6000), bandpass_np(xv_np[ch_i], 1000, 6000)),
                "high_6_22k": fft_xcorr_lag(bandpass_np(x_np[ch_i], 6000, 22050), bandpass_np(xv_np[ch_i], 6000, 22050)),
            }
        # 5 windows on L channel
        win_bounds = [(0, 220500), (220500, 529200), (529200, 793800), (793800, 1058400), (1058400, 1320960)]
        win_lags = [fft_xcorr_lag(x_np[0, a:b], xv_np[0, a:b]) for a, b in win_bounds]
        music_xcorr[sid] = {"per_channel": per_ch, "windows_L": win_lags}

        clean_vae_roundtrip[sid] = {
            "c_vae_vs_c": eval_ssim_kl(c[..., :1320960], c_vae),
            "x_vae_vs_x": eval_ssim_kl(x[..., :1320960], x_vae),
            "x_vae_vs_c": eval_ssim_kl(c[..., :1320960], x_vae),
            "s0_vs_c": eval_ssim_kl(c[..., :1320960], s_c),
        }
        print(f"[{time.monotonic() - t_start:.1f}s] [0.2 xcorr] done {sid}", flush=True)

    # Free TangoFlux before crop/VRAM profiling so T4 VRAM reflects cached-z_s Path A training
    del model
    gc.collect()
    torch.cuda.empty_cache()

    # --- 0.2 Method 3: Crop vs Full-30s Context & 6-Band STFT Even/Odd Roundtrip ---
    print(f"[{time.monotonic() - t_start:.1f}s] [0.2 stft6+ctx] running", flush=True)
    masks_6 = build_6band_masks(device=device)
    # 6-Band STFT Even/Odd pre-train checks on x0[..., :1320960]
    x_inter = x0[..., :1320960]
    packed_x = stft_6band_pack_even_odd(x_inter, masks_6)
    recon_x = unpack_6band_even_odd(packed_x)
    music_rel_err = float((recon_x - x_inter).square().sum().sqrt() / (x_inter.square().sum().sqrt() + 1e-12))

    # Impulses at even/odd, tones 8/14/18 kHz, silence on 221,184 samples
    l_crop = 108 * HOP  # 221184
    syn_checks = {}
    t_grid = torch.arange(l_crop, device=device, dtype=torch.float32) / SR
    for name, sig in [
        ("impulse_even", F.one_hot(torch.tensor([10000, 10000], device=device), num_classes=l_crop).unsqueeze(0).float()),
        ("impulse_odd", F.one_hot(torch.tensor([10001, 10001], device=device), num_classes=l_crop).unsqueeze(0).float()),
        ("edge_0_1", F.one_hot(torch.tensor([0, 1], device=device), num_classes=l_crop).unsqueeze(0).float()),
        ("tone_8k", torch.stack([torch.sin(2 * np.pi * 8000 * t_grid), torch.cos(2 * np.pi * 8000 * t_grid)]).unsqueeze(0)),
        ("tone_14k", torch.stack([torch.sin(2 * np.pi * 14000 * t_grid), torch.cos(2 * np.pi * 14000 * t_grid)]).unsqueeze(0)),
        ("tone_18k", torch.stack([torch.sin(2 * np.pi * 18000 * t_grid), torch.cos(2 * np.pi * 18000 * t_grid)]).unsqueeze(0)),
        ("silence", torch.zeros(1, 2, l_crop, device=device)),
    ]:
        rec = unpack_6band_even_odd(stft_6band_pack_even_odd(sig, masks_6))
        abs_e = float((rec - sig).abs().max().item())
        rel_e = float((rec - sig).square().sum().sqrt() / (sig.square().sum().sqrt() + 1e-12))
        syn_checks[name] = {"max_abs_err": abs_e, "rel_rms_err": rel_e}

    # Crop vs Full-30s context sweep (center k=200..308 hops)
    k_start = 200
    k_end = k_start + 108
    full_feats = extract_hook_tensors(x0)
    full_h_enc = full_feats["enc.block[0]"][..., k_start * 1024 : k_end * 1024].to(device)
    full_h_dec = full_feats["dec.block[3]"][..., k_start * 1024 : k_end * 1024].to(device)
    full_s0 = full_feats["dec.conv2"][..., k_start * HOP : k_end * HOP].to(device)
    full_band24 = packed_x[..., k_start * 1024 : k_end * 1024]

    ctx_sweep = []
    for ctx_hops in (0, 2, 4, 8, 16, 32):
        s_samp = (k_start - ctx_hops) * HOP
        e_samp = (k_end + ctx_hops) * HOP
        x_ctx = x0[..., s_samp:e_samp]
        cf = extract_hook_tensors(x_ctx)
        c_off_h = ctx_hops * 1024
        c_len_h = 108 * 1024
        c_off_w = ctx_hops * HOP
        c_len_w = 108 * HOP

        ch_enc = cf["enc.block[0]"][..., c_off_h : c_off_h + c_len_h].to(device)
        ch_dec = cf["dec.block[3]"][..., c_off_h : c_off_h + c_len_h].to(device)
        ch_s0 = cf["dec.conv2"][..., c_off_w : c_off_w + c_len_w].to(device)
        cb24 = stft_6band_pack_even_odd(x_ctx, masks_6)[..., c_off_h : c_off_h + c_len_h]

        ctx_sweep.append(
            {
                "ctx_hops": ctx_hops,
                "h_enc_max_abs": float((ch_enc - full_h_enc).abs().max().item()),
                "h_enc_rms": float((ch_enc - full_h_enc).square().mean().sqrt().item()),
                "h_dec_max_abs": float((ch_dec - full_h_dec).abs().max().item()),
                "h_dec_rms": float((ch_dec - full_h_dec).square().mean().sqrt().item()),
                "s0_max_abs": float((ch_s0 - full_s0).abs().max().item()),
                "s0_rms": float((ch_s0 - full_s0).square().mean().sqrt().item()),
                "band24_max_abs": float((cb24 - full_band24).abs().max().item()),
                "band24_rms": float((cb24 - full_band24).square().mean().sqrt().item()),
            }
        )

    # --- 0.3 Initial T4 VRAM & Timing Profile ---
    c0 = clip_tensors[p_sid]["c"]
    del (
        clip_tensors,
        s0_orig,
        s0_fp16_cache,
        s0_tf32,
        z_x,
        z_x_tf32,
        z_s_tf32,
        h,
        y_zero,
        dummy_m,
        proj,
        zx_hook,
        bg,
        bg_feats,
        cur_feats,
        inp,
        burst,
        x,
        c,
        z_x_c,
        z_c_c,
        z_s_c,
        x_vae,
        c_vae,
        s_c,
        x_inter,
        packed_x,
        recon_x,
        masks_6,
        t_grid,
        sig,
        rec,
        full_feats,
        full_h_enc,
        full_h_dec,
        full_s0,
        full_band24,
        x_ctx,
        cf,
        ch_enc,
        ch_dec,
        ch_s0,
        cb24,
    )
    gc.collect()
    torch.cuda.empty_cache()

    save_json(
        out_dir / "step0_probe_partial.json",
        {
            "env": env_info,
            "step0_1_parity": step0_1_report,
            "step0_2_hook_table": hook_records,
            "step0_2_burst_probes": burst_results,
            "step0_2_sign_check": sign_check,
            "step0_2_music_xcorr": music_xcorr,
            "step0_2_clean_vae_preview": clean_vae_roundtrip,
            "step0_2_stft6_roundtrip": {"music_1320960_rel_rms_err": music_rel_err, "synthetic": syn_checks},
            "step0_2_crop_context_sweep": ctx_sweep,
        },
    )
    vram_profile, modspec_checks, inf_profile = run_step0_3_profile(vae, x0, c0, z_s, out_dir, t_start)

    report = {
        "env": env_info,
        "step0_1_parity": step0_1_report,
        "step0_2_hook_table": hook_records,
        "step0_2_burst_probes": burst_results,
        "step0_2_sign_check": sign_check,
        "step0_2_music_xcorr": music_xcorr,
        "step0_2_stft6_roundtrip": {"music_1320960_rel_rms_err": music_rel_err, "synthetic": syn_checks},
        "step0_2_crop_context_sweep": ctx_sweep,
        "step0_3_clean_vae_preview": clean_vae_roundtrip,
        "step0_3_modspec_amp_checks": modspec_checks,
        "step0_3_vram_profile": {"train_crop_221184": vram_profile, "infer_30s": inf_profile},
    }
    save_json(out_dir / "step0_probe_report.json", report)
    print("STEP0 PROBE COMPLETE ->", out_dir / "step0_probe_report.json", flush=True)


def run_probe_03_only(bundle_dir: Path, out_dir: Path) -> None:
    """Fast VAE-only 0.3 runner (VRAM microbatch profile, ModSpec checks, fp32 30s inference)."""
    t_start = time.monotonic()
    assert torch.cuda.is_available(), "CUDA GPU is required for Step 0.3 probe"
    out_dir.mkdir(parents=True, exist_ok=True)
    lock = json.loads((bundle_dir / "run_lock.json").read_text(encoding="utf-8"))
    print(f"[{time.monotonic() - t_start:.1f}s] [0.3-only] GPU={torch.cuda.get_device_name(0)}", flush=True)

    from diffusers import AutoencoderOobleck

    _, _, vae_dir, _ = _stage_frozen_assets(lock["pinned_assets"])
    device = torch.device("cuda")
    vae = AutoencoderOobleck.from_pretrained(str(vae_dir), local_files_only=True).to(device).eval().requires_grad_(False)
    p_sid = lock["probe_clips"][0]["sample_id"]
    x0 = read_stereo(bundle_dir / f"audio/{p_sid}_input.wav", 1323000).to(device)
    c0 = read_stereo(bundle_dir / f"audio/{p_sid}_clean.wav", 1323000).to(device)
    with torch.no_grad():
        z_s = vae.encode(c0).latent_dist.mode()
    assert z_s.shape == (1, 64, 645), z_s.shape
    run_step0_3_profile(vae, x0, c0, z_s, out_dir, t_start)
    print("STEP0.3 ONLY COMPLETE ->", out_dir / "step0_3_profile.json", flush=True)


if __name__ == "__main__":
    bundle = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/kaggle/temp/path_a_probe")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/kaggle/working")
    run_probe(bundle, out)
