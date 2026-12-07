"""Launch and collect parallel Path A Step 1 training arms on private Kaggle T4 kernels."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
OUT_BASE = ROOT / "artifacts/11_path_a/step1_train"
GDRIVE_OUT_BASE = GDRIVE / "artifacts/11_path_a/step1_train"
KAGGLE_SDK = ROOT / "artifacts/10_extension/v5/confirm_1960/kaggle_sdk"

CROPS_DATASET = "aajayagh/sonicmaster-path-a-step1-crops"
VAE_DATASET = "aajayagh/sonicmaster-private-vae-f21265c1"

ARM_SLUGS = {
    "arm1_plain": "arm1-plain",
    "arm2_shared": "arm2-shared",
    "arm2_perband": "arm2-perband",
}


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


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


def submit(
    arm: str,
    account_line: int,
    max_epochs: int = 20,
    max_wall_sec: float = 30000.0,
    resume_kernel: str | None = None,
    run_tag: str | None = None,
) -> None:
    arm_slug = ARM_SLUGS[arm]
    k_slug = f"sonicmaster-path-a-{arm_slug}-{run_tag}-gpu" if run_tag else f"sonicmaster-path-a-{arm_slug}-gpu"
    out_dir = OUT_BASE / arm
    k_dir = out_dir / "kaggle_kernel"
    k_dir.mkdir(parents=True, exist_ok=True)

    api, owner = kaggle_api(account_line)
    kernel_ref = f"{owner}/{k_slug}"
    assert kernel_ref != resume_kernel, f"Cannot self-reference {kernel_ref}; pass --run-tag r2"
    kernel_sources = [resume_kernel] if resume_kernel else []
    resume_slug = resume_kernel.split("/")[-1] if resume_kernel else ""

    wrapper = f"""import sys
from pathlib import Path
import torch

assert torch.cuda.is_available(), "CUDA GPU required for Step 1 training"
print("GPU:", torch.cuda.get_device_name(0), "| VRAM GiB:", round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2), flush=True)

manifest_hits = sorted(Path("/kaggle/input").rglob("crop_manifest.json"))
assert manifest_hits, f"Missing crop_manifest.json under /kaggle/input: {{list(Path('/kaggle/input').iterdir())}}"
crops_dir = manifest_hits[0].parent

vae_hits = sorted(Path("/kaggle/input").rglob("diffusion_pytorch_model.safetensors"))
assert vae_hits, f"Missing VAE safetensors under /kaggle/input: {{list(Path('/kaggle/input').iterdir())}}"
vae_dir = vae_hits[0].parent

resume_dir = None
resume_slug = {resume_slug!r}
last_hits = sorted(Path("/kaggle/input").rglob("last.pt"))
if resume_slug:
    matched = [p for p in last_hits if resume_slug in str(p)]
    assert matched, f"Resume kernel '{{resume_slug}}' requested but last.pt not found in /kaggle/input: {{last_hits}}"
    resume_dir = matched[0].parent
elif last_hits:
    resume_dir = last_hits[0].parent
print("Resume dir:", resume_dir, flush=True)

sys.path.insert(0, str(crops_dir))
from step1_train import run_kaggle_train

summary = run_kaggle_train(
    arm_type={arm!r},
    crops_dir=crops_dir,
    vae_dir=vae_dir,
    out_dir=Path("/kaggle/working"),
    max_epochs={int(max_epochs)},
    microbatch=2,
    grad_accum=4,
    lr=1e-4,
    seed=27,
    resume_dir=resume_dir,
    max_cached_shards=4,
    max_wall_sec={float(max_wall_sec)},
)
print("TRAIN SUMMARY:", summary, flush=True)
"""
    compile(wrapper, "train_runner.py", "exec")
    (k_dir / "train_runner.py").write_text(wrapper, encoding="utf-8")
    save_json(
        k_dir / "kernel-metadata.json",
        {
            "id": kernel_ref,
            "title": k_slug,
            "code_file": "train_runner.py",
            "language": "python",
            "kernel_type": "script",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": False,
            "enable_tpu": False,
            "dataset_sources": [CROPS_DATASET, VAE_DATASET],
            "competition_sources": [],
            "kernel_sources": kernel_sources,
            "model_sources": [],
        },
    )

    res = api.kernels_push(str(k_dir), acc="NvidiaTeslaT4")
    err = getattr(res, "error", None) or getattr(res, "error_message", None)
    url = getattr(res, "url", None)
    if err or not url:
        raise RuntimeError(f"Kernel push failed: {err}")

    receipt = {
        "arm": arm,
        "kernel": kernel_ref,
        "url": url,
        "account_line": account_line,
        "owner": owner,
        "max_epochs": max_epochs,
        "max_wall_sec": max_wall_sec,
        "resume_kernel": resume_kernel,
        "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    save_json(out_dir / "kernel_receipt.json", receipt)
    print(f"Submitted {kernel_ref} -> {url}", flush=True)


def check_status(arm: str, account_line: int) -> str:
    out_dir = OUT_BASE / arm
    receipt = json.loads((out_dir / "kernel_receipt.json").read_text(encoding="utf-8"))
    kernel = receipt["kernel"]
    api, owner = kaggle_api(account_line)
    assert kernel.startswith(owner + "/"), f"Account mismatch: {owner} vs {kernel}"
    st = kernel_state(api, kernel)
    print(f"{kernel}: {st}", flush=True)
    return st


def collect(arm: str, account_line: int, wait_sec: int = 43200) -> None:
    out_dir = OUT_BASE / arm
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
            raise RuntimeError(f"Kernel {kernel} failed with status={st}")
        if time.time() - t0 > wait_sec:
            raise TimeoutError(f"Timed out waiting for {kernel}")
        time.sleep(60)

    api.kernels_output(kernel, str(out_dir), page_size=100)
    for req in ("best.pt", "last.pt", "train_history.json", "train_summary.json"):
        assert (out_dir / req).is_file(), f"Missing output {req} in {out_dir}"

    gd_dir = GDRIVE_OUT_BASE / arm
    gd_dir.mkdir(parents=True, exist_ok=True)
    for fname in ("best.pt", "last.pt", "train_history.json", "train_summary.json"):
        src = out_dir / fname
        tmp = gd_dir / f"{fname}.part"
        shutil.copyfile(src, tmp)
        tmp.replace(gd_dir / fname)

    summary = json.loads((out_dir / "train_summary.json").read_text(encoding="utf-8"))
    print(f"Collected {arm} -> {out_dir} & {gd_dir} | summary={summary}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sub = sub.add_parser("submit")
    p_sub.add_argument("--arm", choices=sorted(ARM_SLUGS.keys()), required=True)
    p_sub.add_argument("--account-line", type=int, required=True)
    p_sub.add_argument("--max-epochs", type=int, default=20)
    p_sub.add_argument("--max-wall-sec", type=float, default=30000.0)
    p_sub.add_argument("--resume-kernel", default=None)
    p_sub.add_argument("--run-tag", default=None)

    p_st = sub.add_parser("status")
    p_st.add_argument("--arm", choices=sorted(ARM_SLUGS.keys()), required=True)
    p_st.add_argument("--account-line", type=int, required=True)

    p_col = sub.add_parser("collect")
    p_col.add_argument("--arm", choices=sorted(ARM_SLUGS.keys()), required=True)
    p_col.add_argument("--account-line", type=int, required=True)
    p_col.add_argument("--wait-sec", type=int, default=43200)

    args = ap.parse_args()
    if args.cmd == "submit":
        submit(args.arm, args.account_line, args.max_epochs, args.max_wall_sec, args.resume_kernel, args.run_tag)
    elif args.cmd == "status":
        check_status(args.arm, args.account_line)
    else:
        collect(args.arm, args.account_line, args.wait_sec)


if __name__ == "__main__":
    main()
