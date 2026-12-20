"""Rebuild all 33 conditions, keeping the original 27 and every matched comparison."""

import argparse
import csv
import io
import json
from pathlib import Path

import numpy as np

from .assets import ROOT, sha
from .cross_score import NEW, PARENTS, PROTOCOL, previous, validate
from .evaluate import EXPECTED, FIELDS, METRICS, cohort
from .expanded_report import ARMS, NAMES, csvfile, read_records, require, stats

FROZEN = ROOT / "docs/integration/expanded"
ORIGINAL_SHA = "d31f6fd07ef50863e240f69a57d2573ced2b37c871129b1442937fecf3ea40d0"
SUMMARY_SHA = "b16bca8b0d35b71d15c95a071f8cad50633b71f85a628cd9e4a2d993e72e26a2"
ALL = {**ARMS, **NEW}
TREATMENT_ORDER = ("EQ32", "EQ_BLEND", "EQ100_LEVEL_DYN", "EQ_M2")
PRIMARY = {
    key: (p, mode)
    for p in PARENTS
    for key, (base, mode) in ALL.items()
    if base == p and mode in TREATMENT_ORDER
}


def pinned(path, digest):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    require(sha(data) == digest, "Historical scores changed: " + path.name)
    return data.decode()


def comparison_rows(report, order=TREATMENT_ORDER):
    means = {m["method"]: m for m in report["means"]}
    for p in PARENTS:
        for mode in order:
            name = p + "_" + mode.lower()
            effect = report["effects"][name]
            item = dict(
                version=NAMES[p], controller=mode, clips=report["clips"], songs=report["songs"]
            )
            for metric in METRICS:
                item[metric + "_base"] = means[p][metric]
                item[metric] = means[name][metric]
                for label, value in zip(
                    ("delta", "lo95", "hi95"), effect["intervals"][metric], strict=True
                ):
                    item[metric + "_" + label] = value
                item[metric + "_omit_min"], item[metric + "_omit_max"] = effect[
                    "leave_one_song_out"
                ][metric]
            item.update(peaks_base=means[p]["peaks"], peaks=means[name]["peaks"])
            for k in (
                "added_peaks",
                "resolved_peaks",
                "ssim_decreases",
                "kl_increases",
                "level_error_decreases",
            ):
                item[k] = effect[k]
            yield item


def build(source, out):
    rows = cohort()
    baseline = previous(rows)
    frozen = list(csv.DictReader(io.StringIO(pinned(FROZEN / "paired.csv", ORIGINAL_SHA))))
    old_summary = json.loads(pinned(FROZEN / "summary.json", SUMMARY_SHA))
    records = read_records(source, rows)
    panel = []
    vectors = {k: [] for k in ALL}
    require(len(frozen) == len(rows) * len(ARMS), "Incomplete original panel")
    for i, (r, old, obj) in enumerate(zip(rows, baseline, records, strict=True)):
        validate(obj, r, old)
        sid = r["sample_id"]
        original = frozen[i * len(ARMS) : (i + 1) * len(ARMS)]
        require([e["method"] for e in original] == list(ARMS), "Historical order changed")
        for entry in original:
            k = entry["method"]
            require(
                entry["sample_id"] == sid and entry["source_id"] == r["source_id"],
                "Mismatched rows on " + sid,
            )
            if k in obj["anchors"]:
                require(entry["pcm_sha256"] == obj["anchors"][k], "Changed parent " + k)
            vectors[k].append([float(entry[m]) for m in (*METRICS, "peak")])
        panel.extend(original)
        for k, (parent, controller) in NEW.items():
            y = obj["scores"][k]
            vectors[k].append([y[m] for m in (*METRICS, "peak")])
            panel.append(
                dict(
                    sample_id=sid,
                    source_id=r["source_id"],
                    method=k,
                    parent=parent,
                    controller=controller,
                    **{m: y[m] for m in FIELDS},
                    pcm_sha256=obj["pcm_sha256"][k],
                    kind="blind",
                )
            )
    means, effects = stats(rows, {k: np.array(v) for k, v in vectors.items()}, arms=ALL)
    require(
        means[: len(ARMS)] == old_summary["means"]
        and {k: v for k, v in effects.items() if k not in NEW} == old_summary["effects"],
        "Old averages or paired results changed",
    )
    report = dict(
        protocol=PROTOCOL,
        clips=len(rows),
        songs=len({r["source_id"] for r in rows}),
        observations=len(panel),
        new_observations=len(rows) * len(NEW),
        manifest=EXPECTED,
        prior_panel_sha256=ORIGINAL_SHA,
        assets=records[0]["assets"],
        bootstrap=dict(unit="song", draws=10000, seed=203),
        means=means,
        effects=effects,
    )
    out.mkdir(parents=True, exist_ok=False)
    csvfile(out / "paired.csv", panel)
    csvfile(out / "means.csv", means)
    csvfile(out / "comparisons.csv", list(comparison_rows(report)))
    (out / "records.jsonl").write_text(
        "".join(json.dumps(obj, allow_nan=False) + "\n" for obj in records)
    )
    (out / "summary.json").write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    report = build(a.source, a.out)
    print(report["observations"], "scores including", report["new_observations"], "new rows")
    for r in comparison_rows(report):
        print(r["version"], r["controller"], *(f"{r[m]:.5f}" for m in METRICS), r["peaks"])
