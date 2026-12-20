"""Recompute the historical validation screen separately from all paired Dev outcomes."""

import csv
import math
import statistics
import argparse
from pathlib import Path

from .assets import HANDOFF
from .expanded_report import csvfile, require


def ranked_methods():
    common = {}
    candidates = {}
    for run in ("D028A", "D028B", "D028C", "D028D"):
        root = HANDOFF / "reports" / run
        with (root / "rank19.csv").open() as fp:
            ranked = {r["method"]: r for r in csv.DictReader(fp)}
        data = (
            "19_deg_gain_vs_input_SM.csv" if run == "D028A" else "19_degradation_comparison.csv"
        )
        with (root / data).open() as fp:
            rows = list(csv.DictReader(fp))
        if run == "D028A":
            panel = {(r["kind"], r["metric"]) for r in rows}
            require(len(panel) == 19, "Unexpected historical panel")
        for name, row in ranked.items():
            subset = [
                r for r in rows if r["method"] == name and (r["kind"], r["metric"]) in panel
            ]
            obs = {(r["kind"], r["metric"]): r for r in subset}
            require(len(subset) == 19 and set(obs) == panel, "Incomplete comparator panel")
            gains = []
            for pair in sorted(panel):
                r = obs[pair]
                base = float(r["base_error"] if run == "D028A" else r["input_error"])
                gain = float(r["gain_vs_input_pct"])
                require(
                    base > 0 and abs(100 * (1 - float(r["mean_error"]) / base) - gain) < 1e-6,
                    "Historical gain mismatch",
                )
                if name in ("COPY", "E0_GENERIC", "D028_EQ_M2", "D028_EQ_M2_HALF"):
                    q = common.setdefault((name, pair), r)
                    require(
                        q["cases"] == r["cases"]
                        and abs(float(q["mean_error"]) - float(r["mean_error"])) < 1e-10,
                        "Historical controls differ",
                    )
                gains.append(gain)
            avg = statistics.mean(gains)
            require(
                math.isclose(avg, float(row["mean_gain_pct"]), abs_tol=1e-8), "Rank mismatch"
            )
            if (
                name in ("GT", "COPY", "E0_GENERIC")
                or row.get("role") == "LABEL_KNOWN_DIAGNOSTIC"
            ):
                continue
            key = name.removeprefix("D028_")
            record = dict(
                method=key,
                source=run,
                original_name=name,
                mean_reduction_pct=avg,
                median_reduction_pct=statistics.median(gains),
                categories_improved=sum(g > 0 for g in gains),
            )
            existing = candidates.setdefault(key, record)
            require(abs(existing["mean_reduction_pct"] - avg) < 1e-8, "Conflicting repeat")
    return sorted(candidates.values(), key=lambda r: -r["mean_reduction_pct"])


def screen():
    chosen = ranked_methods()[:4]
    require(
        [r["method"] for r in chosen] == ["EQ_M2", "EQ100_LEVEL_DYN", "EQ32", "EQ_BLEND"],
        "Revisit the historical selection before comparing methods",
    )
    return chosen


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    csvfile(a.out, screen())
