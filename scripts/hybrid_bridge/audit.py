"""Cross-check the paper's Dev panel, decisions and confidence intervals without audio."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .assets import ROOT
from .engine import RECIPES, accept_v3
from .evaluate import ARMS, EXPECTED, MANIFEST, summarize
from .report import KEYS, read_panel, table

RESULTS = ROOT / "docs/integration"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check(folder, paper):
    rows, values = read_panel(folder / "paired.csv")
    summary = json.loads((folder / "summary.json").read_text())
    effects = json.loads((folder / "effects.json").read_text())
    with (folder / "diagnostics.csv").open() as f:
        decisions = list(csv.DictReader(f))
    ids = np.array([r["source_id"] for r in rows])
    sources = sorted(set(ids))
    require(
        len(rows) == summary["n"] == 280 and len(sources) == summary["sources"] == 40,
        "Wrong sample count",
    )
    require(len(decisions) == len(rows) and summary["manifest"] == EXPECTED, "Wrong manifest")
    require(summary["observations"] == 2800, "Unexpected observation count")
    require(
        (effects["unit"], effects["draws"], effects["seed"]) == ("song", 10000, 203),
        "Wrong uncertainty protocol",
    )
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "rebuilt"
        # Validation here also covers every PCM digest, checkpoint identity and V3 fallback.
        summarize(output, rows, folder / "records.jsonl", quiet=True)
        for name in ("diagnostics.csv", "paired.csv", "summary.json"):
            require(
                (output / name).read_text() == (folder / name).read_text(),
                f"{name} differs from records",
            )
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

    counts, historical, mismatch = Counter(), [], []
    for r, t in zip(rows, decisions, strict=True):
        sid = r["sample_id"]
        require((sid, r["source_id"]) == (t["sample_id"], t["source_id"]), sid)
        d = {k: float(t[k]) for k in ["guard_s", "d_kl", "d_mod"]}
        require(np.isfinite(list(d.values())).all(), sid)
        candidate = "DSP" if accept_v3(d) else "A0"
        require(t["v3_source"] == candidate, sid)
        counts[candidate] += 1
        # The archived blind export used the A0 file on fallback.
        old = r["sha256"]["v3_blind"] != r["sha256"]["A0"]
        historical.append(old)
        if old != accept_v3(d):
            mismatch.append(sid)
    require(counts == summary["v3_sources"], "Inconsistent V3 composition")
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
            [summary["means"][arm][m] for m in KEYS],
            values[arm][:, :3].mean(0),
            rtol=0,
            atol=1e-11,
        )
        require((values[arm][:, 3] > 1).sum() == summary["peaks_over_one"][arm], arm)
    require(
        set(effects["intervals"]) == {f"{name} - {src}" for name, (src, _) in RECIPES.items()},
        "Invalid contrasts",
    )
    changes = {}
    for name, (parent, mode) in RECIPES.items():
        label = name + " - " + parent
        compare(name, parent, effects["intervals"][label])
        before, after = values[parent], values[name]
        delta = after - before
        worst = int(delta[:, 1].argmax())
        changes[name] = dict(
            parent=parent,
            controller=mode,
            ssim_decreases=int((delta[:, 0] < 0).sum()),
            kl_increases=int((delta[:, 1] > 0).sum()),
            level_error_decreases=int((delta[:, 2] < 0).sum()),
            new_peaks=int(((before[:, 3] <= 1) & (after[:, 3] > 1)).sum()),
            resolved_peaks=int(((before[:, 3] > 1) & (after[:, 3] <= 1)).sum()),
            largest_kl_increase=rows[worst]["sample_id"],
            degradations=rows[worst]["degradations"],
            kl_before=float(before[worst, 1]),
            kl_after=float(after[worst, 1]),
        )
    # A source contributes seven related observations. Check how much any one
    # source can shift the primary effects without refitting the methods.
    sensitivity = {}
    for base in ("v3", "v4"):
        delta = values[base + "_eq_m2"][:, :3] - values[base][:, :3]
        without = np.array([delta[ids != song].mean(axis=0) for song in sources])
        sensitivity[base] = {
            k: dict(
                minimum=float(without[:, i].min()),
                maximum=float(without[:, i].max()),
                excluded_at_minimum=str(sources[without[:, i].argmin()]),
                excluded_at_maximum=str(sources[without[:, i].argmax()]),
            )
            for i, k in enumerate(KEYS)
        }
    return dict(
        leave_one_song_out=sensitivity,
        clips=len(rows),
        sources=len(sources),
        observations=len(rows) * len(ARMS),
        v3_sources=counts,
        prior_v3_non_A0=sum(historical),
        changed_ids=mismatch,
        changes=changes,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, default=RESULTS)
    p.add_argument("--paper", type=Path, default=ROOT / "docs/report_sc203")
    args = p.parse_args()
    print(json.dumps(check(args.results, args.paper), indent=2, allow_nan=False))
