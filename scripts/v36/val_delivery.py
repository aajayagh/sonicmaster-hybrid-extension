"""Collect content-verified V36 shard outputs and create a private, versioned dataset."""

import argparse
import contextlib
import csv
import io
import json
import os
import re
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import requests
from job_result import inspect
from kaggle_control import ROOT, authenticate, check_workspace
from kaggle_access import output_pages
from val_native_inputs import sha

VAL = ROOT / "artifacts/v36/val"
STORE = ROOT / ".git/v36-delivery"
BLIND = "Restore and master this music track"


def api_for(owner):
    if owner == "aajayagh":
        raise ValueError("Read-only account")
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        return authenticate(owner)


def private_version(api, ref):
    name = ref.split("/")[1]
    datasets = [d for d in api.dataset_list(mine=True, search=name) if d.ref == ref]
    if (
        len(datasets) != 1
        or not datasets[0].is_private
        or api.dataset_status(ref) != "ready"
    ):
        raise ValueError(f"Expected a ready private dataset: {ref}")
    version = datasets[0].current_version_number
    if version < 1:
        raise ValueError("Dataset version unavailable")
    return version


def download(url):
    for _ in range(3):
        try:
            with requests.get(url, timeout=(20, 100)) as r:
                if r.status_code == 200:
                    return r.content
                if r.status_code not in (408, 429, 500, 502, 503, 504):
                    raise RuntimeError(f"Artifact returned HTTP {r.status_code}")
                reason = f"HTTP {r.status_code}"
        except requests.RequestException as exc:
            reason = type(exc).__name__
    raise RuntimeError(f"Incomplete artifact transfer after three attempts: {reason}")


def collect(ref, kind, shard):
    import hashlib

    check_workspace()
    owner, slug = ref.split("/")
    if not re.fullmatch(f"sc203-v36-val-a0-{kind}-s{shard}-r[0-9]+", slug):
        raise ValueError("Invalid generation ref")
    api = api_for(owner)
    if str(api.kernels_status(ref).status).split(".")[-1] != "COMPLETE":
        raise ValueError("Generation is incomplete")
    base = f"val_{kind}_s{shard}/"
    index = base + "v36_val_generation.json"
    official = {
        r["sample_id"]: r
        for r in csv.DictReader((VAL / "val_manifest.csv").open())
        if int(r["shard"]) == shard
    }
    intended = {base + "audio/" + sid + ".flac": sid for sid in official}
    entries = {}
    doc = None
    for page in output_pages(api, ref):
        for f in page.files:
            if f.file_name == index:
                doc = json.loads(download(f.url))
            if f.file_name in intended:
                entries[intended[f.file_name]] = f.url
    if (
        not doc
        or not doc.get("complete")
        or (doc["kind"], doc["shard"]) != (kind, shard)
    ):
        raise ValueError("Incomplete generation receipt")
    info = {r["sample_id"]: r for r in doc["rows"]}
    if (
        len(doc["rows"]) != 700
        or set(entries) != set(official)
        or set(info) != set(official)
    ):
        raise ValueError("Shard membership mismatch")
    for sid, r in info.items():
        o = official[sid]
        if (
            r["source_id"] != o["source_id"]
            or r["prompt"] != (o["prompt"] if kind == "gt" else BLIND)
            or r["peak_pcm"] <= 0
        ):
            raise ValueError("Mismatched output: " + sid)
    folder = STORE / kind / "audio"
    folder.mkdir(parents=True, exist_ok=True)

    def transfer(item):
        sid, url = item
        path = folder / (sid + ".flac")
        if path.exists():
            if sha(path) != info[sid]["sha256"]:
                raise ValueError("Existing evidence differs for " + sid)
            return
        check_workspace()
        data = download(url)
        if hashlib.sha256(data).hexdigest() != info[sid]["sha256"]:
            raise ValueError("Received different bytes for " + sid)
        with TemporaryDirectory(dir=folder) as work:
            tmp = Path(work) / path.name
            tmp.write_bytes(data)
            try:
                os.link(tmp, path)
            except FileExistsError:
                if sha(path) != info[sid]["sha256"]:
                    raise ValueError("Concurrent transfer differs for " + sid) from None

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(transfer, entries.items()))
    doc["kernel_ref"] = ref
    receipt = STORE / kind / (f"shard_{shard}.json")
    if receipt.is_file() and json.loads(receipt.read_text()) != doc:
        raise ValueError("Different prior receipt")
    receipt.write_text(json.dumps(doc, indent=2) + "\n")
    print("Verified shard", shard, len(info), flush=True)


def create(owner, kind):
    check_workspace()
    api = api_for(owner)
    name = "sc203-v36-val-a0-" + kind
    ref = owner + "/" + name
    if ref in {d.ref for d in api.dataset_list(mine=True, search=name)}:
        raise RuntimeError(
            "Dataset exists; use its private readback instead of creating again"
        )
    folder = STORE / kind
    upload = folder / "upload"
    upload.mkdir(parents=True, exist_ok=True)
    allrows = []
    origins = []
    source_sets = []
    for shard in range(5):
        doc = json.loads((folder / f"shard_{shard}.json").read_text())
        if not doc["complete"] or doc["val_manifest_sha256"] != sha(
            VAL / "val_manifest.csv"
        ):
            raise ValueError("Wrong generation manifest")
        stem = f"a0_{kind}_s{shard}"
        with tarfile.open(upload / (stem + ".tar"), "w") as tar:
            for r in doc["rows"]:
                sid = r["sample_id"]
                path = folder / "audio" / (sid + ".flac")
                if sha(path) != r["sha256"]:
                    raise ValueError("Changed local FLAC: " + sid)
                check_workspace()
                tar.add(path, arcname=path.name, recursive=False)
                allrows.append({**r, "shard": shard, "path": stem + "/" + path.name})
        origins.append(
            {
                "shard": shard,
                "kernel_ref": doc["kernel_ref"],
                "config": doc["config"],
                "parity_receipt_sha256": doc["parity_receipt_sha256"],
            }
        )
        source_sets.append({r["source_id"] for r in doc["rows"]})
    ids = {r["sample_id"] for r in allrows}
    if (
        len(allrows) != len(ids)
        or len(ids) != 3500
        or len(set.union(*source_sets)) != 500
        or any(len(s) != 100 for s in source_sets)
    ):
        raise ValueError("Missing or duplicate source groups")
    manifest = upload / "a0_manifest.csv"
    with manifest.open("w", newline="") as f:
        writer = csv.DictWriter(f, allrows[0].keys())
        writer.writeheader()
        writer.writerows(sorted(allrows, key=lambda r: r["sample_id"]))
    metadata = {
        "kind": kind,
        "ref": ref,
        "official_val_manifest_sha256": sha(VAL / "val_manifest.csv"),
        "manifest_sha256": sha(manifest),
        "shards": origins,
        "clips": 3500,
        "sources": 500,
    }
    (upload / "v36_dataset.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (upload / "dataset-metadata.json").write_text(
        json.dumps(
            {
                "id": ref,
                "title": "SC203 V36 Val A0 " + kind,
                "licenses": [{"name": "other"}],
                "description": "Private SC203 original validation recordings restored with frozen SonicMaster (amaai-lab/SonicMasterDataset, CC BY 2.0). Source revision 04cc0dd51ff748b41373308d9ee152796c840233. See the two manifests for individual prompts and provenance.",
            }
        )
    )
    check_workspace()
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        response = api.dataset_create_new(
            str(upload), public=False, quiet=True, convert_to_csv=False
        )
    if getattr(response, "error", ""):
        raise RuntimeError("Kaggle rejected final private dataset")
    print("Submitted private dataset", ref, metadata["manifest_sha256"], flush=True)


def record(ref, kind):
    check_workspace()
    owner, slug = ref.split("/")
    if not re.fullmatch(f"sc203-v36-val-verify-{kind}-r[0-9]+", slug):
        raise ValueError("Unexpected dataset verification job")
    name = "val_dataset_readback.json"
    if inspect(ref, [name]) != "COMPLETE":
        raise ValueError("The full Kaggle readback is still incomplete")
    evidence = ROOT / ".git/v36-jobs" / ref / "outputs" / name
    doc = json.loads(evidence.read_text())
    dataset = f"{owner}/sc203-v36-val-a0-{kind}"
    api = api_for(owner)
    version = private_version(api, dataset)
    if (
        doc["ref"] != dataset
        or doc["kind"] != kind
        or doc["dataset_version"] != version
        or not doc["complete"]
        or (doc["n_files"], doc["n_sources"]) != (3500, 500)
        or doc["silent_files"]
        or doc["nonfinite_files"]
        or doc["min_peak_pcm"] <= 0
        or sum(doc["frame_counts"].values()) != 3500
        or doc["val_manifest_sha256"] != sha(VAL / "val_manifest.csv")
    ):
        raise ValueError("Readback differs from the current delivery")
    with TemporaryDirectory(dir=ROOT / ".git") as work:
        temp = Path(work)
        manifest = temp / "a0_manifest.csv"
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            api.dataset_download_file(
                f"{dataset}/{version}", manifest.name, path=work, quiet=True, force=True
            )
        if sha(manifest) != doc["manifest_sha256"]:
            raise ValueError(
                "Published manifest differs from the verified FLAC inventory"
            )
        check_workspace()
        receipt = temp / "receipt.json"
        receipt.write_text(
            json.dumps(
                {
                    **doc,
                    "private": True,
                    "verification_kernel": ref,
                    "readback_sha256": sha(evidence),
                },
                indent=2,
            )
            + "\n"
        )
        # The receipt is installed last, after its manifest. Repeating the command is safe.
        for src, dest in (
            (manifest, VAL / f"{kind}_a0_manifest.csv"),
            (receipt, VAL / f"{kind}_dataset_receipt.json"),
        ):
            try:
                os.link(src, dest)
            except FileExistsError:
                if sha(src) != sha(dest):
                    raise ValueError(
                        f"Conflicting delivery evidence: {dest.name}"
                    ) from None
    print(
        "Verified private dataset",
        dataset,
        "version",
        version,
        "3500 FLACs",
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=("gt", "blind"))
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("ref")
    c.add_argument("shard", type=int, choices=range(5))
    u = sub.add_parser("create")
    u.add_argument("owner")
    v = sub.add_parser("record")
    v.add_argument("ref")
    a = p.parse_args()
    if a.cmd == "collect":
        collect(a.ref, a.kind, a.shard)
    elif a.cmd == "create":
        create(a.owner, a.kind)
    else:
        record(a.ref, a.kind)
