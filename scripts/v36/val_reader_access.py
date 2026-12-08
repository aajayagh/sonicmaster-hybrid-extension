"""Grant the approved reader access to a verified private val dataset and test it."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
from datetime import UTC, datetime

import requests
from job_result import keep_bytes
from kaggle_control import authenticate, check_workspace
from kagglesdk.datasets.types.dataset_api_service import (
    ApiDownloadDatasetRequest,
    ApiGetDatasetMetadataRequest,
    ApiUpdateDatasetMetadataRequest,
)
from kagglesdk.datasets.types.dataset_types import DatasetCollaborator, DatasetSettings
from kagglesdk.users.types.users_enums import CollaboratorType
from val_delivery import VAL, api_for, private_version, sha

OWNER = "maitvng"
READER = "aajayagh"


def grant_reader(slug, version):
    ref = f"{OWNER}/{slug}"
    api = api_for(OWNER)
    if private_version(api, ref) != version:
        raise ValueError(
            "The owner's current version differs from the verified dataset"
        )

    query = ApiGetDatasetMetadataRequest()
    query.owner_slug, query.dataset_slug = OWNER, slug
    with api.build_kaggle_client() as client:
        datasets = client.datasets.dataset_api_client

        def metadata():
            response = datasets.get_dataset_metadata(query)
            info = response.info
            if (
                response.error_message
                or not info
                or not info.is_private
                or (info.owner_user, info.dataset_slug) != (OWNER, slug)
            ):
                raise ValueError("Unexpected metadata for the private owner dataset")
            return info

        info = metadata()
        existing = info.collaborators or []
        if not any(c.username == READER for c in existing):
            # Round-trip the owner's settings, including existing collaborators.
            settings = DatasetSettings.from_dict(info.to_dict())
            settings.is_private = True
            reader = DatasetCollaborator()
            reader.username = READER
            reader.role = CollaboratorType.READER
            settings.collaborators = [*existing, reader]
            update = ApiUpdateDatasetMetadataRequest()
            update.owner_slug = OWNER
            update.dataset_slug = slug
            update.settings = settings
            check_workspace()
            if datasets.update_dataset_metadata(update).errors:
                raise ValueError("Kaggle rejected the reader grant")
            info = metadata()
        roles = [c.role for c in (info.collaborators or []) if c.username == READER]
        if roles != [CollaboratorType.READER]:
            raise ValueError("Kaggle did not confirm the Reader role")
        return info.dataset_id


def deliver(kind):
    check_workspace()
    slug = f"sc203-v36-val-a0-{kind}"
    ref = f"{OWNER}/{slug}"
    receipt = json.loads((VAL / f"{kind}_dataset_receipt.json").read_bytes())
    manifest = VAL / f"{kind}_a0_manifest.csv"
    if (
        (receipt["ref"], receipt["kind"]) != (ref, kind)
        or not (receipt["complete"] and receipt["private"])
        or (receipt["n_files"], receipt["n_sources"]) != (3500, 500)
        or receipt["manifest_sha256"] != sha(manifest)
    ):
        raise ValueError("The delivery needs a complete readback for this manifest")
    version = receipt["dataset_version"]
    dataset_id = grant_reader(slug, version)

    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        reader_api = authenticate(READER)
    request = ApiDownloadDatasetRequest()
    request.owner_slug, request.dataset_slug = OWNER, slug
    request.dataset_version_number = version
    with reader_api.build_kaggle_client() as client:

        def read_file(name):
            request.file_name = name
            with client.datasets.dataset_api_client.download_dataset(
                request
            ) as response:
                response.raise_for_status()
                return response.content

        published = read_file("a0_manifest.csv")
        if published != manifest.read_bytes():
            raise ValueError("The reader received a different manifest")
        rows = list(csv.DictReader(io.StringIO(published.decode("utf-8"))))
        example = rows[0]
        flac_hash = hashlib.sha256(read_file(example["path"])).hexdigest()
        if len(rows) != receipt["n_files"] or flac_hash != example["sha256"]:
            raise ValueError(
                "The reader's sample FLAC or inventory differs from the verified manifest"
            )

    path = VAL / f"{kind}_reader_access.json"
    proof = {
        "ref": ref,
        "dataset_id": dataset_id,
        "dataset_version": version,
        "private": True,
        "recipient": READER,
        "role": "READER",
        "manifest_sha256_read_as_recipient": hashlib.sha256(published).hexdigest(),
        "n_rows": len(rows),
        "verified_file": {k: example[k] for k in ("sample_id", "path", "sha256")},
    }
    if not path.is_file():
        dated = {**proof, "verified_at_utc": datetime.now(UTC).isoformat()}
        check_workspace()
        try:
            keep_bytes(path, (json.dumps(dated, indent=2) + "\n").encode())
        except ValueError:
            if not path.is_file():
                raise
    previous = json.loads(path.read_bytes())
    previous.pop("verified_at_utc")
    if previous != proof:
        raise ValueError("Conflicting earlier access evidence")
    print(
        READER,
        "read",
        ref,
        "version",
        version,
        "manifest and",
        example["path"],
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["gt", "blind"])
    try:
        deliver(parser.parse_args().kind)
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        raise SystemExit(
            f"Kaggle reader-access request returned HTTP {status}"
        ) from None
