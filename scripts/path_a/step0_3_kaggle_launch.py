"""Stage and launch Batch A (shard_18..21) and Batch B (shard_22..25) on private Kaggle T4 kernels."""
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

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
MANIFEST_PATH = ROOT / "artifacts/11_path_a/step0_3_cache/step0_3_manifest.json"
CACHE_GDRIVE = GDRIVE / "artifacts/11_path_a/step0_3_cache"
KAGGLE_SDK = ROOT / "artifacts/10_extension/v5/confirm_1960/kaggle_sdk"
ASSETS_DATASET = "aajayagh/sc203-frozen-assets-20261104"
IN_FRAMES = 1323000

BATCH_SPECS = {
    "a": {"shard_ids": ["shard_18", "shard_19", "shard_20", "shard_21"], "slug": "b18-21"},
    "b": {"shard_ids": ["shard_22", "shard_23", "shard_24", "shard_25"], "slug": "b22-25"},
    "c": {"shard_ids": ["shard_17"], "slug": "b17"},
}


def resolve_audio(rel_path: str) -> Path:
    dp = ROOT / rel_path
    if dp.is_file():
        return dp
    gp = GDRIVE / rel_path
    if gp.is_file():
        return gp
    raise FileNotFoundError(f"Missing audio on D: and G:: {rel_path}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _encode_flac(task: tuple[str, Path]) -> tuple[str, bytes]:
    import numpy as np
    import soundfile as sf

    arc_name, wav_path = task
    arr, sr = sf.read(io.BytesIO(wav_path.read_bytes()), always_2d=True, dtype="int16")
    assert sr == 44100 and arr.shape[0] >= IN_FRAMES, (wav_path, sr, arr.shape)
    if arr.shape[1] == 1:
        arr = np.repeat(arr, 2, axis=1)
    bio = io.BytesIO()
    sf.write(bio, arr[:IN_FRAMES], 44100, format="FLAC", subtype="PCM_16")
    return arc_name, bio.getvalue()


def stage(batch: str) -> None:
    spec = BATCH_SPECS[batch]
    out_dir = ROOT / f"artifacts/11_path_a/step0_3_cache/kaggle_{batch}"
    up_dir = out_dir / "kaggle_upload"
    up_dir.mkdir(parents=True, exist_ok=True)

    full_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    target_shards = [s for s in full_manifest["shards"] if s["shard_id"] in spec["shard_ids"]]
    assert len(target_shards) == len(spec["shard_ids"]), [s["shard_id"] for s in target_shards]

    batch_manifest = {"pinned_assets": full_manifest["pinned_assets"], "shards": target_shards}
    tasks: list[tuple[str, Path]] = []
    seen_arc: set[str] = set()
    for sp in target_shards:
        for src_id, clean_rel in sp["clean_paths"].items():
            arc = f"audio/clean_{src_id}.flac"
            if arc not in seen_arc:
                seen_arc.add(arc)
                tasks.append((arc, resolve_audio(clean_rel)))
        for clip in sp["clips"]:
            arc = f"audio/input_{clip['sample_id']}.flac"
            if arc not in seen_arc:
                seen_arc.add(arc)
                tasks.append((arc, resolve_audio(clip["path_x"])))

    print(f"[stage {batch}] encoding {len(tasks)} lossless FLAC files...", flush=True)
    bundle_zip = up_dir / f"batch_{batch}_bundle.zip"
    tmp_zip = bundle_zip.with_suffix(".part")
    with ZipFile(tmp_zip, "w", compression=ZIP_STORED) as z:
        z.writestr("batch_manifest.json", json.dumps(batch_manifest, indent=2, ensure_ascii=False))
        z.write(ROOT / "scripts/path_a/step0_3_kaggle_worker.py", "step0_3_kaggle_worker.py")
        for sm_rel in ("model.py", "utils.py", "configs/tangoflux_config.yaml"):
            z.write(ROOT / "SonicMaster" / sm_rel, f"SonicMaster/{sm_rel}")
        with ThreadPoolExecutor(max_workers=8) as ex:
            for idx, (arc_name, data) in enumerate(ex.map(_encode_flac, tasks), 1):
                z.writestr(arc_name, data)
                if idx % 160 == 0 or idx == len(tasks):
                    print(f"  [stage {batch}] {idx}/{len(tasks)} packed", flush=True)

    tmp_zip.replace(bundle_zip)
    save_json(out_dir / "staged.json", {"bundle_zip": sha256(bundle_zip), "bytes": bundle_zip.stat().st_size})
    print(f"Staged {bundle_zip} ({bundle_zip.stat().st_size / (1024**2):.1f} MiB)", flush=True)


def kaggle_api(account_line: int):
    sys.path.insert(0, str(KAGGLE_SDK))
    lines = Path(r"C:\Users\ADMIN\.kaggle\access_token.txt").read_text(encoding="utf-8").splitlines()
    tokens = [line.strip() for line in lines if line.strip()]
    os.environ["KAGGLE_API_TOKEN"] = tokens[account_line]
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api, str(api.config_values["username"])


def kernel_state(api, kernel: str) -> str:
    return str(api.kernels_status(kernel).status).lower().split(".")[-1]


def submit(batch: str, account_line: int, skip_upload: bool = False) -> None:
    spec = BATCH_SPECS[batch]
    ds_slug = f"sonicmaster-path-a-cache-{spec['slug']}"
    k_slug = f"sonicmaster-path-a-cache-{spec['slug']}-gpu"
    out_dir = ROOT / f"artifacts/11_path_a/step0_3_cache/kaggle_{batch}"
    up_dir = out_dir / "kaggle_upload"
    bundle_zip = up_dir / f"batch_{batch}_bundle.zip"
    assert bundle_zip.is_file(), f"Missing {bundle_zip}; run stage first"

    api, owner = kaggle_api(account_line)
    ds_ref = f"{owner}/{ds_slug}"
    save_json(
        up_dir / "dataset-metadata.json",
        {
            "id": ds_ref,
            "title": ds_slug,
            "licenses": [{"name": "other"}],
            "description": f"Private Path A Step 0.3 latent cache batch {spec['slug']}.",
        },
    )
    bundle_sha = sha256(bundle_zip)
    intent_ds = out_dir / f"dataset_intent_{owner}_{batch}.json"
    prev = json.loads(intent_ds.read_text(encoding="utf-8")) if intent_ds.is_file() else {}
    already = prev.get("dataset") == ds_ref and prev.get("bundle_sha256") == bundle_sha
    if not skip_upload and not already:
        exists_already = False
        try:
            api.dataset_status(ds_ref, format="json")
            exists_already = True
        except Exception:
            exists_already = False
        if exists_already:
            res = api.dataset_create_version(
                str(up_dir),
                version_notes=f"Update Step 0.3 cache batch {batch}",
                quiet=False,
                convert_to_csv=False,
                delete_old_versions=False,
            )
        else:
            res = api.dataset_create_new(str(up_dir), public=False, quiet=False, convert_to_csv=False)
        if getattr(res, "error", None):
            raise RuntimeError(f"Dataset upload failed: {res.error}")
        save_json(intent_ds, {"dataset": ds_ref, "bundle_sha256": bundle_sha, "private": True})

    for _ in range(60):
        try:
            st = json.loads(api.dataset_status(ds_ref, format="json")).get("status")
            print(f"Dataset {ds_ref}: {st}", flush=True)
            if st == "ready":
                break
        except Exception as exc:
            print(f"Waiting dataset ({type(exc).__name__})...", flush=True)
        time.sleep(10)
    else:
        raise TimeoutError(f"Dataset {ds_ref} did not become ready")

    k_dir = out_dir / "kaggle_kernel"
    k_dir.mkdir(parents=True, exist_ok=True)
    kernel_ref = f"{owner}/{k_slug}"
    wrapper = f"""import sys
from pathlib import Path
from zipfile import ZipFile

found = list(Path("/kaggle/input").rglob("batch_manifest.json"))
if found:
    work = found[0].parent
else:
    bundles = list(Path("/kaggle/input").rglob("batch_{batch}_bundle.zip"))
    assert len(bundles) == 1, f"Expected batch_manifest.json or zip, got {{list(Path('/kaggle/input').iterdir())}}"
    work = Path("/kaggle/temp/step0_3_batch_{batch}")
    work.mkdir(parents=True, exist_ok=True)
    with ZipFile(bundles[0]) as z:
        z.extractall(work)

sys.path.insert(0, str(work))
from step0_3_kaggle_worker import run_batch
run_batch(work, Path("/kaggle/working"))
"""
    compile(wrapper, "batch_runner.py", "exec")
    (k_dir / "batch_runner.py").write_text(wrapper, encoding="utf-8")
    save_json(
        k_dir / "kernel-metadata.json",
        {
            "id": kernel_ref,
            "title": k_slug,
            "code_file": "batch_runner.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": False,
            "enable_tpu": False,
            "dataset_sources": [ds_ref, ASSETS_DATASET],
            "competition_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
    )
    res = api.kernels_push(str(k_dir), acc="NvidiaTeslaT4")
    err = getattr(res, "error_message", None)
    url = getattr(res, "url", None)
    if err or not url:
        raise RuntimeError(f"Kernel push failed: {err}")
    save_json(out_dir / "kernel_receipt.json", {"kernel": kernel_ref, "url": url, "account_line": account_line, "batch": batch})
    print(f"Submitted {kernel_ref} -> {url}", flush=True)


def collect(batch: str, account_line: int, wait_sec: int = 3600) -> None:
    spec = BATCH_SPECS[batch]
    out_dir = ROOT / f"artifacts/11_path_a/step0_3_cache/kaggle_{batch}"
    receipt = json.loads((out_dir / "kernel_receipt.json").read_text(encoding="utf-8"))
    kernel = receipt["kernel"]
    api, owner = kaggle_api(account_line)
    assert kernel.startswith(owner + "/"), f"Account mismatch: {owner} vs {kernel}"
    t0 = time.time()
    while True:
        st = kernel_state(api, kernel)
        print(f"[{int(time.time() - t0)}s] {kernel}: {st}", flush=True)
        if st in {"complete", "succeeded"}:
            break
        if st in {"error", "cancelled", "canceled"}:
            api.kernels_output(kernel, str(out_dir), page_size=100)
            raise RuntimeError(f"Kernel failed with status={st}")
        if time.time() - t0 > wait_sec:
            raise TimeoutError(f"Timed out waiting for {kernel}")
        time.sleep(30)
    api.kernels_output(kernel, str(out_dir), page_size=100)
    CACHE_GDRIVE.mkdir(parents=True, exist_ok=True)
    for sid in spec["shard_ids"]:
        pt_p = out_dir / f"{sid}.pt"
        meta_p = out_dir / f"{sid}_meta.json"
        assert pt_p.is_file() and meta_p.is_file(), f"Missing output for {sid}"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        assert meta.get("n_failed") == 0 and sha256(pt_p) == meta["shard_pt_sha256"], f"Corrupt {sid}"
        shutil.copyfile(pt_p, CACHE_GDRIVE / f"{sid}.pt.part")
        (CACHE_GDRIVE / f"{sid}.pt.part").replace(CACHE_GDRIVE / f"{sid}.pt")
        shutil.copy2(meta_p, CACHE_GDRIVE / f"{sid}_meta.json")
    print(f"Collected and verified {spec['shard_ids']} -> {CACHE_GDRIVE}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("stage", "submit", "collect"))
    ap.add_argument("--batch", choices=("a", "b", "c"), required=True)
    ap.add_argument("--account-line", type=int, default=10)
    ap.add_argument("--wait-sec", type=int, default=3600)
    ap.add_argument("--skip-upload", action="store_true")
    args = ap.parse_args()
    if args.step == "stage":
        stage(args.batch)
    elif args.step == "submit":
        submit(args.batch, args.account_line, skip_upload=args.skip_upload)
    elif args.step == "collect":
        collect(args.batch, args.account_line, args.wait_sec)
