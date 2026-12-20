"""Rebuild the complete 27-condition panel from the frozen initial and supplemental records."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from .assets import ROOT, sha
from .engine import STRENGTHS
from .evaluate import (
    ASSETS,
    EXPECTED,
    FIELDS,
    METRICS,
    cohort,
    validate_measurements,
    validate_record,
)
from .versions import EXTRA, HEAD_SHA, LABELLED, PHASE, STEMS, route

BASE = ROOT / "docs/integration/records.jsonl"
BASE_SHA = "4373ef3840087ad7c4e21c73731641f61c435cd839ce986d092c25f248ff3e77"
NAMES = {
    "v3": "V3-Blind",
    "v4": "V4-8 A1",
    "v4_7c": "V4-7c",
    "v4_8_local": "V4-8 Local",
    "v4_8_global": "V4-8 Global",
    "v2_pa1": "V2 PA1",
    "v3_label": "V3-C",
    "input": "Input",
    "A0": "A0",
}
BLIND = ("v3", "v4", *PHASE)
PARENTS = (*BLIND, *LABELLED, "input", "A0")
MODES = {"": "original", **{"_" + tag: mode for tag, mode in STRENGTHS.items()}}
ARMS = {p + tag: (p, mode) for p in PARENTS for tag, mode in MODES.items()}
NEW = {p + tag for p in EXTRA for tag in MODES}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def source_type(k):
    return "labelled" if k in LABELLED else "blind" if k in BLIND else "control"


def validate_extra(rec, old, r):
    sid = r["sample_id"]
    validate_record(old, r)
    require(
        all(rec.get(k) == r[k] for k in ("sample_id", "source_id", "frames"))
        and rec["manifest"] == EXPECTED
        and rec["assets"] == {**ASSETS, "global_head.pt": HEAD_SHA},
        "Provenance mismatch: " + sid,
    )
    scores, digests = rec["scores"], rec["pcm_sha256"]
    validate_measurements(scores, digests, r, NEW)
    require(
        scores["A0"] == old["scores"]["A0"] and digests["A0"] == old["pcm_sha256"]["A0"],
        "Changed teacher: " + sid,
    )
    trace = rec["trace"]
    label, phase = trace["labels"], trace["phase"]
    require(
        set(trace) == {"labels", "phase"}
        and set(phase) == {"p_rev", "global", "local"}
        and all(0 <= v <= 1 for v in phase.values())
        and phase["p_rev"] == old["trace"]["v4"]["p_rev_7c_mean"],
        "Inconsistent phase features: " + sid,
    )
    require(set(label) == {"gain_db", "stems", *LABELLED}, "Unexpected diagnostics: " + sid)
    gain = 20 * np.log10(
        (old["scores"]["A0"]["rms"] + 1e-9) / (old["scores"]["input"]["rms"] + 1e-9)
    )
    require(abs(gain - label["gain_db"]) < 1e-8, "Inconsistent gain: " + sid)
    used = {}
    for name in LABELLED:
        action = route(name, r["degradations"], gain)
        require(label[name] == action, "Label route mismatch: " + sid)
        if action == "vocal_mask_P":
            for role in ("voc", "acc"):
                fn = f"{sid}_{role}.flac"
                used[fn] = STEMS[fn]
    require(label["stems"] == used, "Wrong vocal stem: " + sid)
    fallback = [k for k in LABELLED if label[k] in {"S", "S_guard"}]
    if old["trace"]["v3_source"] == "A0":
        fallback.append("v3")
    for name in fallback:
        for tag in MODES:
            other = old if name == "v3" else rec
            require(
                all(
                    other[k][name + tag] == rec[k]["A0" + tag] for k in ("scores", "pcm_sha256")
                ),
                "Inconsistent fallback: " + sid,
            )
    return dict(
        sample_id=sid,
        source_id=r["source_id"],
        degradations="|".join(r["degradations"]),
        v3_source=old["trace"]["v3_source"],
        # The PA1 runner calls both A0 exits S. Keep that native name alongside the reason.
        v2_native="S" if label["v2_pa1"] == "S_guard" else label["v2_pa1"],
        v2_pa1=label["v2_pa1"],
        v3_label=label["v3_label"],
        gain_db=label["gain_db"],
        stem_files=len(used),
        **phase,
    )


def read_records(source, rows):
    if source.is_dir():
        files = {r["sample_id"] + ".json" for r in rows}
        require({p.name for p in source.iterdir()} == files, "Expected exactly 280 JSON files")
        records = [json.loads((source / n).read_text()) for n in sorted(files)]
    else:
        records = [json.loads(line) for line in source.read_text().splitlines()]
    require(
        [o["sample_id"] for o in records] == [r["sample_id"] for r in rows],
        "Missing, duplicate or unsorted clips",
    )
    return records


def csvfile(path, data):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def stats(rows, values, *, arms=ARMS):
    songs = np.array([r["source_id"] for r in rows])
    ids = sorted(set(songs))
    idx = np.random.default_rng(203).integers(0, len(ids), size=(10000, len(ids)))
    summary = []
    effects = {}
    for key, (parent, setting) in arms.items():
        val = values[key]
        avg = val[:, :3].mean(0)
        summary.append(
            dict(
                version=NAMES[parent],
                kind=source_type(parent),
                method=key,
                setting=setting,
                n=len(rows),
                **dict(zip(METRICS, avg)),
                peaks=int((val[:, 3] > 1).sum()),
            )
        )
        if key == parent:
            continue
        delta = (val - values[parent])[:, :3]
        grouped = np.stack([delta[songs == song].mean(0) for song in ids])
        lo, hi = np.percentile(grouped[idx].mean(1), [2.5, 97.5], axis=0)
        leave = (grouped.sum(0) - grouped) / (len(ids) - 1)
        effects[key] = dict(
            parent=parent,
            controller=setting,
            intervals={
                k: [float(delta[:, j].mean()), float(lo[j]), float(hi[j])]
                for j, k in enumerate(METRICS)
            },
            leave_one_song_out={
                k: [float(leave[:, j].min()), float(leave[:, j].max())]
                for j, k in enumerate(METRICS)
            },
            ssim_decreases=int((delta[:, 0] < 0).sum()),
            kl_increases=int((delta[:, 1] > 0).sum()),
            level_error_decreases=int((delta[:, 2] < 0).sum()),
            added_peaks=int(((values[parent][:, 3] <= 1) & (val[:, 3] > 1)).sum()),
            resolved_peaks=int(((values[parent][:, 3] > 1) & (val[:, 3] <= 1)).sum()),
        )
    return summary, effects


def build(source, out):
    rows = cohort()
    require(sha(BASE.read_bytes().replace(b"\r\n", b"\n")) == BASE_SHA, "Initial data changed")
    core = read_records(BASE, rows)
    extras = read_records(source, rows)
    panel = []
    diag = []
    values = {k: [] for k in ARMS}
    for r, old, extra in zip(rows, core, extras, strict=True):
        diag.append(validate_extra(extra, old, r))
        for key, (parent, mode) in ARMS.items():
            obs = old if key in old["scores"] else extra
            score = obs["scores"][key]
            values[key].append([score[m] for m in (*METRICS, "peak")])
            panel.append(
                dict(
                    sample_id=r["sample_id"],
                    source_id=r["source_id"],
                    method=key,
                    parent=parent if key != parent else "",
                    controller=mode if key != parent else "",
                    **{m: score[m] for m in FIELDS},
                    pcm_sha256=obs["pcm_sha256"][key],
                    kind=source_type(parent),
                )
            )
    require(
        set().union(*(d["trace"]["labels"]["stems"] for d in extras)) == set(STEMS),
        "Unexpected stem inventory",
    )
    means, effects = stats(rows, {k: np.array(v) for k, v in values.items()})
    report = dict(
        clips=len(rows),
        songs=len(set(r["source_id"] for r in rows)),
        observations=len(panel),
        initial_sha256=BASE_SHA,
        manifest=EXPECTED,
        assets=extras[0]["assets"],
        bootstrap=dict(unit="song", draws=10000, seed=203),
        routes={
            k: Counter(row[k] for row in diag) for k in ("v2_pa1", "v3_label", "v3_source")
        },
        means=means,
        effects=effects,
    )
    out.mkdir(parents=True, exist_ok=False)
    csvfile(out / "paired.csv", panel)
    csvfile(out / "diagnostics.csv", diag)
    csvfile(out / "means.csv", means)
    (out / "supplement.jsonl").write_text(
        "".join(json.dumps(o, allow_nan=False) + "\n" for o in extras)
    )
    (out / "summary.json").write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--source", type=Path, required=True, help="Score folder or supplement.jsonl"
    )
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = build(args.source, args.out)
    print(result["observations"], "scores", len(result["effects"]), "paired comparisons")
