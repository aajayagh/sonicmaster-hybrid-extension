"""Stage lossless audio and launch private Kaggle jobs for the locked V5 Confirm."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

from scripts.extension.v5_lock_confirm import CHECKPOINTS, OUT, ROOT, lock_json, sha256

SHARDS = 4
DATASET_SLUG = "sonicmaster-v5-confirm-1960-inputs"
UPLOAD = OUT / "kaggle_upload"
MODULES = ("branch_r", "v4_alignment", "v4_models", "v4_8_phase_utility", "v5_core")


def stage():
    import numpy as np
    import soundfile as sf

    protocol_path = OUT / "protocol.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    inputs = json.loads((OUT / "inputs.json").read_text(encoding="utf-8"))
    if len(inputs) != 1960:
        raise ValueError("Confirm audio preflight must cover all 1960 clips")
    if (OUT / "staged.json").exists():
        print("The package has already been staged", flush=True)
        return
    UPLOAD.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(protocol_path, UPLOAD / "protocol.json")
    for arm, path in CHECKPOINTS.items():
        if sha256(path) != protocol["checkpoints"][arm]["sha256"]:
            raise ValueError(f"Checkpoint changed for {arm}")
        shutil.copyfile(path, UPLOAD / f"{arm}.pt")
    source_dir = ROOT / "scripts/extension"
    with ZipFile(UPLOAD / "code.zip", "w", compression=ZIP_STORED) as archive:
        archive.writestr("scripts/__init__.py", "")
        archive.writestr("scripts/extension/__init__.py", "")
        for name in MODULES:
            archive.write(source_dir / f"{name}.py", f"scripts/extension/{name}.py")
        archive.write(source_dir / "v5_confirm_infer.py", "v5_confirm_infer.py")

    assignments = {s: i % SHARDS for i, s in enumerate(sorted({r["source_id"] for r in inputs}))}

    def encode(row):
        packed = {key: row[key] for key in ("sample_id", "source_id", "frames")}
        packed.update(paths={}, sha256={})
        files = {}
        for arm in ("input", "A0"):
            path = Path(row["paths"][arm])
            original = path.read_bytes()
            if hashlib.sha256(original).hexdigest() != row["sha256"][arm]:
                raise ValueError(f"Input changed: {path}")
            stream = io.BytesIO(original)
            subtype = sf.info(stream).subtype
            stream.seek(0)
            if subtype not in {"PCM_16", "PCM_24"}:
                archive_name = f"audio/{arm}/{row['sample_id']}.wav"
                payload = original
            else:
                archive_name = f"audio/{arm}/{row['sample_id']}.flac"
                data, sr = sf.read(stream, frames=row["frames"], dtype="int32", always_2d=True)
                compressed = io.BytesIO()
                sf.write(compressed, data, sr, format="FLAC", subtype=subtype)
                payload = compressed.getvalue()
                recovered, recovered_sr = sf.read(io.BytesIO(payload), dtype="int32", always_2d=True)
                if recovered_sr != sr or not np.array_equal(data, recovered):
                    raise ValueError(f"PCM changed during packaging: {path}")
            packed["paths"][arm] = archive_name
            packed["sha256"][arm] = hashlib.sha256(payload).hexdigest()
            files[archive_name] = payload
        return packed, files

    staged = []
    for shard in range(SHARDS):
        final = UPLOAD / f"audio-{shard}.zip"
        shard_manifest = OUT / f"audio-{shard}.json"
        if final.is_file() and shard_manifest.is_file():
            staged.extend(json.loads(shard_manifest.read_text(encoding="utf-8")))
            continue
        selected = [r for r in inputs if assignments[r["source_id"]] == shard]
        generated = []
        temp = final.with_suffix(".part")
        with ZipFile(temp, "w", compression=ZIP_STORED) as archive, ThreadPoolExecutor(max_workers=8) as pool:
            for offset in range(0, len(selected), 24):
                for packed, files in pool.map(encode, selected[offset:offset + 24]):
                    for archive_name, payload in files.items():
                        archive.writestr(archive_name, payload)
                    generated.append(packed)
                print(f"Pack shard {shard}: {len(generated)}/{len(selected)}", flush=True)
        temp.replace(final)
        lock_json(shard_manifest, generated)
        staged.extend(generated)
    staged.sort(key=lambda r: r["sample_id"])
    lock_json(UPLOAD / "kaggle_manifest.json", staged)
    lock_json(OUT / "staged.json", {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in UPLOAD.iterdir()})


def kaggle_api(account_line):
    sys.path.insert(0, str(OUT / "kaggle_sdk"))
    lines = Path("C:/Users/ADMIN/.kaggle/access_token.txt").read_text(encoding="utf-8").splitlines()
    os.environ["KAGGLE_API_TOKEN"] = [line.strip() for line in lines if line.strip()][account_line]
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api, str(api.config_values["username"])


def kernel_state(api, kernel):
    return str(api.kernels_status(kernel).status).lower().split(".")[-1]


def submit(account_line):
    api, owner = kaggle_api(account_line)
    ref = f"{owner}/{DATASET_SLUG}"
    staged = json.loads((OUT / "staged.json").read_text(encoding="utf-8"))
    receipt = OUT / "dataset_receipt.json"
    intent = OUT / "dataset_intent.json"
    if not intent.exists():
        for name, expected in staged.items():
            path = UPLOAD / name
            if path.stat().st_size != expected["bytes"] or sha256(path) != expected["sha256"]:
                raise ValueError(f"Staging file changed: {name}")
        lock_json(UPLOAD / "dataset-metadata.json", {
            "id": ref, "title": DATASET_SLUG, "licenses": [{"name": "other"}],
            "description": "Private Hybrid-V5 Locked Confirm artifacts. Audio source: amaai-lab/SonicMasterDataset. Original data terms apply.",
        })
        if {p.name for p in UPLOAD.iterdir()} != set(staged) | {"dataset-metadata.json"}:
            raise ValueError("Unexpected file in private upload directory")
        lock_json(intent, {"dataset": ref, "private": True})
        result = api.dataset_create_new(str(UPLOAD), public=False, quiet=False, convert_to_csv=False)
        if getattr(result, "error", None):
            raise RuntimeError("Kaggle rejected dataset creation")
        lock_json(receipt, {"dataset": ref, "status": getattr(result, "status", None)})
    if json.loads(intent.read_text(encoding="utf-8"))["dataset"] != ref:
        raise ValueError("Account differs from the upload intent")

    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest

    request = ApiGetDatasetMetadataRequest()
    request.owner_slug, request.dataset_slug = ref.split("/")
    from requests import HTTPError

    try:
        with api.build_kaggle_client() as client:
            meta = client.datasets.dataset_api_client.get_dataset_metadata(request)
    except HTTPError as exc:
        if receipt.is_file() and exc.response is not None and exc.response.status_code in {403, 404, 429, 503}:
            print("Waiting for the private Kaggle dataset to become available", flush=True)
            return False
        raise
    if meta.info is None or meta.info.is_private is not True:
        raise ValueError("Confirm input dataset must be private")
    status = json.loads(api.dataset_status(ref, format="json"))
    print(f"Kaggle dataset {ref}: {status['status']}", flush=True)
    if status["status"] != "ready":
        return False
    active = 0
    for receipt_path in sorted(OUT.glob("shard_*_receipt.json")):
        kernel = json.loads(receipt_path.read_text(encoding="utf-8"))["kernel"]
        state = kernel_state(api, kernel)
        if state in {"error", "cancelled", "canceled"}:
            raise RuntimeError(f"Kaggle kernel reached {state}: {kernel}")
        if state not in {"complete", "succeeded"}:
            active += 1
    for shard in range(SHARDS):
        folder = OUT / f"kaggle_shard_{shard}"
        folder.mkdir(exist_ok=True)
        slug = f"sonicmaster-v5-confirm-1960-s{shard}"
        kernel = f"{owner}/{slug}"
        script = f'''from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import shutil
import sys

root, = Path("/kaggle/input").rglob("protocol.json")
source = root.parent
bundle = Path("/kaggle/temp/confirm")
bundle.mkdir(parents=True, exist_ok=True)
for name in ("protocol.json", "kaggle_manifest.json", "base_ctf.pt", "blind_route_v3.pt"):
    shutil.copyfile(source / name, bundle / name)
for name in ("code", "audio-{shard}"):
    archive = source / (name + ".zip")
    if archive.is_file():
        with ZipFile(archive) as z:
            z.extractall(bundle)
    else:
        shutil.copytree(source / name, bundle, dirs_exist_ok=True)
sys.path.insert(0, str(bundle))
from v5_confirm_infer import run
rendered = Path("/kaggle/temp/rendered")
run(bundle, rendered, {shard}, {SHARDS})
output = Path("/kaggle/working")
shutil.copyfile(rendered / "infer_meta.json", output / "infer_meta.json")
for arm in ("base_ctf", "blind_route_v3"):
    with ZipFile(output / (arm + ".zip"), "w", compression=ZIP_STORED) as z:
        for p in sorted((rendered / arm).glob("*.flac")):
            z.write(p, p.relative_to(rendered))
'''
        compile(script, "infer.py", "exec")
        (folder / "infer.py").write_text(script, encoding="utf-8")
        lock_json(folder / "kernel-metadata.json", dict(id=kernel, title=slug, code_file="infer.py",
                  language="python", kernel_type="script", is_private=True, enable_gpu=True,
                  enable_internet=False, enable_tpu=False, dataset_sources=[ref], competition_sources=[],
                  kernel_sources=[], model_sources=[]))
        intent_path = OUT / f"shard_{shard}_submit_intent.json"
        if intent_path.exists():
            if not (OUT / f"shard_{shard}_receipt.json").is_file():
                print(f"{kernel}: {kernel_state(api, kernel)}", flush=True)
                raise RuntimeError(f"Submission intent exists without a receipt for {kernel}")
            continue
        if active >= 2:
            return False
        lock_json(intent_path, {"kernel": kernel, "private": True, "dataset": ref})
        result = api.kernels_push(str(folder), acc="NvidiaTeslaT4")
        error = getattr(result, "error_message", None)
        url = getattr(result, "url", None)
        if error or not url:
            raise RuntimeError(f"Kaggle did not confirm submission for {kernel}")
        lock_json(OUT / f"shard_{shard}_receipt.json", {"kernel": kernel, "url": url})
        print(url, flush=True)
        active += 1
    return True


def collect(account_line, shard_accounts=None):
    shard_accounts = shard_accounts or {}
    complete = True
    for shard in range(SHARDS):
        folder = OUT / "renders" / f"shard_{shard}"
        if (folder / "collected.json").is_file():
            continue
        line = shard_accounts.get(shard, account_line)
        api, owner = kaggle_api(line)
        slug = f"{owner}/sonicmaster-v5-confirm-1960-s{shard}"
        receipt = next((p for p in OUT.glob(f"shard_{shard}_*receipt.json")
                        if json.loads(p.read_text(encoding="utf-8"))["kernel"] == slug), None)
        if receipt is None:
            complete = False
            continue
        kernel = json.loads(receipt.read_text(encoding="utf-8"))["kernel"]
        if not kernel.startswith(owner + "/"):
            raise ValueError("Download account differs from submission account")
        state = kernel_state(api, kernel)
        print(f"Kaggle {kernel}: {state}", flush=True)
        if state in {"error", "cancelled", "canceled"}:
            raise RuntimeError(f"Kaggle kernel reached {state}: {kernel}")
        if state not in {"complete", "succeeded"}:
            complete = False
            continue
        folder.mkdir(parents=True, exist_ok=True)
        api.kernels_output(kernel, str(folder), file_pattern=r"^infer_meta\.json$", page_size=100)
        inputs = json.loads((OUT / "inputs.json").read_text(encoding="utf-8"))
        sources = sorted({r["source_id"] for r in inputs})
        chosen = set(sources[shard::SHARDS])
        expected_ids = {r["sample_id"] for r in inputs if r["source_id"] in chosen}
        run = json.loads((folder / "infer_meta.json").read_text(encoding="utf-8"))
        if (run["protocol_sha256"], run["shard"], run["shards"]) != (sha256(OUT / "protocol.json"), shard, SHARDS):
            raise ValueError(f"Remote protocol or shard identity differs for {kernel}")
        if {r["sample_id"] for r in run["results"]} != expected_ids or len(run["results"]) != len(expected_ids):
            raise ValueError(f"Remote output coverage differs for {kernel}")
        for row in run["results"]:
            if set(row["arms"]) != set(CHECKPOINTS):
                raise ValueError(f"Remote arm coverage differs for {row['sample_id']}")
        for arm in CHECKPOINTS:
            api.kernels_output(kernel, str(folder), file_pattern=rf"^{arm}\.zip$", page_size=100)
            expected = {f"{arm}/{r['sample_id']}.flac": r["arms"][arm]["sha256"] for r in run["results"]}
            archive = folder / f"{arm}.zip"
            with ZipFile(archive) as z:
                if len(z.namelist()) != len(expected) or set(z.namelist()) != set(expected):
                    raise ValueError(f"Archive index differs for {kernel}/{arm}")
                for name, checksum in expected.items():
                    path = Path(z.extract(name, folder))
                    if sha256(path) != checksum:
                        raise ValueError(f"Remote output hash differs for {name}")
            archive.unlink()
        lock_json(folder / "collected.json", {"kernel": kernel, "clips": len(expected_ids)})
    return complete


def release_local_upload_archives():
    """Recover disk space used by generated bundle copies after all shards are confirmed."""
    if any(not list(OUT.glob(f"shard_{shard}_*receipt.json")) for shard in range(SHARDS)):
        raise ValueError("Wait for the four Kaggle submission receipts")
    folder = UPLOAD.resolve()
    if not folder.is_relative_to(OUT.resolve()) or folder.name != "kaggle_upload":
        raise ValueError("Unexpected staging directory")
    staged = json.loads((OUT / "staged.json").read_text(encoding="utf-8"))
    for shard in range(SHARDS):
        name = f"audio-{shard}.zip"
        path = folder / name
        if path.is_file():
            if path.stat().st_size != staged[name]["bytes"]:
                raise ValueError(f"Unexpected local archive size for {name}")
            path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("stage", "submit", "collect", "account", "release-staging"))
    parser.add_argument("--account-line", default=1, type=int)
    parser.add_argument("--shard-account", nargs=2, action="append", type=int, default=[], metavar=("SHARD", "ACCOUNT_LINE"))
    args = parser.parse_args()
    try:
        if args.step == "stage":
            stage()
        elif args.step == "release-staging":
            release_local_upload_archives()
        elif args.step == "account":
            print(f"Kaggle account: {kaggle_api(args.account_line)[1]}")
        elif args.step == "submit":
            while not submit(args.account_line):
                time.sleep(40)
        elif args.step == "collect":
            sys.exit(0 if collect(args.account_line, dict(args.shard_account)) else 10)
    except Exception as exc:
        # HTTP exceptions can embed signed storage URLs.
        if args.step != "stage" and not isinstance(exc, (ValueError, RuntimeError)):
            raise SystemExit(f"Kaggle {args.step} failed: {type(exc).__name__}") from None
        raise
