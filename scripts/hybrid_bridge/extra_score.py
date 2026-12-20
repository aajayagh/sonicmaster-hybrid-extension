"""Render supplemental conditions on the same locked Dev pairs."""

import argparse
import json
import time
from pathlib import Path

import torch
from .__main__ import read_wav, stats
from .evaluate import cohort, EXPECTED, score, logmel
from .assets import pcm_sha, sha
from .engine import Bridge
from .versions import HEAD_SHA, global_head, phase_versions, labelled, variants


def measure(b, head, data, stems, r):
    sid = r["sample_id"]

    def load(key):
        prefix = r["source_id"] if key == "clean" else sid
        raw = (data / f"{prefix}_{key}.wav").read_bytes()
        if sha(raw) != r["sha256"][key]:
            raise ValueError(f"Unverified {key}: {sid}")
        return read_wav(raw, r["frames"])

    x, s = load("input"), load("A0")
    labels, tags = labelled(x, s, r["degradations"], sid, stems)
    states, gates = phase_versions(b, x, s, head)
    signals = dict(variants({"A0": s, **labels, **states}))
    # Reference is read only after generating every supplemental waveform.
    clean = load("clean")
    m, rms = logmel(clean.mean(0)), stats(clean)["rms"]
    return dict(
        sample_id=sid,
        source_id=r["source_id"],
        frames=r["frames"],
        manifest=EXPECTED,
        assets={**b.hashes, "global_head.pt": HEAD_SHA},
        trace={"labels": tags, "phase": gates},
        scores={k: score(y, m, rms) for k, y in signals.items()},
        pcm_sha256={k: pcm_sha(y) for k, y in signals.items()},
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "stems", "head", "out"):
        p.add_argument("--" + key, required=True, type=Path)
    p.add_argument("--shards", type=int, default=1)
    p.add_argument("--index", type=int, default=0)
    args = p.parse_args()
    if not 0 <= args.index < args.shards:
        p.error("Invalid shard")
    torch.set_num_threads(2)
    torch.manual_seed(0)
    b = Bridge()
    head = global_head(args.head, b.device)
    args.out.mkdir(parents=True, exist_ok=True)
    for r in cohort()[args.index :: args.shards]:
        dest = args.out / (r["sample_id"] + ".json")
        if dest.exists():
            raise FileExistsError(dest)
        start = time.monotonic()
        rec = measure(b, head, args.data, args.stems, r)
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, allow_nan=False) + "\n")
        tmp.rename(dest)
        print(
            dest.stem,
            rec["trace"]["labels"]["v2_pa1"],
            rec["trace"]["labels"]["v3_label"],
            round(time.monotonic() - start, 1),
            flush=True,
        )


if __name__ == "__main__":
    main()
