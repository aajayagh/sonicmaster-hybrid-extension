"""Locate val rows using only the publisher's JSON sidecars. No audio is read."""

import bisect
import csv
import hashlib
import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from scripts.v36.val_manifest import REV

BASE = (
    "https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/" + REV + "/"
)
LOCAL = threading.local()


def sidecar(shard):
    if not hasattr(LOCAL, "http"):
        LOCAL.http = requests.Session()
    for attempt in range(3):
        try:
            r = LOCAL.http.get(BASE + f"{shard:05d}.json", timeout=(15, 45))
            r.raise_for_status()
            rows = [json.loads(line) for line in r.content.splitlines() if line]
            break
        except (ValueError, requests.RequestException):
            if attempt == 2:
                raise
    ids = [row["id"] for row in rows]
    if ids != sorted(ids) or len(set(ids)) != len(ids):
        raise ValueError("Unsorted sidecar: " + str(shard))
    return rows, ids, hashlib.sha256(r.content).hexdigest()


def run():
    out = Path("/kaggle/working/val_catalog")
    out.mkdir(exist_ok=False)
    val_path = Path("artifacts/v36/val/val_manifest.csv")
    val = {r["sample_id"]: r for r in csv.DictReader(val_path.open())}
    dev = {
        r["sample_id"]
        for r in json.loads(
            Path(
                "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
            ).read_text()
        )
    }
    if len(dev) != 280 or len(val) != 3500:
        raise ValueError("Unexpected registration")
    wanted = sorted(val)
    jobs = [(1, 1894, 0, len(wanted))]
    locations = {}
    examined = 0

    def search(job):
        low, high, lo, hi = job
        n = (low + high) // 2
        records, ids, digest = sidecar(n)
        a = bisect.bisect_left(wanted, ids[0], lo, hi)
        b = bisect.bisect_right(wanted, ids[-1], a, hi)
        children = []
        if lo < a:
            if low == n:
                raise ValueError("Missing lower val IDs")
            children.append((low, n - 1, lo, a))
        if b < hi:
            if high == n:
                raise ValueError("Missing upper val IDs")
            children.append((n + 1, high, b, hi))
        protected = sum(
            r["meta"]["split"] == "test" and r["id"] not in dev for r in records
        )
        found = {}
        for sid in wanted[a:b]:
            i = bisect.bisect_left(ids, sid)
            if i == len(ids) or ids[i] != sid:
                raise ValueError("Missing val ID " + sid)
            m = records[i]["meta"]
            if (m["split"], str(m["source_id"]), m["prompt"]) != (
                "val",
                val[sid]["source_id"],
                val[sid]["prompt"],
            ):
                raise ValueError("Val metadata disagrees for " + sid)
            found[sid] = {
                "parquet": f"data/{n:05d}.parquet",
                "ordinal": i,
                "sidecar_sha256": digest,
                "file_rows": len(ids),
                "other_test_rows": protected,
            }
        return children, found

    with ThreadPoolExecutor(6) as pool:
        while jobs:
            examined += len(jobs)
            next_jobs = []
            for children, found in pool.map(search, jobs):
                next_jobs.extend(children)
                locations.update(found)
            jobs = next_jobs
            print("Metadata sidecars", examined, "val IDs", len(locations), flush=True)
    if set(locations) != set(wanted):
        raise ValueError("Val catalog incomplete")
    result = {
        "dataset_revision": REV,
        "val_manifest_sha256": hashlib.sha256(val_path.read_bytes()).hexdigest(),
        "rows": locations,
        "n_sources": len({r["source_id"] for r in val.values()}),
        "parts": len({r["parquet"] for r in locations.values()}),
        "protected_neighbors": dict(
            Counter(
                "present" if r["other_test_rows"] else "absent"
                for r in locations.values()
            )
        ),
    }
    (out / "locations.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    run()
