"""Preserve only completed, registered validation inputs before retrying a failed CPU job."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
import tarfile
from pathlib import Path

from kaggle_control import ROOT, authenticate, check_workspace
from kaggle_access import output_pages
from pack_evaluation import ASSIGNED
from val_delivery import download
from val_native_inputs import sha


def preserve(shard, version):
    check_workspace()
    owner = ASSIGNED[shard]
    kernel = f"{owner}/sc203-v36-val-input-s{shard}-r{version}"
    name = f"sc203-v36-preserved-s{shard}-r{version}"
    out = ROOT / ".git/v36-upload" / name
    out.mkdir(parents=True, exist_ok=True)
    val = ROOT / "artifacts/v36/val"
    native = json.loads((val / "native_input_refs.json").read_text())["rows"]
    allowed = {
        r["sample_id"]
        for r in csv.DictReader((val / "val_manifest.csv").open())
        if r["split"] == "val"
        and int(r["shard"]) == shard
        and r["sample_id"] not in native
    }
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    if str(api.kernels_status(kernel).status).rsplit(".", 1)[-1] != "ERROR":
        raise ValueError("Expected an errored private stage")
    marker = out / "v36_preserved.json"
    cached = json.loads(marker.read_text()) if marker.is_file() else None
    if cached and (cached["shard"] != shard or cached["previous_kernel"] != kernel):
        raise ValueError("Recovery index points to a different stage")
    files = {}
    for pg in output_pages(api, kernel):
        for f in pg.files:
            sid = Path(f.file_name).stem
            if sid not in allowed or f.file_name != f"val_s{shard}/inputs/{sid}.flac":
                continue
            dest = out / (sid + ".flac")
            if sid in files:
                raise ValueError("Duplicate output: " + sid)
            if cached and dest.is_file():
                digest = sha(dest)
                if digest != cached["files"].get(sid):
                    raise ValueError("Changed cached artifact: " + sid)
                files[sid] = digest
                continue
            data = download(f.url)
            if not data.startswith(b"fLaC"):
                raise ValueError("Invalid encoded artifact")
            if dest.exists() and dest.read_bytes() != data:
                raise ValueError("Changed preserved output")
            dest.write_bytes(data)
            files[sid] = hashlib.sha256(data).hexdigest()
    if not files:
        raise ValueError("No partial files in failed job")
    index = {"shard": shard, "previous_kernel": kernel, "files": files}
    if cached:
        if index != cached:
            raise ValueError("Remote output inventory differs from the recovery index")
    else:
        marker.write_text(json.dumps(index, indent=2) + "\n")
    ref = owner + "/" + name
    if ref not in {x.ref for x in api.dataset_list(mine=True, search=name)}:
        check_workspace()
        upload = out / "upload"
        upload.mkdir(exist_ok=True)
        (upload / marker.name).write_bytes(marker.read_bytes())
        # Kaggle expands TARs inside the private dataset. One blob avoids a separate
        # upload session for each of the hundreds of already-verified FLAC files.
        archive = upload / "preserved.tar"
        part = archive.with_suffix(".partial")
        with tarfile.open(part, "w") as tar:
            for sid in sorted(files):
                f = out / (sid + ".flac")
                tar.add(f, arcname=f.name, recursive=False)
        part.replace(archive)
        (upload / "dataset-metadata.json").write_text(
            json.dumps(
                {
                    "id": ref,
                    "title": name.replace("-", " ").title(),
                    "licenses": [{"name": "other"}],
                    "description": "Immutable partial val FLACs from the prior private SC203 V36 job. Pinned SonicMasterDataset inputs, CC BY 2.0.",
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
            raise RuntimeError("Private recovery dataset rejected")
    print(ref, "preserved", len(files), "FLACs", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("shard", type=int, choices=range(5))
    p.add_argument("--version", type=int, default=1)
    a = p.parse_args()
    preserve(a.shard, a.version)
