"""Compute paired factorial effects for the guard diagnostics from C3c."""
from __future__ import annotations

import argparse
from collections import defaultdict
from itertools import product
from math import factorial
from pathlib import Path

import numpy as np

from scripts.extension.v5_c3c_harm import read, write_csv, write_json
from scripts.extension.v5_c3c_probe import RUN


BITS = tuple("".join(bits) for bits in product("01", repeat=3))
NAMES = ("magnitude", "phase", "residual")


def difference(losses, index, key):
    return losses[key[:index] + "1" + key[index + 1:]] - losses[key]


def effects(losses):
    base = dict(baseline=losses["000"], full=losses["111"], total=losses["111"] - losses["000"])
    for index, name in enumerate(NAMES):
        increments = {key: difference(losses, index, key) for key in BITS if key[index] == "0"}
        for key, value in increments.items():
            base[f"{name}_from_{key}"] = value
        base[f"{name}_shapley"] = sum(
            value * factorial(key.count("1")) * factorial(2 - key.count("1")) / 6
            for key, value in increments.items()
        )
    for indices, name in (((0, 1), "magnitude_phase"), ((0, 2), "magnitude_residual"),
                          ((1, 2), "phase_residual")):
        a, b = indices
        third = 3 - a - b
        for active in "01":
            key = ["0"] * 3
            key[third] = active
            left = difference(losses, a, "".join(key))
            key[b] = "1"
            right = difference(losses, a, "".join(key))
            base[f"{name}_third_{active}"] = right - left
    base["three_way"] = base["magnitude_phase_third_1"] - base["magnitude_phase_third_0"]
    assert abs(sum(base[f"{name}_shapley"] for name in NAMES) - base["total"]) < 1e-10
    return base


def summarize(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["metric"], row["encoding"])].append(row)
    out = {}
    for (metric, encoding), selected in grouped.items():
        sources = sorted({r["source_id"] for r in selected})
        indices = np.searchsorted(sources, [r["source_id"] for r in selected])
        n = np.bincount(indices)
        draws = np.random.default_rng(42).multinomial(len(sources), np.full(len(sources), 1 / len(sources)), size=10_000)
        counts = draws @ n
        keys = list(selected[0])[4:]
        out[f"{metric}/{encoding}"] = dict(clips=len(selected), sources=len(sources), estimates={})
        estimates = out[f"{metric}/{encoding}"]["estimates"]
        for key in keys:
            values = np.array([r[key] for r in selected])
            b = (draws @ np.bincount(indices, weights=values)) / counts
            estimates[key] = {"mean": float(values.mean()), "ci95": np.quantile(b, [.025, .975]).tolist(),
                              "positive_fraction": float((values > 0).mean())}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    root = args.run / "c3c"
    registry = read(root / "registry.json")["val_manifest.csv"]["rows"]
    reg = {row["sample_id"]: row for row in registry}
    targets = set(read(root / "smoke_ids.json")) if args.smoke else set(reg)
    files = (root / "smoke").glob("*.json") if args.smoke else (root / "telemetry").glob("shard_*/*.json")
    cases = [read(p) for p in files if p.name != "protocol.json"]
    assert len(cases) == len(targets) and {c["sample_id"] for c in cases} == targets
    rows = []
    for c in cases:
        sid = c["sample_id"]
        combinations = c["factorial"]
        assert set(BITS) <= set(combinations)
        for metric in set(reg[sid]["degradations_specifics"].split(";")) & {"bright", "clip"}:
            clean = c["references"]["clean"][metric]
            for encoding in ("float", "pcm16"):
                losses = {k: abs(combinations[k][encoding][metric] - clean) for k in BITS}
                rows.append(dict(sample_id=sid, source_id=c["source_id"], metric=metric, encoding=encoding,
                                 **effects(losses)))
    target = args.run / ("c3d_smoke" if args.smoke else "c3d_guard_diagnostics")
    target.mkdir(exist_ok=True)
    write_csv(target / "effects.csv", rows)
    write_json(target / "interaction_ci.json", summarize(rows))
    print(f"Wrote {len(rows)} diagnostic contrasts in {target}", flush=True)


if __name__ == "__main__":
    main()
