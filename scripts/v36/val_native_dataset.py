"""Upload only a leased shard's isolated val input files as a new private dataset."""

import argparse
import contextlib
import csv
import io
import json
import tarfile

from kaggle_control import ROOT, authenticate, check_workspace
from val_native_inputs import DEST, REG, sha


def create(owner, shard):
    check_workspace()
    if owner == "aajayagh":
        raise ValueError("Read-only account")
    name = f"sc203-v36-val-native-s{shard}"
    ref = owner + "/" + name
    upload = ROOT / ".git/v36-upload" / name / owner
    upload.mkdir(parents=True, exist_ok=True)
    manifest = ROOT / "artifacts/v36/val/val_manifest.csv"
    native = json.loads(REG.read_text())["rows"]
    rows = [r for r in csv.DictReader(manifest.open()) if int(r["shard"]) == shard]
    if len(rows) != 700 or len({r["source_id"] for r in rows}) != 100:
        raise ValueError("Wrong validation shard")
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    if ref in {d.ref for d in api.dataset_list(mine=True, search=name)}:
        raise RuntimeError("Dataset already exists; reconcile it before a new upload")
    bundle = upload / (name + ".tar")
    entries = {}
    with tarfile.open(bundle, "w") as tar:
        for row in rows:
            sid = row["sample_id"]
            if sid not in native:
                continue
            expected = native[sid]["sha256"]
            p = DEST / (sid + ".flac")
            if sha(p) != expected:
                raise ValueError("Changed native input: " + sid)
            entries[sid] = expected
            tar.add(p, arcname=p.name, recursive=False)
    index = {
        "shard": shard,
        "manifest_sha256": sha(manifest),
        "archive": bundle.name,
        "archive_sha256": sha(bundle),
        "files": entries,
    }
    (upload / f"v36_val_native_s{shard}.json").write_text(
        json.dumps(index, indent=2) + "\n"
    )
    (upload / "dataset-metadata.json").write_text(
        json.dumps(
            {
                "id": ref,
                "title": f"SC203 V36 Val Native S{shard}",
                "licenses": [{"name": "other"}],
                "description": "Private validation inputs from amaai-lab/SonicMasterDataset, CC BY 2.0. Pinned original FLAC data; revision 04cc0dd51ff748b41373308d9ee152796c840233.",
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
        raise RuntimeError("Private native bundle rejected")
    print(ref, len(entries), index["archive_sha256"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("owner")
    p.add_argument("shard", type=int, choices=range(5))
    a = p.parse_args()
    create(a.owner, a.shard)
