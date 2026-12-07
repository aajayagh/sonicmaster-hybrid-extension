"""Verify every FLAC in the delivered dataset on Kaggle before handoff."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf
from scripts.v36.inference import BLIND, sha


def run(ref, dataset_version):
    (pointer,) = Path("/kaggle/input").rglob("v36_dataset.json")
    md = json.loads(pointer.read_text())
    manifest = pointer.parent / "a0_manifest.csv"
    references = Path("artifacts/v36/val/val_manifest.csv")
    if (
        md["ref"] != ref
        or dataset_version < 1
        or md["kind"] not in ("gt", "blind")
        or sha(references) != md["official_val_manifest_sha256"]
        or sha(manifest) != md["manifest_sha256"]
    ):
        raise ValueError("Manifest checksum mismatch")
    val = {r["sample_id"]: r for r in csv.DictReader(references.open())}
    rows = list(csv.DictReader(manifest.open()))
    files = list(pointer.parent.rglob("*.flac"))
    by_id = {p.stem: p for p in files}
    if (
        len(rows) != 3500
        or len(files) != 3500
        or set(by_id) != set(val)
        or {r["sample_id"] for r in rows} != set(val)
    ):
        raise ValueError("Dataset membership mismatch")
    frames = Counter()
    min_peak = 32768
    for r in rows:
        sid = r["sample_id"]
        p = by_id[sid]
        original = val[sid]
        if (
            p.relative_to(pointer.parent).as_posix() != r["path"]
            or original["source_id"] != r["source_id"]
            or r["prompt"] != (original["prompt"] if md["kind"] == "gt" else BLIND)
            or r["sha256"] != sha(p)
        ):
            raise ValueError("Content or registration mismatch for " + sid)
        with sf.SoundFile(p) as wav:
            if (wav.subtype, wav.channels, wav.samplerate, wav.frames) != (
                "PCM_16",
                2,
                44100,
                int(r["frames"]),
            ):
                raise ValueError("Invalid format for " + sid)
            pcm = wav.read(dtype="int16", always_2d=True)
        if hashlib.sha256(pcm.tobytes()).hexdigest() != r["pcm_sha256"] or not np.any(
            pcm
        ):
            raise ValueError("Different or silent PCM for " + sid)
        frames[len(pcm)] += 1
        min_peak = min(min_peak, int(np.abs(pcm.astype("int32")).max()))
    receipt = {
        "kind": md["kind"],
        "ref": md["ref"],
        "dataset_version": dataset_version,
        "n_files": len(files),
        "n_sources": len({r["source_id"] for r in rows}),
        "manifest_sha256": sha(manifest),
        "val_manifest_sha256": sha(references),
        "frame_counts": dict(frames),
        "min_peak_pcm": min_peak,
        "nonfinite_files": 0,
        "silent_files": 0,
        "complete": True,
        "pcm_format": "FLAC signed PCM_16, stereo 44100 Hz; all decoded hashes verified",
    }
    Path("/kaggle/working/val_dataset_readback.json").write_text(
        json.dumps(receipt, indent=2) + "\n"
    )
    print("Validated", receipt["n_files"], "FLACs", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", required=True)
    parser.add_argument("--dataset-version", type=int, required=True)
    args = parser.parse_args()
    run(args.ref, args.dataset_version)
