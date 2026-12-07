"""Disk-safe streaming in-memory runner for Oracle E1-E5 + B2 on Dev 280.

Quantizes rendered audio to exact PCM_16 in RAM via io.BytesIO (ZERO WAV files written to disk),
scores spectral/guards/MSD on CPU and CLAP/Audiobox-PQ on GPU by swapping one model at a time onto CUDA,
and flushes atomic checkpoints after every batch.
"""
from __future__ import annotations

import argparse
import csv
import gc
import importlib.metadata as _im
import io
import json
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly

_orig_im_version = _im.version


def _safe_im_version(pkg: str):
    v = _orig_im_version(pkg)
    return np.__version__ if (pkg == "numpy" and v is None) else v


_im.version = _safe_im_version

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "SonicMaster" / "evaluation"))
sys.path.append(str(ROOT / "tools/eval-env/Lib/site-packages"))

import evaluate_control_multiple_degs_mass as attr_eval  # noqa: E402
from audiobox_aesthetics.infer import initialize_predictor  # noqa: E402
from scripts.extension.branch_r import estimate_lag_samples  # noqa: E402
from scripts.extension.eval_dev import logmel  # noqa: E402
from scripts.extension.v4_alignment import align_teacher_to_input  # noqa: E402
from scripts.extension.v4_clap import clap_window, matched_embeddings  # noqa: E402
from scripts.extension.v4_rescore_dev import fad  # noqa: E402
from scripts.extension.v4_rescore_perceptual import load_clap  # noqa: E402
from scripts.extension.v4_runtime import spectral_scores  # noqa: E402
from scripts.extension.v5_core import V5BlindRouteNet  # noqa: E402
from scripts.extension.v5_oracle_b2_dev_gpu import (  # noqa: E402
    ALL_ARMS,
    SR,
    load_stereo_exact,
    run_shared_chunked,
)
from scripts.neural_codec_bypass.fallback_attributes import evaluator  # noqa: E402

RECHECK = ROOT / "artifacts/10_extension/v4/matched_dev_recheck"
V3_ORIG_DIR = ROOT / "artifacts/10_extension/v5/matched_dev_v5_blind_route_v3"
DEFAULT_OUT = ROOT / "artifacts/10_extension/v5/oracle_b2_dev280"
CHECKPOINTS = ROOT / "tmp/rescore_failure_segments"
REVERB_SET = {"small", "big", "mix", "real"}
BASELINE_ARMS = ("input", "A0", "E0_v3_orig")


def save_json(path: Path, obj: object) -> None:
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def read_wav_f32(path: Path, frames: int) -> np.ndarray:
    audio, rate = sf.read(str(path), frames=frames, dtype="float32", always_2d=True)
    if rate != SR or len(audio) != frames:
        raise ValueError(f"Extent mismatch in {path}: got {(len(audio), rate)}, expected {(frames, SR)}")
    return np.repeat(audio, 2, axis=1) if audio.shape[1] == 1 else audio


def quantize_pcm16_in_memory(y_lr_float: np.ndarray) -> np.ndarray:
    """Quantize (frames, 2) float32 audio identically to disk PCM_16 WAV and return int16 array."""
    buf = io.BytesIO()
    sf.write(buf, np.clip(y_lr_float, -1.0, 1.0), SR, subtype="PCM_16", format="WAV")
    buf.seek(0)
    arr_i16, rate = sf.read(buf, dtype="int16", always_2d=True)
    if rate != SR or arr_i16.shape != y_lr_float.shape:
        raise ValueError(f"BytesIO PCM_16 shape/SR mismatch: {(arr_i16.shape, rate)} vs {y_lr_float.shape}")
    return arr_i16


def i16_to_f32(arr_i16: np.ndarray) -> np.ndarray:
    return arr_i16.astype(np.float32) / 32768.0


def move_clap(clap_model, dev: str) -> None:
    clap_model.to(dev)
    if hasattr(clap_model, "device"):
        clap_model.device = torch.device(dev)
    if dev == "cpu" and torch.cuda.is_available():
        torch.cuda.empty_cache()


def move_audiobox(predictor, dev: str) -> None:
    predictor.device = dev
    predictor.model.to(dev)
    if dev == "cpu" and torch.cuda.is_available():
        torch.cuda.empty_cache()


def ensure_baselines(
    manifest: list[dict],
    out_dir: Path,
    clap_model,
    predictor,
    workers: int,
    pq_batch_size: int,
) -> tuple[dict[tuple[str, str], dict], dict[str, list[float]], dict[str, np.ndarray]]:
    ids = [r["sample_id"] for r in manifest]
    id_to_idx = {sid: i for i, sid in enumerate(ids)}
    spec_path = out_dir / "spectral.json"
    pq_path = out_dir / "pq.json"
    clap_path = out_dir / "clap_embeddings.npz"

    # 1. Load existing state if present
    spec_map: dict[tuple[str, str], dict] = {}
    if spec_path.is_file():
        for row in json.loads(spec_path.read_text(encoding="utf-8")):
            spec_map[(row["sample_id"], row["arm"])] = row

    recheck_spec = {
        (r["sample_id"], r["arm"]): r
        for r in json.loads((RECHECK / "spectral.json").read_text(encoding="utf-8"))
    }
    evaluate_fn = evaluator()

    @lru_cache(maxsize=48)
    def clean_ref(rel_path: str, frames: int):
        c = read_wav_f32(ROOT / rel_path, frames)
        cm = c.mean(axis=1)
        return c, cm, logmel(cm)

    need_spec_recs = [
        rec
        for rec in manifest
        if any((rec["sample_id"], arm) not in spec_map for arm in BASELINE_ARMS)
    ]
    if need_spec_recs:
        print(f"Populating baseline spectral/guards/MSD for {len(need_spec_recs)} clips...", flush=True)

        def score_base_clip(rec: dict) -> list[dict]:
            sid = rec["sample_id"]
            src = rec["source_id"]
            frames = int(rec["frames"])
            degs = rec["degradations"]
            is_rev = bool(set(degs) & REVERB_SET)
            active = [d for d in degs if d not in REVERB_SET]

            c, cm, ref_mel = clean_ref(rec["paths"]["clean"], frames)
            x = read_wav_f32(ROOT / rec["paths"]["input"], frames)
            xm = x.mean(axis=1)
            out_rows: list[dict] = []

            for arm in BASELINE_ARMS:
                if (sid, arm) in spec_map:
                    out_rows.append(spec_map[(sid, arm)])
                    continue
                if arm in ("input", "A0") and (sid, arm) in recheck_spec:
                    base = recheck_spec[(sid, arm)]
                    msd_val = None
                    if is_rev:
                        y_arr = x if arm == "input" else read_wav_f32(ROOT / rec["paths"]["A0"], frames)
                        msd_val = float(attr_eval.modulation_spectrum_distance(cm, y_arr.mean(axis=1), fs=SR))
                    out_rows.append(
                        {
                            "sample_id": sid,
                            "source_id": src,
                            "arm": arm,
                            "ssim": float(base["ssim"]),
                            "kl1000": float(base["kl1000"]),
                            "msd": msd_val,
                            "errors": dict(base["errors"]),
                        }
                    )
                else:
                    y_path = V3_ORIG_DIR / "out_wav" / f"{sid}.wav"
                    y = read_wav_f32(y_path, frames)
                    ym = y.mean(axis=1)
                    ssim, kl = spectral_scores(ref_mel, y.T)
                    details = evaluate_fn(cm, xm, ym, active, c, x, y)
                    errors = {}
                    for deg, fields in details.items():
                        val = fields.get("abs_error_after", fields.get("cosine_abs_error_after"))
                        if val is not None and np.isfinite(val):
                            errors[deg] = float(val)
                    msd_val = float(attr_eval.modulation_spectrum_distance(cm, ym, fs=SR)) if is_rev else None
                    out_rows.append(
                        {
                            "sample_id": sid,
                            "source_id": src,
                            "arm": arm,
                            "ssim": float(ssim),
                            "kl1000": float(kl),
                            "msd": msd_val,
                            "errors": errors,
                        }
                    )
            return out_rows

        with ThreadPoolExecutor(max_workers=workers) as pool:
            for i, rows_clip in enumerate(pool.map(score_base_clip, need_spec_recs), 1):
                for r in rows_clip:
                    spec_map[(r["sample_id"], r["arm"])] = r
                if i % 70 == 0 or i == len(need_spec_recs):
                    print(f"  baseline spectral {i}/{len(need_spec_recs)}", flush=True)
        save_json(spec_path, list(spec_map.values()))

    # 2. CLAP embeddings for baselines + in-memory CLAP parity check
    recheck_clap = np.load(RECHECK / "clap_embeddings.npz", allow_pickle=False)
    assert list(recheck_clap["ids"]) == ids
    embeddings: dict[str, np.ndarray] = {}
    if clap_path.is_file():
        with np.load(clap_path, allow_pickle=False) as old:
            if list(old["ids"]) == ids:
                for k in old.files:
                    if k != "ids":
                        embeddings[k] = old[k].astype(np.float64)
    embeddings["clean"] = recheck_clap["clean"].astype(np.float64)
    embeddings["A0"] = recheck_clap["A0"].astype(np.float64)
    for arm in ALL_ARMS:
        if arm not in embeddings:
            embeddings[arm] = np.full((len(ids), embeddings["clean"].shape[1]), np.nan, dtype=np.float64)

    need_clap_base = [a for a in ("input", "E0_v3_orig") if a not in embeddings or not np.isfinite(embeddings[a]).all()]
    if need_clap_base:
        print(f"Computing baseline CLAP embeddings: {need_clap_base}...", flush=True)
        move_clap(clap_model, "cuda" if torch.cuda.is_available() else "cpu")
        frames_list = [int(r["frames"]) for r in manifest]
        with torch.inference_mode():
            for arm in need_clap_base:
                paths = [
                    (ROOT / r["paths"]["input"]) if arm == "input" else (V3_ORIG_DIR / "out_wav" / f"{r['sample_id']}.wav")
                    for r in manifest
                ]
                emb = matched_embeddings(clap_model, paths, frames_list, batch_size=8).astype(np.float64)
                embeddings[arm] = emb
        move_clap(clap_model, "cpu")
        tmp_npz = clap_path.with_suffix(".npz.part")
        with tmp_npz.open("wb") as stream:
            np.savez(stream, ids=np.array(ids), **embeddings)
        tmp_npz.replace(clap_path)

    # Verify E0_v3_orig CLAP parity & in-memory BytesIO resample parity on clip 0
    v3_ref = json.loads((V3_ORIG_DIR / "summary.json").read_text(encoding="utf-8"))
    fad_diff = abs(fad(embeddings["clean"], embeddings["E0_v3_orig"]) - v3_ref["groups"]["all"]["fad_clap"])
    if fad_diff >= 1e-6:
        raise ValueError(f"E0_v3_orig FAD parity failed: diff={fad_diff}")

    rec0 = manifest[0]
    e0_wav0 = read_wav_f32(V3_ORIG_DIR / "out_wav" / f"{rec0['sample_id']}.wav", int(rec0["frames"]))
    e0_i16 = quantize_pcm16_in_memory(e0_wav0)
    e0_f32 = i16_to_f32(e0_i16)
    st0, ln0 = clap_window(int(rec0["frames"]))
    clap_in0 = resample_poly(e0_f32[st0 : st0 + ln0].mean(axis=1), 160, 147)
    move_clap(clap_model, "cuda" if torch.cuda.is_available() else "cpu")
    with torch.inference_mode():
        emb0_mem = clap_model.get_audio_embedding_from_data([clap_in0], use_tensor=False)[0].astype(np.float64)
    move_clap(clap_model, "cpu")
    clap_mem_diff = float(np.max(np.abs(emb0_mem - embeddings["E0_v3_orig"][id_to_idx[rec0["sample_id"]]])))
    print(f"Verified E0_v3_orig FAD parity diff={fad_diff:.2e} | CLAP in-memory clip 0 diff={clap_mem_diff:.2e}", flush=True)
    if clap_mem_diff >= 1e-5:
        raise ValueError(f"CLAP in-memory parity check failed: {clap_mem_diff}")

    # 3. Baseline PQ
    pq_scores: dict[str, list[float]] = {}
    if pq_path.is_file():
        old_pq = json.loads(pq_path.read_text(encoding="utf-8"))
        if old_pq.get("ids") == ids:
            pq_scores = {
                k: [None if x is None else float(x) for x in v]
                for k, v in old_pq.get("scores", {}).items()
            }

    cached_pq = json.loads((RECHECK / "pq.json").read_text(encoding="utf-8"))
    assert cached_pq["ids"] == ids
    v3_csv = {r["sample_id"]: float(r["pq"]) for r in csv.DictReader((V3_ORIG_DIR / "per_sample.csv").open(encoding="utf-8"))}
    pq_scores["A0"] = [float(v) for v in cached_pq["scores"]["A0"]]
    pq_scores["E0_v3_orig"] = [float(v3_csv[sid]) for sid in ids]

    if "input" not in pq_scores or any(v is None or not np.isfinite(v) for v in pq_scores["input"]):
        print("Scoring baseline Input Audiobox PQ...", flush=True)
        move_audiobox(predictor, "cuda" if torch.cuda.is_available() else "cpu")
        inp_vals: list[float] = []
        bs = max(1, int(pq_batch_size))
        i = 0
        while i < len(manifest):
            batch = manifest[i : i + bs]
            try:
                inputs = [
                    {"path": torch.from_numpy(read_wav_f32(ROOT / r["paths"]["input"], int(r["frames"])).T.copy()), "sample_rate": SR}
                    for r in batch
                ]
                preds = predictor.forward(inputs)
                inp_vals.extend(float(p["PQ"]) for p in preds)
                i += len(batch)
                if i % 70 == 0 or i >= len(manifest):
                    print(f"  Input PQ {i}/{len(manifest)}", flush=True)
            except RuntimeError as exc:
                if "out of memory" in str(exc).lower() and bs > 1:
                    bs = 1
                    torch.cuda.empty_cache()
                else:
                    raise
        move_audiobox(predictor, "cpu")
        pq_scores["input"] = inp_vals

    for arm in ALL_ARMS:
        if arm not in pq_scores or len(pq_scores[arm]) != len(ids):
            pq_scores[arm] = [None] * len(ids)
    save_json(pq_path, {"ids": ids, "scores": pq_scores})
    return spec_map, pq_scores, embeddings


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--ckpt",
        type=Path,
        default=ROOT / "artifacts/10_extension/v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt",
    )
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--batch-clips", type=int, default=10)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pq-batch-size", type=int, default=3)
    ap.add_argument("--max-clips", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    if not args.resume:
        for fname in ("infer_meta.json", "spectral.json", "pq.json", "clap_embeddings.npz"):
            p = args.out_dir / fname
            if p.is_file():
                p.unlink()

    free_mb = shutil.disk_usage("d:/").free / 1e6
    print(f"V5 Oracle+B2 streaming runner starting | D:\\ free = {free_mb:.1f} MB", flush=True)
    if free_mb < 500.0:
        raise RuntimeError(f"Insufficient free space on D:\\ ({free_mb:.1f} MB < 500 MB)")

    manifest = json.loads((RECHECK / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 280
    ids = [r["sample_id"] for r in manifest]
    id_to_idx = {sid: i for i, sid in enumerate(ids)}

    device_str = "cuda" if torch.cuda.is_available() else "cpu"
    device = torch.device(device_str)

    # Initialize all 3 models once on CPU; swap only one at a time onto GPU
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
    )
    model.load_state_dict(ckpt["model"], strict=True)
    model.eval()
    model.to("cpu")

    clap_model = load_clap(torch, torch.device("cpu"))
    move_clap(clap_model, "cpu")
    predictor = initialize_predictor(str(CHECKPOINTS / "audiobox_checkpoint.pt"))
    move_audiobox(predictor, "cpu")

    spec_map, pq_scores, embeddings = ensure_baselines(
        manifest=manifest,
        out_dir=args.out_dir,
        clap_model=clap_model,
        predictor=predictor,
        workers=args.workers,
        pq_batch_size=args.pq_batch_size,
    )

    meta_path = args.out_dir / "infer_meta.json"
    rows_by_id: dict[str, dict] = {}
    parity_checks: list[dict] = []
    if args.resume and meta_path.is_file():
        old_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for r in old_meta.get("per_sample", []):
            rows_by_id[r["sample_id"]] = r
        parity_checks = list(old_meta.get("parity_checks", []))

    target_manifest = manifest[: args.max_clips] if args.max_clips > 0 else manifest

    pending_items: list[tuple[int, dict]] = []
    for idx, rec in enumerate(target_manifest):
        sid = rec["sample_id"]
        c_idx = id_to_idx[sid]
        done_meta = sid in rows_by_id
        done_spec = all((sid, arm) in spec_map for arm in ALL_ARMS)
        done_pq = all(pq_scores[arm][c_idx] is not None and np.isfinite(pq_scores[arm][c_idx]) for arm in ALL_ARMS)
        done_clap = all(np.isfinite(embeddings[arm][c_idx]).all() for arm in ALL_ARMS)
        if not (args.resume and done_meta and done_spec and done_pq and done_clap):
            pending_items.append((idx, rec))

    print(f"Target clips: {len(target_manifest)} | Pending clips: {len(pending_items)} | batch_clips={args.batch_clips}", flush=True)

    evaluate_fn = evaluator()

    @lru_cache(maxsize=24)
    def clean_ref_cache(rel_path: str, frames: int):
        c = read_wav_f32(ROOT / rel_path, frames)
        cm = c.mean(axis=1)
        return c, cm, logmel(cm)

    t0 = time.time()
    n_batches = (len(pending_items) + args.batch_clips - 1) // args.batch_clips

    for b_idx in range(n_batches):
        batch = pending_items[b_idx * args.batch_clips : (b_idx + 1) * args.batch_clips]
        bt0 = time.time()
        batch_audio: dict[str, dict[str, np.ndarray]] = {}

        # --- A. Render 7 arms on GPU (V5BlindRouteNet) ---
        model.to(device)
        with torch.no_grad():
            for idx, rec in batch:
                sid = rec["sample_id"]
                frames = int(rec["frames"])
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
                    y_exist = load_stereo_exact(V3_ORIG_DIR / "out_wav" / f"{sid}.wav", frames)
                    e0_q = i16_to_f32(quantize_pcm16_in_memory(outputs["E0_orig"].squeeze(0).cpu().numpy().T)).T
                    diff_wav = float(np.max(np.abs(e0_q - y_exist)))
                    print(f"Parity check clip {idx} ({sid}): vs forward_track={diff_ft:.3e}, vs disk_wav={diff_wav:.3e}", flush=True)
                    if diff_ft >= 1e-4 or diff_wav >= 1e-4:
                        raise RuntimeError(f"Parity check failed on {sid}: ft={diff_ft}, wav={diff_wav}")
                    parity_checks = [p for p in parity_checks if p["sample_id"] != sid]
                    parity_checks.append(
                        {"sample_id": sid, "diff_vs_forward_track": diff_ft, "diff_vs_disk_wav": diff_wav}
                    )

                y_noal, diag_noal = model.forward_track(x_t, s_raw_t, chunk_sec=chunk_sec, overlap_ratio=0.5)
                if not torch.isfinite(y_noal).all():
                    raise ValueError(f"Non-finite E5_no_align for {sid}")
                outputs["E5_no_align"] = y_noal

                batch_audio[sid] = {
                    arm: quantize_pcm16_in_memory(outputs[arm].squeeze(0).cpu().numpy().T)
                    for arm in ALL_ARMS
                }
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
                del x_t, s_t, s_raw_t, c_t, outputs, y_noal

        model.to("cpu")
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        # --- B. Spectral + 15 Guards + Reverb MSD on CPU ---
        def score_mem_clip(item: tuple[int, dict]) -> list[dict]:
            _, rec = item
            sid = rec["sample_id"]
            src = rec["source_id"]
            frames = int(rec["frames"])
            degs = rec["degradations"]
            is_rev = bool(set(degs) & REVERB_SET)
            active = [d for d in degs if d not in REVERB_SET]

            c, cm, ref_mel = clean_ref_cache(rec["paths"]["clean"], frames)
            x = read_wav_f32(ROOT / rec["paths"]["input"], frames)
            xm = x.mean(axis=1)

            clip_rows: list[dict] = []
            for arm in ALL_ARMS:
                y = i16_to_f32(batch_audio[sid][arm])
                ym = y.mean(axis=1)
                ssim, kl = spectral_scores(ref_mel, y.T)
                details = evaluate_fn(cm, xm, ym, active, c, x, y)
                errors = {}
                for deg, fields in details.items():
                    val = fields.get("abs_error_after", fields.get("cosine_abs_error_after"))
                    if val is not None and np.isfinite(val):
                        errors[deg] = float(val)
                msd_val = float(attr_eval.modulation_spectrum_distance(cm, ym, fs=SR)) if is_rev else None
                clip_rows.append(
                    {
                        "sample_id": sid,
                        "source_id": src,
                        "arm": arm,
                        "ssim": float(ssim),
                        "kl1000": float(kl),
                        "msd": msd_val,
                        "errors": errors,
                    }
                )
            return clip_rows

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for clip_rows in pool.map(score_mem_clip, batch):
                for r in clip_rows:
                    spec_map[(r["sample_id"], r["arm"])] = r

        # --- C. CLAP Embeddings on GPU ---
        move_clap(clap_model, device_str)
        clap_inputs: list[np.ndarray] = []
        clap_targets: list[tuple[str, int]] = []
        for _, rec in batch:
            sid = rec["sample_id"]
            c_idx = id_to_idx[sid]
            st_c, ln_c = clap_window(int(rec["frames"]))
            for arm in ALL_ARMS:
                y_mono = i16_to_f32(batch_audio[sid][arm])[st_c : st_c + ln_c].mean(axis=1)
                clap_inputs.append(resample_poly(y_mono, 160, 147))
                clap_targets.append((arm, c_idx))

        with torch.inference_mode():
            emb_parts = []
            for cs in range(0, len(clap_inputs), 8):
                emb_parts.append(clap_model.get_audio_embedding_from_data(clap_inputs[cs : cs + 8], use_tensor=False))
            emb_all = np.concatenate(emb_parts, axis=0).astype(np.float64)
        if not np.isfinite(emb_all).all():
            raise ValueError("Non-finite CLAP embeddings in streaming batch")
        for (arm, c_idx), vec in zip(clap_targets, emb_all, strict=True):
            embeddings[arm][c_idx] = vec
        move_clap(clap_model, "cpu")
        del clap_inputs, emb_parts, emb_all

        # --- D. Audiobox PQ on GPU ---
        move_audiobox(predictor, device_str)
        pq_items: list[tuple[str, int, np.ndarray]] = []
        for _, rec in batch:
            sid = rec["sample_id"]
            c_idx = id_to_idx[sid]
            for arm in ALL_ARMS:
                pq_items.append((arm, c_idx, batch_audio[sid][arm]))
        pi = 0
        bs = max(1, int(args.pq_batch_size))
        while pi < len(pq_items):
            sub = pq_items[pi : pi + bs]
            try:
                inputs = [{"path": torch.from_numpy(i16_to_f32(arr).T.copy()), "sample_rate": SR} for _, _, arr in sub]
                preds = predictor.forward(inputs)
                for (arm, c_idx, _), pred in zip(sub, preds, strict=True):
                    pq_scores[arm][c_idx] = float(pred["PQ"])
                pi += len(sub)
            except RuntimeError as exc:
                if "out of memory" in str(exc).lower() and bs > 1:
                    bs = 1
                    torch.cuda.empty_cache()
                    print("  CUDA OOM in Audiobox PQ; falling back to batch_size=1", flush=True)
                else:
                    raise
        move_audiobox(predictor, "cpu")
        del pq_items

        # --- E. Flush Atomic Checkpoints & Release Batch Audio ---
        del batch_audio
        gc.collect()

        save_json(args.out_dir / "spectral.json", list(spec_map.values()))
        save_json(args.out_dir / "pq.json", {"ids": ids, "scores": pq_scores})
        tmp_npz = (args.out_dir / "clap_embeddings.npz").with_suffix(".npz.part")
        with tmp_npz.open("wb") as stream:
            np.savez(stream, ids=np.array(ids), **embeddings)
        tmp_npz.replace(args.out_dir / "clap_embeddings.npz")

        ordered_rows = [rows_by_id[r["sample_id"]] for r in manifest if r["sample_id"] in rows_by_id]
        meta_obj = {
            "ckpt": str(args.ckpt),
            "ckpt_epoch": ckpt.get("epoch"),
            "inference_config": cfg,
            "arms": list(ALL_ARMS),
            "elapsed_sec": round(time.time() - t0, 1),
            "parity_checks": parity_checks,
            "per_sample": ordered_rows,
        }
        if len(ordered_rows) == len(manifest):
            meta_obj["e5_summary_diag"] = {
                "n_clips": len(ordered_rows),
                "lag_nonzero_count": int(sum(1 for r in ordered_rows if r["lag_samples"] != 0)),
                "lag_abs_samples_mean": float(np.mean([abs(r["lag_samples"]) for r in ordered_rows])),
                "lag_abs_samples_p95": float(np.percentile([abs(r["lag_samples"]) for r in ordered_rows], 95)),
                "lag_abs_samples_max": int(max(abs(r["lag_samples"]) for r in ordered_rows)),
                "lag_abs_ms_mean": float(np.mean([abs(r["lag_ms"]) for r in ordered_rows])),
                "lag_abs_ms_p95": float(np.percentile([abs(r["lag_ms"]) for r in ordered_rows], 95)),
                "corr_peak_mean": float(np.mean([r["corr_peak"] for r in ordered_rows])),
                "cos_ps_energy_mean": float(np.mean([r["cos_ps_energy"] for r in ordered_rows])),
                "cos_ps_b0_mean": float(np.mean([r["cos_ps_b0"] for r in ordered_rows])),
                "cos_ps_b1_mean": float(np.mean([r["cos_ps_b1"] for r in ordered_rows])),
                "cos_ps_b2_mean": float(np.mean([r["cos_ps_b2"] for r in ordered_rows])),
                "cos_ps_b3_mean": float(np.mean([r["cos_ps_b3"] for r in ordered_rows])),
                "cancel_lt02_all_mean": float(np.mean([r["cancel_lt02_all"] for r in ordered_rows])),
                "cancel_lt02_active_gp05_mean": float(np.mean([r["cancel_lt02_active_gp05"] for r in ordered_rows])),
            }
        save_json(meta_path, meta_obj)

        free_now = shutil.disk_usage("d:/").free / 1e6
        print(
            f"Batch {b_idx + 1}/{n_batches} done ({len(ordered_rows)}/{len(target_manifest)} clips) "
            f"in {time.time() - bt0:.1f}s (total {time.time() - t0:.1f}s) | D:\\ free = {free_now:.1f} MB",
            flush=True,
        )
        if free_now < 500.0:
            raise RuntimeError(f"Aborting: D:\\ free space dropped below 500 MB ({free_now:.1f} MB)")

    print(f"DONE streaming pass in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
