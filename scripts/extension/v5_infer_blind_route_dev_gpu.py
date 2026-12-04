"""GPU inference for V5-BlindRoute (Phase 2 label-free decoupled routing) on Dev 280."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_models import compute_track_norm  # noqa: E402
from scripts.extension.v5_core import V5BlindRouteNet  # noqa: E402

SR = 44100


def load_stereo_exact(path: Path, frames: int) -> np.ndarray:
    y, sr = sf.read(str(path), frames=frames, dtype="float32", always_2d=True)
    if sr != SR:
        raise ValueError(f"Unexpected SR {sr} in {path}")
    if len(y) != frames:
        raise ValueError(f"Frame mismatch in {path}: got {len(y)}, expected {frames}")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    return y.T.copy()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--ckpt",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/v5_blind_route/out/v5_blind_route/best.pt",
    )
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/matched_dev_v5_blind_route",
    )
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"V5-BlindRoute Dev 280 Inference starting on {device}", flush=True)

    manifest = json.loads((ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 280

    ckpt = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    cfg = ckpt.get("inference_config", {})
    chunk_sec = float(cfg.get("chunk_sec", 8.0))
    model = V5BlindRouteNet(
        hop=int(cfg.get("hop", 512)),
        gate_bias_init=float(cfg.get("gate_bias_init", -3.5)),
        u_deadzone_lo=float(cfg.get("u_deadzone_lo", 0.25)),
        u_deadzone_hi=float(cfg.get("u_deadzone_hi", 0.75)),
        gamma_init_hi=float(cfg.get("gamma_init_hi", 0.0)),
        use_iter_gamma=bool(cfg.get("use_iter_gamma", False)),
    ).to(device)
    model.load_state_dict(ckpt["model"], strict=True)
    model.eval()

    (args.out_dir / "out_wav").mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    parity_max_diff = None
    t0 = time.time()

    with torch.no_grad():
        for idx, rec in enumerate(manifest):
            sid = rec["sample_id"]
            frames = int(rec["frames"])
            x_np = load_stereo_exact(ROOT / rec["paths"]["input"], frames)
            s_np = load_stereo_exact(ROOT / rec["paths"]["A0"], frames)
            s_al = align_teacher_to_input(x_np, s_np)

            x_t = torch.from_numpy(x_np).unsqueeze(0).to(device)
            s_t = torch.from_numpy(s_al).unsqueeze(0).to(device)

            if idx == 0:
                n8 = min(frames, int(round(chunk_sec * SR)))
                x_c, s_c = x_t[:, :, :n8], s_t[:, :, :n8]
                x_in, s_in, sc, raw_st = compute_track_norm(x_c, s_c)
                y_norm, _ = model.forward_normalized(x_in, s_in, raw_st)
                y_a = y_norm * sc
                rms_s = torch.sqrt(torch.mean(s_c.float() ** 2) + 1e-12)
                rms_y = torch.sqrt(torch.mean(y_a.float() ** 2) + 1e-12)
                if rms_s > 1e-6 and rms_y > 1e-6:
                    y_a = y_a * (rms_s / rms_y).to(y_a.dtype)
                y_trk, _ = model.forward_track(x_c, s_c, chunk_sec=chunk_sec, overlap_ratio=0.5)
                parity_max_diff = float(torch.max(torch.abs(y_a - y_trk)).item())
                print(f"Parity check clip 0 ({sid}, {n8} samples) max_abs_diff = {parity_max_diff:.3e}", flush=True)
                assert parity_max_diff < 1e-4

            y_out, diag = model.forward_track(x_t, s_t, chunk_sec=chunk_sec, overlap_ratio=0.5)
            y_save = np.clip(y_out.squeeze(0).cpu().numpy().T, -1.0, 1.0).astype(np.float32)
            sf.write(str(args.out_dir / "out_wav" / f"{sid}.wav"), y_save, SR, subtype="PCM_16")
            rows.append(
                {
                    "sample_id": sid,
                    "source_id": rec["source_id"],
                    "degs": "|".join(rec["degradations"]),
                    "g_mean_M": float(diag.get("g_mean_M", 0.0)),
                    "g_mean_S": float(diag.get("g_mean_S", 0.0)),
                    "gm_eff_mean": float(diag.get("gm_eff_mean", 0.0)),
                    "u_loc_mean": float(diag.get("u_loc_mean", 0.0)),
                    "u_eff_mean": float(diag.get("u_eff_mean", 0.0)),
                    "res_rms": float(diag.get("res_rms", 0.0)),
                }
            )
            if (idx + 1) % 35 == 0 or (idx + 1) == len(manifest):
                print(f"  Exported {idx + 1}/280 in {time.time() - t0:.1f}s", flush=True)

    elapsed = round(time.time() - t0, 1)
    (args.out_dir / "infer_meta.json").write_text(
        json.dumps(
            {
                "arm": "v5_blind_route",
                "ckpt_epoch": ckpt.get("epoch"),
                "elapsed_sec": elapsed,
                "parity_max_abs_diff": parity_max_diff,
                "n_samples": len(rows),
                "per_sample": rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"DONE V5-BlindRoute Dev 280 inference in {elapsed}s | parity={parity_max_diff:.3e}", flush=True)


if __name__ == "__main__":
    main()
