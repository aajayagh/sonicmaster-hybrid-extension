"""Transfer single-record, revision-pinned val inputs previously staged by SC203."""

import argparse
import contextlib
import hashlib
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from kaggle_control import ROOT, check_workspace, authenticate
from kaggle_access import output_pages
from val_manifest import REV

DEST = ROOT / ".git/v36-transfer/val-native"
REG = ROOT / "artifacts/v36/val/native_input_refs.json"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory(bao):
    import csv

    check_workspace()
    val = {
        r["sample_id"]: r
        for r in csv.DictReader((ROOT / "artifacts/v36/val/val_manifest.csv").open())
    }
    records = {}
    parent = bao / "outputs/lanes/c3"
    stages = [
        *parent.glob("sonic_eval_v35/*val-eval-stage-*/manifest.json"),
        *parent.glob("sonic_val_v35/*selector-stage*/manifest.json"),
    ]
    for p in stages:
        j = json.loads(p.read_text())
        if (
            j["revision"],
            j["frames"],
            j["channels"],
            j["sample_rate"],
            j["status"],
        ) != (REV, 1323000, 2, 44100, "FINAL"):
            raise ValueError("Unverified IAD raw-input provenance")
        for r in j["rows"]:
            sid = r["row_id"]
            if (
                sid in val
                and r["status"] == "READY"
                and str(r["source_id"]) == val[sid]["source_id"]
            ):
                records[sid] = {
                    "kind": "kernel",
                    "stage_manifest_sha256": sha(p),
                    **r["x"],
                }
    # Earlier project backups have the same public-revision source ID and individual input SHA.
    originals = bao.parent / "sonicmaster-kaggle/.qa/autopilot"
    DEST.mkdir(parents=True, exist_ok=True)
    for root in originals.glob("restore-check-*/audio"):
        for sid in val:
            p = root / sid / "input.flac"
            receipt = p.with_name("audio.json")
            if not (p.is_file() and receipt.is_file()):
                continue
            d = json.loads(receipt.read_text())
            if d.get("revision") != REV or d.get("sha256", {}).get("input.flac") != sha(
                p
            ):
                continue
            record = records.setdefault(
                sid,
                {
                    "kind": "local",
                    "sha256": sha(p),
                    "audio_receipt_sha256": sha(receipt),
                },
            )
            if record["sha256"] == sha(p) and not (DEST / (sid + ".flac")).exists():
                os.link(p, DEST / (sid + ".flac"))
    REG.write_text(
        json.dumps({"revision": REV, "rows": records}, sort_keys=True, indent=2) + "\n"
    )
    print(
        "Isolated input records",
        len(records),
        "locally verified",
        len(list(DEST.glob("*.flac"))),
        flush=True,
    )


def fetch(owner):
    check_workspace()
    records = json.loads(REG.read_text())["rows"]
    groups = {}
    for sid, r in records.items():
        if r["kind"] == "kernel" and r["ref"].split("/")[0] == owner:
            groups.setdefault(r["ref"], {})[r["path"]] = (sid, r["sha256"])
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    for ref, targets in groups.items():
        found = set()
        for page in output_pages(api, ref):
            items = [
                (f.url, *targets[f.file_name])
                for f in page.files
                if f.file_name in targets
            ]

            def download(item):
                url, sid, digest = item
                dest = DEST / (sid + ".flac")
                if dest.is_file() and sha(dest) == digest:
                    return sid
                check_workspace()
                for attempt in range(3):
                    try:
                        with requests.get(url, stream=True, timeout=(15, 90)) as resp:
                            if resp.status_code != 200:
                                raise RuntimeError(
                                    "Kernel input unavailable for " + sid
                                )
                            data = resp.content
                        if hashlib.sha256(data).hexdigest() != digest:
                            raise ValueError(
                                "Kernel input checksum mismatch for " + sid
                            )
                        break
                    except requests.RequestException:
                        if attempt == 2:
                            raise RuntimeError("Read error for " + sid) from None
                dest.write_bytes(data)
                return sid

            with ThreadPoolExecutor(4) as pool:
                found.update(pool.map(download, items))
        print(ref, len(found), "/", len(targets), "isolated input files", flush=True)
        if len(found) != len(targets):
            raise ValueError("Incomplete single-record input stage")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--inventory", type=Path)
    g.add_argument("--owner")
    a = p.parse_args()
    if a.inventory:
        inventory(a.inventory)
    else:
        fetch(a.owner)
