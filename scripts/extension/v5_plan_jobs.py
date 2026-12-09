"""Build reproducible, private Kaggle packages for the pilot controls."""

import argparse
from pathlib import Path

from scripts.v36.package_job import build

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


def package(phase, owner, root, attempt):
    slug = f"sc203-v5-plan-{phase}-r{attempt}"
    files = [*CORE, *INFERENCE, DEV, SPLITS]
    datasets = [PILOT, f"{owner}/sc203-v36-dev280-inputs"]
    if phase == "b3":
        entry, args = B3, ["--eval-dev"]
        files.append(RENDER)
    else:
        entry, args = RADARS, [phase, "--screen-dev"]
        files.extend([B3, RENDER, "scripts/extension/v5_pilot_val_mismatch_audit.py"])
        datasets.append(f"{owner}/sc203-v36-dev280-a0")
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
    cli.add_argument("phase", choices=("b3", "b4", "b5"))
    cli.add_argument("--owner", default="maitvng")
    cli.add_argument("--package-root", required=True, type=Path)
    cli.add_argument("--attempt", type=int, default=1)
    opts = cli.parse_args()
    package(opts.phase, opts.owner, opts.package_root, opts.attempt)
