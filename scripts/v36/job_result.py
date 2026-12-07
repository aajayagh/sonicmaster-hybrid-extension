"""Read one named V36 job. Download only requested small outputs and its own log."""

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(
        Path.home() / "Documents/ChatGPT/sc203/.worktrees/research-v5-panel/scripts/v24"
    ),
)
from kaggle_access import authenticate, output_pages


def check_private_package(api, ref):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest

    request = ApiGetKernelRequest()
    request.user_name, request.kernel_slug = ref.split("/")
    with api.build_kaggle_client() as client:
        remote = client.kernels.kernels_api_client.get_kernel(request)
    if remote.metadata.ref != ref or not remote.metadata.is_private:
        raise ValueError("Expected a private V36 kernel: " + ref)
    receipt = ROOT / ".git/v36-jobs" / ref / "receipt.json"
    if (
        receipt.is_file()
        and hashlib.sha256(remote.blob.source.encode()).hexdigest()
        != json.loads(receipt.read_text())["request_sha256"]
    ):
        raise ValueError("Remote source differs from the dispatched package: " + ref)


def keep_bytes(path, data):
    if path.is_file():
        if path.read_bytes() != data:
            raise ValueError("Conflicting recorded evidence: " + str(path))
        return
    with TemporaryDirectory(dir=path.parent) as work:
        staged = Path(work) / path.name
        staged.write_bytes(data)
        try:
            os.link(staged, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError(
                    "Conflicting concurrent evidence: " + str(path)
                ) from None


def inspect(ref, names):
    owner, slug = ref.split("/")
    if owner == "aajayagh" or not re.fullmatch(r"sc203-v36-[a-z0-9-]+", slug):
        raise ValueError("Expected a private V36 compute job")
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    status = str(api.kernels_status(ref).status).rsplit(".", 1)[-1]
    print(ref, status, flush=True)
    if status not in {"COMPLETE", "ERROR", "CANCELLED"}:
        return status
    out = ROOT / ".git/v36-jobs" / ref / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    found = set()
    for pg in output_pages(api, ref):
        if pg.log:
            (out / "kernel.log").write_text(pg.log)
            if status != "COMPLETE":
                log = pg.log
                try:
                    log = "".join(x.get("data", "") for x in json.loads(log))
                except ValueError:
                    pass
                lines = [
                    x
                    for x in log.splitlines()
                    if re.search(r"(Error|Exception|Traceback|File \")", x)
                ]
                print(re.sub(r"https?://\S+", "[URL]", "\n".join(lines[-12:]))[-2100:])
        for f in pg.files:
            if f.file_name not in names:
                continue
            p = Path(f.file_name)
            if (
                p.is_absolute()
                or ".." in p.parts
                or p.suffix not in (".csv", ".json", ".md", ".npz")
            ):
                raise ValueError("Unexpected output path")
            dest = out / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            with requests.get(f.url, timeout=90, stream=True) as r:
                if r.status_code != 200:
                    raise RuntimeError("Output unavailable: " + f.file_name)
                data = r.content
            keep_bytes(dest, data)
            found.add(f.file_name)
    print("Retrieved", sorted(found), "missing", sorted(set(names) - found), flush=True)

    return status


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ref")
    p.add_argument("name", nargs="*")
    a = p.parse_args()
    inspect(a.ref, a.name)
