"""Verify and install the public V5 C3 checkpoints and provision authorized run inputs."""
from __future__ import annotations

import argparse
import ast
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request
import zlib

ROOT = Path("artifacts/10_extension/v5/clean_retrain")
RUN = Path("artifacts/10_extension/v5/post_c3b/r04")
LOCK = ROOT / "public_release.json"
CACHE = Path("tmp/c3b_edge_inputs")
TEMPLATE_REF = "maitvng/sc203-v5-c3c-r04-b-v1/1"
CONTROL_TEMPLATE_REF = "maitvng/sc203-v5-c3d-r04-local100-v1/1"
SMOKE_IDS = ("1458848_deg7", "1466090_deg4", "1329630_deg7", "751372_deg7",
             "1894567_deg7", "261406_deg6", "1027377_deg6", "1806770_deg3")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def install_checkpoints():
    meta = json.loads(LOCK.read_text(encoding="utf8"))
    for model in meta["checkpoints"]:
        relative = Path(model["path"])
        source = ROOT / relative
        raw = source.read_bytes()
        if len(raw) != model["bytes"] or sha(raw) != model["sha256"]:
            raise ValueError(f"Checkpoint hash mismatch: {source}")
        target = CACHE / relative
        if not target.is_file() or sha(target.read_bytes()) != model["sha256"]:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        print(f"Verified {source}", flush=True)


def authenticated_client():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    return api


def read_notebook(api, ref, folder):
    api.kernels_pull(ref, str(folder), metadata=True)
    metadata = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf8"))
    return (folder / metadata["code_file"]).read_text(encoding="utf-8-sig")


def unpack_notebook(source):
    tree = ast.parse(source)
    content, = (node.args[0].value for node in ast.walk(tree) if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute) and node.func.attr == "b64decode"
                and isinstance(node.args[0], ast.Constant))
    mapping = json.loads(zlib.decompress(base64.b64decode(content)))
    return {name: base64.b64decode(payload) for name, payload in mapping.items()}


def place(path, raw, expected=None):
    if expected and sha(raw) != expected:
        raise ValueError(f"Hash mismatch: {path}")
    if path.is_file():
        existing = path.read_bytes()
        if existing == raw:
            return
        if path.suffix == ".py" and existing.replace(b"\r\n", b"\n") == raw.replace(b"\r\n", b"\n"):
            return
        raise FileExistsError(f"Existing different input: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def hydrate(audio_scope):
    api = authenticated_client()
    source = read_notebook(api, TEMPLATE_REF, Path("tmp/v5_release/notebook"))
    payload = unpack_notebook(source)
    registry = payload["c3c_registry.json"]
    expected = "eed108c2dd036cae5cb4c97b304a60a9b2543d9b89b86a7453ee85001c25424c"
    if sha(registry) != expected:
        raise ValueError("Unexpected archived r04 registry")
    place(RUN / "c3c/registry.json", registry)
    smoke_path = RUN / "c3c/smoke_ids.json"
    if not smoke_path.is_file():
        place(smoke_path, (json.dumps(SMOKE_IDS) + "\n").encode("utf8"))
    for relative in ("c3b/summary.json", "c3b/spectral.json", "references/c3b_references/c3b_references.json"):
        path = ROOT / relative
        place(path, payload[path.as_posix()])
    evaluator_path = Path("SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py")
    raw = payload.get(evaluator_path.as_posix())
    if raw is None:
        url = ("https://raw.githubusercontent.com/AMAAI-Lab/SonicMaster/"
               "ab32b2d456e461b6bbc188d666caf2eabefa2f31/evaluation/evaluate_control_multiple_degs_mass.py")
        with urllib.request.urlopen(url, timeout=30) as response:
            raw = response.read()
    expected_evaluator = "c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456"
    if sha(raw.replace(b"\r\n", b"\n")) != expected_evaluator:
        raise ValueError("Unexpected SonicMaster evaluator")
    place(evaluator_path, raw)
    print("Restored the registered 560-clip protocol and evaluator", flush=True)
    if audio_scope == "none":
        return
    from scripts.extension import v5_c3d_restore_local as restore
    restore.client = authenticated_client
    restore.FETCH.mkdir(parents=True, exist_ok=True)
    rows = json.loads(registry)["gt_a0_manifest.csv"]["rows"]
    if audio_scope == "smoke":
        rows = [row for row in rows if row["sample_id"] in SMOKE_IDS]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(download, rows) for download in (restore.fetch_references, restore.fetch_a0)]
        for job in jobs:
            job.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hydrate", action="store_true", help="Recover private C3d metadata via your Kaggle access")
    parser.add_argument("--audio", choices=("none", "smoke", "all"), default="none")
    parser.add_argument("--controls-template", action="store_true", help="Pull the pinned private C3d.4 launch template")
    args = parser.parse_args()
    install_checkpoints()
    if args.hydrate or args.audio != "none":
        hydrate(args.audio)
    if args.controls_template:
        read_notebook(authenticated_client(), CONTROL_TEMPLATE_REF, RUN / "c3d_kaggle_collection/template")
        print("Recovered private Kaggle controls template", flush=True)


if __name__ == "__main__":
    main()
