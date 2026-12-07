"""Create one immutable private input bundle containing only the registered Dev WAVs."""

import argparse
import contextlib
import hashlib
import io
import json
import tarfile

from stage_dev_files import ROOT, rows, authenticate
from kaggle_control import check_workspace


def create(owner, parity, reference=False):
    check_workspace()
    if owner == "aajayagh":
        raise ValueError("Read-only account")
    mode = "parity10" if parity else "dev280"
    suffix = "a0" if reference else "inputs"
    name = "sc203-v36-" + mode + "-" + suffix
    ref = owner + "/" + name
    upload = ROOT / ".git/v36-upload" / name
    upload.mkdir(parents=True, exist_ok=True)
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    existing = [d.ref for d in api.dataset_list(mine=True, search=name)]
    if ref in existing:
        raise RuntimeError(
            "Input bundle already exists; verify private metadata and its manifest"
        )
    records = rows(parity)
    files = {}
    staged = ROOT / ".git/v36-transfer" / ("a0" if reference else "dev")
    bundle = upload / (mode + ("-a0" if reference else "") + ".tar")
    with tarfile.open(bundle, "w") as tar:
        for row in records:
            members = (
                [("A0", row["sample_id"] + "_A0.wav")]
                if reference
                else [
                    ("clean", row["source_id"] + "_clean.wav"),
                    ("input", row["sample_id"] + "_input.wav"),
                ]
            )
            for arm, name in members:
                expected = row["sha256"][arm]
                if name in files:
                    if files[name] != expected:
                        raise ValueError("Inconsistent source hash")
                    continue
                p = staged / name
                if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
                    raise ValueError("Unverified input " + name)
                files[name] = expected
                tar.add(p, arcname=name, recursive=False)
    index = {
        "clip_ids": [r["sample_id"] for r in records],
        "files": files,
        "archive": bundle.name,
        "archive_sha256": hashlib.file_digest(bundle.open("rb"), "sha256").hexdigest(),
    }
    (
        upload / ("v36_a0_bundle.json" if reference else "v36_dev_bundle.json")
    ).write_text(json.dumps(index, indent=2) + "\n")
    (upload / "dataset-metadata.json").write_text(
        json.dumps(
            {
                "id": ref,
                "title": "SC203 V36 " + mode + " " + suffix,
                "licenses": [{"name": "other"}],
                "description": "Private SC203 evaluation cache of registered SonicMasterDataset clips. Source: https://huggingface.co/datasets/amaai-lab/SonicMasterDataset (CC BY 2.0), revision 04cc0dd51ff748b41373308d9ee152796c840233.",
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
        raise RuntimeError("Private dataset creation failed")
    print(
        "PRIVATE INPUT",
        ref,
        len(index["clip_ids"]),
        len(files),
        index["archive_sha256"],
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("owner")
    p.add_argument("--parity", action="store_true")
    p.add_argument("--reference", action="store_true")
    a = p.parse_args()
    create(a.owner, a.parity, a.reference)
