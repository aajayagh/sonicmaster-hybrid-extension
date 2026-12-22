"""Check the exploratory V5 B comparisons using only published scores."""

import numpy as np
import pytest

from .final_contrasts import pq_changes, supplementary
from .final_report import GROUPS, METHODS, METRICS, rows

SONGS = [f"HQ{i:02d}" for i in range(1, 51)]


def index(file, *keys):
    records = rows(file)
    result = {tuple(r[k] for k in keys): r for r in records}
    assert len(result) == len(records)
    return result


def test_supplementary_differences():
    panel = index("Four-Metrics.csv", "group", "method")
    paired = index("Paired-Four.csv", "group", "method", "baseline", "metric")
    extra = index("V5-Additional.csv", "contrast", "metric", "baseline")
    columns = ("delta", "ci_low", "ci_high")
    for method in METHODS:
        if method == "v5_b":
            continue
        r = extra.pop(("overall", "fad_clap", method))
        diff = float(panel["overall", "v5_b"]["fad_clap"]) - float(
            panel["overall", method]["fad_clap"]
        )
        assert float(r["delta"]) == diff < 0
        assert float(r["ci_low"]) < float(r["ci_high"]) < 0
        if method in ("v4", "A0"):
            original = paired["overall", "v5_b", method, "fad_clap"]
            assert all(float(r[k]) == float(original[k]) for k in columns)

    draws = np.random.default_rng(203).integers(0, 50, (10000, 50))
    for group, key, baseline, delta, low, high in pq_changes(draws):
        r = extra.pop((group, key, baseline))
        values = [float(r[k]) for k in columns]
        np.testing.assert_allclose(values, [delta, low, high], atol=1e-12, rtol=0)
        triple, single = (
            float(paired[g, "v5_b", baseline, "pq"]["delta"])
            for g in ("triple", "single")
        )
        assert abs(triple - single - delta) < 1e-12
        assert low > 0 if baseline == "v4" else high < 0
    assert not extra


def test_reject_unverified_archive(tmp_path):
    archive = tmp_path / "Bootstrap.npz"
    archive.write_bytes(b"wrong data")
    with pytest.raises(ValueError, match="original frozen T4"):
        list(supplementary(archive))


def test_omitted_songs_and_stability():
    by_song = index("By-song-primary.csv", "group", "method", "source_id")
    omitted = index("Leave-one-song.csv", "group", "method", "omitted")
    assert set(omitted) == set(by_song) and len(omitted) == 1400
    for g, n in GROUPS.items():
        for m in METHODS:
            for s in SONGS:
                row = omitted[g, m, s]
                assert int(row["songs"]) == 49 and int(row["n"]) == 49 * (n // 50)
                assert 0 <= float(row["fad_clap"]) < np.inf
            for k in ("ssim", "kl1000", "pq"):
                means = np.array([float(by_song[g, m, s][k]) for s in SONGS])
                stored = [float(omitted[g, m, s][k]) for s in SONGS]
                np.testing.assert_allclose(
                    stored, (means.sum() - means) / 49, atol=1e-12, rtol=0
                )

    # FAD comes from each 49-song pool. Match the previous stability export.
    stable = index("Stability.csv", "group", "method", "baseline", "metric")
    paired = index("Paired-Four.csv", "group", "method", "baseline", "metric")
    assert set(stable) == set(paired) and len(stable) == 192
    for (g, m, b, k), r in stable.items():
        deltas = np.array(
            [float(omitted[g, m, s][k]) - float(omitted[g, b, s][k]) for s in SONGS]
        )
        full = float(paired[g, m, b, k]["delta"])
        changes = abs(deltas - full)
        assert SONGS[changes.argmax()] == r["most_influential"]
        np.testing.assert_allclose(
            [float(r[c]) for c in ("all_songs", "omit_min", "omit_max", "max_change")],
            [full, deltas.min(), deltas.max(), changes.max()],
            atol=1e-12,
            rtol=0,
        )
        assert int(r["same_sign"]) == (np.sign(deltas) == np.sign(full)).sum()


def test_restorer_ranks_and_metric_leaders():
    panels = {None: {}, **{s: {} for s in SONGS}}
    for r in rows("Four-Metrics.csv") + rows("Leave-one-song.csv"):
        if r["group"] == "overall" and r["method"] != "input":
            panels[r.get("omitted")][r["method"]] = r
    for omitted, panel in panels.items():
        assert set(panel) == set(METHODS) - {"input"}
        ranks = {m: [] for m in panel}
        leaders = []
        for key, direction in METRICS.items():
            assert len({float(r[key]) for r in panel.values()}) == len(panel)
            order = sorted(
                panel, key=lambda m: float(panel[m][key]), reverse=direction == "up"
            )
            leaders.append(order[0])
            for place, m in enumerate(order, 1):
                ranks[m].append(place)
        assert leaders == ["v4", "A0", "A0", "v5_b"]
        if omitted is None:
            assert ranks["v4"] == [1, 6, 2, 2]
            assert ranks["v5_b"] == [4, 3, 3, 1]
            assert ranks["A0"] == [6, 1, 1, 6]
        means = {m: np.mean(v) for m, v in ranks.items()}
        assert min(means.values()) == 2.75
        assert {m for m, v in means.items() if v == 2.75} == {"v4", "v5_b"}
