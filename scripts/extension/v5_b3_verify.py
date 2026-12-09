"""Audit the submitted input-only B3 pilot before reporting its five-arm Dev panel."""

import argparse
import json
import math
from pathlib import Path

import torch

from scripts.extension.v4_models import HybridV4Net
from scripts.extension.v5_b3_predictive import CONFIG, CROP, SEED, SPLIT, validate
from scripts.extension.v5_lock_confirm import ROOT, sha256
from scripts.extension.v5_plan_dev_score import DEV, atomic_json, registered_rows

REGISTRATION = ROOT / "artifacts/10_extension/v5/plan_followup/b3/run.json"


def selection(val, eq, ms):
    return (
        val["l_stft"]
        + 0.5 * val["l_kl"]
        + 0.5 * val["l_mod"]
        + eq * val["l_eq"]
        + ms * val.get("l_ms", 0.0)
    )


def verify(directory, pilot_manifest):
    registration = json.loads(REGISTRATION.read_text())
    receipt = json.loads((directory / "readback.json").read_text())
    if (receipt["ref"], receipt["version"], receipt["source_sha256"]) != (
        registration["ref"],
        registration["version"],
        registration["sha256"],
    ):
        raise ValueError("B3 package identity differs")
    files = {}
    for name, info in receipt["files"].items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()):
            raise ValueError("Unexpected output path")
        if (
            path.name in files
            or path.stat().st_size != info["bytes"]
            or sha256(path) != info["sha256"]
        ):
            raise ValueError(f"Invalid or duplicate B3 output: {name}")
        files[path.name] = path
    history = json.loads(files["history.json"].read_text())
    bundle = torch.load(files["best.pt"], map_location="cpu", weights_only=True)
    render = json.loads(files["b3_dev.json"].read_text())
    split = json.loads(SPLIT.read_text())["pilot"]
    validate(json.loads(pilot_manifest.read_text()), split)
    dev = registered_rows()
    if {r["source_id"] for r in dev} != set(split["test_sources"]):
        raise ValueError("Rendered Dev sources and pilot split disagree")
    fields = ("sample_id", "source_id", "frames")
    roster = [tuple(r[k] for k in fields) for r in dev]
    if [tuple(r[k] for k in fields) for r in render["rows"]] != roster:
        raise ValueError("B3 rendered IDs, order or durations differ")
    if not (
        sha256(pilot_manifest)
        == history["pilot_meta_sha256"]
        == registration["pilot_meta_sha256"]
        and sha256(DEV)
        == registration["dev_manifest_sha256"]
        == render["dev_manifest_sha256"]
        and sha256(SPLIT) == history["split_sha256"]
    ):
        raise ValueError("Input manifests differ from registration")
    for key, expected in dict(
        seed=SEED,
        epochs=20,
        train_clips=2800,
        val_clips=560,
        train_sources=400,
        val_sources=80,
        batch_size=12,
        crop_frames=CROP,
        stage2_epoch=6,
        train_batches=233,
        validation_batches=47,
    ).items():
        if history[key] != expected:
            raise ValueError("Training budget differs: " + key)
    rows = history["history"]
    if [r["epoch"] for r in rows] != list(range(1, 21)):
        raise ValueError("Incomplete epoch history")
    updates = []
    for row in rows:
        if row["stage"] != (1 if row["epoch"] < 6 else 2) or not (
            math.isfinite(row["seconds"])
            and row["seconds"] > 0
            and all(math.isfinite(v) for k in ("train", "val") for v in row[k].values())
            and math.isclose(
                selection(row["val"], 0.25, 0.25), row["selection"], abs_tol=1e-9
            )
        ):
            raise ValueError(f"Invalid training record at epoch {row['epoch']}")
        actual = history["train_batches"] - row["train"]["skipped_amp_updates"]
        if not 0 < actual <= history["train_batches"]:
            raise ValueError("Invalid optimizer update count")
        updates.append(actual)
    eligible = [r for r in rows if r["stage"] == 2]
    best = min(eligible, key=lambda r: r["selection"])
    v3_best = min(eligible, key=lambda r: selection(r["val"], 0.40, 0.75))
    net = HybridV4Net(**CONFIG)
    net.load_state_dict(bundle["model"], strict=True)
    n = sum(p.numel() for p in net.parameters())
    if not (
        bundle["config"] == CONFIG
        and not net.has_teacher
        and bundle["seed"] == SEED
        and n
        == history["parameters"]
        == bundle["parameters"]
        == render["parameters"]
        == 1936192
        and all(torch.isfinite(p).all() for p in net.parameters())
        and render["arm"] == "b3"
        and render["checkpoint_sha256"] == sha256(files["best.pt"])
        and best["epoch"] == bundle["epoch"] == render["selected_epoch"]
        and math.isclose(best["selection"], bundle["selection"], abs_tol=1e-9)
    ):
        raise ValueError("Training history, selected model and Dev render disagree")
    return dict(
        ref=receipt["ref"],
        version=receipt["version"],
        source_sha256=receipt["source_sha256"],
        hashes={
            k: sha256(files[k])
            for k in ("history.json", "best.pt", "b3_dev.json", "b3_dev.zip")
        },
        split_sha256=history["split_sha256"],
        pilot_meta_sha256=history["pilot_meta_sha256"],
        dev_manifest_sha256=render["dev_manifest_sha256"],
        parameters=n,
        device=history["device"],
        train_clips=2800,
        val_clips=560,
        dev_clips=len(dev),
        sources=dict(train=400, val=80, dev=40, confirm=280, overlaps=0),
        epoch=best["epoch"],
        pilot_val_score=best["selection"],
        epoch_using_v3_weights_on_same_history=v3_best["epoch"],
        v3_weighted_score_at_that_epoch=selection(v3_best["val"], 0.40, 0.75),
        successful_amp_updates=updates,
        training_and_validation_wall_seconds=sum(r["seconds"] for r in rows),
        rendering_seconds_including_io=render["elapsed_seconds"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readback", type=Path, required=True)
    parser.add_argument("--pilot-manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    atomic_json(args.out, verify(args.readback, args.pilot_manifest))
