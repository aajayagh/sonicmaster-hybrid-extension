"""Run the canonical Stage-2 trainer for a registered B4/B5 head, then render locked Dev."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts.extension.v5_b3_predictive import SPLIT, pilot_root, validate
from scripts.extension.v5_plan_dev_render import render

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm")
    parser.add_argument("trainer", type=Path)
    args = parser.parse_args()
    data = pilot_root()
    manifest = data / "pilot_meta.json"
    validate(json.loads(manifest.read_text()), json.loads(SPLIT.read_text())["pilot"])
    subprocess.run(
        [sys.executable, str(args.trainer)],
        env={**os.environ, "SC203_PILOT_DIR": str(data)},
        check=True,
    )
    work = Path("/kaggle/working")
    render(work / "out" / args.arm / "best.pt", args.arm, work)
