"""Aggregate the three A1 follow-up experiments and paired source intervals."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.extension.a1_followup_score import OUT, RECHECK, REVERB, V4, save_json
from scripts.extension.eval_dev import source_bootstrap_ci


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def local_values(folder):
    spec, pq = [read(folder / f"{file}.json") for file in ("spectral", "pq")]
    assert spec.keys() == pq.keys()
    for sid, values in spec.items():
        assert values.keys() == pq[sid].keys()
        for arm, value in values.items():
            value["pq"] = pq[sid][arm]
    return spec


def existing_dev():
    cached = {}
    for row in read_csv(RECHECK / "paired_scores.csv"):
        if row["arm"] in ("A0", "v3_label", "v3_blind", "v4_4"):
            cached.setdefault(row["sample_id"], {})[row["arm"]] = {
                k: float(row[k]) for k in ("ssim", "kl1000", "pq")}
    for row in read_csv(V4 / "matched_dev_v4_8_a1_deadzone/per_sample.csv"):
        sid = row["sample_id"]
        assert float(row["pq_A0"]) == cached[sid]["A0"]["pq"]
        assert float(row["pq_v4_4"]) == cached[sid]["v4_4"]["pq"]
        cached[sid]["A1"] = {k: float(row[k]) for k in ("ssim", "kl1000", "pq")}
    return cached


def group_stats(rows, values, pairs):
    result = {"n": len(rows), "sources": len({r["source_id"] for r in rows}), "arms": {}, "vs": {}}
    def items(arm):
        return [values[r["sample_id"]][arm] for r in rows]
    for arm in values[rows[0]["sample_id"]]:
        arr = items(arm)
        stats = {k: float(np.mean([a[k] for a in arr])) for k in ("ssim", "kl1000", "pq")}
        if all("msd" in a for a in arr):
            stats["msd"] = float(np.mean([a["msd"] for a in arr]))
        vocal_errors = [a["guard_errors"]["vocal"] for a in arr if "vocal" in a.get("guard_errors", {})]
        if vocal_errors:
            stats["vocal_band_abs_error"] = float(np.mean(vocal_errors))
        result["arms"][arm] = stats
    for arm, ref in pairs:
        differences = []
        for row, a, b in zip(rows, items(arm), items(ref), strict=True):
            differences.append({"source_id": row["source_id"], "pq": a["pq"] - b["pq"],
                                "ssim": a["ssim"] - b["ssim"]})
        result["vs"][arm + "_minus_" + ref] = {
            metric: {"mean_clip": float(np.mean([r[metric] for r in differences])),
                     "source_ci": source_bootstrap_ci(differences, metric)}
            for metric in ("pq", "ssim")}
    return result


def dsp_results(cached):
    folder = OUT / "dsp_only"
    values = local_values(folder)
    for sid, item in values.items():
        item.update(cached[sid])
    rows = read(RECHECK / "manifest.json")
    meta = {r["sample_id"]: r for r in read(folder / "export.json")}
    diag = {r["sample_id"]: r for r in read_csv(V4.parent / "dev/hybrid_v3_blind/blind_dev_diagnostics.csv")}
    groups = {"all": rows}
    for row in rows:
        sid = row["sample_id"]
        tags = set(row["degradations"])
        d = diag[sid]
        guard = float(d["guard_s"]) > 0.5
        uses_v3_dsp = not (guard or tags & (REVERB | {"clip"}))
        uses_blind_dsp = not guard and float(d["d_kl"]) <= 1.0 and float(d["d_mod"]) <= 0.08
        applied = set(meta[sid]["applied"])
        coverage = "passthrough" if not applied else "all_tags" if applied == tags else "partial"
        if not applied:
            assert values[sid]["input"]["pq"] == values[sid]["dsp_only"]["pq"]
        tags_for_group = [f"{len(tags)}_errors", "multi" if len(tags) > 1 else "single",
                          coverage, "with_reverb" if tags & REVERB else "without_reverb",
                          "v3_dsp" if uses_v3_dsp else "v3_a0",
                          "blind_dsp" if uses_blind_dsp else "blind_a0"]
        if applied:
            tags_for_group += ["processed"]
        if uses_v3_dsp and applied:
            tags_for_group += ["v3_and_dsp_processed"]
        if uses_v3_dsp and not tags & {"xband", "vocal"}:
            tags_for_group += ["v3_peq"]
        for label in tags_for_group + ["tag_" + t for t in sorted(tags)]:
            groups.setdefault(label, []).append(row)
    pairs = (("dsp_only", "input"), ("dsp_only", "A0"), ("A1", "A0"), ("v3_label", "dsp_only"))
    out = {"groups": {k: group_stats(v, values, pairs) for k, v in groups.items()},
           "applied_tag_counts": dict(Counter(tag for r in meta.values() for tag in r["applied"]))}
    if (folder / "fad.json").is_file():
        out["fad"] = read(folder / "fad.json")
    return out


def vocal_results(cached):
    folder = OUT / "vocal"
    values = local_values(folder)
    rows = read(folder / "manifest.json")
    groups = {"all": rows}
    for r in rows:
        values[r["sample_id"]].update({a: cached[r["sample_id"]][a] for a in ("A0", "A1")})
        groups.setdefault(r["vocal_group"], []).append(r)
    pairs = (("vocal_mask", "A1"), ("constant_mix", "A1"), ("vocal_mask", "constant_mix"))
    return {"groups": {k: group_stats(v, values, pairs) for k, v in groups.items()}}


def medley_results(dataset="medley"):
    folder = OUT / dataset
    values = local_values(folder)
    rows = read(folder / "manifest.json")
    groups = {"all": rows}
    for r in rows:
        groups.setdefault(r["case"], []).append(r)
    if dataset == "medley_extended":
        routes = read(folder / "v3_routes.json")
        for row in rows:
            sid = row["sample_id"]
            route = routes[sid]
            groups.setdefault("v3_" + route, []).append(row)
            if route in {"S", "S_guard"}:
                for metric in ("pq", "ssim", "kl1000"):
                    assert values[sid]["A0"][metric] == values[sid]["v3_label"][metric], sid
        pairs = (("v3_label", "A0"), ("A1", "A0"))
    else:
        pairs = (("dsp", "input"), ("A1", "A0"))
    return {"groups": {k: group_stats(v, values, pairs) for k, v in groups.items()}}


def main():
    cached = existing_dev()
    results = {}
    for folder, fn in (("dsp_only", lambda: dsp_results(cached)), ("vocal", lambda: vocal_results(cached)),
                       ("medley", medley_results), ("medley_extended", lambda: medley_results("medley_extended"))):
        if (OUT / folder / "pq.json").is_file() and (OUT / folder / "spectral.json").is_file():
            results[folder] = fn()
    save_json(OUT / "summary.json", results)


if __name__ == "__main__":
    main()
