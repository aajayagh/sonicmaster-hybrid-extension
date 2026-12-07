"""Zero-training-hour Oracle E1-E5 + B2 GPU inference & alignment/phase diagnostics on Dev 280.

Runs frozen V5-BlindRoute-v3 checkpoint once per 8s chunk for 6 aligned arms:
  - B2_gamma1: remove gamma_band ceiling (gamma=1.0)
  - B2_thr_050_075: Method-D zero-centered deadzone [0.50, 0.75] locked from Pilot Val
  - E1_oracle_xs: oracle counterfactual modulation utility (x vs S)
  - E2_oracle_ps: oracle counterfactual modulation utility (keepP vs S)
  - E3_oracle_indep: independent oracle gates (u_A, u_phi, u_R)
  - E4_oracle_ps_gamma1: E2 oracle utility + gamma=1.0
Plus:
  - E5_no_align: V5-BlindRoute-v3 with unaligned teacher S (skipping cross-correlation alignment)
  - E5 lag & phase-disagreement / near-cancellation diagnostics across all 280 clips.

Strictly evaluates Dev 280 (matched_dev_recheck/manifest.json); never touches Locked Confirm or Official Test.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torch.nn.functional as F

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.branch_r import estimate_lag_samples  # noqa: E402
from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    build_band_map_4,
    compute_mag_targets,
    upsample_gate_to_stft,
)
from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_models import (  # noqa: E402
    compress_stft,
    compute_track_norm,
    istft_ms,
    lr_to_ms,
    ms_to_lr,
    stft_ms,
)
from scripts.extension.v5_core import (  # noqa: E402
    V5BlindRouteNet,
    compute_v5_counterfactual_targets,
    extract_standalone_blind_features,
)

SR = 44100
SHARED_ARMS = (
    "B2_gamma1",
    "B2_thr_050_075",
    "E1_oracle_xs",
    "E2_oracle_ps",
    "E3_oracle_indep",
    "E4_oracle_ps_gamma1",
)
ALL_ARMS = (*SHARED_ARMS, "E5_no_align")


def load_stereo_exact(path: Path, frames: int) -> np.ndarray:
    y, sr = sf.read(str(path), frames=frames, dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError(f"Unexpected SR {sr} in {path}")
    if len(y) != frames:
        raise ValueError(f"Frame mismatch in {path}: got {len(y)}, expected {frames}")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    return y.T.copy()


def apply_deadzone(u_loc: torch.Tensor, lo: float, hi: float) -> torch.Tensor:
    span = max(float(hi) - float(lo), 1e-4)
    return torch.clamp((u_loc - float(lo)) / span, 0.0, 1.0)


@torch.no_grad()
def render_from_tensors(
    mag_p: torch.Tensor,
    mag_s: torch.Tensor,
    u_p: torch.Tensor,
    u_s: torch.Tensor,
    r_ms: torch.Tensor,
    residual_scale: float,
    gm_eff: torch.Tensor,
    gp: torch.Tensor,
    rg: torch.Tensor,
    n_samples: int,
    n_fft: int = 2048,
    hop: int = 512,
) -> tuple[torch.Tensor, torch.Tensor]:
    mag_fused = (1.0 - gm_eff) * mag_p + gm_eff * mag_s
    u_mix = (1.0 - gp) * u_p + gp * u_s
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat = mag_fused * (u_mix / u_norm) + float(residual_scale) * rg * r_ms
    y_hat = ms_to_lr(istft_ms(z_hat, length=n_samples, n_fft=n_fft, hop=hop))
    return y_hat, u_norm


@torch.no_grad()
def run_shared_chunked(
    model: V5BlindRouteNet,
    x_t: torch.Tensor,
    s_t: torch.Tensor,
    c_t: torch.Tensor,
    chunk_sec: float = 8.0,
    overlap_ratio: float = 0.5,
    include_e0: bool = False,
) -> tuple[dict[str, torch.Tensor], dict[str, float]]:
    """Run encoder + blocks + filter once per chunk and render all aligned oracle/B2 arms."""
    x_in, s_in, scale, raw_stats = compute_track_norm(x_t, s_t)
    assert s_in is not None
    c_in = c_t / scale
    n_samples = x_in.shape[-1]
    chunk_len = int(round(chunk_sec * SR))
    hop_len = max(1, int(round(chunk_len * (1.0 - overlap_ratio))))

    arms_to_render = (("E0_orig",) + SHARED_ARMS) if include_e0 else SHARED_ARMS
    bmap4_grid = build_band_map_4(n_freqs=model.n_fft // 2 + 1).to(x_t.device)

    if n_samples <= chunk_len:
        pad_l = 0
        pad_r = 0
        x_pad, s_pad, c_pad = x_in, s_in, c_in
        starts = [0]
        eff_chunk = n_samples
        win = torch.ones((n_samples,), device=x_t.device, dtype=x_t.dtype)
    else:
        pad_l = hop_len
        pad_r = hop_len
        x_pad = F.pad(x_in, (pad_l, pad_r), mode="reflect")
        s_pad = F.pad(s_in, (pad_l, pad_r), mode="reflect")
        c_pad = F.pad(c_in, (pad_l, pad_r), mode="reflect")
        total_pad = x_pad.shape[-1]
        eff_chunk = chunk_len
        win = torch.hann_window(eff_chunk, periodic=True, device=x_t.device, dtype=x_t.dtype)
        starts = list(range(0, max(1, total_pad - eff_chunk + 1), hop_len))
        if starts[-1] + eff_chunk < total_pad:
            starts.append(total_pad - eff_chunk)

    total_len = x_pad.shape[-1]
    acc = {k: torch.zeros_like(x_pad) for k in arms_to_render}
    w_sum = torch.zeros((1, 1, total_len), device=x_t.device, dtype=x_t.dtype)

    dec = model.decoder
    rms_x_raw = torch.exp(raw_stats[:, 0].float())
    gamma_band_orig = 0.90 * torch.sigmoid(model.gamma_band_logits)
    gamma_bins_orig = gamma_band_orig[dec.band_map][None, None, :, None]
    ones_gamma = torch.ones_like(gamma_bins_orig)

    stat_acc: dict[str, list[float]] = {
        "cos_ps_energy": [],
        "cos_ps_b0": [],
        "cos_ps_b1": [],
        "cos_ps_b2": [],
        "cos_ps_b3": [],
        "cancel_lt02_all": [],
        "cancel_lt02_active_gp05": [],
        "u_loc_mean": [],
        "u_eff_e0_mean": [],
        "u_eff_thr050_mean": [],
        "u_eff_e1_mean": [],
        "u_eff_e2_mean": [],
        "u_A_eff_mean": [],
        "u_R_eff_mean": [],
    }

    for st in starts:
        en = st + eff_chunk
        xc = x_pad[:, :, st:en]
        sc = s_pad[:, :, st:en]
        cc = c_pad[:, :, st:en]
        n_c = xc.shape[-1]

        z_x = stft_ms(lr_to_ms(xc), n_fft=model.n_fft, hop=model.hop)
        z_s = stft_ms(lr_to_ms(sc), n_fft=model.n_fft, hop=model.hop)
        zc_x = compress_stft(z_x)
        zc_s = compress_stft(z_s)

        h = model.encoder(zc_x, zc_s, raw_stats)
        for blk in model.blocks:
            h = blk(h)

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
                p_l = -k_off
                z_shifted = F.pad(z_x_c[..., : n_frames - p_l], (p_l, 0))
            else:
                p_r = k_off
                z_shifted = F.pad(z_x_c[..., p_r:], (0, p_r))
            f_w = f_w + dec._apply_2x2_complex(dwk_bins[:, :, :, tap_idx, :], z_shifted)

        feats = extract_standalone_blind_features(xc.float(), sc.float(), z_x_c, z_s_c, rms_x_raw=rms_x_raw)
        u_wb = torch.sigmoid(model.utility_net(feats))
        u_loc = upsample_gate_to_stft(u_wb, n_frames=n_frames, band_map_4=model.band_map_4)

        mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
        mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
        u_p = f_w / mag_p
        u_s = z_s_c / mag_s

        # Energy-weighted phase cosine cos(P, S)
        dot_ps = torch.real(f_w * torch.conj(z_s_c))
        w_ps = mag_p * mag_s
        stat_acc["cos_ps_energy"].append(float((dot_ps.sum() / w_ps.sum().clamp(min=1e-9)).item()))
        for b_i in range(4):
            bm = bmap4_grid == b_i
            stat_acc[f"cos_ps_b{b_i}"].append(
                float((dot_ps[:, :, bm, :].sum() / w_ps[:, :, bm, :].sum().clamp(min=1e-9)).item())
            )

        # Predicted utility deadzones
        u_eff_orig = apply_deadzone(u_loc, model.u_deadzone_lo, model.u_deadzone_hi)
        u_eff_thr = apply_deadzone(u_loc, 0.50, 0.75)

        # Phase cancellation stats under E0_orig routing
        u_mix_e0 = (1.0 - u_eff_orig) * u_p + u_eff_orig * u_s
        u_norm_e0 = torch.sqrt(u_mix_e0.real**2 + u_mix_e0.imag**2 + 1e-6)
        stat_acc["cancel_lt02_all"].append(float((u_norm_e0 < 0.2).float().mean().item()))
        act_gp = u_eff_orig.expand_as(u_norm_e0) > 0.05
        if act_gp.any():
            stat_acc["cancel_lt02_active_gp05"].append(float((u_norm_e0[act_gp] < 0.2).float().mean().item()))
        else:
            stat_acc["cancel_lt02_active_gp05"].append(0.0)

        # Oracle utility targets using clean cc
        u_wb_e1 = compute_v5_counterfactual_targets(xc.float(), sc.float(), cc.float())["u_star"]
        u_eff_e1 = apply_deadzone(
            upsample_gate_to_stft(u_wb_e1, n_frames=n_frames, band_map_4=model.band_map_4),
            0.25,
            0.57,
        )

        y_keepP = ms_to_lr(istft_ms(f_w + dec.residual_scale * r_ms, length=n_c, n_fft=model.n_fft, hop=model.hop))
        t_e2 = compute_v5_counterfactual_targets(y_keepP.float(), sc.float(), cc.float())
        u_wb_e2 = t_e2["u_star"]
        n_win = u_wb_e2.shape[1]
        u_eff_e2 = apply_deadzone(
            upsample_gate_to_stft(u_wb_e2, n_frames=n_frames, band_map_4=model.band_map_4),
            0.25,
            0.57,
        )

        # Independent oracle gates E3
        y_noR = ms_to_lr(istft_ms(f_w, length=n_c, n_fft=model.n_fft, hop=model.hop))
        mag_keepP = stft_ms(lr_to_ms(y_keepP.float()), n_fft=model.n_fft, hop=model.hop).abs()
        mag_noR = stft_ms(lr_to_ms(y_noR.float()), n_fft=model.n_fft, hop=model.hop).abs()
        mag_sc = stft_ms(lr_to_ms(sc.float()), n_fft=model.n_fft, hop=model.hop).abs()
        mag_cc = stft_ms(lr_to_ms(cc.float()), n_fft=model.n_fft, hop=model.hop).abs()

        u_A_wb = compute_mag_targets(mag_keepP, mag_sc, mag_cc, n_win=n_win, offset_b0=0.0, temp_tau=0.08)["u_star"]
        u_A_eff = apply_deadzone(
            upsample_gate_to_stft(u_A_wb, n_frames=n_frames, band_map_4=model.band_map_4),
            0.25,
            0.57,
        )
        u_R_wb = compute_mag_targets(mag_noR, mag_keepP, mag_cc, n_win=n_win, offset_b0=0.0, temp_tau=0.08)["u_star"]
        u_R_eff = apply_deadzone(
            upsample_gate_to_stft(u_R_wb, n_frames=n_frames, band_map_4=model.band_map_4),
            0.25,
            0.57,
        )

        stat_acc["u_loc_mean"].append(float(u_loc.mean().item()))
        stat_acc["u_eff_e0_mean"].append(float(u_eff_orig.mean().item()))
        stat_acc["u_eff_thr050_mean"].append(float(u_eff_thr.mean().item()))
        stat_acc["u_eff_e1_mean"].append(float(u_eff_e1.mean().item()))
        stat_acc["u_eff_e2_mean"].append(float(u_eff_e2.mean().item()))
        stat_acc["u_A_eff_mean"].append(float(u_A_eff.mean().item()))
        stat_acc["u_R_eff_mean"].append(float(u_R_eff.mean().item()))

        arm_configs: dict[str, tuple[torch.Tensor, torch.Tensor, torch.Tensor]] = {
            "B2_gamma1": (
                g_ms + u_eff_orig * ones_gamma * (1.0 - g_ms),
                u_eff_orig,
                1.0 - u_eff_orig,
            ),
            "B2_thr_050_075": (
                g_ms + u_eff_thr * gamma_bins_orig * (1.0 - g_ms),
                u_eff_thr,
                1.0 - u_eff_thr,
            ),
            "E1_oracle_xs": (
                g_ms + u_eff_e1 * gamma_bins_orig * (1.0 - g_ms),
                u_eff_e1,
                1.0 - u_eff_e1,
            ),
            "E2_oracle_ps": (
                g_ms + u_eff_e2 * gamma_bins_orig * (1.0 - g_ms),
                u_eff_e2,
                1.0 - u_eff_e2,
            ),
            "E3_oracle_indep": (
                g_ms + u_A_eff * ones_gamma * (1.0 - g_ms),
                u_eff_e2,
                u_R_eff,
            ),
            "E4_oracle_ps_gamma1": (
                g_ms + u_eff_e2 * ones_gamma * (1.0 - g_ms),
                u_eff_e2,
                1.0 - u_eff_e2,
            ),
        }
        if include_e0:
            arm_configs["E0_orig"] = (
                g_ms + u_eff_orig * gamma_bins_orig * (1.0 - g_ms),
                u_eff_orig,
                1.0 - u_eff_orig,
            )

        w_chunk = win[None, None, :]
        for arm_name, (gm_arm, gp_arm, rg_arm) in arm_configs.items():
            y_c, _ = render_from_tensors(
                mag_p=mag_p,
                mag_s=mag_s,
                u_p=u_p,
                u_s=u_s,
                r_ms=r_ms,
                residual_scale=float(dec.residual_scale),
                gm_eff=gm_arm,
                gp=gp_arm,
                rg=rg_arm,
                n_samples=n_c,
                n_fft=model.n_fft,
                hop=model.hop,
            )
            acc[arm_name][:, :, st:en] += y_c * w_chunk
        w_sum[:, :, st:en] += w_chunk

    rms_s = torch.sqrt(torch.mean(s_t.float() ** 2) + 1e-12)
    outputs: dict[str, torch.Tensor] = {}
    w_safe = torch.clamp(w_sum, min=1e-6)
    for arm_name in arms_to_render:
        y_pad = acc[arm_name] / w_safe
        y_in = y_pad[:, :, pad_l : pad_l + n_samples]
        y_out = y_in * scale
        rms_y = torch.sqrt(torch.mean(y_out.float() ** 2) + 1e-12)
        if rms_s > 1e-6 and rms_y > 1e-6:
            y_out = y_out * (rms_s / rms_y).to(y_out.dtype)
        if not torch.isfinite(y_out).all():
            raise ValueError(f"Non-finite output detected in {arm_name}")
        outputs[arm_name] = y_out

    stats_mean = {k: float(sum(v) / max(len(v), 1)) for k, v in stat_acc.items()}
    return outputs, stats_mean


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--ckpt",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt",
    )
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/oracle_b2_dev280",
    )
    ap.add_argument("--resume", action="store_true", help="Skip clips that already have all 7 output WAVs.")
    ap.add_argument("--max-clips", type=int, default=0, help="Optional limit for quick smoke test.")
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"V5 Oracle E1-E5 + B2 Dev 280 inference starting on {device}", flush=True)

    manifest = json.loads((ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json").read_text(encoding="utf-8"))
    if args.max_clips > 0:
        manifest = manifest[: args.max_clips]
    elif len(manifest) != 280:
        raise ValueError(f"Expected 280 Dev clips, got {len(manifest)}")

    ckpt = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    cfg = ckpt.get("inference_config", {})
    chunk_sec = float(cfg.get("chunk_sec", 8.0))
    model = V5BlindRouteNet(
        hop=int(cfg.get("hop", 512)),
        gate_bias_init=float(cfg.get("gate_bias_init", -3.5)),
        u_deadzone_lo=float(cfg.get("u_deadzone_lo", 0.25)),
        u_deadzone_hi=float(cfg.get("u_deadzone_hi", 0.57)),
        gamma_init_hi=float(cfg.get("gamma_init_hi", 1.2657)),
        use_iter_gamma=bool(cfg.get("use_iter_gamma", False)),
    ).to(device)
    model.load_state_dict(ckpt["model"], strict=True)
    model.eval()

    for arm in ALL_ARMS:
        (args.out_dir / "out_wav" / arm).mkdir(parents=True, exist_ok=True)
    meta_path = args.out_dir / "infer_meta.json"
    rows_by_id: dict[str, dict] = {}
    parity_checks: list[dict] = []
    if args.resume and meta_path.is_file():
        old = json.loads(meta_path.read_text(encoding="utf-8"))
        for r in old.get("per_sample", []):
            rows_by_id[r["sample_id"]] = r
        parity_checks = list(old.get("parity_checks", []))

    t0 = time.time()

    with torch.no_grad():
        for idx, rec in enumerate(manifest):
            sid = rec["sample_id"]
            frames = int(rec["frames"])
            wav_paths = [args.out_dir / "out_wav" / arm / f"{sid}.wav" for arm in ALL_ARMS]
            if args.resume and sid in rows_by_id and all(p.is_file() for p in wav_paths):
                continue

            x_np = load_stereo_exact(ROOT / rec["paths"]["input"], frames)
            s_np = load_stereo_exact(ROOT / rec["paths"]["A0"], frames)
            c_np = load_stereo_exact(ROOT / rec["paths"]["clean"], frames)

            lag_samples, corr_peak = estimate_lag_samples(x_np.T, s_np.T, max_lag=512)
            s_al = align_teacher_to_input(x_np, s_np)

            x_t = torch.from_numpy(x_np).unsqueeze(0).to(device)
            s_t = torch.from_numpy(s_al).unsqueeze(0).to(device)
            s_raw_t = torch.from_numpy(s_np).unsqueeze(0).to(device)
            c_t = torch.from_numpy(c_np).unsqueeze(0).to(device)

            check_parity = idx in (0, 1, 2)
            outputs, stats = run_shared_chunked(
                model=model,
                x_t=x_t,
                s_t=s_t,
                c_t=c_t,
                chunk_sec=chunk_sec,
                overlap_ratio=0.5,
                include_e0=check_parity,
            )

            if check_parity:
                y_ft, _ = model.forward_track(x_t, s_t, chunk_sec=chunk_sec, overlap_ratio=0.5)
                diff_ft = float(torch.max(torch.abs(outputs["E0_orig"] - y_ft)).item())
                existing_wav = ROOT / "artifacts/10_extension/v5/matched_dev_v5_blind_route_v3/out_wav" / f"{sid}.wav"
                diff_wav = None
                if existing_wav.is_file():
                    y_exist = load_stereo_exact(existing_wav, frames)
                    y_e0_np = np.clip(outputs["E0_orig"].squeeze(0).cpu().numpy(), -1.0, 1.0).astype(np.float32)
                    diff_wav = float(np.max(np.abs(y_e0_np - y_exist)))
                print(
                    f"Parity check clip {idx} ({sid}): vs forward_track={diff_ft:.3e}, vs existing_wav={diff_wav:.3e}",
                    flush=True,
                )
                if diff_ft >= 1e-4:
                    raise RuntimeError(f"Parity failed vs forward_track on {sid}: {diff_ft}")
                parity_checks.append(
                    {"sample_id": sid, "diff_vs_forward_track": diff_ft, "diff_vs_existing_wav": diff_wav}
                )

            y_noal, diag_noal = model.forward_track(x_t, s_raw_t, chunk_sec=chunk_sec, overlap_ratio=0.5)
            if not torch.isfinite(y_noal).all():
                raise ValueError(f"Non-finite output in E5_no_align for {sid}")
            outputs["E5_no_align"] = y_noal

            for arm_name in ALL_ARMS:
                y_save = np.clip(outputs[arm_name].squeeze(0).cpu().numpy().T, -1.0, 1.0).astype(np.float32)
                out_p = args.out_dir / "out_wav" / arm_name / f"{sid}.wav"
                tmp_p = out_p.with_suffix(".wav.part")
                sf.write(str(tmp_p), y_save, SR, subtype="PCM_16", format="WAV")
                tmp_p.replace(out_p)

            rows_by_id[sid] = {
                "sample_id": sid,
                "source_id": rec["source_id"],
                "degs": "|".join(rec["degradations"]),
                "lag_samples": int(lag_samples),
                "lag_ms": float(lag_samples * 1000.0 / SR),
                "corr_peak": float(corr_peak),
                "no_align_u_eff_mean": float(diag_noal.get("u_eff_mean", 0.0)),
                **stats,
            }

            done = idx + 1
            if done % 20 == 0 or done == len(manifest):
                print(f"  Rendered {done}/{len(manifest)} clips (7 arms) in {time.time() - t0:.1f}s", flush=True)
            if done % 40 == 0:
                tmp_m = meta_path.with_suffix(".json.part")
                tmp_m.write_text(
                    json.dumps(
                        {
                            "ckpt": str(args.ckpt),
                            "ckpt_epoch": ckpt.get("epoch"),
                            "inference_config": cfg,
                            "arms": list(ALL_ARMS),
                            "parity_checks": parity_checks,
                            "per_sample": list(rows_by_id.values()),
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                tmp_m.replace(meta_path)

    rows = [rows_by_id[r["sample_id"]] for r in manifest]
    elapsed = round(time.time() - t0, 1)
    summary_diag = {
        "n_clips": len(rows),
        "lag_nonzero_count": int(sum(1 for r in rows if r["lag_samples"] != 0)),
        "lag_abs_samples_mean": float(np.mean([abs(r["lag_samples"]) for r in rows])),
        "lag_abs_samples_p95": float(np.percentile([abs(r["lag_samples"]) for r in rows], 95)),
        "lag_abs_samples_max": int(max(abs(r["lag_samples"]) for r in rows)),
        "lag_abs_ms_mean": float(np.mean([abs(r["lag_ms"]) for r in rows])),
        "lag_abs_ms_p95": float(np.percentile([abs(r["lag_ms"]) for r in rows], 95)),
        "corr_peak_mean": float(np.mean([r["corr_peak"] for r in rows])),
        "cos_ps_energy_mean": float(np.mean([r["cos_ps_energy"] for r in rows])),
        "cos_ps_b0_mean": float(np.mean([r["cos_ps_b0"] for r in rows])),
        "cos_ps_b1_mean": float(np.mean([r["cos_ps_b1"] for r in rows])),
        "cos_ps_b2_mean": float(np.mean([r["cos_ps_b2"] for r in rows])),
        "cos_ps_b3_mean": float(np.mean([r["cos_ps_b3"] for r in rows])),
        "cancel_lt02_all_mean": float(np.mean([r["cancel_lt02_all"] for r in rows])),
        "cancel_lt02_active_gp05_mean": float(np.mean([r["cancel_lt02_active_gp05"] for r in rows])),
    }
    meta = {
        "ckpt": str(args.ckpt),
        "ckpt_epoch": ckpt.get("epoch"),
        "inference_config": cfg,
        "arms": list(ALL_ARMS),
        "elapsed_sec": elapsed,
        "parity_checks": parity_checks,
        "e5_summary_diag": summary_diag,
        "per_sample": rows,
    }
    tmp_m = meta_path.with_suffix(".json.part")
    tmp_m.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    tmp_m.replace(meta_path)
    print(f"DONE V5 Oracle+B2 inference: {len(rows)} clips, {elapsed}s", flush=True)


if __name__ == "__main__":
    main()
