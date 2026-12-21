"""Check the full-clip D032 panel and the printed results without audio."""

import csv

import numpy as np

from .d032_report import DATA, NEW, OLD, ROOT, build, comparisons, panel


def test_regenerate_d032(tmp_path):
    build(tmp_path)
    for path in [
        DATA / "means.csv",
        DATA / "comparisons.csv",
        ROOT / "docs/report_sc203/tables/d032.tex",
    ]:
        assert (tmp_path / path.name).read_text() == path.read_text()


def test_d032_sources_and_peaks():
    for path, methods in (("eq_repeat.csv", OLD), ("noeq_reflect.csv", NEW)):
        with (DATA / path).open(newline="") as f:
            scores = list(csv.DictReader(f))
        assert len(scores) == len({r["pcm_sha256"] for r in scores}) == 1680
        assert {r["method"] for r in scores} == set(methods)
        for row in scores:
            parent, controller = row["method"].split("_", 1)
            assert (row["parent"], row["controller"], row["kind"]) == (
                parent,
                controller.upper(),
                "blind",
            )
            assert (float(row["peak"]) > 1) == (int(row["above_full_scale"]) > 0)
    values = panel()
    assert all(x.shape == (280, 4) and np.isfinite(x).all() for x in values.values())
    assert max(values, key=lambda m: values[m][:, 0].mean()) == "v4_d032_c_noeq_reflect"
    assert min(values, key=lambda m: values[m][:, 1].mean()) == "v4_d032_b_noeq_reflect"
    assert [
        sum(np.count_nonzero(values[m][:, 3]) for m in methods)
        for methods in (OLD, NEW)
    ] == [1319, 1120]
    for m in NEW:
        over = values[m][:, 3]
        parent = values[m[:2]][:, 3]
        assert np.count_nonzero(over) > np.count_nonzero(parent)
        assert over.sum() < parent.sum()


def test_d032_paired_conclusions():
    paired = list(comparisons(panel()))
    assert len(paired) == 36
    stable = set(NEW)
    for r in paired:
        sign = 1 if r["metric"] == "ssim" else -1
        m = r["method"]
        if r["anchor"] == m[:2]:
            assert r["ci_low"] < 0 < r["ci_high"]
            if min(sign * r["omit_min"], sign * r["omit_max"]) <= 0:
                stable.discard(m)
            improved = m.startswith("v4") and not (
                m.startswith("v4_d032_a") and r["metric"] == "abs_rms_db"
            )
            assert (sign * r["delta"] > 0) == improved
        else:
            assert r["anchor"] == m.removesuffix("_noeq_reflect")
            assert min(sign * r["ci_low"], sign * r["ci_high"]) > 0
    assert stable == {"v4_d032_b_noeq_reflect"}


def test_d032_fixed_padding_subset():
    # This control has only one full clip per song and must stay outside the panel.
    with (DATA / "eq_reflect_subset.csv").open(newline="") as f:
        control = list(csv.DictReader(f))
    with (DATA / "noeq_reflect.csv").open(newline="") as f:
        current = {
            (r["sample_id"], r["method"]): float(r["kl1000"]) for r in csv.DictReader(f)
        }
    clips = [
        f"{s}_deg{i % 7 + 1}"
        for i, s in enumerate(sorted({key.split("_")[0] for key, _ in current}))
    ]
    assert len(control) == 240
    draws = np.random.default_rng(203).integers(0, 40, (10000, 40))
    decreases = []
    for old, m in zip(OLD, NEW, strict=True):
        scores = {
            r["sample_id"]: float(r["kl1000"])
            for r in control
            if r["method"] == old + "_eq_reflect"
        }
        assert set(scores) == set(clips)
        diff = np.array([scores[c] - current[c, m] for c in clips])
        assert np.percentile(diff[draws].mean(axis=1), 2.5) > 0
        decreases.append(round(diff.mean(), 3))
    assert decreases == [0.540, 0.546, 0.489, 0.676, 0.688, 0.606]


def test_d032_individual_clips():
    data = panel()
    for arm, count, samples in (("b", 63, 118472), ("c", 58, 107802)):
        scores = data[f"v4_d032_{arm}_noeq_reflect"]
        diff = (scores[:, :3] - data["v4"][:, :3]) * [1, -1, -1]
        assert (diff > 0).all(axis=1).sum() == count
        assert scores[:, 3].sum() == samples
    assert data["v4"][:, 3].sum() == 147381
