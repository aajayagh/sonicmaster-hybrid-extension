"""Stage probe WAVs and launch private Kaggle T4 kernel for Path A Step 0.1 & 0.2."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(r"d:\SonicMaster_Reproducing")
LOCK_PATH = ROOT / "artifacts/11_path_a/step0_lock/run_lock.json"
OUT = ROOT / "artifacts/11_path_a/step0_single_clip"
UPLOAD = OUT / "kaggle_upload"
KAGGLE_SDK = ROOT / "artifacts/10_extension/v5/confirm_1960/kaggle_sdk"
DATASET_SLUG = "sonicmaster-path-a-step0-probe"
KERNEL_SLUG = "sonicmaster-path-a-step0-probe-gpu"
ASSETS_DATASETS = {
    "aajayagh": "aajayagh/sc203-frozen-assets-20261104",
    "lquangnhtt": "lquangnhtt/sc203-frozen-assets-20261106",
}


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


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stage() -> None:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    UPLOAD.mkdir(parents=True, exist_ok=True)
    bundle_zip = UPLOAD / "probe_bundle.zip"
    existing_audio: dict[str, bytes] = {}
    if bundle_zip.is_file():
        with ZipFile(bundle_zip, "r") as zin:
            for name in zin.namelist():
                if name.startswith("audio/") and name.endswith(".wav"):
                    existing_audio[name] = zin.read(name)

    tmp_zip = bundle_zip.with_suffix(".part")
    with ZipFile(tmp_zip, "w", compression=ZIP_STORED) as z:
        z.write(LOCK_PATH, "run_lock.json")
        z.write(ROOT / "scripts/path_a/step0_single_clip_probe.py", "step0_single_clip_probe.py")
        for sm_rel in ("model.py", "utils.py", "configs/tangoflux_config.yaml"):
            z.write(ROOT / "SonicMaster" / sm_rel, f"SonicMaster/{sm_rel}")
        for clip in lock["probe_clips"]:
            sid = clip["sample_id"]
            for branch in ("clean", "input", "A0"):
                arc_name = f"audio/{sid}_{branch}.wav"
                expected_sha = clip["assets"][branch]["sha256"]
                src = ROOT / clip["assets"][branch]["rel_path"]
                restored_src = OUT / "restored_bundle" / arc_name
                if src.is_file():
                    data = src.read_bytes()
                elif restored_src.is_file():
                    data = restored_src.read_bytes()
                elif arc_name in existing_audio:
                    data = existing_audio[arc_name]
                else:
                    raise FileNotFoundError(f"Missing audio locally and in existing bundle: {src}")
                assert sha256_bytes(data) == expected_sha, f"Hash mismatch: {arc_name}"
                z.writestr(arc_name, data)
    tmp_zip.replace(bundle_zip)
    save_json(OUT / "staged.json", {"bundle_zip": sha256(bundle_zip), "bytes": bundle_zip.stat().st_size})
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


def submit(account_line: int, skip_upload: bool = False, only_03: bool = False) -> None:
    api, owner = kaggle_api(account_line)
    ds_ref = f"{owner}/{DATASET_SLUG}"
    ds_meta = UPLOAD / "dataset-metadata.json"
    save_json(
        ds_meta,
        {
            "id": ds_ref,
            "title": DATASET_SLUG,
            "licenses": [{"name": "other"}],
            "description": "Private Path A Step 0.1/0.2 single-clip probe bundle.",
        },
    )
    bundle_sha = sha256(UPLOAD / "probe_bundle.zip")
    intent_ds = OUT / f"dataset_intent_{owner}.json"
    prev_intent = json.loads(intent_ds.read_text(encoding="utf-8")) if intent_ds.is_file() else {}
    already_uploaded = prev_intent.get("dataset") == ds_ref and prev_intent.get("bundle_sha256") == bundle_sha
    if not skip_upload and not already_uploaded:
        exists_already = False
        try:
            api.dataset_status(ds_ref, format="json")
            exists_already = True
        except Exception:
            exists_already = False
        if exists_already:
            res = api.dataset_create_version(
                str(UPLOAD),
                version_notes="Update offline Step 0 probe bundle",
                quiet=False,
                convert_to_csv=False,
                delete_old_versions=False,
            )
        else:
            res = api.dataset_create_new(str(UPLOAD), public=False, quiet=False, convert_to_csv=False)
        if getattr(res, "error", None):
            raise RuntimeError(f"Dataset upload failed: {res.error}")
        save_json(intent_ds, {"dataset": ds_ref, "bundle_sha256": bundle_sha, "private": True})
        save_json(OUT / "dataset_receipt.json", {"dataset": ds_ref, "bundle_sha256": bundle_sha, "status": getattr(res, "status", None)})

    # Wait for dataset ready
    for _ in range(30):
        try:
            status = json.loads(api.dataset_status(ds_ref, format="json"))
            st = status.get("status")
            print(f"Dataset {ds_ref}: {st}", flush=True)
            if st == "ready":
                break
        except Exception as exc:
            print(f"Waiting dataset ({type(exc).__name__})...", flush=True)
        time.sleep(10)
    else:
        raise TimeoutError(f"Dataset {ds_ref} did not become ready")

    k_dir = OUT / "kaggle_kernel"
    k_dir.mkdir(parents=True, exist_ok=True)
    kernel_ref = f"{owner}/{KERNEL_SLUG}"
    fn_name = "run_probe_03_only" if only_03 else "run_probe"
    wrapper = f"""import sys
from pathlib import Path
from zipfile import ZipFile

locks = list(Path("/kaggle/input").rglob("run_lock.json"))
if locks:
    work = locks[0].parent
else:
    bundles = list(Path("/kaggle/input").rglob("probe_bundle.zip"))
    assert len(bundles) == 1, f"Expected run_lock.json or probe_bundle.zip under /kaggle/input, found {{list(Path('/kaggle/input').iterdir())}}"
    work = Path("/kaggle/temp/path_a_probe")
    work.mkdir(parents=True, exist_ok=True)
    with ZipFile(bundles[0]) as z:
        z.extractall(work)

sys.path.insert(0, str(work))
from step0_single_clip_probe import {fn_name}
{fn_name}(work, Path("/kaggle/working"))
"""
    compile(wrapper, "probe_runner.py", "exec")
    (k_dir / "probe_runner.py").write_text(wrapper, encoding="utf-8")
    assets_ds = ASSETS_DATASETS.get(owner, ASSETS_DATASETS["aajayagh"])
    save_json(
        k_dir / "kernel-metadata.json",
        {
            "id": kernel_ref,
            "title": KERNEL_SLUG,
            "code_file": "probe_runner.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": False,
            "enable_tpu": False,
            "dataset_sources": [ds_ref, assets_ds],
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
    save_json(OUT / "kernel_receipt.json", {"kernel": kernel_ref, "url": url, "account_line": account_line})
    print(f"Submitted {kernel_ref} -> {url}", flush=True)


def collect(account_line: int, wait_sec: int = 900, only_03: bool = False) -> None:
    receipt = json.loads((OUT / "kernel_receipt.json").read_text(encoding="utf-8"))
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
            api.kernels_output(kernel, str(OUT), page_size=100)
            raise RuntimeError(f"Kernel failed with status={st}")
        if time.time() - t0 > wait_sec:
            raise TimeoutError(f"Timed out waiting for {kernel}")
        time.sleep(20)
    api.kernels_output(kernel, str(OUT), page_size=100)
    target_file = "step0_3_profile.json" if only_03 else "step0_probe_report.json"
    assert (OUT / target_file).is_file(), f"Missing {target_file} in kernel output"
    print(f"Collected outputs to {OUT}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("stage", "submit", "collect", "account"))
    ap.add_argument("--account-line", type=int, default=1)
    ap.add_argument("--wait-sec", type=int, default=900)
    ap.add_argument("--skip-upload", action="store_true")
    ap.add_argument("--only-03", action="store_true")
    args = ap.parse_args()
    if args.step == "stage":
        stage()
    elif args.step == "account":
        print("Kaggle account:", kaggle_api(args.account_line)[1])
    elif args.step == "submit":
        submit(args.account_line, skip_upload=args.skip_upload, only_03=args.only_03)
    elif args.step == "collect":
        collect(args.account_line, args.wait_sec, only_03=args.only_03)
