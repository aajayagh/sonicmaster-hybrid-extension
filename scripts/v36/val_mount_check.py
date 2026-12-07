"""Exercise the generation worker's mounted input and PCM path on Kaggle CPU."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from scripts.v36 import inference as inf
from scripts.v36.dev_infer import ROOT, save
from scripts.v36.val_infer import inputs, teacher_input


def check(shard, out):
    val = ROOT / "artifacts/v36/val"
    manifest = val / "val_manifest.csv"
    audit = json.loads((val / "clean_splits_audit.json").read_text())
    digest = inf.sha(manifest)
    if digest != audit["manifest_sha256"] or not audit["valid_for_a0"]:
        raise ValueError("Different validation roster on the worker")
    with manifest.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if int(r["shard"]) == shard]
    ready = json.loads((val / f"ready_s{shard}.json").read_text())
    mounted = inputs(shard, val, rows)
    native = json.loads((val / "native_input_refs.json").read_text())["rows"]
    counts = Counter()
    examples = {}
    for sid, (path, input_sha) in sorted(mounted.items()):
        x = teacher_input(path, sid)
        kind = "native" if sid in native else "parquet"
        counts[kind] += 1
        if kind not in examples:
            examples[kind] = {
                "sample_id": sid,
                "input_sha256": input_sha,
                "teacher_input_f32le_sha256": hashlib.sha256(
                    x.astype("<f4", copy=False).tobytes()
                ).hexdigest(),
            }
    if counts != {
        "native": ready["native_inputs"],
        "parquet": ready["hf_inputs"],
    } or set(mounted) != {r["sample_id"] for r in rows}:
        raise ValueError("Mounted input coverage differs from the verified shard")
    doc = {
        "shard": shard,
        "clips": len(mounted),
        "sources": len({r["source_id"] for r in rows}),
        "manifest_sha256": digest,
        "stage_receipt_sha256": inf.sha(val / f"ready_s{shard}.json"),
        "input_counts": dict(counts),
        "frames_per_clip": 1323000,
        "channels": 2,
        "sample_rate": inf.SR,
        "teacher_input_examples": examples,
        "a0_forward_calls": 0,
    }
    save(out, doc)
    print(
        "Verified mounted teacher inputs",
        doc["sources"],
        doc["clips"],
        dict(counts),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard", type=int, choices=range(5), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    check(args.shard, args.out)
