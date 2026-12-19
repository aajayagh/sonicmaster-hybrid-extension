"""Cross-check the paper's Dev panel, decisions and confidence intervals without audio."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .assets import ROOT
from .engine import accept_v3
from .evaluate import ARMS, EXPECTED, MANIFEST
from .report import KEYS, read_panel, table

RESULTS = ROOT / "docs/integration"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check(folder, paper):
    rows, values, routes = read_panel(folder / "paired.csv")
    summary = json.loads((folder / "summary.json").read_text())
    effects = json.loads((folder / "effects.json").read_text())
    with (folder / "routing.csv").open() as f:
        decisions = list(csv.DictReader(f))
    ids = np.array([r["source_id"] for r in rows])
    sources = sorted(set(ids))
    require(
        len(rows) == summary["n"] == 280 and len(sources) == summary["sources"] == 40,
        "Wrong sample count",
    )
    require(len(decisions) == len(rows) and summary["manifest"] == EXPECTED, "Wrong manifest")
    require(routes == summary["routes"] == effects["counts"], "Conflicting routing counts")
    pilot = json.loads((MANIFEST.parent.parent / "pilot_splits.json").read_text())["pilot"]
    require(set(sources) == set(pilot["test_sources"]), "Unexpected development sources")
    for key, count in [
        ("train_sources", 400),
        ("val_sources", 80),
        ("locked_confirm_sources", 280),
    ]:
        require(len(set(pilot[key])) == count and set(sources).isdisjoint(pilot[key]), key)
    for src in sources:
        require(
            Counter(len(r["degradations"]) for r in rows if r["source_id"] == src)
            == {1: 4, 2: 2, 3: 1},
            src,
        )

    selected, historical, mismatch = {}, [], []
    for r, t in zip(rows, decisions, strict=True):
        sid = r["sample_id"]
        require((sid, r["source_id"]) == (t["sample_id"], t["source_id"]), sid)
        d = {k: float(t[k]) for k in ["guard_s", "d_kl", "d_mod"]}
        require(np.isfinite(list(d.values())).all(), sid)
        selected[sid] = "v3_d028" if accept_v3(d) else "v4_d028"
        require(selected[sid] == t["route"], sid)
        # The archived blind export used the A0 file on fallback.
        old = r["sha256"]["v3_blind"] != r["sha256"]["A0"]
        historical.append(old)
        if old != accept_v3(d):
            mismatch.append(sid)
    with (folder / "paired.csv").open() as f:
        for rec in csv.DictReader(f):
            require(rec["route"] == selected[rec["sample_id"]], rec["sample_id"])
            require(
                (float(rec["peak"]) > 1) == (int(rec["above_full_scale"]) > 0),
                "Inconsistent headroom count",
            )
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "paired.tex"
        table(values, path)
        require(path.read_text() == (paper / "tables/paired.tex").read_text(), "Table 1 differs")
    idx = np.random.default_rng(203).integers(0, len(sources), size=(10000, len(sources)))

    def compare(lhs, rhs, recorded):
        diff = values[lhs][:, :3] - values[rhs][:, :3]
        songs = np.array([diff[ids == s].mean(0) for s in sources])
        bounds = np.percentile(songs[idx].mean(1), [2.5, 97.5], axis=0)
        np.testing.assert_allclose(
            [recorded[m] for m in KEYS], np.vstack([diff.mean(0), bounds]).T, rtol=0, atol=1e-11
        )

    for arm in ARMS:
        np.testing.assert_allclose(
            [summary["means"][arm][m] for m in KEYS], values[arm][:, :3].mean(0), rtol=0, atol=1e-11
        )
        require((values[arm][:, 3] > 1).sum() == summary["peaks_over_one"][arm], arm)
        compare("hybrid", arm, summary["hybrid_minus"][arm])
    for label, numbers in effects["intervals"].items():
        compare(*label.split(" - "), numbers)

    change = values["hybrid"][:, 1] - values["route_only"][:, 1]
    worst = int(change.argmax())
    historical = np.asarray(historical)

    # Sensitivity analysis uses the current audio arms and the archive's choice only.
    def reselect(left, right):
        mean = np.where(historical[:, None], values[left], values[right])[:, :3].mean(0)
        return dict(zip(KEYS, map(float, mean)))

    return dict(
        clips=len(rows),
        sources=len(sources),
        observations=len(rows) * len(ARMS),
        routes=routes,
        prior_v3_non_A0=int(historical.sum()),
        changed_ids=mismatch,
        fixed_prior_selection={
            "route_only": reselect("v3", "v4"),
            "hybrid": reselect("v3_d028", "v4_d028"),
        },
        kl_increases=int((change > 0).sum()),
        largest_increase=rows[worst]["sample_id"],
        degradations=rows[worst]["degradations"],
        kl_before=float(values["route_only"][worst, 1]),
        kl_after=float(values["hybrid"][worst, 1]),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, default=RESULTS)
    p.add_argument("--paper", type=Path, default=ROOT / "docs/report_sc203")
    args = p.parse_args()
    print(json.dumps(check(args.results, args.paper), indent=2, allow_nan=False))
