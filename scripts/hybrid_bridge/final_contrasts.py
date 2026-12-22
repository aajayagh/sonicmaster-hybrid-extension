"""Reproduce the supplementary V5 B comparisons on the frozen Final Test."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from .final_report import DATA, METHODS, METRICS, rows


def pq_changes(draws):
    """Contrast the two within-song PQ differences using identical song draws."""
    points = {
        (r["group"], r["method"], r["source_id"]): float(r["pq"])
        for r in rows("By-song-primary.csv")
    }
    sources = sorted({song for _, _, song in points})

    def shift(method):
        return np.array(
            [points["triple", method, s] - points["single", method, s] for s in sources]
        )

    for baseline in ("v4", "A0"):
        change = shift("v5_b") - shift(baseline)
        limits = np.percentile(change[draws].mean(axis=1), [2.5, 97.5])
        yield ("triple_minus_single", "pq", baseline, change.mean(), *limits)


def supplementary(bootstrap):
    """Use pooled FAD in each paired draw. Never bootstrap clip-level FAD."""
    spec = json.loads((DATA / "Provenance.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(bootstrap.read_bytes()).hexdigest()
    if digest != spec["evidence_sha256"]["bootstrap"]:
        raise ValueError("Expected the original frozen T4 bootstrap archive")
    with np.load(bootstrap, allow_pickle=False) as data:
        if data["names"].tolist() != list(METHODS) or data["metrics"].tolist() != list(
            METRICS
        ):
            raise ValueError("Unexpected order of systems or metrics")
        draws = data["draws"]
        pooled = data["overall"][:, :, list(METRICS).index("fad_clap")]
    if not np.array_equal(
        draws, np.random.default_rng(203).integers(0, 50, (10000, 50))
    ):
        raise ValueError("Incorrect song draw sequence")
    scores = {
        r["method"]: float(r["fad_clap"])
        for r in rows("Four-Metrics.csv")
        if r["group"] == "overall"
    }
    v5 = pooled[:, list(METHODS).index("v5_b")]
    for j, baseline in enumerate(METHODS):
        if baseline != "v5_b":
            delta = scores["v5_b"] - scores[baseline]
            limits = np.percentile(v5 - pooled[:, j], [2.5, 97.5])
            yield ("overall", "fad_clap", baseline, delta, *limits)
    yield from pq_changes(draws)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    values = list(supplementary(args.bootstrap))
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ("contrast", "metric", "baseline", "delta", "ci_low", "ci_high")
        )
        writer.writerows(values)
