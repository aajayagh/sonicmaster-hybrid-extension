"""Audit Dev sources and attach upstream clip metadata without using it to fit EQ."""
import csv
import hashlib
import json
from collections import defaultdict

from guided_eq_dev import ROOT, OUT


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    paths = [OUT / directory / "manifest.json" for directory in ("", "other_eq", "limits")]
    upstream = ROOT / "artifacts/14_run7000/manifest7000.jsonl"
    with upstream.open(encoding="utf8") as stream:
        metadata = {r["sample_id"]: r for r in map(json.loads,stream)}
    with (ROOT / "artifacts/pa1_audio_router/pilot/inputs_manifest.csv").open(encoding="utf-8-sig") as stream:
        original = list(csv.DictReader(stream))
    splits = defaultdict(set)
    for r in original:
        splits[r["split_ext"]].add(r["source_id"])
    rows = []
    for path in paths:
        if path.exists():
            for row in read_json(path):
                m = metadata[row["id"]]
                assert row["source"] in splits["dev"]
                rows.append({**row, **{k:m.get(k) for k in ("clip_start","clip_end","vocalinstrumental",
                                                            "hidden_clipping","degradation_tracking")},
                             "split":"dev"})
    content = defaultdict(set)
    for row in rows:
        content[row["sha256"]["clean"]].add(row["source"])
    audit = {
        "clips": len(rows), "sources": len({r["source"] for r in rows}),
        "subgroups_by_manifest": {str(p.relative_to(OUT)): sorted({r["source"] for r in read_json(p)})
                                   for p in paths if p.exists()},
        "dev_confirm_source_overlap": sorted(splits["dev"] & splits["confirm"]),
        "same_clean_file_across_distinct_sources": [sorted(v) for v in content.values() if len(v)>1],
        "independent_holdout": None,
        "provenance": {"checkpoint_lock": read_json(ROOT / "artifacts/14_run7000/reproduction_config_lock.json")["run_lock"],
                       "prompt": "Make it sound better!", "precision": "fp32",
                       "flow_device": "cuda", "vae_device": "cpu for X-band; see receipt for other clips"},
        "manifest_sha256": hashlib.sha256(upstream.read_bytes()).hexdigest()
    }
    (OUT / "split_audit.json").write_text(json.dumps(audit,indent=2))
    (OUT / "audited_manifest.json").write_text(json.dumps(rows,indent=2))


if __name__ == "__main__":
    main()
