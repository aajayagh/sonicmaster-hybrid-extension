"""Collect content-verified V36 shard outputs and create a private, versioned dataset."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import tarfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from operator import itemgetter
from pathlib import Path
from tempfile import TemporaryDirectory

import requests
from job_result import check_private_package, inspect, keep_bytes
from kaggle_access import output_pages
from kaggle_control import ROOT, authenticate, check_workspace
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


def registered_input_hashes(shard, official, ready):
    name = f"val_s{shard}/v36_val_hf_inputs.json"
    path = ROOT / ".git/v36-jobs" / ready["kernel"] / "outputs" / name
    if not path.is_file():
        inspect(ready["kernel"], [name])
    if sha(path) != ready["hf_receipt_sha256"]:
        raise ValueError("Different Parquet input evidence")
    stage = json.loads(path.read_text())["rows"]
    hashes = {r["sample_id"]: r["sha256"] for r in stage}
    native = json.loads((VAL / "native_input_refs.json").read_text())["rows"]
    isolated = {sid: native[sid]["sha256"] for sid in official.keys() & native.keys()}
    if (
        len(hashes) != len(stage)
        or hashes.keys() & isolated.keys()
        or (hashes.keys() | isolated.keys()) != official.keys()
    ):
        raise ValueError("Input receipts differ from the registered shard")
    return hashes | isolated


def record_shard_download(ref, kind, shard, raw):
    """Keep a small handoff receipt after all FLAC transfers passed their SHA checks."""
    check_workspace()
    folder = STORE / kind
    verified = folder / f"shard_{shard}.json"
    source = json.loads(raw)
    if (
        not source["complete"]
        or (source["kind"], source["shard"]) != (kind, shard)
        or json.loads(verified.read_text()) != {**source, "kernel_ref": ref}
    ):
        raise ValueError("Verified downloads differ from the Kaggle generation receipt")
    rows = source["rows"]
    ids = {r["sample_id"] for r in rows}
    if (
        len(rows) != 700
        or len(ids) != 700
        or any(not (folder / "audio" / (sid + ".flac")).is_file() for sid in ids)
    ):
        raise ValueError("The verified shard is missing local FLACs")
    summary = {
        "stage": "kernel_output_download",
        "kind": kind,
        "shard": shard,
        "kernel": ref,
        "n_files_verified_by_sha256": len(ids),
        "n_sources": len({r["source_id"] for r in rows}),
        "frame_counts": dict(Counter(r["frames"] for r in rows)),
        "min_peak_pcm_at_generation": min(r["peak_pcm"] for r in rows),
        "val_manifest_sha256": source["val_manifest_sha256"],
        "parity_receipt_sha256": source["parity_receipt_sha256"],
        "generation_receipt_sha256": hashlib.sha256(raw).hexdigest(),
        "local_download_receipt_sha256": sha(verified),
    }
    keep_bytes(
        VAL / f"{kind}_download_s{shard}.json",
        (json.dumps(summary, indent=2) + "\n").encode(),
    )


def collect(ref, kind, shard):
    check_workspace()
    owner, slug = ref.split("/")
    if not re.fullmatch(f"sc203-v36-val-a0-{kind}-s{shard}-r[0-9]+", slug):
        raise ValueError("Invalid generation ref")
    ready = json.loads((VAL / f"ready_s{shard}.json").read_text())
    if ready["owner"] != owner:
        raise ValueError("Unexpected generation owner")
    api = api_for(owner)
    if str(api.kernels_status(ref).status).split(".")[-1] != "COMPLETE":
        raise ValueError("Generation is incomplete")
    check_private_package(api, ref)
    base = f"val_{kind}_s{shard}/"
    index = base + "v36_val_generation.json"
    official = {
        r["sample_id"]: r
        for r in csv.DictReader((VAL / "val_manifest.csv").open())
        if int(r["shard"]) == shard
    }
    intended = {base + "audio/" + sid + ".flac": sid for sid in official}
    entries = {}
    raw = None
    for page in output_pages(api, ref):
        for f in page.files:
            if f.file_name == index:
                if raw is not None:
                    raise ValueError("Duplicate generation receipt")
                raw = download(f.url)
            if f.file_name.endswith(".flac"):
                sid = intended.get(f.file_name)
                if sid is None or sid in entries:
                    raise ValueError(
                        "Unexpected or duplicate FLAC in the output inventory"
                    )
                entries[sid] = f.url
    doc = json.loads(raw) if raw is not None else None
    if (
        not doc
        or not doc.get("complete")
        or (doc["kind"], doc["shard"]) != (kind, shard)
    ):
        raise ValueError("Incomplete generation receipt")
    parity = ROOT / "artifacts/v36/parity/result.json"
    proof = json.loads(parity.read_text())
    locked = (
        "teacher_commit",
        "revisions",
        "weight_sha256",
        "steps",
        "solver",
        "seed",
        "guidance",
        "duration_s",
        "precision",
    )
    if (
        not proof["passed"]
        or doc["parity_receipt_sha256"] != sha(parity)
        or doc["val_manifest_sha256"] != sha(VAL / "val_manifest.csv")
        or doc["config"].get("backend") != "cuda"
        or any(doc["config"][key] != proof["config"][key] for key in locked)
    ):
        raise ValueError(
            "Generation differs from the registered GPU parity or val manifest"
        )
    extents = {r["new_frames"] for r in proof["rows"]}
    input_hashes = registered_input_hashes(shard, official, ready)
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
            or r["input_sha256"] != input_hashes[sid]
            or r["frames"] not in extents
            or not 0 < r["peak_pcm"] <= 32768
            or r["path"] != f"audio/{sid}.flac"
        ):
            raise ValueError("Mismatched output: " + sid)
    raw_path = ROOT / ".git/v36-jobs" / ref / "outputs" / index
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    keep_bytes(raw_path, raw)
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
    keep_bytes(receipt, (json.dumps(doc, indent=2) + "\n").encode())
    record_shard_download(ref, kind, shard, raw)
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
    collected = []
    origins = []
    val_sha = sha(VAL / "val_manifest.csv")
    for shard in range(5):
        receipt = folder / f"shard_{shard}.json"
        if not receipt.is_file():
            raise ValueError(f"Shard {shard} has not finished collection")
        doc = json.loads(receipt.read_text())
        if (
            not doc["complete"]
            or (doc["kind"], doc["shard"]) != (kind, shard)
            or doc["val_manifest_sha256"] != val_sha
        ):
            raise ValueError("Wrong generation manifest")
        origin = {
            "shard": shard,
            "kernel_ref": doc["kernel_ref"],
            "config": doc["config"],
            "parity_receipt_sha256": doc["parity_receipt_sha256"],
        }
        note = VAL / f"{kind}_download_s{shard}.json"
        if note.is_file():
            evidence = json.loads(note.read_text())
            if (
                evidence["local_download_receipt_sha256"] != sha(receipt)
                or evidence["kernel"] != doc["kernel_ref"]
            ):
                raise ValueError(f"Shard {shard} differs from its verified download")
            origin["generation_receipt_sha256"] = evidence["generation_receipt_sha256"]
        collected.append(doc)
        origins.append(origin)

    upload.mkdir(parents=True, exist_ok=True)
    allrows = []
    source_sets = []
    for shard, doc in enumerate(collected):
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
        "official_val_manifest_sha256": val_sha,
        "manifest_sha256": sha(manifest),
        "shards": origins,
        "clips": 3500,
        "sources": 500,
    }
    (upload / "v36_dataset.json").write_text(json.dumps(metadata, indent=2) + "\n")
    prompt_note = (
        "Each clip uses its original official prompt."
        if kind == "gt"
        else f'Every clip uses the same prompt: "{BLIND}".'
    )
    (upload / "dataset-metadata.json").write_text(
        json.dumps(
            {
                "id": ref,
                "title": "SC203 V36 Val A0 " + kind,
                "licenses": [{"name": "other"}],
                "description": (
                    "Frozen SonicMaster A0 outputs for 3,500 official validation clips "
                    "from 500 sources in amaai-lab/SonicMasterDataset (CC BY 2.0, "
                    "revision 04cc0dd51ff748b41373308d9ee152796c840233). "
                    f"{prompt_note} In a0_manifest.csv, look up sample_id and open its "
                    "relative path. The manifest records the input, FLAC and decoded "
                    "PCM hashes. Generation details are in v36_dataset.json."
                ),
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


def record_input_pairing(blind_manifest, blind):
    """Match the two published datasets by clip, independent of CSV row order."""
    original_manifest = VAL / "gt_a0_manifest.csv"
    original = json.loads((VAL / "gt_dataset_receipt.json").read_bytes())
    if (
        not original["complete"]
        or not original["private"]
        or original["kind"] != "gt"
        or original["manifest_sha256"] != sha(original_manifest)
        or original["val_manifest_sha256"] != blind["val_manifest_sha256"]
        or original["parity_receipt_sha256"] != blind["parity_receipt_sha256"]
    ):
        raise ValueError("The original-prompt reference differs from its readback")

    fields = ("sample_id", "source_id", "shard", "input_sha256", "frames")
    key = itemgetter(*fields)
    with (
        original_manifest.open(newline="") as gt_file,
        blind_manifest.open(newline="") as blind_file,
    ):
        expected = Counter(map(key, csv.DictReader(gt_file)))
        actual = Counter(map(key, csv.DictReader(blind_file)))
    if (
        expected != actual
        or len(expected) != original["n_files"]
        or actual.total() != blind["n_files"]
    ):
        raise ValueError("The published prompt manifests have different input rows")

    proof = {
        "matched_clips": actual.total(),
        "fields": fields,
        "original_ref": original["ref"],
        "original_version": original["dataset_version"],
        "original_manifest_sha256": original["manifest_sha256"],
        "blind_ref": blind["ref"],
        "blind_version": blind["dataset_version"],
        "blind_manifest_sha256": blind["manifest_sha256"],
    }
    keep_bytes(
        VAL / "prompt_input_pairing.json", (json.dumps(proof, indent=2) + "\n").encode()
    )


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
    check_private_package(api, ref)
    version = private_version(api, dataset)
    upload = STORE / kind / "upload/v36_dataset.json"
    if (
        upload.is_file()
        and json.loads(upload.read_text())["manifest_sha256"] != doc["manifest_sha256"]
    ):
        raise ValueError("The published manifest differs from the prepared upload")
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
        or doc["parity_receipt_sha256"]
        != sha(ROOT / "artifacts/v36/parity/result.json")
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
        if kind == "blind":
            record_input_pairing(manifest, doc)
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
