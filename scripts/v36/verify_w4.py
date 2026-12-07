"""Reconcile the three private CPU inference shards before scoring W4."""

import argparse
import hashlib
import json
import re

from job_result import check_private_package, keep_bytes
from kaggle_access import output_pages
from kaggle_control import ROOT, check_workspace
from pack_evaluation import CPU_PARITY, DEV, OWNER, W4
from val_delivery import api_for, download
from val_native_inputs import sha


def verify(refs):
    check_workspace()
    jobs = {}
    for ref in refs:
        match = re.fullmatch(rf"{OWNER}/sc203-v36-w4-cpu-s([012])-r[0-9]+", ref)
        if not match or int(match[1]) in jobs:
            raise ValueError("Expected one private W4 CPU ref per shard")
        jobs[int(match[1])] = ref
    if jobs.keys() != {0, 1, 2}:
        raise ValueError("Supply all three W4 inference refs")
    api = api_for(OWNER)
    states = {ref: str(api.kernels_status(ref).status).split(".")[-1] for ref in refs}
    for ref, state in states.items():
        print(ref, state, flush=True)
    if any(s != "COMPLETE" for s in states.values()):
        return False

    protocol = json.loads((ROOT / W4).read_text())
    manifest = ROOT / DEV
    rows = json.loads(manifest.read_text())
    sources = sorted({r["source_id"] for r in rows})
    if (len(rows), len({r["sample_id"] for r in rows}), len(sources)) != (280, 280, 40):
        raise ValueError("Unexpected Dev roster")
    if sha(manifest) != protocol["dev_manifest_sha256"]:
        raise ValueError("Dev manifest differs from registration")
    derived = {"v3_gt", "A0_blind", "v3_blind"}
    evidence = {
        "dev_manifest_sha256": protocol["dev_manifest_sha256"],
        "parity_sha256": sha(ROOT / CPU_PARITY),
        "prompt": protocol["prompt"],
        "sources": len(sources),
        "clips": len(rows),
        "shards": [],
    }
    for shard, ref in sorted(jobs.items()):
        check_private_package(api, ref)
        group = set(sources[shard::3])
        roster = {r["sample_id"]: r for r in rows if r["source_id"] in group}
        base = f"w4_s{shard}/"
        actual = []
        receipts = []
        for page in output_pages(api, ref):
            for entry in page.files:
                if entry.file_name.endswith(".flac"):
                    actual.append(entry.file_name)
                elif entry.file_name == base + "infer_receipt.json":
                    receipts.append(download(entry.url))
        expected = {f"{base}{arm}/{sid}.flac" for sid in roster for arm in derived}
        if (
            set(actual) != expected
            or len(actual) != len(expected)
            or len(receipts) != 1
        ):
            raise ValueError("Incomplete or unexpected W4 output inventory: " + ref)
        raw = receipts[0]
        d = json.loads(raw)
        if (
            (d["mode"], d["shard"], d["shards"], d["config"]["backend"])
            != ("w4", shard, 3, "cpu")
            or not d.get("complete")
            or d["blind_prompt"] != evidence["prompt"]
            or d["dev_manifest_sha256"] != evidence["dev_manifest_sha256"]
            or d["parity_sha256"] != evidence["parity_sha256"]
            or (d["expected_clips"], d["expected_sources"]) != (len(roster), len(group))
            or len(d["rows"]) != len(roster)
            or {r["sample_id"] for r in d["rows"]} != roster.keys()
        ):
            raise ValueError("W4 inference receipt differs from registration: " + ref)
        for r in d["rows"]:
            source = roster[r["sample_id"]]
            if (
                (r["source_id"], r["frames"]) != (source["source_id"], source["frames"])
                or r["arms"].keys() != derived
                or any(v["frames"] < r["frames"] for v in r["arms"].values())
            ):
                raise ValueError(
                    "Different W4 source, scoring interval or arms: " + r["sample_id"]
                )
        evidence["shards"].append(
            {
                "ref": ref,
                "sources": len(group),
                "clips": len(roster),
                "flac_files": len(actual),
                "inference_receipt_sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    check_workspace()
    path = ROOT / "artifacts/v36/blind_prompt/inference.json"
    keep_bytes(path, (json.dumps(evidence, indent=2) + "\n").encode())
    print("Verified 280 Dev IDs, 40 sources and 840 published inference FLACs")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("refs", nargs=3)
    if not verify(parser.parse_args().refs):
        raise SystemExit(2)
