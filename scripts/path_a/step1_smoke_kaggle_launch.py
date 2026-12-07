"""Stage and launch offline Step 1 Smoke Suite (all 8 gates) on private Kaggle T4 kernel."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(r"d:\SonicMaster_Reproducing")
LOCK_PATH = ROOT / "artifacts/11_path_a/step0_lock/run_lock.json"
RESTORED_AUDIO = ROOT / "artifacts/11_path_a/step0_single_clip/restored_bundle/audio"
OUT = ROOT / "artifacts/11_path_a/step1_smoke"
UPLOAD = OUT / "kaggle_upload"
KAGGLE_SDK = ROOT / "artifacts/10_extension/v5/confirm_1960/kaggle_sdk"
DATASET_SLUG = "sonicmaster-path-a-step1-smoke"
KERNEL_SLUG = "sonicmaster-path-a-step1-smoke-gpu"
VAE_DATASET = "aajayagh/sonicmaster-private-vae-f21265c1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def stage() -> None:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    p_clip = lock["probe_clips"][0]
    p_sid = p_clip["sample_id"]
    UPLOAD.mkdir(parents=True, exist_ok=True)
    bundle_zip = UPLOAD / "step1_smoke_bundle.zip"
    tmp_zip = bundle_zip.with_suffix(".part")

    with ZipFile(tmp_zip, "w", compression=ZIP_STORED) as z:
        z.write(LOCK_PATH, "run_lock.json")
        for fname in ("models.py", "losses.py", "step1_smoke.py"):
            z.write(ROOT / "scripts/path_a" / fname, fname)
        for branch in ("clean", "input"):
            arc_name = f"audio/{p_sid}_{branch}.wav"
            expected_sha = p_clip["assets"][branch]["sha256"]
            src = ROOT / p_clip["assets"][branch]["rel_path"]
            fallback = RESTORED_AUDIO / f"{p_sid}_{branch}.wav"
            raw = src.read_bytes() if src.is_file() else fallback.read_bytes()
            assert sha256_bytes(raw) == expected_sha, f"SHA-256 mismatch for {arc_name}"
            z.writestr(arc_name, raw)

    tmp_zip.replace(bundle_zip)
    save_json(OUT / "staged.json", {"bundle_zip": sha256(bundle_zip), "bytes": bundle_zip.stat().st_size})
    print(f"Staged {bundle_zip} ({bundle_zip.stat().st_size / (1024**2):.2f} MiB)", flush=True)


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


def submit(account_line: int, skip_upload: bool = False, acc: str = "NvidiaTeslaT4") -> None:
    api, owner = kaggle_api(account_line)
    ds_ref = f"{owner}/{DATASET_SLUG}"
    ds_meta = UPLOAD / "dataset-metadata.json"
    save_json(
        ds_meta,
        {
            "id": ds_ref,
            "title": DATASET_SLUG,
            "licenses": [{"name": "other"}],
            "description": "Private Path A Step 1 pre-train smoke suite bundle.",
        },
    )
    bundle_sha = sha256(UPLOAD / "step1_smoke_bundle.zip")
    intent_ds = OUT / f"dataset_intent_{owner}.json"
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
                str(UPLOAD),
                version_notes="Update offline Step 1 smoke bundle",
                quiet=False,
                convert_to_csv=False,
                delete_old_versions=False,
            )
        else:
            res = api.dataset_create_new(str(UPLOAD), public=False, quiet=False, convert_to_csv=False)
        if getattr(res, "error", None):
            raise RuntimeError(f"Dataset upload failed: {res.error}")
        save_json(intent_ds, {"dataset": ds_ref, "bundle_sha256": bundle_sha, "private": True})

    for _ in range(30):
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

    k_dir = OUT / "kaggle_kernel"
    k_dir.mkdir(parents=True, exist_ok=True)
    kernel_ref = f"{owner}/{KERNEL_SLUG}"
    wrapper = """import json
import sys
from pathlib import Path
from zipfile import ZipFile

found = list(Path("/kaggle/input").rglob("step1_smoke.py"))
if found:
    work = found[0].parent
else:
    bundles = list(Path("/kaggle/input").rglob("step1_smoke_bundle.zip"))
    assert len(bundles) == 1, f"Expected step1_smoke.py or step1_smoke_bundle.zip, got {list(Path('/kaggle/input').iterdir())}"
    work = Path("/kaggle/temp/step1_smoke")
    work.mkdir(parents=True, exist_ok=True)
    with ZipFile(bundles[0]) as z:
        z.extractall(work)

hits = list(Path("/kaggle/input").rglob("diffusion_pytorch_model.safetensors"))
assert len(hits) == 1, f"Expected diffusion_pytorch_model.safetensors under /kaggle/input, got {hits}"
vae_dir = hits[0].parent
assert (vae_dir / "config.json").is_file(), f"Missing VAE config.json in {vae_dir}"

sys.path.insert(0, str(work))
from step1_smoke import run_step1_smoke
run_step1_smoke(work, vae_dir, Path("/kaggle/working"))
"""
    compile(wrapper, "smoke_runner.py", "exec")
    (k_dir / "smoke_runner.py").write_text(wrapper, encoding="utf-8")
    save_json(
        k_dir / "kernel-metadata.json",
        {
            "id": kernel_ref,
            "title": KERNEL_SLUG,
            "code_file": "smoke_runner.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": False,
            "enable_tpu": False,
            "dataset_sources": [ds_ref, VAE_DATASET],
            "competition_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
    )
    res = api.kernels_push(str(k_dir), acc=acc)
    err = getattr(res, "error_message", None)
    url = getattr(res, "url", None)
    if err or not url:
        raise RuntimeError(f"Kernel push failed: {err}")
    save_json(OUT / "kernel_receipt.json", {"kernel": kernel_ref, "url": url, "account_line": account_line})
    print(f"Submitted {kernel_ref} -> {url}", flush=True)


def collect(account_line: int, wait_sec: int = 900) -> None:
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
    assert (OUT / "step1_smoke_report.json").is_file(), "Missing step1_smoke_report.json"
    print(f"Collected outputs to {OUT}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("stage", "submit", "collect"))
    ap.add_argument("--account-line", type=int, default=0)
    ap.add_argument("--wait-sec", type=int, default=900)
    ap.add_argument("--skip-upload", action="store_true")
    ap.add_argument("--acc", type=str, default="NvidiaTeslaT4")
    args = ap.parse_args()
    if args.step == "stage":
        stage()
    elif args.step == "submit":
        submit(args.account_line, skip_upload=args.skip_upload, acc=args.acc)
    elif args.step == "collect":
        collect(args.account_line, args.wait_sec)
