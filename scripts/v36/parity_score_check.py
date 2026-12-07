"""Calibrate the PQ parity check using only the ten hash-verified archived A0 WAVs."""

import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.v36 import inference as inf
from scripts.v36.dev_infer import MANIFEST, ROOT, STAGE, extract, save


def run():
    os.environ["USE_TF"] = "0"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "--disable-pip-version-check",
            "audiobox-aesthetics==0.0.4",
        ],
        check=True,
    )
    import torch
    from audiobox_aesthetics.infer import initialize_predictor

    rows = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])[:10]
    spec = json.loads((ROOT / "artifacts/v36/parity/selection.json").read_text())
    if [r["sample_id"] for r in rows] != [r["sample_id"] for r in spec["clips"]]:
        raise ValueError("Parity IDs changed")
    extract("a0", rows, {r["sample_id"] for r in rows})
    (lock,) = Path("/kaggle/input").rglob("v36_scorers.json")
    path = lock.parent / "audiobox_checkpoint.pt"
    if inf.sha(path) != inf.PQ_SHA:
        raise ValueError("PQ checkpoint changed")
    torch.set_num_threads(3)
    predictor = initialize_predictor(str(path))
    out = []
    with torch.inference_mode():
        for i in range(0, len(rows), 3):
            batch = rows[i : i + 3]
            samples = [
                torch.from_numpy(
                    inf.array(
                        STAGE / (r["sample_id"] + "_A0.wav"), r["frames"]
                    ).T.copy()
                )
                for r in batch
            ]
            pred = predictor.forward(
                [{"path": a, "sample_rate": 44100} for a in samples]
            )
            for j, (r, v) in enumerate(zip(batch, pred, strict=True)):
                pq = float(v["PQ"])
                old = spec["clips"][i + j]["pq_A0"]
                out.append(
                    {
                        "sample_id": r["sample_id"],
                        "frames": r["frames"],
                        "pq": pq,
                        "historical_pq": old,
                        "delta": pq - old,
                    }
                )
    save(
        Path("/kaggle/working/archived_a0_pq.json"),
        {
            "rows": out,
            "weight_sha256": inf.sha(path),
            "max_abs_delta": max(abs(r["delta"]) for r in out),
            "torch": str(torch.__version__),
            "device": str(predictor.device),
        },
    )


if __name__ == "__main__":
    run()
