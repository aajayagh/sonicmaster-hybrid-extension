"""Build the official val manifest and audit source IDs on a Kaggle CPU worker."""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import requests

REV = "04cc0dd51ff748b41373308d9ee152796c840233"
URL = f"https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/{REV}/SonicMasterdataset.jsonl"


def format_val(item):
    # Field order and group names follow scripts/generate_manifests.py::format_row.
    sid, source = item["id"], str(item["source_id"])
    groups, tags = item["degradations"], item["degradations_specifics"]
    hidden = item.get("hidden_clipping", [False, 0])
    return {
        "sample_id": sid,
        "source_id": source,
        "variant": sid.rsplit("_", 1)[1],
        "split": "val",
        "num_degradations": len(groups),
        "degradation_group": {1: "Single", 2: "Double", 3: "Triple"}[len(groups)],
        "degradations": ";".join(groups),
        "degradations_specifics": ";".join(tags),
        "prompt": item["prompt"],
        "alt_prompt": item.get("alt_prompt", ""),
        "hidden_clipping": hidden[0]
        if isinstance(hidden, list) and hidden
        else bool(hidden),
        "hidden_clipping_level": hidden[1]
        if isinstance(hidden, list) and len(hidden) > 1
        else 0,
        "clip_start": item.get("clip_start", 0),
        "clip_end": item.get("clip_end", 30),
        "duration": item.get("duration", 30),
        "sample_rate": 44100,
        "channels": 2,
        "genre_group": item.get("genre_group", ""),
        "name": item.get("name", ""),
        "gender": item.get("gender", ""),
        "clean_filename": source + ".flac",
        "degraded_filename": sid + ".flac",
    }


def run(iad_path, out):
    if not Path("/kaggle/working").is_dir():
        raise RuntimeError("Run this audit on Kaggle")
    out.mkdir(parents=True, exist_ok=False)
    source = Path("/kaggle/temp/v36-official-metadata.jsonl")
    digest = hashlib.sha256()
    length = 196207279
    with requests.Session() as http, source.open("wb") as f:
        for start in range(0, length, 4 << 20):
            end = min(length, start + (4 << 20)) - 1
            for attempt in range(3):
                try:
                    resp = http.get(
                        URL,
                        params={"range": f"{start}-{end}"},
                        headers={"Range": f"bytes={start}-{end}"},
                        timeout=(15, 60),
                    )
                    resp.raise_for_status()
                    if (
                        resp.status_code != 206
                        or resp.headers.get("Content-Range")
                        != f"bytes {start}-{end}/{length}"
                        or len(resp.content) != end - start + 1
                    ):
                        raise ValueError("Bad response extent from HF")
                    data = resp.content
                    break
                except (ValueError, requests.RequestException):
                    if attempt == 2:
                        raise
            f.write(data)
            digest.update(data)
    if (
        digest.hexdigest()
        != "33dde207934aa8ef167bf601a7777d07cd6d8a6b758c18b2e51e836d02ff39bb"
    ):
        raise ValueError("Metadata hash differs from the pinned Git LFS pointer")
    ids = defaultdict(set)
    counts = Counter()
    rows = []
    record_ids = []
    with source.open() as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                record_ids.append(item["id"])
                split = item["split"]
                ids[split].add(str(item["source_id"]))
                counts[split] += 1
                if split == "val":
                    rows.append(format_val(item))
    val = ids["val"]
    iad = json.loads(iad_path.read_text())
    variants = defaultdict(set)
    for row in rows:
        variants[row["source_id"]].add(row["variant"])
    invalid = [s for s, v in variants.items() if v != {f"deg{i}" for i in range(1, 8)}]
    val_train, val_test = sorted(val & ids["train"]), sorted(val & ids["test"])
    roster = set(iad["source_ids"])
    audit = {
        "dataset": URL,
        "revision": REV,
        "metadata_sha256": digest.hexdigest(),
        "source_counts": {k: len(v) for k, v in ids.items()},
        "clip_counts": dict(counts),
        "val_minus_expected": {"sources": len(val) - 500, "clips": len(rows) - 3500},
        "val_intersect_train": val_train,
        "val_intersect_test": val_test,
        "invalid_variant_sources": invalid,
        "iad_provenance": {k: v for k, v in iad.items() if k != "source_ids"},
        "iad_in_val": sorted(roster & val),
        "iad_outside_val": sorted(roster - val),
    }
    rows.sort(key=lambda r: r["sample_id"])
    dev_path = Path("artifacts/10_extension/v4/matched_dev_recheck/manifest.json")
    dev_ids = {r["sample_id"] for r in json.loads(dev_path.read_text())}
    wanted = dev_ids | {r["sample_id"] for r in rows}
    # Physical HF sidecars are ordered by ID. Each remote lookup must still verify ID and prompt.
    positions = {sid: i for i, sid in enumerate(sorted(record_ids)) if sid in wanted}
    if set(positions) != wanted or len(dev_ids) != 280:
        raise ValueError("Incomplete val / registered Dev lookup")
    (out / "row_positions.json").write_text(
        json.dumps(positions, sort_keys=True) + "\n"
    )
    if not rows:
        raise ValueError("Official val is empty")
    order = {s: i % 5 for i, s in enumerate(sorted(val))}
    for row in rows:
        row["shard"] = order[row["source_id"]]
    dest = out / "val_manifest.csv"
    with dest.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    audit["manifest_sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
    audit["shards"] = dict(Counter(r["shard"] for r in rows))
    passed = (
        not (val_train or val_test or invalid or roster - val)
        and len(val) == 500
        and len(ids["test"]) == 1000
        and len(rows) == len({r["sample_id"] for r in rows}) == 3500
        and len(roster) == 275
        and all(r["prompt"].strip() for r in rows)
    )
    audit["valid_for_a0"] = passed
    (out / "clean_splits_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    source.unlink()  # Download cache only. Retain its digest and the complete val manifest.
    if not passed:
        raise ValueError("Inspect clean_splits_audit.json before inference")
    print(
        "VAL AUDIT",
        len(val),
        "sources,",
        len(rows),
        "clips,",
        len(roster & val),
        "IAD sources",
        flush=True,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--iad", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.iad, args.out)
