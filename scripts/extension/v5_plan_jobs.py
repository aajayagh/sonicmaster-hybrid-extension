"""Build reproducible, private Kaggle packages for the pilot controls."""

import argparse
import subprocess
import sys
from pathlib import Path

from scripts.v36.package_job import ROOT, build

PILOT = "aajayagh/sonicmaster-v4-pilot-5s"
DEV = "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
SPLITS = "artifacts/10_extension/v4/pilot_splits.json"
B3 = "scripts/extension/v5_b3_predictive.py"
RENDER = "scripts/extension/v5_plan_dev_render.py"
RADARS = "scripts/extension/v5_radar_controls.py"
CORE = [
    "scripts/extension/" + n + ".py"
    for n in (
        "branch_r",
        "v4_alignment",
        "v4_models",
        "v4_losses",
        "v4_8_phase_utility",
        "v5_core",
        "v5_global_radar",
    )
]
INFERENCE = ["scripts/v36/inference.py", "scripts/v36/dev_infer.py"]


def package(phase, owner, root, attempt, *, target=None, head=None):
    fit = phase in ("b4-fit", "b5-fit")
    slug_part = phase + "-" + target.replace("_", "-") if fit and target else phase
    slug = f"sc203-v5-plan-{slug_part}-r{attempt}"
    files = [*CORE, *INFERENCE, DEV, SPLITS]
    datasets = [PILOT, "maitvng/sc203-v36-dev280-inputs"]
    if phase == "b3":
        entry, args = B3, ["--eval-dev"]
        files.append(RENDER)
    elif fit:
        valid = (
            {"global"}
            if phase == "b5-fit"
            else {
                "hard",
                "raw_soft",
                "spectral_relative",
                "predictor_teacher",
                "action_pair",
            }
        )
        if target not in valid or not head or not head.is_file():
            raise ValueError(
                "Stage 2 requires the selected trained radar and its checkpoint"
            )
        arm = phase.replace("-", "_") + "_" + target
        generator = ROOT / "scripts/extension/v5_kaggle_train_blind_route.py"
        command = [
            sys.executable,
            str(generator),
            "--dry-run",
            "--k-slug",
            slug,
            "--out-name",
            arm,
            "--u-ckpt",
            str(head),
            "--epochs",
            "20",
            "--stage2-epoch",
            "6",
            "--batch-size",
            "12",
            "--lr",
            "5e-4",
            "--gamma-init-hi",
            "1.2657",
            "--gamma-lr-mult",
            "5.0",
            "--lambda-ms",
            "0.75",
            "--lambda-g",
            "0.002",
            "--gate-bias-init",
            "-3.5",
            "--u-deadzone-lo",
            "0.25",
            "--u-deadzone-hi",
            "0.57",
            "--local-comp-eta",
            "0.8",
            "--seed",
            "20261201",
        ]
        if phase == "b5-fit":
            command.append("--global-radar")
        subprocess.run(command, check=True)
        generated = (
            f"artifacts/10_extension/v5/kaggle_kernel_{arm}/train_v5_blind_route.py"
        )
        entry = "scripts/extension/v5_plan_fit.py"
        args = [arm, generated]
        files.extend([B3, RENDER, generated])
        datasets.append("maitvng/sc203-v36-dev280-a0")
    else:
        entry, args = RADARS, [phase, "--screen-dev"]
        files.extend([B3, RENDER, "scripts/extension/v5_pilot_val_mismatch_audit.py"])
        datasets.append("maitvng/sc203-v36-dev280-a0")
    build(
        owner,
        slug,
        slug,
        entry,
        files,
        args,
        datasets=datasets,
        gpu=True,
        package_root=root,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase", choices=("b3", "b4", "b5", "b4-fit", "b5-fit"))
    cli.add_argument("--owner", default="maitvng")
    cli.add_argument("--package-root", required=True, type=Path)
    cli.add_argument("--attempt", type=int, default=1)
    cli.add_argument("--target")
    cli.add_argument("--head", type=Path)
    opts = cli.parse_args()
    package(
        opts.phase,
        opts.owner,
        opts.package_root,
        opts.attempt,
        target=opts.target,
        head=opts.head,
    )
