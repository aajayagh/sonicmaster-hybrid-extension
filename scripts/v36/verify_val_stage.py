"""Reconcile a complete private input dataset and its matching val-only CPU output."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path

from kaggle_control import ROOT, authenticate, check_workspace
from job_result import inspect
from pack_evaluation import ASSIGNED


def reconcile(shard, version):
    check_workspace()
    owner = ASSIGNED[shard]
    ref = f"{owner}/sc203-v36-val-native-s{shard}"
    kernel = f"{owner}/sc203-v36-val-input-s{shard}-r{version}"
    output = f"val_s{shard}/v36_val_hf_inputs.json"
    with (
        contextlib.redirect_stderr(io.StringIO()),
        contextlib.redirect_stdout(io.StringIO()),
    ):
        api = authenticate(owner)
    metadata = [
        d for d in api.dataset_list(mine=True, search=ref.split("/")[1]) if d.ref == ref
    ]
    if (
        len(metadata) != 1
        or not metadata[0].is_private
        or api.dataset_status(ref) != "ready"
    ):
        raise ValueError("Private native input dataset is not ready for " + ref)
    files = {}
    token = None
    while True:
        page = api.dataset_list_files(ref, page_token=token, page_size=500)
        for entry in page.files:
            if entry.name.endswith(".flac"):
                sid = Path(entry.name).stem
                if sid in files:
                    raise ValueError("Duplicate native filename")
                files[sid] = entry.total_bytes
        token = page.next_page_token
        if not token:
            break
    val = ROOT / "artifacts/v36/val"
    official = {
        r["sample_id"]: r
        for r in csv.DictReader((val / "val_manifest.csv").open())
        if int(r["shard"]) == shard
    }
    isolated = json.loads((val / "native_input_refs.json").read_text())["rows"]
    expected = set(official) & set(isolated)
    if set(files) != expected or any(n <= 0 for n in files.values()):
        raise ValueError("Native dataset file inventory differs")
    stage_status = str(api.kernels_status(kernel).status).rsplit(".", 1)[-1]
    print(
        ref, "private", len(files), "native inputs;", kernel, stage_status, flush=True
    )
    if stage_status != "COMPLETE":
        return
    inspect(kernel, [output])
    path = ROOT / ".git/v36-jobs" / kernel / "outputs" / output
    stage = json.loads(path.read_text())
    ready = {r["sample_id"]: r for r in stage["rows"]}
    if (
        stage["shard"] != shard
        or set(ready) != set(official) - expected
        or len(ready) != len(stage["rows"])
        or any(
            r["source_id"] != official[s]["source_id"] or r["frames"] != 1323000
            for s, r in ready.items()
        )
    ):
        raise ValueError("HF worker output differs from the registered complement")
    combined = {
        "shard": shard,
        "owner": owner,
        "kernel": kernel,
        "dataset": ref,
        "private": True,
        "native_inputs": len(expected),
        "hf_inputs": len(ready),
        "total": len(official),
        "n_sources": len({r["source_id"] for r in official.values()}),
        "hf_shared_page_rows": sum(r["shared_with_test"] for r in ready.values()),
        "hf_receipt_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    if combined["total"] != 700 or combined["n_sources"] != 100:
        raise ValueError("Incomplete shard")
    dest = val / f"ready_s{shard}.json"
    if dest.exists() and json.loads(dest.read_text()) != combined:
        raise ValueError("Conflicting readiness receipt")
    dest.write_text(json.dumps(combined, indent=2) + "\n")
    print(json.dumps(combined), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("shard", type=int, choices=range(5))
    p.add_argument("--version", type=int, default=1)
    a = p.parse_args()
    reconcile(a.shard, a.version)
