"""Verify and summarize the C3c decoder probe and export diagnostics."""
from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

import numpy as np

from scripts.extension.v5_c3c_harm import read, write_csv, write_json
from scripts.extension.v5_c3c_probe import EDGE, M0, RUN


def summarize_run(run, smoke):
    root = run / "c3c"
    registry = read(root / "registry.json")
    expected = {r["sample_id"] for r in registry["val_manifest.csv"]["rows"]}
    if smoke:
        expected = set(read(root / "smoke_ids.json"))
        files = sorted((root / "smoke").glob("*.json"))
    else:
        files = sorted((root / "telemetry").glob("shard_*/*.json"))
    cases = [read(path) for path in files if path.name != "protocol.json"]
    got = {row["sample_id"] for row in cases}
    if got != expected or len(got) != len(cases):
        raise ValueError(f"Missing {len(expected - got)} clips or duplicate outputs")
    assert len({c["checkpoint_sha256"] for c in cases}) == 1
    source_count = len({c["source_id"] for c in cases})
    export_rows = []
    routing_rows = []
    with (root / "harm_by_clip.csv").open(newline="", encoding="utf-8") as stream:
        harms = {(r["sample_id"], r["metric"]): r["group"] for r in csv.DictReader(stream) if r["arm"] == M0}
    for case in cases:
        sid = case["sample_id"]
        common = dict(sample_id=sid, source_id=case["source_id"])
        for name, item in case["exports"].items():
            mask = item["flatness_delta"]["-60"]
            errors = item["errors"]
            export_rows.append(dict(**common, arm=name, relevant_clip=(sid, "clip") in harms,
                                    relevant_bright=(sid, "bright") in harms,
                                    clip_error=errors["clip"], bright_error=errors["bright"],
                                    flatness=item["clip"], bright=item["bright"], peak=item["peak"], rms=item["rms"],
                                    crest=item["crest"], over_full_scale=item["over_full_scale"],
                                    near_full_scale=item["near_full_scale"], quiet_frames=mask["quiet_frames"],
                                    quiet_delta=mask["quiet_delta"], active_delta=mask["active_delta"]))
        numerators = np.sum([ch["weighted_numerators"] for ch in case["chunks"]], axis=0)
        denominator = np.sum([ch["denominators"] for ch in case["chunks"]], axis=0)
        labels = case["chunks"][0]["labels"]
        for band in ("all", "above_6khz"):
            ids = slice(None, -1) if band == "all" else slice(-1, None)
            num = numerators[ids].sum(axis=(0, 3))
            den = denominator[ids].sum(axis=(0, 2))
            for weight, row, total in zip(("raw", "a0_energy"), num, den, strict=True):
                scores = {k: float(v / total) if total else None for k, v in zip(labels, row, strict=True)}
                routing_rows.append(dict(**common, band=band, weight=weight,
                                         bright_group=harms.get((sid, "bright")), clip_group=harms.get((sid, "clip")),
                                         **scores))
    export_groups = {}
    for name in sorted({r["arm"] for r in export_rows}):
        clips = [r for r in export_rows if r["arm"] == name and r["relevant_clip"]]
        bright = [r for r in export_rows if r["arm"] == name and r["relevant_bright"]]
        export_groups[name] = {
            "mean_clip_error": statistics.mean(r["clip_error"] for r in clips) if clips else None,
            "mean_bright_error": statistics.mean(r["bright_error"] for r in bright) if bright else None,
            "quiet_delta_flatness": sum(r["quiet_delta"] for r in clips),
            "active_delta_flatness": sum(r["active_delta"] for r in clips),
        }
    summary = dict(clips=len(cases), sources=source_count,
                   ola_max_abs=max(c["ola_max_abs"] for c in cases),
                   original_max_abs=max((c["original_max_abs"] for c in cases if c["original_max_abs"] is not None), default=None),
                   edge_guard_deltas={c["sample_id"]: c["c3b_guard_deltas"][EDGE[c["sample_id"]]]
                                      for c in cases if c["sample_id"] in EDGE},
                   seconds_per_clip=statistics.median(c["seconds"] for c in cases),
                   peak_mib=max(c["peak_mib"] for c in cases), export_groups=export_groups)
    dest = root / "smoke_summary" if smoke else root
    dest.mkdir(exist_ok=True)
    write_csv(dest / "export.csv", export_rows)
    write_csv(dest / "routing.csv", routing_rows)
    report = ["# Ảnh hưởng của xuất audio", "", f"Dữ liệu gồm {len(cases)} clip từ {source_count} nguồn.", "",
              "| Arm | Sai số clip trung bình | Sai số bright trung bình | Tổng Δ flatness ở frame quiet | Tổng Δ ở frame active |",
              "|---|---:|---:|---:|---:|"]
    for arm, values in export_groups.items():
        cells = [f"{value:.8g}" if value is not None else "—" for value in values.values()]
        report.append(f"| {arm} | " + " | ".join(cells) + " |")
    report.extend(["", "Nhóm quiet dùng RMS mono dưới −60 dBFS của X1. Hai cột Δ dùng thay đổi có dấu so với X1.",
                   "Các sai số trung bình tính riêng trên các clip có nhãn tương ứng.", ""])
    (dest / "export_summary.md").write_text("\n".join(report), encoding="utf-8")
    groups = []
    for tag in ("bright", "clip"):
        for band in ("all", "above_6khz"):
            for weight in ("raw", "a0_energy"):
                for group in ("A", "B"):
                    records = [r for r in routing_rows if (r[f"{tag}_group"], r["band"], r["weight"]) ==
                               (group, band, weight)]
                    if not records:
                        continue
                    values = {}
                    for key in ("u_loc", "u_eff", "u_zero", "u_one", "gm_eff", "gp", "rg", "phase_cosine"):
                        valid = [r[key] for r in records if r[key] is not None]
                        values[key] = statistics.mean(valid) if valid else None
                    groups.append(dict(tag=tag, group=group, band=band, weight=weight,
                                       clips=len(records), sources=len({r["source_id"] for r in records}), **values))
    write_csv(dest / "routing_by_group.csv", groups)
    write_json(dest / "parity.json", summary)
    print(f"Validated {len(cases)} clips from {source_count} sources. Results in {dest}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    summarize_run(args.run, args.smoke)


if __name__ == "__main__":
    main()
