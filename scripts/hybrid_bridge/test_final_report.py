"""Audit the frozen T4 panel using published measurements, without running models."""

import json
from collections import Counter, defaultdict

import numpy as np

from .final_report import DATA, GROUPS, METHODS, METRICS, ROOT, build, rows, table, vae_controls


def test_trial_membership_and_rollups():
    primary = rows("Results-11900.csv")
    assert (
        len(primary) == len({(r["sample_id"], r["method"]) for r in primary}) == 11900
    )
    membership = defaultdict(set)
    by_song = defaultdict(list)
    counts = Counter()
    for r in primary:
        method, group, song = r["method"], r["group"], r["source_id"]
        assert r["sample_id"].startswith(song + "_")
        assert group != "overall" and group in GROUPS
        assert (
            len(r["effects"].split()) == ("single", "double", "triple").index(group) + 1
        )
        membership[r["sample_id"], group, song, r["effects"]].add(method)
        for g in (group, "overall"):
            by_song[g, method, song].append(r)
            counts[g, method] += 1
    assert len(membership) == 1700 and all(
        m == set(METHODS) for m in membership.values()
    )
    assert counts == {(g, m): n for g, n in GROUPS.items() for m in METHODS}
    songs = rows("By-song-primary.csv")
    keys = ("ssim", "kl1000", "pq", "abs_rms_db")
    assert len(by_song) == len(songs) == 1400
    panels = defaultdict(list)
    for r in songs:
        group, method = r["group"], r["method"]
        subset = by_song.pop((group, method, r["source_id"]))
        assert len(subset) == int(r["n"]) == GROUPS[group] // 50
        means = [np.mean([float(item[key]) for item in subset]) for key in keys]
        np.testing.assert_allclose(
            means, [float(r[k]) for k in keys], rtol=0, atol=1e-12
        )
        panels[group, method].append(means)
    for r in rows("Four-Metrics.csv"):
        block = panels.pop((r["group"], r["method"]))
        assert len(block) == int(r["songs"]) == 50
        np.testing.assert_allclose(
            np.mean(block, axis=0), [float(r[k]) for k in keys], rtol=0, atol=1e-12
        )
    assert not panels and not by_song


def test_paired_intervals_and_pooled_fad():
    panel = {(r["group"], r["method"]): r for r in rows("Four-Metrics.csv")}
    songs = {
        (r["group"], r["method"], r["source_id"]): r
        for r in rows("By-song-primary.csv")
    }
    keys = {
        (g, m, b, k)
        for g in GROUPS
        for m in METHODS
        for b in ("A0", "v4")
        if b != m
        for k in METRICS
    }
    draws = np.random.default_rng(203).integers(0, 50, (10000, 50))
    for r in rows("Paired-Four.csv"):
        g, m, b, k = (r[name] for name in ("group", "method", "baseline", "metric"))
        keys.remove((g, m, b, k))
        assert r["direction"] == METRICS[k]
        assert int(r["n"]) == GROUPS[g] and int(r["songs"]) == 50
        mean, base = (float(panel[g, name][k]) for name in (m, b))
        assert (float(r["mean"]), float(r["base"])) == (mean, base)
        assert abs(mean - base - float(r["delta"])) < 1e-12
        bounds = [float(r["ci_low"]), float(r["ci_high"])]
        assert np.isfinite(bounds).all() and bounds[0] <= bounds[1]
        if k == "fad_clap":
            # Recomputing FAD requires the private embeddings, not individual scores.
            assert all(r["songs_" + c] == "" for c in ("better", "equal", "worse"))
            continue
        diff = np.array(
            [
                float(songs[g, m, f"HQ{i:02}"][k]) - float(songs[g, b, f"HQ{i:02}"][k])
                for i in range(1, 51)
            ]
        )
        estimate = np.percentile(diff[draws].mean(axis=1), [2.5, 97.5])
        np.testing.assert_allclose(estimate, bounds, rtol=0, atol=1e-12)
        signed = diff if METRICS[k] == "up" else -diff
        assert int(r["songs_better"]) == (signed > 0).sum()
        assert int(r["songs_equal"]) == (signed == 0).sum()
        assert int(r["songs_worse"]) == (signed < 0).sum()
    assert not keys
    audit = json.loads((DATA / "Independent-Four.json").read_text())
    assert audit["verified"] and audit["all_bootstrap_fad"] == 280000
    assert audit["panels"] == 28 and audit["intervals"] == 192


def test_replays_and_report(tmp_path):
    replay = rows("Replay-350.csv")
    assert len(replay) == len({(r["source_id"], r["method"]) for r in replay}) == 350
    for r in replay:
        assert r["first"] == r["second"]
        assert all(r[k] == "True" for k in ("pcm_match", "score_match", "trace_match"))
    build(tmp_path)
    for filename in ("final_test.tex", "final_contrasts.tex"):
        tex = ROOT / "docs/report_sc203/tables" / filename
        assert tex.read_bytes() == (tmp_path / filename).read_bytes()
    assert (tmp_path / "final_test.pdf").read_bytes().startswith(b"%PDF")


def test_vae_is_an_unranked_control():
    controls = vae_controls()
    assert "vae" not in METHODS and len(METHODS) == 7
    rendered = table().splitlines()
    assert len([line for line in rendered if " & VAE round trip & " in line]) == 4
    for group, n in GROUPS.items():
        control = controls[group]
        assert int(control["n"]) == n and int(control["songs"]) == 50
        pos = next(i for i, line in enumerate(rendered) if line.startswith(group.title() + " & Input & "))
        values = " & ".join(f"{float(control[k]):.6f}" for k in METRICS)
        assert rendered[pos+1] == f"({n:,}) & VAE round trip & " + values + r"\\"
        assert " & SonicMaster A0 & " in rendered[pos+2]
