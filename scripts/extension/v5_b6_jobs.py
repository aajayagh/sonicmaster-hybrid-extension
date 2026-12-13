"""Package B6 Stage 2 and render each checkpoint on the locked Dev 280 roster."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_STORED, ZipFile
import zlib

ROOT = Path(__file__).resolve().parents[2]
PILOT_REVISION = "cbc3f56909b7090c93766fcc0ba8fdf8a3a88f1f"
ARMS = {"b6_uniform": "--uniform-comp", "b6_ctf_local": "--ctf-local-comp"}
RADAR = "artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/standalone_u.pt"
RADAR_SHA = "eb02cc4890c6b8b8e1b479f80e4b08b54597014563e1f9ef172bf25ce4bc0702"
DEV = "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
SPLIT = "artifacts/10_extension/v4/pilot_splits.json"
SOURCES = [
    "aajayagh/sonicmaster-v4-pilot-5s",
    "maitvng/sc203-v36-dev280-inputs",
    "maitvng/sc203-v36-dev280-a0",
]
SCORER_SOURCE = "maitvng/sc203-v36-scorer-assets-r1"
ENTRY = "scripts/extension/v5_b6_jobs.py"
MODELS = [
    f"scripts/extension/{module}.py"
    for module in ("branch_r", "v4_alignment", "v4_models", "v4_losses", "v4_8_phase_utility", "v5_core")
]
REFERENCES = {
    "v3": ("v5_blind_route_v3", "af4e8e2f180ecedf156d8e89d3d08fb388012a0c1dd0d5078cae77a7d2c45bde"),
    "base_ctf": ("v5_base_ctf", "9bdb169bda4c8e32f99ee6b6b9137f09a6c875f3af0a0769cf8fad4d4faf5668"),
}


def train_slug(arm: str, attempt: int) -> str:
    return f"sc203-v5-{arm.replace('_', '-')}-r{attempt}"


def package(arm: str, out: Path, owner: str, attempt: int) -> None:
    if hashlib.sha256((ROOT / RADAR).read_bytes()).hexdigest() != RADAR_SHA:
        raise ValueError("The frozen radar differs from the v3 checkpoint")
    slug = train_slug(arm, attempt)
    subprocess.run(
        [
            sys.executable, str(ROOT / "scripts/extension/v5_kaggle_train_blind_route.py"),
            "--dry-run", "--out-name", arm, "--k-slug", slug, "--u-ckpt", str(ROOT / RADAR),
            "--epochs", "20", "--stage2-epoch", "6", "--batch-size", "12", "--lr", "5e-4",
            "--gamma-init-hi", "1.2657", "--gamma-lr-mult", "5.0", "--lambda-ms", "0.75",
            "--lambda-g", "0.002", "--gate-bias-init", "-3.5", "--u-deadzone-lo", "0.25",
            "--u-deadzone-hi", "0.57", "--local-comp-eta", "0.8", "--seed", "20261201", ARMS[arm],
        ],
        cwd=ROOT,
        check=True,
    )
    trainer = f"artifacts/10_extension/v5/kaggle_kernel_{arm}/train_v5_blind_route.py"
    build_kernel(out, owner, slug, ["run", arm, "--trainer", trainer], working_files=[trainer])


def package_score(out: Path, owner: str, attempt: int, uniform_run: int, ctf_run: int) -> None:
    kernels = [
        f"{owner}/{train_slug('b6_uniform', uniform_run)}",
        f"{owner}/{train_slug('b6_ctf_local', ctf_run)}",
    ]
    scoring = [
        f"scripts/extension/{module}.py"
        for module in (
            "a1_followup_score", "eval_dev", "v4_clap", "v4_rescore_dev",
            "v4_rescore_perceptual", "v4_runtime", "v5_confirm_score", "v5_lock_confirm",
            "v5_plan_dev_score", "v5_plan_dev_stats",
        )
    ] + [
        "scripts/neural_codec_bypass/fallback_attributes.py",
        "scripts/v36/score_worker.py", "scripts/v36/scorer_assets.py",
        "scripts/v36/summarize_scores.py",
        "artifacts/v36/blind_prompt/summary.json",
        "artifacts/v36/blind_prompt/scorer_assets.json",
        "artifacts/v36/blind_prompt/protocol.json",
        "artifacts/10_extension/v5/matched_dev_v5_base_ctf/summary.json",
        "artifacts/10_extension/v5/matched_dev_v5_blind_route_v3/summary.json",
    ]
    build_kernel(out, owner, f"sc203-v5-b6-score-r{attempt}", ["score"], frozen_files=scoring, kernels=kernels)


def build_kernel(out, owner, slug, args, *, working_files=(), frozen_files=(), kernels=()):
    frozen = [
        DEV, SPLIT, "scripts/v36/dev_infer.py", "scripts/v36/inference.py",
        "scripts/extension/v5_b3_predictive.py", *frozen_files,
    ]
    payload = {
        name: subprocess.check_output(
            ["git", "show", f"{PILOT_REVISION}:{name}"], cwd=ROOT
        ).decode("utf-8")
        for name in frozen
    }
    for name in [ENTRY, *MODELS, *working_files]:
        payload[name] = (ROOT / name).read_text(encoding="utf-8")
    encoded = base64.b64encode(zlib.compress(json.dumps(payload).encode(), 9)).decode()
    code = f"""import base64, json, os, runpy, sys, zlib
from pathlib import Path
root = Path("/kaggle/temp/sc203_v5_b6")
for name, data in json.loads(zlib.decompress(base64.b64decode({encoded!r}))).items():
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode("utf-8"))
os.chdir(root)
sys.path.insert(0, str(root))
sys.argv = [{ENTRY!r}, *{args!r}]
runpy.run_path({ENTRY!r}, run_name="__main__")
"""
    compile(code, "kernel.py", "exec")
    if len(code.encode()) >= 900_000:
        raise ValueError("The B6 package exceeds the Kaggle script limit")
    dest = out / slug
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "kernel.py").write_text(code, encoding="utf-8")
    metadata = {
        "id": f"{owner}/{slug}", "title": slug, "code_file": "kernel.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_tpu": False, "enable_internet": bool(kernels),
        "dataset_sources": SOURCES[1:] if kernels else SOURCES,
        "competition_sources": [],
        "kernel_sources": [*kernels, SCORER_SOURCE] if kernels else [],
    }
    (dest / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(dest, flush=True)


def run(arm: str, trainer: Path) -> None:
    from scripts.extension.v5_b3_predictive import pilot_root, validate

    work = Path("/kaggle/working")
    data = pilot_root()
    validate(
        json.loads((data / "pilot_meta.json").read_text()),
        json.loads((ROOT / SPLIT).read_text())["pilot"],
    )
    subprocess.run([sys.executable, str(trainer)], env={**os.environ, "SC203_PILOT_DIR": str(data)}, check=True)
    render(arm, work / "out" / arm / "best.pt", work, stage_dev())


def stage_dev():
    from scripts.v36 import dev_infer

    rows = json.loads((ROOT / DEV).read_text())
    ids = {r["sample_id"] for r in rows}
    if len(rows) != 280 or len(ids) != 280 or len({r["source_id"] for r in rows}) != 40:
        raise ValueError("Invalid Dev roster")
    for kind in ("dev", "a0"):
        dev_infer.extract(kind, rows, ids)
    return rows


def render(arm, checkpoint, work, rows):
    import numpy as np
    import torch
    from scripts.extension.v4_alignment import align_teacher_to_input
    from scripts.extension.v5_core import V5BaseCTFNet, V5BlindRouteNet
    from scripts.v36 import dev_infer, inference as inf

    ckpt = torch.load(checkpoint, map_location="cpu", weights_only=True)
    cfg = ckpt["inference_config"]
    ctf = arm in ("base_ctf", "b6_ctf_local")
    if arm in ARMS and cfg["ctf_local_comp"] != ctf:
        raise ValueError("Checkpoint does not match the B6 arm")
    common = dict(hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"])
    if ctf:
        model = V5BaseCTFNet(**common)
    else:
        model = V5BlindRouteNet(
            **common, gamma_init_hi=cfg["gamma_init_hi"],
            u_deadzone_lo=cfg["u_deadzone_lo"], u_deadzone_hi=cfg["u_deadzone_hi"],
        )
    model.load_state_dict(ckpt["model"], strict=True)
    model.cuda().eval()
    records = []
    audio_file = work / "render.flac"
    with torch.inference_mode(), ZipFile(work / f"{arm}_dev.zip", "w", ZIP_STORED) as archive:
        for index, row in enumerate(rows, 1):
            sid, frames = row["sample_id"], row["frames"]
            x = inf.array(dev_infer.STAGE / f"{sid}_input.wav", frames).T.copy()
            a0 = inf.array(dev_infer.STAGE / f"{sid}_A0.wav", frames).T.copy()
            s = torch.from_numpy(align_teacher_to_input(x, a0, max_lag=512).copy())[None].cuda()
            y, _ = model.forward_track(torch.from_numpy(x)[None].cuda(), s)
            if ctf:
                rms_s = torch.sqrt(s.float().square().mean() + 1e-12)
                rms_y = torch.sqrt(y.float().square().mean() + 1e-12)
                if rms_s > 1e-6 and rms_y > 1e-6:
                    y = y * (rms_s / rms_y).to(y.dtype)
            signal = y[0].T.cpu().numpy()
            if signal.shape != (frames, 2) or not np.isfinite(signal).all() or not np.any(signal):
                raise ValueError(f"Invalid Dev render for {sid}")
            info = inf.write_audio(audio_file, signal)
            archive.write(audio_file, sid + ".flac")
            records.append(dict(sample_id=sid, source_id=row["source_id"], **info))
            if index % 40 == 0:
                print(f"{arm}: {index}/280 renders", flush=True)
    audio_file.unlink()
    dev_infer.save(work / f"{arm}_dev.json", {
        "arm": arm, "dev_manifest_sha256": inf.sha(ROOT / DEV),
        "checkpoint_sha256": inf.sha(checkpoint), "selected_epoch": ckpt["epoch"],
        "radar_sha256": RADAR_SHA if arm != "base_ctf" else None,
        "rms_match": True, "parameters": sum(p.numel() for p in model.parameters()),
        "rows": records,
    })


def score():
    import shutil
    from scripts.v36 import dev_infer, inference as inf, score_worker, scorer_assets

    work = Path("/kaggle/working")
    renders = Path("/kaggle/temp/b6-renders")
    renders.mkdir()
    manifests = list(Path("/kaggle/input").rglob("v36_scorers.json"))
    if len(manifests) != 1:
        raise ValueError(f"Expected one mounted scorer manifest, found {len(manifests)}")
    weights = manifests[0].parent
    for name, (_, digest, _) in scorer_assets.LOCK.items():
        if inf.sha(weights / name) != digest:
            raise ValueError(f"Unexpected scorer weights for {name}")
    rows = stage_dev()
    for arm in ARMS:
        (receipt,) = Path("/kaggle/input").rglob(f"{arm}_dev.json")
        info = json.loads(receipt.read_text())
        if info["dev_manifest_sha256"] != inf.sha(ROOT / DEV) or info["radar_sha256"] != RADAR_SHA:
            raise ValueError(f"Invalid B6 render provenance for {arm}")
        for source in (receipt, receipt.with_suffix(".zip")):
            (renders / source.name).symlink_to(source)
    for arm, (variant, digest) in REFERENCES.items():
        url = (
            "https://raw.githubusercontent.com/aajayagh/sonicmaster-hybrid-extension/"
            f"{PILOT_REVISION}/artifacts/10_extension/v5/{variant}/out/{variant}/best.pt"
        )
        checkpoint = inf.fetch(url, renders / f"{arm}.pt", digest)
        render(arm, checkpoint, renders, rows)
    score_worker.configure("spectral")
    score_worker.configure("perceptual")
    name = "evaluation/evaluate_control_multiple_degs_mass.py"
    inf.fetch(
        f"https://raw.githubusercontent.com/AMAAI-Lab/SonicMaster/{inf.TEACHER}/{name}",
        ROOT / "SonicMaster" / name,
        "c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456",
    )
    cache = Path("/kaggle/temp/b6-scoring")
    subprocess.run([
        sys.executable, "-m", "scripts.extension.v5_plan_dev_score",
        "--arms", "input", "A0", "base_ctf", "v3", *ARMS,
        "--audio", str(dev_infer.STAGE), "--teacher", str(dev_infer.STAGE),
        "--renders", str(renders), "--weights", str(weights), "--cache", str(cache),
    ], check=True)
    # Preserve the inputs and vectors needed to reproduce the paired intervals.
    measured = cache / "measured"
    shutil.make_archive(str(work / "b6_measured"), "zip", measured)
    subprocess.run([
        sys.executable, "-m", "scripts.extension.v5_plan_dev_stats",
        "--arms", *ARMS, "--measures", str(measured), "--out", str(work / "b6"),
    ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("package")
    build.add_argument("arm", choices=ARMS)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--owner", default="maitvng")
    build.add_argument("--attempt", type=int, default=1)
    scoring = sub.add_parser("package-score")
    scoring.add_argument("--out", type=Path, required=True)
    scoring.add_argument("--owner", default="maitvng")
    scoring.add_argument("--attempt", type=int, default=1)
    scoring.add_argument("--uniform-run", type=int, default=1)
    scoring.add_argument("--ctf-run", type=int, default=1)
    worker = sub.add_parser("run")
    worker.add_argument("arm", choices=ARMS)
    worker.add_argument("--trainer", type=Path, required=True)
    sub.add_parser("score")
    args = parser.parse_args()
    if args.command == "package":
        package(args.arm, args.out, args.owner, args.attempt)
    elif args.command == "run":
        run(args.arm, args.trainer)
    elif args.command == "package-score":
        package_score(args.out, args.owner, args.attempt, args.uniform_run, args.ctf_run)
    else:
        score()
