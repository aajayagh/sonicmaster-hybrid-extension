"""Check both WRP branches, archived comparisons and independent song resampling."""

import csv
import json

import numpy as np
import pytest

from .assets import ROOT
from .cross_paper import check, table
from .cross_report import TREATMENT_ORDER, comparison_rows
from .evaluate import METRICS, cohort
from .expanded_report import csvfile
from .wrp_report import ARCHIVE, NEW, ORDER, WRP, rebuild, validate


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def panel():
    return rebuild()


def test_published_scores(panel, tmp_path):
    report, rows = panel
    assert len(rows) == 9800 and rows[:9240] == read(ARCHIVE / "paired.csv")
    assert len(report["effects"]) == 26 and check(report) == ORDER
    assert check(json.loads((ARCHIVE / "summary.json").read_text())) == TREATMENT_ORDER
    for name, data in (
        ("comparisons", list(comparison_rows(report, ORDER))),
        ("means", report["means"]),
        ("selection", report["selection"]),
    ):
        path = tmp_path / (name + ".csv")
        csvfile(path, data)
        assert path.read_text() == (WRP / path.name).read_text()
    table(report, tmp_path / "four.tex")
    assert (tmp_path / "four.tex").read_text() == (
        ROOT / "docs/report_sc203/tables/four.tex"
    ).read_text()


@pytest.mark.parametrize(
    "field,bad",
    [("parent", "v4"), ("sample_id", "unknown"), ("ssim", "nan"), ("pcm_sha256", None)],
)
def test_reject_invalid_wrp_pair(field, bad):
    scores = read(WRP / "scores.csv")
    scores[0][field] = bad if bad is not None else scores[1][field]
    with pytest.raises(ValueError):
        validate(cohort(), scores, [])


def test_wrp_checks():
    checks = read(WRP / "checks.csv")
    assert len(checks) == 560
    assert len({r["residual_sha256"] for r in checks}) == 560
    assert sum(bool(r["repeat_max_error"]) for r in checks) == 6
    for rec, score in zip(checks, read(WRP / "scores.csv"), strict=True):
        for k in ("sample_id", "method", "pcm_sha256"):
            assert rec[k] == score[k]
        assert int(rec["windows"]) == 14 and float(rec["min_flow_delta_rms"]) > 0
        assert float(rec["repeat_max_error"] or 0) == 0
        for k in ("master_recompute_max_abs", "metric_max_error", "parent_metric_max_error"):
            assert float(rec[k]) == 0


def test_wrp_contrasts(panel):
    _, rows = panel
    lookup = {(r["method"], r["sample_id"]): r for r in rows}
    ids = sorted((r["source_id"], r["sample_id"]) for r in cohort())
    draws = np.random.default_rng(203).integers(0, 40, (10000, 40))
    counts = np.array([np.bincount(d, minlength=40) for d in draws])
    contrasts = read(WRP / "contrasts.csv")
    assert len(contrasts) == 30
    assert {(r["method"], r["anchor"], r["metric"]) for r in contrasts} == {
        (k, p + suffix, m)
        for k, (p, _) in NEW.items()
        for suffix in ("", *("_" + name.lower() for name in TREATMENT_ORDER))
        for m in METRICS
    }
    for rec in contrasts:

        def values(method, field):
            return np.array([float(lookup[method, sid][field]) for _, sid in ids])

        key, base, metric = rec["method"], rec["anchor"], rec["metric"]
        y, x = values(key, metric), values(base, metric)
        delta = y - x
        songs = delta.reshape(40, 7).mean(1)
        lo, hi = np.percentile(counts @ songs / 40, [2.5, 97.5])
        leave = [np.delete(songs, i).mean() for i in range(40)]
        fields = ("mean", "baseline", "delta", "ci_low", "ci_high", "omit_min", "omit_max")
        np.testing.assert_allclose(
            [float(rec[k]) for k in fields],
            [y.mean(), x.mean(), delta.mean(), lo, hi, min(leave), max(leave)],
            rtol=0,
            atol=1e-12,
        )
        sign = 1 if metric == "ssim" else -1
        for name, diff in (("clips", delta), ("songs", songs)):
            assert int(rec[name + "_worse"]) == (sign * diff < 0).sum()
            assert int(rec[name + "_better"]) == (sign * diff > 0).sum()
        after, before = values(key, "peak") > 1, values(base, "peak") > 1
        assert int(rec["new_peak_clips"]) == (after & ~before).sum()
        assert int(rec["resolved_peak_clips"]) == (before & ~after).sum()
