
"""Prepare the five source-disjoint folds for the C3e experiment."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts.extension.v5_c3c_harm import write_json

SPLIT = "artifacts/10_extension/v5/clean_retrain/clean_splits.json"
SPLIT_SHA = "3eb2470cd817cd0c0a2e2dbad953f6fe744a356ff510bdc9700525d26b954669"
SPLIT_REVISION = "32848d1"


def load_split():
    path = Path(SPLIT)
    original = path.read_bytes() if path.is_file() else subprocess.check_output(
        ["git", "show", f"{SPLIT_REVISION}:{SPLIT}"],
    )
    if hashlib.sha256(original).hexdigest() != SPLIT_SHA:
        raise ValueError("C3 split does not match the registered training receipt")
    return json.loads(original)


def source_hash(source_ids):
    return hashlib.sha256(("\n".join(source_ids) + "\n").encode("utf8")).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    split = load_split()
    training = sorted(split["train_sources"])
    validation = sorted(split["val_sources"])
    assert len(training) == len(set(training)) == 420
    assert len(validation) == len(set(validation)) == 80
    assert not set(training).intersection(validation)
    shuffled = np.random.default_rng(args.seed).permutation(training)
    folds = []
    for index, sources in enumerate(np.split(shuffled, 5)):
        held_out = sorted(sources.tolist())
        fit = sorted(set(training).difference(held_out))
        assert len(held_out) == 84 and len(fit) == 336
        folds.append(dict(fold=index, fit_sources=fit, held_out_sources=held_out,
                          fit_sha256=source_hash(fit), held_out_sha256=source_hash(held_out)))
    assert sorted(s for fold in folds for s in fold["held_out_sources"]) == training
    args.out.mkdir(parents=True, exist_ok=True)
    write_json(args.out / "folds.json",
               dict(split_sha256=SPLIT_SHA, val_sha256=source_hash(validation),
                    seed=args.seed, folds=folds, fit_clips_per_fold=2352,
                    held_out_clips_per_fold=588, render_target="2940 train crops"))
    print("C3e fold roster ready: 5 × 84 held-out sources, no overlap with validation", flush=True)


if __name__ == "__main__":
    main()
