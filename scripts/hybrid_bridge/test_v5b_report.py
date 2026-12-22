"""Check every V5 B Dev pairing, reported contrast and table against saved scores."""

import hashlib

import numpy as np

from .v5b_report import DATA, LABELS, METRICS, NEW, ROOT, build, panel, rows


def test_frozen_panel_and_table(tmp_path):
    parts = (
        "four/paired.csv", "wrp/scores.csv", "d032/eq_repeat.csv", "d032/noeq_reflect.csv",
        "v5b_dev/original.csv", "v5b_dev/combinations.csv",
    )
    lines = []
    for part in parts:
        chunk = (DATA.parent / part).read_bytes().splitlines()
        assert not lines or lines[0] == chunk[0]
        lines.extend(chunk[1:] if lines else chunk)
    assert len(lines) == 54 * 280 + 1
    assert hashlib.sha256(b"\r\n".join(lines) + b"\r\n").hexdigest() == (
        "1afd7a53ba97f8bca9b386abcce0006a59db024da465b14bec4227c6762c7523"
    )
    build(tmp_path)
    table = ROOT / "docs/report_sc203/tables/v5_dev.tex"
    assert table.read_text() == (tmp_path / table.name).read_text()


def test_means_and_overrange():
    values = panel()
    expected = rows(DATA / "means.csv")
    assert len(expected) == len(LABELS) == 9
    for row in expected:
        d = values.pop(row["method"])
        assert d.shape == (280, 4) and int(row["clips"]) == 280 and int(row["songs"]) == 40
        np.testing.assert_allclose(
            d[:, :3].mean(0), [float(row[k]) for k in METRICS], rtol=0, atol=1e-12
        )
        assert np.count_nonzero(d[:, 3]) == int(row["peak_clips"])
    assert not values


def test_all_paired_intervals():
    values = panel()
    draws = np.random.default_rng(203).integers(0, 40, (10000, 40))
    keys = {(name, metric) for name in NEW for metric in METRICS}
    for row in rows(DATA / "paired.csv"):
        m, k = row["method"], row["metric"]
        keys.remove((m, k))
        assert row["anchor"] == "v5_b"
        diff = (values[m] - values["v5_b"])[:, METRICS.index(k)]
        songs = diff.reshape(40, 7).mean(1)
        lo, hi = np.percentile(songs[draws].mean(1), [2.5, 97.5])
        np.testing.assert_allclose(
            [diff.mean(), lo, hi], [float(row[f]) for f in ("delta", "ci_low", "ci_high")],
            atol=1e-12, rtol=0,
        )
        sign = 1 if k == "ssim" else -1
        assert (sign * diff > 0).sum() == int(row["clips_better"])
        assert (sign * songs > 0).sum() == int(row["songs_better"])
        if "_d032_" in m:
            assert lo < 0 < hi
        else:
            assert sign * diff.mean() < 0
    assert not keys


def test_d032_clips_and_pcm24():
    base, best = "v5_b", "v5_b_d032_b_noeq_reflect"
    values = panel()
    for method, joint in ((best, 39), ("v5_b_d032_c_noeq_reflect", 42)):
        gains = (values[method] - values[base])[:, :3] * [1, -1, -1]
        assert (gains > 0).all(axis=1).sum() == joint
    clips = {r["sample_id"]: r["source_id"] for r in rows(DATA / "original.csv")}
    exported = rows(DATA / "pcm24_ssim.csv")
    scores = {(r["sample_id"], r["method"]): float(r["ssim"]) for r in exported}
    assert len(scores) == len(exported) == 560
    assert all(clips[r["sample_id"]] == r["source_id"] for r in exported)
    diff = np.mean([scores[s, best] - scores[s, base] for s in clips])
    assert abs(diff - 0.000002673183459758) < 1e-12
