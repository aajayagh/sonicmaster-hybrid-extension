"""Score follow-up exports; reuse the frozen Dev baselines by sample ID."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
V4 = ROOT / "artifacts/10_extension/v4"
OUT = V4 / "a1_followup"
RECHECK = V4 / "matched_dev_recheck"
REVERB = {"small", "big", "mix", "real"}


def records(dataset):
    folder = OUT / dataset
    if dataset == "dsp_only":
        manifest = json.loads((RECHECK / "manifest.json").read_text("utf-8"))
        arms = ("input", "dsp_only")
    elif dataset == "vocal":
        manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
        arms = ("vocal_mask", "constant_mix")
    else:
        manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
        arms = ("input", "dsp", "A0", "A1") if dataset == "medley" else ("input", "A0", "v3_label", "A1")
    listing = []
    for row in manifest:
        sid = row["sample_id"]
        if dataset == "dsp_only":
            input_path = ROOT / row["paths"]["input"]
            clean = ROOT / row["paths"]["clean"]
            paths = {"input": input_path, "dsp_only": folder / "out_wav" / f"{sid}.wav"}
        elif dataset == "vocal":
            input_path = ROOT / row["paths"]["input"]
            clean = ROOT / row["paths"]["clean"]
            paths = {arm: folder / arm / f"{sid}.wav" for arm in arms}
        else:
            clean = folder / "clean" / f"{row['source_id']}.wav"
            paths = {arm: folder / arm / f"{sid}.wav" for arm in arms}
            input_path = paths["input"]
        frame_count = row["frames"]
        if dataset in {"medley", "medley_extended"}:
            frame_count = min(frame_count, *(sf.info(p).frames for p in paths.values()))
        listing.append((row, frame_count, input_path, clean, paths))
    return listing


def audio(path, n):
    y, rate = sf.read(path, frames=n, dtype="float32", always_2d=True)
    if rate != 44100 or len(y) != n:
        raise ValueError(f"Extent mismatch: {path}")
    return np.repeat(y, 2, axis=1) if y.shape[1] == 1 else y


def save_json(path, obj):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf-8")
    temporary.replace(path)


def spectrum(listing, folder):
    from scripts.extension.eval_dev import logmel
    from scripts.extension.v4_runtime import spectral_scores
    from scripts.neural_codec_bypass.fallback_attributes import evaluator

    evaluate = evaluator()
    modulation_distance = evaluate.__globals__["modulation_spectrum_distance"]

    def score(item):
        row, n, x_path, clean, paths = item
        reference = audio(clean, n)
        x = audio(x_path, n)
        ref_mono = reference.mean(1)
        x_mono = x.mean(1)
        ref = logmel(ref_mono)
        active = [tag for tag in row["degradations"] if tag not in REVERB]
        is_reverb = bool(set(row["degradations"]) & REVERB)
        result = {}
        for arm, path in paths.items():
            signal = audio(path, n)
            ssim, kl = spectral_scores(ref, signal.T)
            mono = signal.mean(1)
            details = evaluate(ref_mono, x_mono, mono, active, reference, x, signal)
            guards = {}
            for tag, values in details.items():
                error = values.get("abs_error_after", values.get("cosine_abs_error_after"))
                if error is not None and np.isfinite(error):
                    guards[tag] = float(error)
            record = {"ssim": ssim, "kl1000": kl, "guard_errors": guards}
            if is_reverb:
                record["msd"] = float(modulation_distance(ref_mono, mono, fs=44100))
            result[arm] = record
        return row["sample_id"], result
    t0 = time.monotonic()
    results = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i, (sid, record) in enumerate(pool.map(score, listing), 1):
            results[sid] = record
            if i % 20 == 0 or i == len(listing):
                print(f"{folder.name} spectral {i}/{len(listing)} {time.monotonic()-t0:.1f}s", flush=True)
    save_json(folder / "spectral.json", results)


def score_pq(listing, folder):
    import torch
    from audiobox_aesthetics.infer import initialize_predictor

    torch.set_num_threads(3)
    predictor = initialize_predictor(str(ROOT / "tmp/rescore_failure_segments/audiobox_checkpoint.pt"))
    results = {row[0]["sample_id"]: {} for row in listing}
    needs = defaultdict(list)
    wave_paths = {}
    state_file = folder / "pq_progress.json"
    progress = json.loads(state_file.read_text("utf-8")) if state_file.is_file() else {}
    for row, n, _, _, paths in listing:
        for arm, path in paths.items():
            # Deduplicate identical decoded PCM on the shared scoring interval.
            arr = audio(path, n)
            key = hashlib.sha256(arr.tobytes()).hexdigest()
            needs[key].append((row["sample_id"], arm))
            wave_paths[key] = (path, n)
    pending = [key for key in needs if key not in progress]
    print(f"{folder.name} PQ {len(needs)} unique signals, {len(pending)} pending", flush=True)
    t0 = time.monotonic()
    for i in range(0, len(pending), 3):
        keys = pending[i:i+3]
        inputs = []
        for key in keys:
            path, n = wave_paths[key]
            inputs.append({"path": torch.from_numpy(audio(path, n).T.copy()), "sample_rate": 44100})
        predictions = predictor.forward(inputs)
        for key, pred in zip(keys, predictions, strict=True):
            progress[key] = float(pred["PQ"])
        if (i + 3) % 30 == 0 or i + 3 >= len(pending):
            save_json(state_file, progress)
            print(f"{folder.name} PQ {min(i+3,len(pending))}/{len(pending)} {time.monotonic()-t0:.1f}s", flush=True)
    for key, references in needs.items():
        for sid, arm in references:
            results[sid][arm] = progress[key]
    save_json(folder / "pq.json", results)


def score_fad(listing, folder):
    import torch
    from scripts.extension.v4_clap import matched_embeddings
    from scripts.extension.v4_rescore_dev import fad
    from scripts.extension.v4_rescore_perceptual import load_clap

    ids = [item[0]["sample_id"] for item in listing]
    frames = [item[1] for item in listing]
    baseline = np.load(RECHECK / "clap_embeddings.npz", allow_pickle=False)
    assert list(baseline["ids"]) == ids
    model = load_clap(torch, "cuda" if torch.cuda.is_available() else "cpu")
    result = {}
    with torch.inference_mode():
        for arm in ("input", "dsp_only"):
            paths = [item[4][arm] for item in listing]
            embedding = baseline[arm] if arm in baseline else matched_embeddings(model, paths, frames)
            result[arm] = fad(baseline["clean"].astype(np.float64), embedding.astype(np.float64))
            print(f"{arm} FAD-CLAP {result[arm]:.6f}", flush=True)
    save_json(folder / "fad.json", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("dsp_only", "vocal", "medley", "medley_extended"))
    parser.add_argument("metric", choices=("spectral", "pq", "fad"))
    opt = parser.parse_args()
    listing = records(opt.dataset)
    if opt.metric == "fad" and opt.dataset != "dsp_only":
        parser.error("FAD uses the cached common 280-clip protocol for DSP only")
    task = {"spectral": spectrum, "pq": score_pq, "fad": score_fad}[opt.metric]
    task(listing, OUT / opt.dataset)


if __name__ == "__main__":
    main()
