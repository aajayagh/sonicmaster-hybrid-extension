"""Rebuild the 35-condition Dev panel from the archived panel and two WRP runs."""

import argparse
import csv
import io
import json
from pathlib import Path

import numpy as np

from .assets import ROOT
from .cross_report import ALL, TREATMENT_ORDER, comparison_rows, pinned
from .cross_score import PARENTS
from .cross_screen import ranked_methods
from .evaluate import EXPECTED, FIELDS, METRICS, cohort, validate_measurements
from .expanded_report import csvfile, require, stats

ARCHIVE = ROOT / "docs/integration/four"
WRP = ROOT / "docs/integration/wrp"
PANEL_SHA = "b3ae06c89ab0c7b20651c2968357d7fda197357d101ffae99e4cdb8f89b31d68"
SCORES_SHA = "a357cf6fd83bd6f080c6970c5ee32b6f83b2772ab1035d2b50a20631e84b55bb"
NEW = {p + "_wrp_eq_m2": (p, "WRP_EQ_M2") for p in PARENTS}
METHODS = {**ALL, **NEW}
ORDER = (*TREATMENT_ORDER, "WRP_EQ_M2")


def validate(rows, scores, previous):
    """Pair each WRP waveform once with the correct source, clip and restoration."""
    require(len(scores) == len(rows) * len(NEW), "Incomplete WRP panel")
    seen = {r["pcm_sha256"] for r in previous}
    for i, row in enumerate(rows):
        measurements, hashes = {}, {}
        for j, (key, (parent, mode)) in enumerate(NEW.items()):
            rec = scores[i * len(NEW) + j]
            require(
                rec["sample_id"] == row["sample_id"]
                and rec["source_id"] == row["source_id"]
                and rec["method"] == key
                and rec["parent"] == parent
                and rec["controller"] == mode
                and rec["kind"] == "blind",
                "Mismatched WRP pair on " + row["sample_id"],
            )
            hashes[key] = rec["pcm_sha256"]
            require(hashes[key] not in seen, "Duplicate WRP waveform")
            seen.add(hashes[key])
            measurements[key] = {
                k: int(rec[k]) if k == "above_full_scale" else float(rec[k]) for k in FIELDS
            }
        validate_measurements(measurements, hashes, row, NEW)


def rebuild():
    rows = cohort()
    old = list(csv.DictReader(io.StringIO(pinned(ARCHIVE / "paired.csv", PANEL_SHA))))
    new = list(csv.DictReader(io.StringIO(pinned(WRP / "scores.csv", SCORES_SHA))))
    validate(rows, new, old)
    panel = old + new
    lookup = {(r["sample_id"], r["method"]): r for r in panel}
    require(len(lookup) == len(panel) == len(rows) * len(METHODS), "Unbalanced Dev panel")
    values = {
        k: np.array(
            [
                [float(lookup[row["sample_id"], k][m]) for m in (*METRICS, "peak")]
                for row in rows
            ]
        )
        for k in METHODS
    }
    means, effects = stats(rows, values, arms=METHODS)
    archive = json.loads((ARCHIVE / "summary.json").read_text())
    require(
        means[: len(ALL)] == archive["means"]
        and {k: v for k, v in effects.items() if k in ALL} == archive["effects"],
        "Historical results changed",
    )
    ranked = ranked_methods()
    require(
        len(ranked) == 56
        and {r["method"] for r in ranked[:5]} == set(ORDER)
        and ranked[4]["method"] == ORDER[-1],
        "Revisit the D028 selection",
    )
    report = dict(
        protocol="D028A-D014A-Dev-v1",
        clips=len(rows),
        songs=len({r["source_id"] for r in rows}),
        observations=len(panel),
        new_observations=len(new),
        manifest=EXPECTED,
        prior_panel_sha256=PANEL_SHA,
        wrp_sha256=SCORES_SHA,
        bootstrap=dict(unit="song", draws=10000, seed=203),
        means=means,
        effects=effects,
        selection=ranked[:5],
    )
    return report, panel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    report, panel = rebuild()
    out.mkdir(parents=True, exist_ok=False)
    csvfile(out / "paired.csv", panel)
    csvfile(out / "means.csv", report["means"])
    csvfile(out / "comparisons.csv", list(comparison_rows(report, ORDER)))
    csvfile(out / "selection.csv", report["selection"])
    (out / "summary.json").write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
    print(len(panel), "observations,", len(report["means"]), "conditions")
