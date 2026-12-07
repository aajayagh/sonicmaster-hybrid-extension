"""Step 1 Pre-Train Smoke Suite for Path A (all 8 gates across Arm 1 & Arm 2 variants)."""
from __future__ import annotations

import copy
import gc
import io
import json
import random
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
import torch.nn.functional as F

from losses import MelKLLoss, ModSpecLoss, PathALoss
from models import (
    HOP,
    SR,
    Scale0bAdapter,
    build_6band_masks,
    stft_6band_pack_even_odd,
    unpack_6band_even_odd,
)


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def read_wav_stereo(path: Path, frames: int = 1323000) -> torch.Tensor:
    wav, sr = sf.read(io.BytesIO(path.read_bytes()), always_2d=True, dtype="float32")
    assert sr == SR and wav.shape[0] >= frames and wav.shape[1] == 2
    return torch.from_numpy(wav[:frames].T.copy()).unsqueeze(0)


@torch.no_grad()
def frozen_vae_prefix(vae: nn.Module, x_bct: torch.Tensor, z_x: torch.Tensor, z_s: torch.Tensor) -> dict[str, torch.Tensor]:
    h_enc0 = vae.encoder.block[0](vae.encoder.conv1(x_bct))
    h = vae.decoder.conv1(z_s)
    for bi in range(4):
        h = vae.decoder.block[bi](h)
    s0 = vae.decoder.conv2(vae.decoder.snake1(vae.decoder.block[4](h)))
    return {"h_enc0": h_enc0, "h": h, "s0": s0, "z_x": z_x, "z_s": z_s}


def check_stft6_roundtrip(x_bct: torch.Tensor) -> dict:
    device = x_bct.device
    masks = build_6band_masks(device=device)
    x_inter = x_bct[..., :1320960]
    rec_music = unpack_6band_even_odd(stft_6band_pack_even_odd(x_inter, masks))
    music_err = float((rec_music - x_inter).square().sum().sqrt() / (x_inter.square().sum().sqrt() + 1e-12))

    l_crop = 108 * HOP
    t_grid = torch.arange(l_crop, device=device, dtype=torch.float32) / SR
    cases = {
        "music": music_err,
    }
    for name, sig in [
        ("impulse_even", F.one_hot(torch.tensor([10000, 10000], device=device), num_classes=l_crop).unsqueeze(0).float()),
        ("impulse_odd", F.one_hot(torch.tensor([10001, 10001], device=device), num_classes=l_crop).unsqueeze(0).float()),
        ("edge_0_1", F.one_hot(torch.tensor([0, 1], device=device), num_classes=l_crop).unsqueeze(0).float()),
        ("tone_8k", torch.stack([torch.sin(2 * np.pi * 8000 * t_grid), torch.cos(2 * np.pi * 8000 * t_grid)]).unsqueeze(0)),
        ("tone_14k", torch.stack([torch.sin(2 * np.pi * 14000 * t_grid), torch.cos(2 * np.pi * 14000 * t_grid)]).unsqueeze(0)),
        ("tone_18k", torch.stack([torch.sin(2 * np.pi * 18000 * t_grid), torch.cos(2 * np.pi * 18000 * t_grid)]).unsqueeze(0)),
    ]:
        rec = unpack_6band_even_odd(stft_6band_pack_even_odd(sig, masks))
        cases[name] = float((rec - sig).square().sum().sqrt() / (sig.square().sum().sqrt() + 1e-12))

    sil = torch.zeros(1, 2, l_crop, device=device)
    sil_abs = float((unpack_6band_even_odd(stft_6band_pack_even_odd(sil, masks)) - sil).abs().max().item())
    assert all(v <= 1e-5 for v in cases.values()) and sil_abs == 0.0
    return {"rel_rms_errors": cases, "silence_max_abs": sil_abs, "pass": True}


def check_modulation_and_shared_parity(device: torch.device) -> dict:
    l_crop = 108 * HOP
    t_half = 108 * 1024
    torch.manual_seed(11)
    xb = torch.randn(1, 2, l_crop, device=device)
    s0b = torch.randn(1, 2, l_crop, device=device)
    hb = torch.randn(1, 128, t_half, device=device)
    zxb = torch.randn(1, 64, 108, device=device)
    zsb = torch.randn(1, 64, 108, device=device)

    perband = Scale0bAdapter("arm2_perband").to(device).eval()
    shared = Scale0bAdapter("arm2_shared").to(device).eval()
    shared.load_state_dict(perband.state_dict())

    with torch.no_grad():
        # g = 0 -> m == 0
        out_g0 = perband.compute_modulation(xb, s0b, hb, zxb, zsb, force_gate_zero=True)
        assert float(out_g0["m"].abs().max().item()) == 0.0

        # alpha = 4.0 on band 2 (1-3 kHz), alpha=1 elsewhere, beta=0, g=1 (q=large)
        a_ovr = torch.zeros(1, 6, max(1, t_half // 256), device=device)
        a_ovr[:, 2, :] = np.log(4.0)
        b_ovr = torch.zeros_like(a_ovr)
        q_ovr = torch.full_like(a_ovr, 40.0)
        m_b2 = perband.compute_modulation(xb, s0b, hb, zxb, zsb, override_abq=(a_ovr, b_ovr, q_ovr))["m"]
        rec_b2 = unpack_6band_even_odd(m_b2)
        rec_x = unpack_6band_even_odd(out_g0["v"])
        # Expected 4x boost on band 2 -> ratio > 1
        ratio_rms = float(rec_b2.square().mean().sqrt() / rec_x.square().mean().sqrt())

        # Exact parity between arm2_perband and arm2_shared under shared (band-constant) weights
        out_p_const = perband.compute_modulation(xb, s0b, hb, zxb, zsb, override_abq=(0.5, -0.1, 0.2))["m"]
        out_s_const = shared.compute_modulation(xb, s0b, hb, zxb, zsb, override_abq=(0.5, -0.1, 0.2))["m"]
        shared_parity_diff = float((out_p_const - out_s_const).abs().max().item())
        assert shared_parity_diff == 0.0

        # Parity when head last layer weights are forced uniform across bands
        with torch.no_grad():
            for blk_w in (perband.head[-1].weight, perband.head[-1].bias):
                pass
            perband.head[-1].weight.zero_()
            perband.head[-1].bias.zero_()
            shared.load_state_dict(perband.state_dict())
            m_p_w = perband.compute_modulation(xb, s0b, hb, zxb, zsb)["m"]
            m_s_w = shared.compute_modulation(xb, s0b, hb, zxb, zsb)["m"]
            w_parity_diff = float((m_p_w - m_s_w).abs().max().item())
            assert w_parity_diff == 0.0

    return {
        "force_gate_zero_max_abs": float(out_g0["m"].abs().max().item()),
        "alpha4_band2_rms_ratio": round(ratio_rms, 4),
        "shared_vs_perband_override_max_diff": shared_parity_diff,
        "shared_vs_perband_uniform_weight_max_diff": w_parity_diff,
        "pass": True,
    }


def check_loss_routing_and_mel_parity(bundle_dir: Path, x0: torch.Tensor, c0: torch.Tensor, device: torch.device) -> dict:
    import librosa

    # 1. Mixed batch routing check (degraded_id_leak == 0.0)
    crit = PathALoss().to(device)
    l_crop = 108 * HOP
    torch.manual_seed(7)
    yb = torch.randn(4, 2, l_crop, device=device, requires_grad=True)
    cb = c0[..., :l_crop].repeat(4, 1, 1)
    is_id = torch.tensor([False, True, False, True], device=device)
    loss_mix, metrics_mix = crit(yb, cb, is_id)
    assert metrics_mix["degraded_id_leak"] == 0.0
    assert metrics_mix["n_deg"] == 2.0 and metrics_mix["n_id"] == 2.0

    # 2. Pure degraded batch has zero identity branch activation
    _, metrics_deg = crit(yb[:2], cb[:2], torch.tensor([False, False], device=device))
    assert "id_loss" not in metrics_deg and metrics_deg["degraded_id_leak"] == 0.0

    # 3. PyTorch MelKLLoss vs librosa scorer on real 30s WAV pair
    mel_kl = MelKLLoss().to(device)
    c_cut = c0[..., :1320960]
    x_cut = x0[..., :1320960]
    kl_torch = float(mel_kl(x_cut, c_cut).item())

    cm = c_cut[0].mean(dim=0).cpu().numpy()
    xm = x_cut[0].mean(dim=0).cpu().numpy()
    m1 = librosa.power_to_db(librosa.feature.melspectrogram(y=cm, sr=SR, n_fft=2048, hop_length=512, n_mels=128), ref=np.max)
    m2 = librosa.power_to_db(librosa.feature.melspectrogram(y=xm, sr=SR, n_fft=2048, hop_length=512, n_mels=128), ref=np.max)
    p = np.mean(m1, axis=1)
    q = np.mean(m2, axis=1)
    p = p / (np.sum(p) + 1e-10)
    q = q / (np.sum(q) + 1e-10)
    kl_librosa = float(np.sum(p * np.log((p + 1e-10) / (q + 1e-10))))
    kl_diff = abs(kl_torch - kl_librosa)
    assert kl_diff < 1e-3, f"MelKLLoss mismatch vs librosa: torch={kl_torch} vs librosa={kl_librosa}"

    # 4. ModSpec AMP stability on silence / near-silence / 8 Hz AM tone
    ms_loss = ModSpecLoss().to(device)
    t_am = torch.arange(l_crop, device=device, dtype=torch.float32) / SR
    am = (0.1 * (1.0 + 0.5 * torch.sin(2 * np.pi * 8.0 * t_am)) * torch.sin(2 * np.pi * 440.0 * t_am)).view(1, 1, -1).repeat(1, 2, 1)
    mod_res = {}
    for name, a_in, a_tg in [
        ("silence", torch.zeros(1, 2, l_crop, device=device), torch.zeros(1, 2, l_crop, device=device)),
        ("near_silence", 1e-6 * torch.ones(1, 2, l_crop, device=device), 1e-6 * torch.ones(1, 2, l_crop, device=device)),
        ("am_8hz", am, 0.1 * torch.sin(2 * np.pi * 440.0 * t_am).view(1, 1, -1).repeat(1, 2, 1)),
    ]:
        pin = a_in.clone().detach().requires_grad_(True)
        with torch.amp.autocast("cuda", dtype=torch.float16):
            lv = ms_loss(pin, a_tg).mean()
        lv.backward()
        mod_res[name] = {
            "loss": float(lv.item()),
            "finite_loss": bool(torch.isfinite(lv).item()),
            "finite_grad": bool(torch.isfinite(pin.grad).all().item()),
        }
        assert mod_res[name]["finite_loss"] and mod_res[name]["finite_grad"]

    return {
        "mixed_batch_leak": metrics_mix["degraded_id_leak"],
        "mel_kl_torch": kl_torch,
        "mel_kl_librosa": kl_librosa,
        "mel_kl_abs_diff": kl_diff,
        "modspec_amp": mod_res,
        "pass": True,
    }


def run_arm_smoke(
    arm_type: str,
    vae: nn.Module,
    x0: torch.Tensor,
    c0: torch.Tensor,
    z_x: torch.Tensor,
    z_s: torch.Tensor,
    device: torch.device,
) -> dict:
    # 1. Zero-init parity on full 30s in deterministic fp32
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.deterministic = True

    adapter = Scale0bAdapter(arm_type).to(device).eval()
    with torch.no_grad():
        pref30 = frozen_vae_prefix(vae, x0, z_x, z_s)
        y_zero = adapter.forward_tail(
            x0,
            pref30["s0"],
            pref30["h"],
            z_x,
            z_s,
            vae.decoder.block[4],
            vae.decoder.snake1,
            vae.decoder.conv2,
            h_enc0=pref30["h_enc0"],
        )
        zero_diff = float((y_zero - pref30["s0"]).abs().max().item())
        assert zero_diff == 0.0, f"{arm_type} zero_init diff={zero_diff}"
    del pref30, y_zero

    torch.backends.cudnn.deterministic = False
    l_crop = 108 * HOP
    # Crop with 16-hop context on each side (start=200 -> 184..324 -> center 200..308)
    k_ctx = 16
    k_st = 200
    x_ctx = x0[..., (k_st - k_ctx) * HOP : (k_st + 108 + k_ctx) * HOP].repeat(2, 1, 1)
    c_center = c0[..., k_st * HOP : (k_st + 108) * HOP].repeat(2, 1, 1)
    zx_ctx = z_x[..., k_st - k_ctx : k_st + 108 + k_ctx].repeat(2, 1, 1)
    zs_ctx = z_s[..., k_st - k_ctx : k_st + 108 + k_ctx].repeat(2, 1, 1)

    with torch.no_grad():
        pref_c = frozen_vae_prefix(vae, x_ctx, zx_ctx, zs_ctx)

    adapter.train()
    opt = torch.optim.AdamW(adapter.parameters(), lr=1e-4, weight_decay=0.0)
    scaler = torch.amp.GradScaler("cuda")
    crit = PathALoss().to(device)
    is_id = torch.tensor([False, True], device=device)

    # 2. 2-step gradient flow check + mb=2 VRAM profile
    grad_steps = []
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(device)
    t0 = time.perf_counter()
    for step_idx in range(2):
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.float16):
            y_full = adapter.forward_tail(
                x_ctx,
                pref_c["s0"],
                pref_c["h"],
                zx_ctx,
                zs_ctx,
                vae.decoder.block[4],
                vae.decoder.snake1,
                vae.decoder.conv2,
                h_enc0=pref_c["h_enc0"],
            )
            y_center = y_full[..., k_ctx * HOP : (k_ctx + 108) * HOP]
        loss, m = crit(y_center, c_center, is_id)
        scaler.scale(loss).backward()
        g_proj = float(adapter.proj.weight.grad.norm().item())
        g_head = float(sum(p.grad.norm().item() for p in adapter.head.parameters() if p.grad is not None))
        g_ctrl = float(sum(p.grad.norm().item() for p in adapter.ctrl.parameters() if p.grad is not None))
        vae_has_grad = any(p.grad is not None for p in vae.parameters())
        assert not vae_has_grad, "Frozen VAE received gradients!"
        assert g_proj > 0.0
        if step_idx == 1:
            assert g_head > 0.0 and g_ctrl > 0.0, f"{arm_type} step 2 missing upstream grad"
        scaler.step(opt)
        scaler.update()
        grad_steps.append({"step": step_idx + 1, "loss": m["total_loss"], "g_proj": g_proj, "g_head": g_head, "g_ctrl": g_ctrl})
    torch.cuda.synchronize()
    sec_per_mb2 = (time.perf_counter() - t0) / 2.0
    peak_train_mib = torch.cuda.max_memory_allocated(device) / (1024**2)

    # 3. Checkpoint save/resume exact parity (for arm2_perband)
    resume_diff = 0.0
    if arm_type == "arm2_perband":
        with tempfile.TemporaryDirectory() as td:
            ckpt_p = Path(td) / "smoke_ckpt.pt"
            rng_state = {"torch": torch.get_rng_state(), "cuda": torch.cuda.get_rng_state(), "py": random.getstate(), "np": np.random.get_state()}
            torch.save({"model": adapter.state_dict(), "opt": opt.state_dict(), "scaler": scaler.state_dict(), "rng": rng_state}, ckpt_p)

            # Reference 1 step
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                yr = adapter.forward_tail(x_ctx, pref_c["s0"], pref_c["h"], zx_ctx, zs_ctx, vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2)[..., k_ctx * HOP : (k_ctx + 108) * HOP]
            lr_val, _ = crit(yr, c_center, is_id)
            scaler.scale(lr_val).backward()
            scaler.step(opt)
            scaler.update()
            ref_loss = float(lr_val.item())

            # Reload and repeat same step
            ckpt = torch.load(ckpt_p, map_location=device, weights_only=False)
            adapter.load_state_dict(ckpt["model"])
            opt.load_state_dict(ckpt["opt"])
            scaler.load_state_dict(ckpt["scaler"])
            torch.set_rng_state(ckpt["rng"]["torch"].cpu())
            torch.cuda.set_rng_state(ckpt["rng"]["cuda"].cpu())
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                yn = adapter.forward_tail(x_ctx, pref_c["s0"], pref_c["h"], zx_ctx, zs_ctx, vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2)[..., k_ctx * HOP : (k_ctx + 108) * HOP]
            ln_val, _ = crit(yn, c_center, is_id)
            resume_diff = abs(float(ln_val.item()) - ref_loss)
            assert resume_diff == 0.0, f"Resume mismatch: {resume_diff}"

    # 4. Mini-overfit 10 more steps on identity batch (arm2_perband only)
    overfit_info = None
    if arm_type == "arm2_perband":
        losses_ov = []
        id_only = torch.tensor([True, True], device=device)
        c_only_x = c0[..., (k_st - k_ctx) * HOP : (k_st + 108 + k_ctx) * HOP].repeat(2, 1, 1)
        with torch.no_grad():
            zc_ctx = vae.encode(c_only_x).latent_dist.mode()
            pref_id = frozen_vae_prefix(vae, c_only_x, zc_ctx, zc_ctx)
        for _ in range(10):
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                yo, aux = adapter.forward_tail(
                    c_only_x, pref_id["s0"], pref_id["h"], zc_ctx, zc_ctx,
                    vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2, return_aux=True,
                )
                yo_c = yo[..., k_ctx * HOP : (k_ctx + 108) * HOP]
            lv, _ = crit(yo_c, c_center, id_only)
            scaler.scale(lv).backward()
            scaler.step(opt)
            scaler.update()
            losses_ov.append(float(lv.item()))
        assert losses_ov[-1] < losses_ov[0], f"Mini-overfit failed to decrease loss: {losses_ov}"
        overfit_info = {"loss_start": losses_ov[0], "loss_end": losses_ov[-1], "proj_norm": float(adapter.proj.weight.norm().item())}
        del pref_id, c_only_x, zc_ctx

    # 5. Full 30s fp32 inference profile
    adapter.eval().requires_grad_(False)
    del opt, scaler, pref_c, x_ctx, c_center, zx_ctx, zs_ctx
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(device)
    t_inf0 = time.perf_counter()
    with torch.no_grad():
        pref30 = frozen_vae_prefix(vae, x0, z_x, z_s)
        y30 = adapter.forward_tail(
            x0, pref30["s0"], pref30["h"], z_x, z_s, vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2, h_enc0=pref30["h_enc0"]
        )
    torch.cuda.synchronize()
    inf_dt = time.perf_counter() - t_inf0
    assert y30.shape == (1, 2, 1320960) and torch.isfinite(y30).all()

    return {
        "arm_type": arm_type,
        "params": int(sum(p.numel() for p in adapter.parameters())),
        "zero_init_fp32_det_max_abs_diff": zero_diff,
        "grad_steps_2": grad_steps,
        "mb2_ctx16_sec_per_step": round(sec_per_mb2, 4),
        "mb2_ctx16_peak_alloc_mib": round(peak_train_mib, 1),
        "ckpt_resume_abs_diff": resume_diff,
        "mini_overfit": overfit_info,
        "infer_30s_sec": round(inf_dt, 4),
        "infer_30s_peak_alloc_mib": round(torch.cuda.max_memory_allocated(device) / (1024**2), 1),
        "pass": True,
    }


def run_step1_smoke(bundle_dir: Path, vae_dir: Path, out_dir: Path) -> dict:
    from diffusers import AutoencoderOobleck

    assert torch.cuda.is_available(), "CUDA GPU required for Step 1 smoke"
    out_dir.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda")

    lock = json.loads((bundle_dir / "run_lock.json").read_text(encoding="utf-8"))
    p_sid = lock["probe_clips"][0]["sample_id"]
    x0 = read_wav_stereo(bundle_dir / f"audio/{p_sid}_input.wav").to(device)
    c0 = read_wav_stereo(bundle_dir / f"audio/{p_sid}_clean.wav").to(device)

    vae = AutoencoderOobleck.from_pretrained(str(vae_dir), local_files_only=True).to(device).eval().requires_grad_(False)
    with torch.no_grad():
        z_x = vae.encode(x0).latent_dist.mode()
        z_s = vae.encode(c0).latent_dist.mode()

    report = {
        "gpu": torch.cuda.get_device_name(0),
        "gate1_stft6_roundtrip": check_stft6_roundtrip(x0),
        "gate2_modulation_and_shared_parity": check_modulation_and_shared_parity(device),
        "gate3_loss_routing_and_mel_parity": check_loss_routing_and_mel_parity(bundle_dir, x0, c0, device),
        "arms": {},
    }
    for arm in ("arm1_plain", "arm2_shared", "arm2_perband"):
        print(f"[smoke] running {arm}...", flush=True)
        report["arms"][arm] = run_arm_smoke(arm, vae, x0, c0, z_x, z_s, device)
        gc.collect()
        torch.cuda.empty_cache()

    save_json(out_dir / "step1_smoke_report.json", report)
    print("STEP 1 SMOKE COMPLETE ->", out_dir / "step1_smoke_report.json", flush=True)
    return report
