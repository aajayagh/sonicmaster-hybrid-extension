"""Check the published panel directly from CSV, independent of the report builder."""

import argparse
import csv
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np


def require(test, why):
    if not test:
        raise ValueError(why)


def entries(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def same(x, y):
    np.testing.assert_allclose(x, y, rtol=0, atol=1e-12)


def check(root):
    docs = root / "docs/integration"
    d = docs / "four"
    manifest = json.loads(
        (root / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json").read_text()
    )
    song = {r["sample_id"]: r["source_id"] for r in manifest}
    ids = sorted(song)
    group = defaultdict(list)
    for sid in ids:
        group[song[sid]].append(sid)
    songs = sorted(group)
    require(
        len(manifest) == len(ids) == 280
        and len(songs) == 40
        and all(len(g) == 7 for g in group.values()),
        "Wrong cohort",
    )
    require("1027669" not in group, "Public example in Dev")
    old = entries(docs / "expanded/paired.csv")
    oldsummary = json.loads((docs / "expanded/summary.json").read_text())
    panel = entries(d / "paired.csv")
    table = {(r["sample_id"], r["method"]): r for r in panel}
    require(
        len(table) == len(panel) == 9240 and len(old) == 7560, "Repeated or missing outputs"
    )
    require(
        [r for r in panel if r["method"] in {v["method"] for v in oldsummary["means"]}] == old,
        "Prior panel changed",
    )
    report = json.loads((d / "summary.json").read_text())
    stats = {r["method"]: r for r in report["means"]}
    means = entries(d / "means.csv")
    require(
        len(means) == len(stats) == len(report["means"]) == 33
        and means == [{k: str(v) for k, v in r.items()} for r in report["means"]],
        "Mean CSV",
    )
    require(
        report["means"][:27] == oldsummary["means"]
        and all(report["effects"][k] == v for k, v in oldsummary["effects"].items()),
        "Historical results",
    )
    require(
        len(report["effects"]) == 24
        and report["observations"] == 9240
        and report["new_observations"] == 1680
        and report["clips"] == 280
        and report["songs"] == 40,
        "Summary counts",
    )
    require(
        report["prior_panel_sha256"]
        == hashlib.sha256(
            (docs / "expanded/paired.csv").read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest(),
        "Prior digest",
    )
    primary = {"v3": "V3-Blind", "v4": "V4-8 A1"}
    modes = ["EQ32", "EQ_BLEND", "EQ100_LEVEL_DYN", "EQ_M2"]
    new = {p + "_" + m.lower(): (p, m) for m in modes[:-1] for p in primary}
    metrics = ("ssim", "kl1000", "abs_rms_db")
    records = lines(d / "records.jsonl")
    require([r["sample_id"] for r in records] == ids, "Record order")
    for obj in records:
        sid = obj["sample_id"]
        require(
            set(obj["scores"]) == set(obj["pcm_sha256"]) == set(new)
            and obj["source_id"] == song[sid]
            and obj["frames"] == 1320960,
            "Clip fields",
        )
        require(
            obj["manifest"] == report["manifest"]
            and obj["assets"] == report["assets"]
            and obj["protocol"] == report["protocol"],
            "Provenance",
        )
        require(
            obj["anchors"]
            == {k: table[sid, k]["pcm_sha256"] for k in ("v3", "v4", "v3_eq_m2", "v4_eq_m2")},
            "Frozen waveform mismatch",
        )
        for k, (p, m) in new.items():
            row = table[sid, k]
            require(
                row["kind"] == "blind"
                and (row["parent"], row["controller"]) == (p, m)
                and row["pcm_sha256"] == obj["pcm_sha256"][k],
                "Controller or signal",
            )
            require(
                all(float(row[c]) == v for c, v in obj["scores"][k].items()), "Score mismatch"
            )

    def score(s, k, m):
        return float(table[s, k][m])

    def over(s, k):
        return score(s, k, "peak") > 1

    for k, row in stats.items():
        for sid in ids:
            require(
                table[sid, k]["source_id"] == song[sid]
                and over(sid, k) == (int(table[sid, k]["above_full_scale"]) > 0),
                "Pair mismatch",
            )
        for m in metrics:
            same(statistics.mean(score(s, k, m) for s in ids), row[m])
        require(
            row["n"] == 280 and row["peaks"] == sum(over(s, k) for s in ids), "N or peak count"
        )
    compared = entries(d / "comparisons.csv")
    cmp = {(r["version"], r["controller"]): r for r in compared}
    require(
        set(cmp) == {(v, m) for v in primary.values() for m in modes} and len(compared) == 8,
        "Comparisons",
    )
    counts = Counter()
    for k, e in report["effects"].items():
        p, t = e["parent"], e["controller"]
        require(
            p + "_" + t.lower() == k
            and all((table[s, k]["parent"], table[s, k]["controller"]) == (p, t) for s in ids),
            "Wrong baseline",
        )
        comp = cmp.get((primary.get(p), t))
        tests = {
            "added_peaks": sum(over(s, k) and not over(s, p) for s in ids),
            "resolved_peaks": sum(over(s, p) and not over(s, k) for s in ids),
            "ssim_decreases": sum(score(s, k, "ssim") < score(s, p, "ssim") for s in ids),
            "kl_increases": sum(score(s, k, "kl1000") > score(s, p, "kl1000") for s in ids),
            "level_error_decreases": sum(
                score(s, k, "abs_rms_db") < score(s, p, "abs_rms_db") for s in ids
            ),
        }
        require(all(e[name] == v for name, v in tests.items()), "Event counts")
        if comp:
            checks = dict(
                tests,
                peaks_base=stats[p]["peaks"],
                peaks=stats[k]["peaks"],
                clips=280,
                songs=40,
            )
            require(
                all(int(comp[name]) == v for name, v in checks.items()), "Summary CSV counts"
            )
        for m in metrics:
            deltas = [
                statistics.mean(score(s, k, m) - score(s, p, m) for s in group[g])
                for g in songs
            ]
            samples = np.random.default_rng(203).choice(deltas, size=(10000, 40)).mean(axis=1)
            lo, hi = np.quantile(samples, [0.025, 0.975])
            leave = [statistics.mean(deltas[:i] + deltas[i + 1 :]) for i in range(40)]
            effect = [statistics.mean(deltas), lo, hi]
            bounds = [min(leave), max(leave)]
            same(effect, e["intervals"][m])
            same(bounds, e["leave_one_song_out"][m])
            same(effect[0], stats[k][m] - stats[p][m])
            if comp:
                names = ("_base", "", "_delta", "_lo95", "_hi95", "_omit_min", "_omit_max")
                same(
                    [float(comp[m + suffix]) for suffix in names],
                    [stats[p][m], stats[k][m], *effect, *bounds],
                )
                counts["comparison_fields"] += len(names)
            counts["song_deltas"] += 40
            counts["intervals"] += 1
            counts["leave_one_song_out_ranges"] += 1
    return dict(
        clips=len(ids),
        songs=len(group),
        observations=len(panel),
        original_rows_preserved=len(old),
        new_observations=len(panel) - len(old),
        means_checked=3 * len(stats),
        peak_counts=len(stats),
        matched_comparisons=len(report["effects"]),
        primary_comparisons=len(cmp),
        **counts,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    print(json.dumps(check(parser.parse_args().root), indent=2))
