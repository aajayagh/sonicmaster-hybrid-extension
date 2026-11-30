"""GPU inference for V4-8 Step 3 on Dev (280 samples): exports matched v4_8_local and v4_8_global WAVs."""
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

from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    GlobalClipPhaseHead,
    LocalPhaseUtilityHead,
    build_band_map_4,
    extract_blind_window_features,
    upsample_gate_to_stft,
)
from scripts.extension.v4_models import (  # noqa: E402
    HybridV4Net,
    compress_stft,
    compute_track_norm,
    istft_ms,
    lr_to_ms,
    ms_to_lr,
    stft_ms,
)
from scripts.extension.v4_runtime import checkpoint_inference_config  # noqa: E402

SR = 44100
REVERB_SET = {"small", "big", "mix", "real"}


def load_stereo_exact(path: Path, frames: int) -> np.ndarray:
    y, sr = sf.read(str(path), frames=frames, dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError(f"Unexpected SR {sr} in {path}")
    if len(y) != frames:
        raise ValueError(f"Frame mismatch in {path}: got {len(y)}, expected {frames}")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    return y.T.copy()


@torch.no_grad()
def extract_7c_chunk_components(
    model: HybridV4Net,
    x_in: torch.Tensor,
    s_in: torch.Tensor,
    raw_stats: torch.Tensor,
) -> dict[str, torch.Tensor]:
    """Run frozen V4-7c on one normalized chunk (B=1) and return reusable synthesis components."""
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
        "z_x": z_x_c,
        "z_s": z_s_c,
        "h": h,
        "mag_fused": mag_fused,
        "u_p": u_p,
        "u_s": u_s,
        "g_ph_eff": g_ph_eff,
        "r_term": r_term,
        "p_rev": p_rev,
        "n_samples": n_samples,
        "n_frames": n_frames,
    }


@torch.no_grad()
def synth_chunk(model: HybridV4Net, comps: dict[str, torch.Tensor], g_ph_tensor: torch.Tensor | float, device: torch.device) -> torch.Tensor:
    u_p = comps["u_p"].to(device)
    u_s = comps["u_s"].to(device)
    mag_fused = comps["mag_fused"].to(device)
    r_term = comps["r_term"].to(device)
    gp = g_ph_tensor.to(device) if isinstance(g_ph_tensor, torch.Tensor) else g_ph_tensor
    u_mix = (1.0 - gp) * u_p + gp * u_s
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    u_out = u_mix / u_norm
    z_hat = mag_fused * u_out + r_term
    y_ms = istft_ms(z_hat, length=int(comps["n_samples"]), n_fft=model.n_fft, hop=model.hop)
    return ms_to_lr(y_ms)


@torch.no_grad()
def forward_track_v4_8_both(
    model: HybridV4Net,
    local_head: LocalPhaseUtilityHead,
    global_head: GlobalClipPhaseHead,
    band_map_4: torch.Tensor,
    x_t: torch.Tensor,
    s_t: torch.Tensor,
    chunk_sec: float = 8.0,
    overlap_ratio: float = 0.5,
    verify_parity: bool = False,
) -> tuple[torch.Tensor, torch.Tensor, dict[str, float]]:
    """Run exact V4-7c OLA backbone once and synthesize both v4_8_local and v4_8_global outputs."""
    device = x_t.device
    rms_x_raw = torch.sqrt(torch.mean(x_t.float() ** 2, dim=(-2, -1)) + 1e-8)
    x_in, s_in, scale, raw_stats = compute_track_norm(x_t, s_t)
    assert s_in is not None
    n_samples = x_in.shape[-1]
    chunk_len = int(round(chunk_sec * SR))
    hop_len = max(1, int(round(chunk_len * (1.0 - overlap_ratio))))

    def _run_chunks(xc_list: list[torch.Tensor], sc_list: list[torch.Tensor]):
        cached_chunks = []
        feats_chunks = []
        p_rev_vals = []
        for xc, sc in zip(xc_list, sc_list):
            comps = extract_7c_chunk_components(model, xc, sc, raw_stats)
            feats = extract_blind_window_features(
                xc, sc, comps["z_x"], comps["z_s"], comps["h"], rms_x_raw=rms_x_raw
            )
            p_rev_vals.append(float(comps["p_rev"].item()))
            feats_chunks.append(feats)
            cached_chunks.append({
                "mag_fused": comps["mag_fused"].cpu(),
                "u_p": comps["u_p"].cpu(),
                "u_s": comps["u_s"].cpu(),
                "g_ph_eff": comps["g_ph_eff"].cpu() if verify_parity else None,
                "r_term": comps["r_term"].cpu(),
                "n_samples": comps["n_samples"],
                "n_frames": comps["n_frames"],
            })
        return cached_chunks, feats_chunks, p_rev_vals

    if n_samples <= chunk_len:
        cached, feats_list, p_revs = _run_chunks([x_in], [s_in])
        feats = feats_list[0]
        u_loc = torch.sigmoid(local_head(feats))
        u_glb = torch.sigmoid(global_head(feats))
        g_loc = upsample_gate_to_stft(u_loc, int(cached[0]["n_frames"]), band_map_4)
        g_glb = float(u_glb[0, 0, 0].item())
        y_loc = synth_chunk(model, cached[0], g_loc, device) * scale
        y_glb = synth_chunk(model, cached[0], g_glb, device) * scale
        parity = None
        if verify_parity:
            y_def = synth_chunk(model, cached[0], cached[0]["g_ph_eff"], device) * scale
            y_ref, _ = model.forward_track(x_t, s_t, chunk_sec=chunk_sec, overlap_ratio=overlap_ratio)
            parity = float(torch.max(torch.abs(y_def - y_ref)).item())
        return y_loc, y_glb, {
            "p_rev_7c_mean": float(np.mean(p_revs)),
            "g_ph_local_mean": float(g_loc.mean().item()),
            "g_ph_global_scalar": g_glb,
            "parity_max_abs_diff": parity,
        }

    pad_l, pad_r = hop_len, hop_len
    x_pad = F.pad(x_in, (pad_l, pad_r), mode="reflect")
    s_pad = F.pad(s_in, (pad_l, pad_r), mode="reflect")
    total_pad = x_pad.shape[-1]
    starts = list(range(0, max(1, total_pad - chunk_len + 1), hop_len))
    if starts[-1] + chunk_len < total_pad:
        starts.append(total_pad - chunk_len)

    xc_list = [x_pad[:, :, st : st + chunk_len] for st in starts]
    sc_list = [s_pad[:, :, st : st + chunk_len] for st in starts]
    cached, feats_list, p_revs = _run_chunks(xc_list, sc_list)

    # Full-track global scalar gate across all chunks (one scalar per clip!)
    feats_track = torch.cat(feats_list, dim=1)
    u_glb_scalar = float(torch.sigmoid(global_head(feats_track))[0, 0, 0].item())

    win = torch.hann_window(chunk_len, periodic=True, device=device, dtype=torch.float32)
    acc_loc = torch.zeros_like(x_pad)
    acc_glb = torch.zeros_like(x_pad)
    acc_def = torch.zeros_like(x_pad) if verify_parity else None
    w_sum = torch.zeros((1, 1, total_pad), device=device, dtype=torch.float32)

    g_loc_means = []
    for st, comp_c, feats in zip(starts, cached, feats_list):
        en = st + chunk_len
        u_loc = torch.sigmoid(local_head(feats))
        g_loc = upsample_gate_to_stft(u_loc, int(comp_c["n_frames"]), band_map_4)
        g_loc_means.append(float(g_loc.mean().item()))

        yc_loc = synth_chunk(model, comp_c, g_loc, device)
        yc_glb = synth_chunk(model, comp_c, u_glb_scalar, device)
        acc_loc[:, :, st:en] += yc_loc * win[None, None, :]
        acc_glb[:, :, st:en] += yc_glb * win[None, None, :]
        w_sum[:, :, st:en] += win[None, None, :]
        if verify_parity and acc_def is not None:
            yc_def = synth_chunk(model, comp_c, comp_c["g_ph_eff"], device)
            acc_def[:, :, st:en] += yc_def * win[None, None, :]

    w_clamp = torch.clamp(w_sum, min=1e-6)
    y_loc = (acc_loc / w_clamp)[:, :, pad_l : pad_l + n_samples] * scale
    y_glb = (acc_glb / w_clamp)[:, :, pad_l : pad_l + n_samples] * scale

    parity = None
    if verify_parity and acc_def is not None:
        y_def = (acc_def / w_clamp)[:, :, pad_l : pad_l + n_samples] * scale
        y_ref, _ = model.forward_track(x_t, s_t, chunk_sec=chunk_sec, overlap_ratio=overlap_ratio)
        parity = float(torch.max(torch.abs(y_def - y_ref)).item())

    return y_loc, y_glb, {
        "p_rev_7c_mean": float(np.mean(p_revs)),
        "g_ph_local_mean": float(np.mean(g_loc_means)),
        "g_ph_global_scalar": u_glb_scalar,
        "parity_max_abs_diff": parity,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt-7c", type=Path, default=ROOT / "artifacts/10_extension/v4/kaggle_out_v4_7c/out/v4_7c/best.pt")
    ap.add_argument("--local-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/local_head.pt")
    ap.add_argument("--global-head", type=Path, default=ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/global_head.pt")
    ap.add_argument("--out-local", type=Path, default=ROOT / "artifacts/10_extension/v4/matched_dev_v4_8_local")
    ap.add_argument("--out-global", type=Path, default=ROOT / "artifacts/10_extension/v4/matched_dev_v4_8_global")
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"V4-8 Dev 280 Inference starting on {device}", flush=True)

    manifest = json.loads((ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 280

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

    band_map_4 = build_band_map_4(n_freqs=1025, sr=SR).to(device)

    for od in (args.out_local, args.out_global):
        (od / "out_wav").mkdir(parents=True, exist_ok=True)

    meta_local: list[dict] = []
    meta_global: list[dict] = []
    parity_max_diff = None
    t0 = time.time()

    for idx, rec in enumerate(manifest):
        sid = rec["sample_id"]
        frames = int(rec["frames"])
        x_np = load_stereo_exact(ROOT / rec["paths"]["input"], frames)
        s_np = load_stereo_exact(ROOT / rec["paths"]["A0"], frames)
        s_al = align_teacher_to_input(x_np, s_np)

        x_t = torch.from_numpy(x_np).unsqueeze(0).to(device)
        s_t = torch.from_numpy(s_al).unsqueeze(0).to(device)

        y_loc, y_glb, diag = forward_track_v4_8_both(
            model,
            local_head,
            global_head,
            band_map_4,
            x_t,
            s_t,
            chunk_sec=cfg["chunk_sec"],
            overlap_ratio=0.5,
            verify_parity=(idx == 0),
        )
        if idx == 0:
            parity_max_diff = diag["parity_max_abs_diff"]
            print(f"Parity check clip 0 ({sid}) max_abs_diff = {parity_max_diff:.3e}", flush=True)
            assert parity_max_diff is not None and parity_max_diff < 1e-4, f"Parity failed: {parity_max_diff}"

        y_loc_np = np.clip(y_loc.squeeze(0).cpu().numpy().T, -1.0, 1.0).astype(np.float32)
        y_glb_np = np.clip(y_glb.squeeze(0).cpu().numpy().T, -1.0, 1.0).astype(np.float32)
        sf.write(str(args.out_local / "out_wav" / f"{sid}.wav"), y_loc_np, SR, subtype="PCM_16")
        sf.write(str(args.out_global / "out_wav" / f"{sid}.wav"), y_glb_np, SR, subtype="PCM_16")

        base_info = {
            "sample_id": sid,
            "source_id": rec["source_id"],
            "degs": "|".join(rec["degradations"]),
            "p_rev_7c_mean": diag["p_rev_7c_mean"],
        }
        meta_local.append(base_info | {"g_ph_mean": diag["g_ph_local_mean"]})
        meta_global.append(base_info | {"g_ph_mean": diag["g_ph_global_scalar"]})

        if (idx + 1) % 35 == 0 or (idx + 1) == len(manifest):
            print(f"  Exported {idx + 1}/280 in {time.time() - t0:.1f}s", flush=True)

    elapsed = round(time.time() - t0, 1)
    for arm, od, rows in (
        ("v4_8_local", args.out_local, meta_local),
        ("v4_8_global", args.out_global, meta_global),
    ):
        (od / "infer_meta.json").write_text(
            json.dumps(
                {
                    "arm": arm,
                    "elapsed_sec": elapsed,
                    "parity_max_abs_diff": parity_max_diff,
                    "n_samples": len(rows),
                    "per_sample": rows,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    print(f"DONE Dev 280 inference in {elapsed}s | parity={parity_max_diff:.3e}", flush=True)


if __name__ == "__main__":
    main()
