"""Train V5 on the registered 420/80 split and lock the C3b validation decision."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib
from collections import Counter

from scripts.extension.v5_b6_jobs import MODELS, PILOT_REVISION, SCORER_SOURCE

ROOT = Path(__file__).resolve().parents[2]
ENTRY = "scripts/extension/v5_c3_jobs.py"
SPLIT = "artifacts/10_extension/v5/clean_retrain/clean_splits.json"
VAL = "artifacts/v36/val"
CROPS = "maitvng/sc203-v5-c3-clean-5s"
A0 = "maitvng/sc203-v36-val-a0-gt"
CROP_SHA = "f8eed7fae9d79554a1b1a8c624749d347b6e33d292d73e399e418db184a1f607"
SPLIT_SHA = "3eb2470cd817cd0c0a2e2dbad953f6fe744a356ff510bdc9700525d26b954669"
A0_SHA = "19cd3eeea62e10835ca0520e6e88c4e9186d513c1a8f53dba637f0dfb40728ff"
VAL_SHA = "ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b"
TRAINERS = {
    "radar": ("v5_kaggle_train_stage1_u.py", "v5_stage1_u", "train_stage1_u.py"),
    "base": ("v5_kaggle_train_ctf.py", "v5_base_ctf", "train_v5_base_ctf.py"),
    "fixed": ("v5_kaggle_train_blind_route.py", "c4_gamma1_fixed", "train_v5_blind_route.py"),
    "learned": ("v5_kaggle_train_blind_route.py", "c4_v3_learned", "train_v5_blind_route.py"),
}


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def frozen(path):
    result = subprocess.run(["git", "show", f"{PILOT_REVISION}:{path}"], cwd=ROOT, capture_output=True)
    if result.returncode == 0:
        return result.stdout
    local = ROOT / path
    if local.is_file():
        return local.read_bytes()
    raise FileNotFoundError(f"Provide the registered C3 input at {local}")


def slug(arm, attempt):
    return f"sc203-v5-c3-{arm}-r{attempt}"


def package(arm, output, owner, attempt, radar_attempt, references_attempt, baseline_attempt):
    train = arm in TRAINERS
    sources = [CROPS] if train else ([] if arm == "references" else [A0])
    kernels = []
    payload = {SPLIT: frozen(SPLIT).decode("utf-8")}
    local = [ENTRY, "scripts/extension/v5_b6_jobs.py"]
    args = ["run", arm]
    if train:
        script, variant, generated = TRAINERS[arm]
        cli = ["--dry-run", "--ds-slug", CROPS, "--seed", "20261201"]
        if arm in ("fixed", "learned"):
            kernels.append(f"{owner}/{slug('radar', radar_attempt)}")
            cli += [
                "--out-name", variant, "--mounted-clean-radar", "--stage2-epoch", "6",
                "--lambda-ms", "0.75", "--lambda-g", "0.002", "--local-comp-eta", "0.8",
            ]
            cli += ["--fixed-gamma-one"] if arm == "fixed" else ["--gamma-init-hi", "1.2657", "--gamma-lr-mult", "5.0"]
        subprocess.run([sys.executable, str(ROOT / "scripts/extension" / script), *cli], cwd=ROOT, check=True)
        trainer = f"artifacts/10_extension/v5/kaggle_kernel_{variant}/{generated}"
        local.append(trainer)
        args.append(trainer)
        payload[f"{VAL}/val_manifest.csv"] = frozen(f"{VAL}/val_manifest.csv").decode("utf-8")
    else:
        configure_evaluation_package(arm, owner, payload, local, kernels, radar_attempt, references_attempt, baseline_attempt)
    for name in local:
        payload[name] = (ROOT / name).read_text(encoding="utf-8")
    encoded = base64.b64encode(zlib.compress(json.dumps(payload).encode(), 9)).decode()
    code = f"""import base64, json, os, runpy, sys, zlib
from pathlib import Path
root = Path("/kaggle/temp/sc203_v5_c3")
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
        raise ValueError("C3 package exceeds the Kaggle script limit")
    job = slug(arm, attempt)
    dest = output / job
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "kernel.py").write_text(code, encoding="utf-8")
    (dest / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{owner}/{job}", "title": job, "code_file": "kernel.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": arm not in ("references", "baseline"), "enable_tpu": False,
        "enable_internet": not train, "dataset_sources": sources,
        "competition_sources": [], "kernel_sources": kernels,
    }, indent=2), encoding="utf-8")
    print(dest, flush=True)


def configure_evaluation_package(arm, owner, payload, local, kernels, radar_attempt, refs_attempt, baseline_attempt):
    local.append("scripts/extension/v5_c3_validation.py")
    validation = set(json.loads(payload[SPLIT])["val_sources"])
    registered = {}
    for name, expected in (
        ("val_manifest.csv", VAL_SHA),
        ("gt_a0_manifest.csv", A0_SHA),
    ):
        raw = frozen(f"{VAL}/{name}")
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"Unexpected registry hash: {name}")
        selected = [row for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))) if row["source_id"] in validation]
        registered[name] = {"registry_sha256": expected, "rows": selected}
    payload[f"{VAL}/c3b_registered.json"] = json.dumps(registered)
    paths = ["scripts/v36/inference.py"]
    if arm == "references":
        locations = json.loads(frozen(f"{VAL}/locations.json"))
        locations["rows"] = {sid: address for sid, address in locations["rows"].items()
                             if sid.rsplit("_", 1)[0] in validation}
        payload[f"{VAL}/locations.json"] = json.dumps(locations)
        targets_raw = frozen("artifacts/10_extension/v5/clean_retrain/clean_targets.json")
        if hashlib.sha256(targets_raw).hexdigest() != "4838543df5bc5f1374c23443e1793895a582221b0caca95347b63a038f913c9a":
            raise ValueError("Unexpected clean reference registry")
        targets = json.loads(targets_raw)["sources"]
        payload[f"{VAL}/clean_targets_80.json"] = json.dumps({src: targets[src] for src in sorted(validation)})
        paths.extend(f"scripts/v36/{name}.py" for name in ("val_catalog", "val_manifest", "val_parquet_stage"))
    else:
        kernels.extend([f"{owner}/{slug('references', refs_attempt)}", SCORER_SOURCE])
        if arm == "score":
            kernels.extend(f"{owner}/{slug(name, 1)}" for name in ("base", "fixed", "learned"))
            kernels.append(f"{owner}/{slug('radar', radar_attempt)}")
            if baseline_attempt is not None:
                kernels.append(f"{owner}/{slug('baseline', baseline_attempt)}")
            local.extend(MODELS)
        paths.extend(
            f"scripts/extension/{name}.py"
            for name in ("a1_followup_score", "eval_dev", "v4_clap", "v4_rescore_dev", "v4_rescore_perceptual",
                         "v4_runtime", "v5_confirm_score", "v5_lock_confirm", "v5_plan_dev_score", "v5_plan_dev_stats")
        )
        paths.extend(f"scripts/v36/{name}.py" for name in
                     ("dev_infer", "score_worker", "scorer_assets", "summarize_scores"))
        paths.append("scripts/neural_codec_bypass/fallback_attributes.py")
    payload.update({p: frozen(p).decode("utf-8") for p in paths})


def clean_split():
    path = ROOT / SPLIT
    if sha(path) != SPLIT_SHA:
        raise ValueError("Unexpected C2 split hash")
    split = json.loads(path.read_text())
    train, val = map(set, (split["train_sources"], split["val_sources"]))
    if len(train) != 420 or len(val) != 80 or train & val:
        raise ValueError("Unexpected C2 split roster")
    return train, val


def crop_data():
    (manifest,) = Path("/kaggle/input").rglob("clean_meta.json")
    if sha(manifest) != CROP_SHA:
        raise ValueError("Unexpected C3 crop manifest")
    return manifest.parent, json.loads(manifest.read_text())


def run_train(arm, trainer):
    source, crops = crop_data()
    train, val = clean_split()
    if crops["split_sha256"] != SPLIT_SHA:
        raise ValueError("C3 crop split hash mismatch")
    root = Path("/kaggle/temp/c3-flat-crops")
    for name in ("clean", "clips"):
        (root / name).mkdir(parents=True)
    with (ROOT / VAL / "val_manifest.csv").open() as f:
        degradation = {r["sample_id"]: r["degradations_specifics"].replace(";", "|") for r in csv.DictReader(f)}
    pilot_meta = {}
    for name, roster in (("train_rows", train), ("val_rows", val)):
        rows = crops[name]
        expected = {(src, f"{src}_deg{i}") for src in roster for i in range(1, 8)}
        if Counter((r["source_id"], r["sample_id"]) for r in rows) != Counter(expected):
            raise ValueError("Unexpected crop roster: " + name)
        pilot_meta[name] = [
            {**row, "degradation_types": degradation[row["sample_id"]]} for row in rows
        ]
        for row in rows:
            sid, src = row["sample_id"], row["source_id"]
            shard = source / f"s{crops['sources'][src]['shard']}"
            file = shard / "clips" / (sid + ".npz")
            if sha(file) != row["sha256"]:
                raise ValueError(f"Unexpected crop hash for {sid}")
            (root / "clips" / file.name).symlink_to(file)
        for src in sorted(roster):
            info = crops["sources"][src]
            file = source / f"s{info['shard']}" / "clean" / (src + ".npy")
            if sha(file) != info["sha256"]:
                raise ValueError(f"Unexpected clean crop hash for {src}")
            (root / "clean" / file.name).symlink_to(file)
    (root / "pilot_meta.json").write_text(json.dumps(pilot_meta))
    env = {**os.environ, "SC203_PILOT_DIR": str(root)}
    if arm == "radar":
        env["SC203_CLEAN_RADAR"] = "1"
    subprocess.run([sys.executable, str(trainer)], env=env, check=True)
    _, variant, _ = TRAINERS[arm]
    output = Path("/kaggle/working/out") / variant
    checkpoint = output / ("standalone_u.pt" if arm == "radar" else "best.pt")
    (output / f"{arm}_training_receipt.json").write_text(json.dumps({
        "arm": arm, "split_sha256": SPLIT_SHA, "crop_manifest_sha256": CROP_SHA,
        "checkpoint_sha256": sha(checkpoint), "train_clips": 2940, "validation_clips": 560,
    }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    arms = [*TRAINERS, "references", "baseline", "score"]
    build = sub.add_parser("package")
    build.add_argument("arm", choices=arms)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--owner", default="maitvng")
    build.add_argument("--attempt", type=int, default=1)
    build.add_argument("--radar-attempt", type=int, default=1)
    build.add_argument("--references-attempt", type=int, default=1)
    build.add_argument("--baseline-attempt", type=int)
    run = sub.add_parser("run")
    run.add_argument("arm", choices=arms)
    run.add_argument("trainer", type=Path, nargs="?")
    options = parser.parse_args()
    if options.action == "package":
        package(options.arm, options.out, options.owner, options.attempt, options.radar_attempt,
                options.references_attempt, options.baseline_attempt)
    elif options.arm in TRAINERS:
        run_train(options.arm, options.trainer)
    else:
        from scripts.extension.v5_c3_validation import prepare, prepare_baseline, score

        {"references": prepare, "baseline": prepare_baseline, "score": score}[options.arm]()
