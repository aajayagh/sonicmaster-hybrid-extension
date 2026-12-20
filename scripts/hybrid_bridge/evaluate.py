"""Paired Dev analysis only. Match a versioned cohort, never tune or select with clean audio."""

import argparse
import csv
import json
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch

from hyb_Dbranch_handoff.src import eq_m2
from scripts.extension.eval_dev import kl_div, logmel, mel_ssim

from .__main__ import read_wav, stats
from .assets import REPLAY_SHA, ROOT, pcm_sha, sha
from .engine import ARMS, RECIPES, STRENGTHS, Bridge, accept_v3

MANIFEST = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
EXPECTED = "37897375159776dfa401301af7eb3f30ba35ea925e0768a66f6b101b99fa3d09"
METRICS = ("ssim", "kl1000", "abs_rms_db")


def cohort():
    raw = MANIFEST.read_bytes()
    if sha(raw) != EXPECTED:
        if sha(raw.replace(b"\r\n", b"\n")) != EXPECTED:
            raise ValueError("Dev manifest changed")
    rows = sorted(json.loads(raw), key=lambda r: r["sample_id"])
    if (
        len(rows) != 280
        or len({r["sample_id"] for r in rows}) != 280
        or set(Counter(r["source_id"] for r in rows).values()) != {7}
    ):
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
    signals = dict(input=x, A0=s, **arms)
    scores = {key: score(signals[key], target, rms) for key in ARMS}
    hashes = {key: pcm_sha(signals[key]) for key in ARMS}
    return dict(
        sample_id=sid,
        source_id=r["source_id"],
        frames=r["frames"],
        trace=trace,
        scores=scores,
        pcm_sha256=hashes,
        manifest=EXPECTED,
        assets=bridge.hashes,
    )


# These are part of the evaluation protocol, not user-supplied checkpoint names.
ASSETS = {
    "eq_models.pt": eq_m2.EQ_CHECKPOINT_SHA,
    "master_controller.pt": eq_m2.M2_CHECKPOINT_SHA,
    "replay.zip": REPLAY_SHA,
}
FIELDS = (*METRICS, "peak", "rms", "above_full_scale")
V3_FIELDS = ("guard_s", "dead_frac", "d_kl", "d_mod", "d_flat")
V4_FIELDS = ("p_rev_7c_mean", "g_ph_mean", "g_mag_mean")
DIAG = ("v3_source", *V3_FIELDS, *V4_FIELDS, "teacher_lag_samples", "teacher_zero_lag_corr")


def validate_measurements(scores, hashes, row, arms):
    sid = row["sample_id"]
    if set(scores) != set(arms) or set(hashes) != set(arms):
        raise ValueError(f"Unexpected methods on {sid}")
    for arm in arms:
        item = scores[arm]
        if (
            not re.fullmatch("[a-f0-9]{64}", hashes[arm])
            or set(item) != set(FIELDS)
            or not np.isfinite(list(item.values())).all()
        ):
            raise ValueError(f"Invalid measurements on {sid} / {arm}")
        count = item["above_full_scale"]
        if (
            type(count) is not int
            or not 0 <= count <= 2 * row["frames"]
            or (count > 0) != (item["peak"] > 1)
            or not 0 <= item["rms"] <= item["peak"]
            or not -1 <= item["ssim"] <= 1
            or item["abs_rms_db"] < 0
        ):
            raise ValueError(f"Invalid range on {sid} / {arm}")


def validate_record(rec, row):
    sid = row["sample_id"]
    if (
        any(rec.get(k) != row[k] for k in ("sample_id", "source_id", "frames"))
        or rec.get("manifest") != EXPECTED
        or rec.get("assets") != ASSETS
    ):
        raise ValueError(f"Inconsistent cohort or assets on {sid}")
    tr, scores, hashes = rec["trace"], rec["scores"], rec["pcm_sha256"]
    if (
        set(tr)
        != {
            "controllers",
            "v3_source",
            "v3",
            "v4",
            "teacher_lag_samples",
            "teacher_zero_lag_corr",
        }
        or tr["controllers"] != STRENGTHS
    ):
        raise ValueError(f"Inconsistent controllers on {sid}")
    if set(tr["v3"]) != set(V3_FIELDS) or set(tr["v4"]) != {*V4_FIELDS, "parity_max_abs_diff"}:
        raise ValueError(f"Incomplete diagnostics on {sid}")
    diag = {**tr, **tr["v3"], **tr["v4"]}
    if (
        not np.isfinite([diag[k] for k in DIAG[1:]]).all()
        or diag["guard_s"] not in (0.0, 1.0)
        or abs(diag["teacher_lag_samples"]) > 512
        or diag["parity_max_abs_diff"] is not None
    ):
        raise ValueError(f"Invalid diagnostics on {sid}")
    source = "DSP" if accept_v3(tr["v3"]) else "A0"
    if tr["v3_source"] != source:
        raise ValueError(f"Inconsistent V3 source on {sid}")
    if set(scores) != set(ARMS) or set(hashes) != set(ARMS):
        raise ValueError(f"Unexpected methods on {sid}")
    if source == "A0" and (hashes["v3"] != hashes["A0"] or scores["v3"] != scores["A0"]):
        raise ValueError(f"Invalid V3 fallback on {sid}")
    validate_measurements(scores, hashes, row, ARMS)
    return {k: diag[k] for k in DIAG}


def summarize(dest, rows, records=None, *, quiet=False):
    """Require one complete, reproducible observation per matched clip."""
    if rows != cohort():
        raise ValueError("Use the entire pinned Dev cohort")
    if records is None:
        files = {p.name for p in dest.glob("*.json")} - {
            "summary.json",
            "effects.json",
            "audit.json",
        }
        if files != {r["sample_id"] + ".json" for r in rows}:
            raise ValueError("Expected one record per clip")
        objects = [json.loads((dest / (r["sample_id"] + ".json")).read_text()) for r in rows]
    else:
        objects = [json.loads(line) for line in records.read_text().splitlines()]
    if [o["sample_id"] for o in objects] != [r["sample_id"] for r in rows]:
        raise ValueError("Expected one record per clip in manifest ID order")
    diagnostics = [validate_record(o, r) for o, r in zip(objects, rows, strict=True)]
    summary = dict(
        n=len(rows),
        sources=len({r["source_id"] for r in rows}),
        observations=len(rows) * len(ARMS),
        manifest=EXPECTED,
        assets=ASSETS,
        controllers=STRENGTHS,
        v3_sources=Counter(d["v3_source"] for d in diagnostics),
        means={},
        peaks_over_one={},
    )
    for arm in ARMS:
        obs = [o["scores"][arm] for o in objects]
        summary["means"][arm] = {k: float(np.mean([v[k] for v in obs])) for k in METRICS}
        summary["peaks_over_one"][arm] = sum(v["above_full_scale"] > 0 for v in obs)
    dest.mkdir(parents=True, exist_ok=True)
    with (
        (dest / "paired.csv").open("w", newline="") as f,
        (dest / "diagnostics.csv").open("w", newline="") as g,
    ):
        panel, diag = csv.writer(f, lineterminator="\n"), csv.writer(g, lineterminator="\n")
        panel.writerow(
            ["sample_id", "source_id", "method", "parent", "controller", *FIELDS, "pcm_sha256"]
        )
        diag.writerow(["sample_id", "source_id", *DIAG])
        for o, d in zip(objects, diagnostics, strict=True):
            pair = [o["sample_id"], o["source_id"]]
            diag.writerow([*pair, *d.values()])
            for arm in ARMS:
                parent, controller = RECIPES.get(arm, ("", ""))
                panel.writerow(
                    [
                        *pair,
                        arm,
                        parent,
                        controller,
                        *(o["scores"][arm][k] for k in FIELDS),
                        o["pcm_sha256"][arm],
                    ]
                )
    (dest / "records.jsonl").write_text(
        "".join(json.dumps(o, allow_nan=False) + "\n" for o in objects)
    )
    (dest / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    if not quiet:
        print(
            f"{len(rows)} clips, {summary['sources']} songs, {summary['observations']} paired measurements"
        )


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
            validate_record(prev, r)
            continue
        obj = evaluate(bridge, a.data, r)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, allow_nan=False) + "\n")
        tmp.replace(path)
        print(
            r["sample_id"],
            obj["trace"]["v3_source"],
            round(time.perf_counter() - start, 1),
            flush=True,
        )
    if a.shards == 1:
        summarize(a.out, rows)


if __name__ == "__main__":
    main()
