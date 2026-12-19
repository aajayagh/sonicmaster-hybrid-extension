"""Paired Dev analysis only. Match a versioned cohort, never tune or select with clean audio."""

import argparse
import csv
import json
from pathlib import Path
from collections import Counter
import time

import numpy as np
import torch

from scripts.extension.eval_dev import kl_div, logmel, mel_ssim
from .__main__ import read_wav, stats
from .assets import ROOT, sha
from .engine import Bridge, accept_v3

MANIFEST = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
EXPECTED = "37897375159776dfa401301af7eb3f30ba35ea925e0768a66f6b101b99fa3d09"
ARMS = ("input", "A0", "d028", "v3", "v4", "v3_d028", "v4_d028", "route_only", "hybrid")


def cohort():
    raw = MANIFEST.read_bytes()
    if sha(raw) != EXPECTED:
        if sha(raw.replace(b"\r\n", b"\n")) != EXPECTED:
            raise ValueError("Dev manifest changed")
    rows = sorted(json.loads(raw), key=lambda r: r["sample_id"])
    if len({r["sample_id"] for r in rows}) != 280 or set(
        Counter(r["source_id"] for r in rows).values()
    ) != {7}:
        raise ValueError("Unexpected cohort")
    return rows


def score(x, ref, clean_rms):
    m = logmel(x.mean(axis=0))
    diag = stats(x)
    diff = abs(20 * np.log10((diag["rms"] + 1e-12) / (clean_rms + 1e-12)))
    return {
        **diag,
        "ssim": float(mel_ssim(ref, m)),
        "kl1000": 1000 * kl_div(ref, m),
        "abs_rms_db": float(diff),
    }


def evaluate(bridge, folder, r):
    sid = r["sample_id"]

    def load(k):
        name = r["source_id"] + "_clean.wav" if k == "clean" else sid + "_" + k + ".wav"
        data = (folder / name).read_bytes()
        if sha(data) != r["sha256"][k]:
            raise ValueError(f"Wrong {k} for {sid}")
        return read_wav(data, r["frames"])

    x, s = load("input"), load("A0")
    arms, trace = bridge.run(x, s)
    # Load the reference strictly after all waveform decisions.
    clean = load("clean")
    target, rms = logmel(clean.mean(axis=0)), stats(clean)["rms"]
    scores = {
        k: score(y, target, rms) for k, y in dict(input=x, A0=s, **arms).items() if k != "hybrid"
    }
    scores["route_only"] = scores[trace["route"].split("_")[0]]
    scores["hybrid"] = scores[trace["route"]]
    return dict(
        sample_id=sid,
        source_id=r["source_id"],
        frames=r["frames"],
        trace=trace,
        scores=scores,
        manifest=EXPECTED,
        assets=bridge.hashes,
    )


def summarize(dest, rows, records=None):
    """Summarize an inference directory or a saved set of per-clip measurements."""
    if records is None:
        reports = [json.loads((dest / (r["sample_id"] + ".json")).read_text()) for r in rows]
    else:
        reports = [json.loads(line) for line in records.read_text().splitlines()]
    if len(reports) != len(rows):
        raise ValueError("Expected exactly one record per clip")
    for r, obj in zip(rows, reports, strict=True):
        if any(obj[key] != r[key] for key in ("sample_id", "source_id", "frames")) or (
            obj["manifest"] != EXPECTED or set(obj["scores"]) != set(ARMS)
        ):
            raise ValueError("Mismatched or incomplete record")
        choice = "v3" if accept_v3(obj["trace"]["v3"]) else "v4"
        selected = choice + "_d028"
        scores = obj["scores"]
        if (
            obj["trace"]["route"] != selected
            or scores["hybrid"] != scores[selected]
            or scores["route_only"] != scores[choice]
            or (choice == "v4" and scores["v3"] != scores["A0"])
            or obj["assets"] != reports[0]["assets"]
        ):
            raise ValueError(f"Inconsistent route or assets for {r['sample_id']}")
    if records is not None:
        dest.mkdir(parents=True, exist_ok=False)
    with (dest / "routing.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        names = ("guard_s", "d_kl", "d_mod", "dead_frac", "d_flat")
        out.writerow(
            [
                "sample_id",
                "source_id",
                "route",
                *names,
                "teacher_lag_samples",
                "teacher_zero_lag_corr",
                "g_ph_mean",
                "g_mag_mean",
            ]
        )
        for obj in reports:
            t = obj["trace"]
            out.writerow(
                [
                    obj["sample_id"],
                    obj["source_id"],
                    t["route"],
                    *(t["v3"][name] for name in names),
                    t["teacher_lag_samples"],
                    t["teacher_zero_lag_corr"],
                    t["v4"]["g_ph_mean"],
                    t["v4"]["g_mag_mean"],
                ]
            )
    with (dest / "paired.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "sample_id",
                "source_id",
                "route",
                "method",
                "ssim",
                "kl1000",
                "abs_rms_db",
                "peak",
                "above_full_scale",
            ]
        )
        for obj in reports:
            for arm in ARMS:
                v = obj["scores"][arm]
                out.writerow(
                    [
                        obj["sample_id"],
                        obj["source_id"],
                        obj["trace"]["route"],
                        arm,
                        v["ssim"],
                        v["kl1000"],
                        v["abs_rms_db"],
                        v["peak"],
                        v["above_full_scale"],
                    ]
                )
    # Seven variants of each source remain together in every draw.
    sources = sorted({r["source_id"] for r in reports})
    ids = np.array([r["source_id"] for r in reports])
    rng = np.random.default_rng(203)
    draws = rng.integers(0, len(sources), size=(10000, len(sources)))
    summary = {
        "n": len(reports),
        "sources": len(sources),
        "manifest": EXPECTED,
        "routes": dict(Counter(r["trace"]["route"] for r in reports)),
        "means": {},
        "hybrid_minus": {},
        "peaks_over_one": {},
    }
    for arm in ARMS:
        summary["peaks_over_one"][arm] = sum(
            r["scores"][arm]["above_full_scale"] > 0 for r in reports
        )
        summary["means"][arm] = {}
        summary["hybrid_minus"][arm] = {}
        for metric in ("ssim", "kl1000", "abs_rms_db"):
            values = np.array([r["scores"][arm][metric] for r in reports])
            diff = np.array([r["scores"]["hybrid"][metric] for r in reports]) - values
            paired = np.array([diff[ids == k].mean() for k in sources])
            lo, hi = np.quantile(paired[draws].mean(axis=1), [0.025, 0.975])
            summary["means"][arm][metric] = values.mean()
            summary["hybrid_minus"][arm][metric] = [diff.mean(), lo, hi]
    (dest / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(json.dumps(summary["means"], indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, help="Verified input, A0 and clean WAVs")
    p.add_argument("--from-records", type=Path, help="Rebuild tables offline from sorted JSONL")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shards", type=int, default=1)
    p.add_argument("--index", type=int, default=0)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--summarize", action="store_true")
    a = p.parse_args()
    rows = cohort()
    if a.from_records is not None:
        if a.data is not None or a.summarize or a.out.exists():
            p.error("Use --from-records with a new --out directory and no other input")
        return summarize(a.out, rows, a.from_records)
    if a.summarize:
        return summarize(a.out, rows)
    if a.data is None:
        p.error("Scoring requires --data")
    if not 0 <= a.index < a.shards or a.threads < 1:
        p.error("Invalid shard or thread count")
    torch.set_num_threads(a.threads)
    torch.manual_seed(0)
    bridge = Bridge()
    a.out.mkdir(parents=True, exist_ok=True)
    for r in rows[a.index :: a.shards]:
        start = time.perf_counter()
        path = a.out / (r["sample_id"] + ".json")
        if path.exists():
            prev = json.loads(path.read_text())
            if (prev["manifest"], prev["sample_id"], prev["assets"]) != (
                EXPECTED,
                r["sample_id"],
                bridge.hashes,
            ):
                raise ValueError("Conflicting prior output")
            continue
        obj = evaluate(bridge, a.data, r)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, allow_nan=False) + "\n")
        tmp.replace(path)
        print(
            r["sample_id"], obj["trace"]["route"], round(time.perf_counter() - start, 1), flush=True
        )
    if a.shards == 1:
        summarize(a.out, rows)


if __name__ == "__main__":
    main()
