"""Summarize V5 harm against A0 using the frozen C3b scores."""
from __future__ import annotations

import argparse
import ast
import base64
import csv
import hashlib
import json
import zlib
from collections import Counter
from pathlib import Path

import numpy as np


ROOT = Path("artifacts/10_extension/v5/clean_retrain/c3b")
ARMS = ("c4_gamma1_fixed", "c4_v3_learned", "c4_v3_learned_gamma1")
REVERB = {"big", "mix", "real", "small"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def registered_rows(path, summary):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    payload, = (
        node.args[0].value for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr == "b64decode" and isinstance(node.args[0], ast.Constant)
    )
    files = json.loads(zlib.decompress(base64.b64decode(payload)))
    registry = json.loads(files["artifacts/v36/val/c3b_registered.json"])
    key = "artifacts/10_extension/v5/clean_retrain/clean_splits.json"
    assert hashlib.sha256(files[key].encode()).hexdigest() == summary["split_sha256"]
    assert registry["val_manifest.csv"]["registry_sha256"] == summary["validation_manifest_sha256"]
    assert registry["gt_a0_manifest.csv"]["registry_sha256"] == summary["a0_manifest_sha256"]
    val = registry["val_manifest.csv"]["rows"]
    teacher = registry["gt_a0_manifest.csv"]["rows"]
    assert len(val) == len(teacher) == 560
    rows = {row["sample_id"]: row for row in val}
    sources = json.loads(files[key])["val_sources"]
    assert len(sources) == 80
    assert set(rows) == {f"{src}_deg{i}" for src in sources for i in range(1, 8)}
    assert Counter((r["source_id"], r["sample_id"]) for r in val) == Counter(
        (r["source_id"], r["sample_id"]) for r in teacher
    )
    return rows, registry


def compare(sid, row, arm, tag, errors):
    x, s, y = errors
    a0 = x - s
    harm = y - s
    if a0 > 0:
        group = "B" if harm > 0 else "A"
    else:
        group = "C" if harm < 0 else "D"
    tags = row["degradations_specifics"].split(";")
    return dict(sample_id=sid, source_id=row["source_id"], arm=arm, metric=tag,
                degradations=len(tags), reverb=bool(set(tags) & REVERB),
                eX=x, eS=s, eY=y, B_A0=a0, B_V5=x-y, H=harm, group=group,
                worse_than_input=y > x, tied=y == s,
                lost_more_than_half=a0 > 0 and harm > 0.5 * a0)


def summarize(rows, sources, weights, guard=False):
    index = np.searchsorted(sources, [row["source_id"] for row in rows])
    h = np.asarray([row["H"] for row in rows])
    x = np.asarray([row["eX"] for row in rows])
    n = np.bincount(index, minlength=len(sources))
    hs = np.bincount(index, weights=h, minlength=len(sources))
    xs = np.bincount(index, weights=x, minlength=len(sources))
    counts = weights @ n
    weighted_harm = weights @ hs
    denominator = weights @ xs if guard else counts
    valid = denominator > 0
    ci = np.quantile(weighted_harm[valid] / denominator[valid], [0.025, 0.975])
    tail = int(np.ceil(len(rows) / 10))
    groups = Counter(row["group"] for row in rows)
    result = dict(clips=len(rows), sources=int(np.count_nonzero(n)),
                  **{key: groups[key] for key in "ABCD"},
                  a0_better=groups["A"] + groups["B"], lost_benefit=groups["B"],
                  worse_than_input=sum(row["worse_than_input"] for row in rows),
                  lost_more_than_half=sum(row["lost_more_than_half"] for row in rows),
                  mean=float(h.mean()), median=float(np.median(h)),
                  p90=float(np.quantile(h, .9)), p95=float(np.quantile(h, .95)),
                  tail_mean=float(np.sort(h)[-tail:].mean()), tail_n=tail, maximum=float(h.max()),
                  guard=float(h.sum()/x.sum()) if guard else None,
                  ci_low=float(ci[0]), ci_high=float(ci[1]), bootstrap_undefined=int((~valid).sum()))
    return result, hs, xs


def write_csv(path, rows):
    tmp = path.with_suffix(".partial")
    with tmp.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def write_json(path, data):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path, default=Path("tmp/c3_jobs/sc203-v5-c3-score-r1/kernel.py"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    summary, spectral, pq = [read(ROOT / name) for name in ("summary.json", "spectral.json", "pq.json")]
    manifest, registry = registered_rows(args.kernel, summary)
    assert set(spectral) == set(pq["ids"]) == set(manifest) and len(pq["ids"]) == 560
    pq = {arm: dict(zip(pq["ids"], values, strict=True)) for arm, values in pq["scores"].items()}
    sources = np.array(sorted({row["source_id"] for row in manifest.values()}))
    weights = np.random.default_rng(42).multinomial(80, np.full(80, 1 / 80), size=10_000)
    details, aggregates, influences = [], [], []
    for arm in ARMS:
        candidates = ("input", "A0", arm)
        metric_rows = {}
        for tag, entry in summary["guards"][arm]["attributes"].items():
            tagged = [sid for sid, row in manifest.items() if tag in row["degradations_specifics"].split(";")]
            assert len(tagged) == entry["n"]
            metric_rows[tag] = [
                compare(sid, manifest[sid], arm, tag, [spectral[sid][a]["guard_errors"][tag] for a in candidates])
                for sid in tagged
            ]
        metric_rows["pq"] = [compare(sid, manifest[sid], arm, "pq", [-pq[a][sid] for a in candidates])
                             for sid in manifest]
        metric_rows["ssim"] = [compare(sid, manifest[sid], arm, "ssim", [-spectral[sid][a]["ssim"] for a in candidates])
                               for sid in manifest]
        for metric, rows in metric_rows.items():
            if not rows:
                continue
            entry = summary["guards"][arm]["attributes"].get(metric)
            guard = bool(entry and entry["eligible"])
            denominator = sum(r["eX"] for r in rows) if guard else None
            details.extend({**row, "guard_contribution": row["H"]/denominator if guard else None} for row in rows)
            for group in ("all", "reverb", "non_reverb", "single", "double", "triple"):
                by_count = {"single": 1, "double": 2, "triple": 3}
                selected = [r for r in rows if group == "all" or
                            (group in by_count and r["degradations"] == by_count[group]) or
                            (group == "reverb" and r["reverb"]) or
                            (group == "non_reverb" and not r["reverb"])]
                if not selected:
                    continue
                stats, hs, xs = summarize(selected, sources, weights, guard)
                aggregates.append(dict(arm=arm, metric=metric, subset=group, **stats))
                if group != "all" or not guard:
                    continue
                full = stats["guard"]
                assert abs(full - entry["normalized_vs_A0"]) <= 1e-8, (arm, metric, full)
                assert (full > .05) == entry["violated"]
                for src, h, x in zip(sources, hs, xs, strict=True):
                    remaining = xs.sum() - x
                    loo = float((hs.sum() - h) / remaining) if remaining > 0 else None
                    influences.append(dict(arm=arm, metric=metric, source_id=src, guard=full,
                                           leave_source_out=loo, change=loo-full if loo is not None else None,
                                           flips=(loo > .05) != (full > .05) if loo is not None else None))
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "harm_by_clip.csv", details)
    write_csv(args.out / "harm_by_tag.csv", aggregates)
    write_csv(args.out / "leave_source_out.csv", sorted(influences, key=lambda r: -abs(r["change"] or 0)))
    write_json(args.out / "registry.json", registry)
    write_json(args.out / "protocol.json", {"inputs_sha256": {p.name: digest(p) for p in (
        args.kernel, ROOT / "summary.json", ROOT / "spectral.json", ROOT / "pq.json", Path(__file__)
    )}, "bootstrap": {"unit": "source_id", "draws": 10_000, "seed": 42}, "numpy": np.__version__,
        "clips": len(manifest), "sources": len(sources), "verified_guards": sum(
            entry["eligible"] for arm in ARMS for entry in summary["guards"][arm]["attributes"].values()
        ), "checkpoints": summary["checkpoints"], "selected": summary["decision"]["selected"]})
    print(f"Validated {len(manifest)} clips from {len(sources)} sources. Wrote {len(details)} comparisons.")
    for row in aggregates:
        if row["arm"] == ARMS[-1] and row["subset"] == "all" and row["metric"] in ("bright", "clip"):
            print(row)


if __name__ == "__main__":
    main()
