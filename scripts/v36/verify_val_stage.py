"""Reconcile a complete private input dataset and its matching val-only CPU output."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from kaggle_control import ROOT, check_workspace
from kaggle_access import output_pages
from job_result import inspect
from pack_evaluation import ASSIGNED
from val_delivery import api_for, private_version
from val_native_inputs import sha


def native_inventory(api, ref):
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
    return files


def reconcile(shard, version):
    check_workspace()
    owner = ASSIGNED[shard]
    ref = f"{owner}/sc203-v36-val-native-s{shard}"
    kernel = f"{owner}/sc203-v36-val-input-s{shard}-r{version}"
    output = f"val_s{shard}/v36_val_hf_inputs.json"
    api = api_for(owner)
    dataset_version = private_version(api, ref)
    files = native_inventory(api, f"{ref}/{dataset_version}")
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


def all_inputs():
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest

    check_workspace()
    val = ROOT / "artifacts/v36/val"
    manifest = val / "val_manifest.csv"
    audit = json.loads((val / "clean_splits_audit.json").read_text())
    if sha(manifest) != audit["manifest_sha256"] or not audit["valid_for_a0"]:
        raise ValueError("Changed official val roster")
    with manifest.open(newline="") as f:
        rows = list(csv.DictReader(f))
    native = json.loads((val / "native_input_refs.json").read_text())["rows"]
    all_ids, all_sources = set(), set()
    shards = []
    for s, owner in enumerate(ASSIGNED):
        ready_path = val / f"ready_s{s}.json"
        ready = json.loads(ready_path.read_text())
        if (ready["shard"], ready["owner"], ready["private"]) != (s, owner, True):
            raise ValueError("Different stage owner or shard")
        official = {
            r["sample_id"]: r["source_id"] for r in rows if r["shard"] == str(s)
        }
        sources = set(official.values())
        if (
            len(official) != 700
            or len(sources) != 100
            or sources & all_sources
            or official.keys() & all_ids
        ):
            raise ValueError("Overlapping or incomplete source shard")
        api = api_for(owner)
        dataset = ready["dataset"]
        version = private_version(api, dataset)
        files = native_inventory(api, f"{dataset}/{version}")
        if set(files) != official.keys() & native.keys() or any(
            n <= 0 for n in files.values()
        ):
            raise ValueError("Published native inventory differs from registration")
        ref = ready["kernel"]
        request = ApiGetKernelRequest()
        request.user_name, request.kernel_slug = ref.split("/")
        with api.build_kaggle_client() as client:
            meta = client.kernels.kernels_api_client.get_kernel(request).metadata
        if (
            meta.ref != ref
            or not meta.is_private
            or str(api.kernels_status(ref).status).split(".")[-1] != "COMPLETE"
        ):
            raise ValueError("Expected a completed private Parquet worker")
        expected = {
            f"val_s{s}/inputs/{sid}.flac" for sid in official.keys() - files.keys()
        }
        mounted = [
            f.file_name
            for pg in output_pages(api, ref)
            for f in pg.files
            if f.file_name.endswith(".flac")
        ]
        if set(mounted) != expected or len(mounted) != len(expected):
            raise ValueError(
                "Published Parquet FLAC inventory differs from registration"
            )
        output_name = f"val_s{s}/v36_val_hf_inputs.json"
        output = ROOT / ".git/v36-jobs" / ref / "outputs" / output_name
        if not output.exists():
            inspect(ref, [output_name])
        if sha(output) != ready["hf_receipt_sha256"]:
            raise ValueError("Changed Parquet sample receipt")
        if (len(files), len(mounted)) != (ready["native_inputs"], ready["hf_inputs"]):
            raise ValueError("Input counts differ from the stage receipt")
        all_ids.update(official)
        all_sources.update(sources)
        shards.append(
            {
                **ready,
                "native_dataset_version": version,
                "kernel_version": meta.current_version_number,
                "readiness_sha256": sha(ready_path),
            }
        )
        print(
            "Confirmed private input sources", s, len(files), len(mounted), flush=True
        )
    if len(all_ids) != len(rows) or len(all_ids) != 3500 or len(all_sources) != 500:
        raise ValueError("Final val input union differs from the official cohort")
    result = {
        "kind": "official_validation_inputs",
        "val_manifest_sha256": sha(manifest),
        "n_inputs": len(all_ids),
        "n_sources": len(all_sources),
        "native_inputs": sum(s["native_inputs"] for s in shards),
        "parquet_inputs": sum(s["hf_inputs"] for s in shards),
        "hf_shared_page_rows": sum(s["hf_shared_page_rows"] for s in shards),
        "shards": shards,
    }
    receipt = val / "input_readiness.json"
    if receipt.exists() and json.loads(receipt.read_text()) != result:
        raise ValueError("Different final input evidence already exists")
    check_workspace()
    receipt.write_text(json.dumps(result, indent=2) + "\n")
    print(
        "Complete official validation inputs",
        len(all_ids),
        len(all_sources),
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("shard", nargs="?", type=int, choices=range(5))
    target.add_argument("--all", action="store_true")
    p.add_argument("--version", type=int, default=1)
    a = p.parse_args()
    if a.all:
        all_inputs()
    else:
        reconcile(a.shard, a.version)
