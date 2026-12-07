"""Validate the downloaded GPU evidence before unlocking W4 or val generation."""

import argparse
import json
import math

from kaggle_control import ROOT, check_workspace
from job_result import inspect


def record(ref, cpu=False):
    check_workspace()
    area = ROOT / "artifacts/v36/parity"
    lock = json.loads((area / "selection.json").read_text())["clips"]
    status = inspect(ref, ["parity/infer_receipt.json"])
    receipt = ROOT / ".git/v36-jobs" / ref / "outputs/parity/infer_receipt.json"
    if not receipt.exists():
        raise RuntimeError("The kernel has not produced a parity receipt")
    d = json.loads(receipt.read_text())
    rows = d["rows"]
    label = ref.rsplit("-", 1)[-1]
    evidence = area / (
        ("medley_cpu_attempt_" if cpu else "gpu_attempt_") + label + ".json"
    )
    if evidence.exists() and evidence.read_bytes() != receipt.read_bytes():
        raise ValueError("A prior attempt uses this label")
    evidence.write_bytes(receipt.read_bytes())
    if (
        d["mode"] != "parity"
        or len(rows) != 10
        or [r["sample_id"] for r in rows] != [r["sample_id"] for r in lock]
    ):
        raise ValueError("Incomplete or incorrect parity cohort")
    cfg = d["config"]
    if cfg.get("backend", "cuda") != ("cpu" if cpu else "cuda"):
        raise ValueError("Unexpected parity backend")
    assets = json.loads((area / "a0_assets.json").read_text())
    protocol = json.loads((area.parent / "blind_prompt/protocol.json").read_text())
    if (
        cfg["teacher_commit"] != assets["teacher_commit"]
        or cfg["revisions"] != assets["revisions"]
        or cfg["weight_sha256"] != assets["teacher_weights_sha256"]
        or cfg["v3_sha256"] != protocol["v3_sha256"]
        or cfg["radar_sha256"] != protocol["radar_sha256"]
    ):
        raise ValueError("Inference weights differ from the registered models")
    if any(not r["byte_equal"] for r in rows):
        pq = json.loads((area / "archived_a0_pq.json").read_text())
        if d["pq_checkpoint_sha256"] != pq["weight_sha256"]:
            raise ValueError("Unexpected parity PQ checkpoint")
    if (
        cfg["seed"],
        cfg["solver"],
        cfg["steps"],
        cfg["precision"],
        cfg["guidance"],
        cfg["duration_s"],
    ) != (0, "Euler", 10, "fp32", 1.0, 30):
        raise ValueError("Teacher configuration differs from registration")
    checks = []
    for measured, expected in zip(rows, lock, strict=True):
        sid = measured["sample_id"]
        if (
            measured["source_id"] != expected["source_id"]
            or measured["frames"] != expected["frames"]
            or measured["new_frames"] != measured["arms"]["A0_regenerated"]["frames"]
        ):
            raise ValueError("Changed frame support or source in " + sid)
        exact = measured["arms"]["A0_regenerated"]["sha256"] == expected["sha256"]["A0"]
        if exact != measured["byte_equal"] or exact and measured["pcm_max_abs"] != 0:
            raise ValueError("Inconsistent waveform evidence " + sid)
        if not exact:
            if not math.isclose(
                measured["pq_historical"], expected["pq_A0"], abs_tol=1e-10
            ):
                raise ValueError("Changed parity PQ reference")
            error = measured["pq_regenerated"] - expected["pq_A0"]
            if not math.isclose(error, measured["delta_pq"], abs_tol=1e-9):
                raise ValueError("Incorrect paired PQ delta")
        valid = (exact or abs(error) <= 0.01) and measured["arms"]["v3_gt"][
            "chunk_parity_max_abs"
        ] < 1e-4
        checks.append(valid)
    if status != "COMPLETE" or not d.get("passed") or not all(checks):
        raise ValueError(
            "Engineering parity failed. Read the preserved per-clip values."
        )
    dest = area / ("medley_cpu_result.json" if cpu else "result.json")
    if dest.exists() and dest.read_bytes() != receipt.read_bytes():
        raise ValueError("A completed parity receipt exists")
    dest.write_bytes(receipt.read_bytes())
    print(
        "Passed",
        len(rows),
        "clips, byte-equal",
        sum(r["byte_equal"] for r in rows),
        "max chunk difference",
        max(r["arms"]["v3_gt"]["chunk_parity_max_abs"] for r in rows),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ref", default="maitvng/sc203-v36-parity-r1", nargs="?")
    p.add_argument(
        "--cpu",
        action="store_true",
        help="Record evidence for the matching CPU inference backend",
    )
    args = p.parse_args()
    record(args.ref, args.cpu)
