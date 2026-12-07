"""Compare one frozen A0 CPU forward with its archived Dev waveform and PQ."""

import importlib.metadata
import json
from pathlib import Path

import numpy as np
from scripts.v36 import inference as inf
from scripts.v36.dev_infer import STAGE, extract, save, setup
from scripts.v36.parity_score_check import selection


def run():
    setup()
    import torch
    from audiobox_aesthetics.infer import initialize_predictor

    torch.set_num_threads(3)
    rows, clips = selection()
    row = rows[0]
    sid = row["sample_id"]
    ids = {r["sample_id"] for r in rows}
    for kind in ("dev", "a0"):
        extract(kind, [row], ids)
    original = STAGE / (sid + "_A0.wav")
    input_path = STAGE / (sid + "_input.wav")
    x = inf.array(input_path)
    teacher = inf.load_teacher(device="cpu")
    if any(next(m.parameters()).dtype != torch.float32 for m in teacher):
        raise ValueError("Expected fp32 teacher and VAE")
    audio = inf.a0(teacher, x, row["prompt"])
    del teacher
    out = Path("/kaggle/working/a0_cpu_check")
    out.mkdir(exist_ok=False)
    regenerated = out / (sid + "_A0.wav")
    meta = inf.write_audio(regenerated, audio)
    fresh, archived = inf.array(regenerated), inf.array(original)
    if fresh.shape != archived.shape or len(fresh) != row["frames"]:
        raise ValueError("A0 CPU and archived frame support differ")
    (assets,) = Path("/kaggle/input").rglob("v36_scorers.json")
    checkpoint = assets.parent / "audiobox_checkpoint.pt"
    if inf.sha(checkpoint) != inf.PQ_SHA:
        raise ValueError("Unexpected Audiobox checkpoint")
    with torch.inference_mode():
        predictor = initialize_predictor(str(checkpoint))
        pq_fresh, pq_archived = (
            float(p["PQ"])
            for p in predictor.forward(
                [
                    {"path": torch.from_numpy(a.T.copy()), "sample_rate": inf.SR}
                    for a in (fresh, archived)
                ]
            )
        )
    history = clips[0]["pq_A0"]
    result = {
        "backend": "cpu",
        "sample_id": sid,
        "source_id": row["source_id"],
        "prompt": row["prompt"],
        "forward_calls": 1,
        "input_frames": len(x),
        "output_frames": meta["frames"],
        "regenerated_sha256": meta["sha256"],
        "archived_sha256": row["sha256"]["A0"],
        "byte_equal": meta["sha256"] == row["sha256"]["A0"],
        "pcm_max_abs": float(np.max(np.abs(fresh - archived))),
        "pq_regenerated": pq_fresh,
        "pq_archived_rescored": pq_archived,
        "pq_history": history,
        "delta_pq_vs_history": pq_fresh - history,
        "within_pq_tolerance": abs(pq_fresh - history) <= 0.01,
        "pq_checkpoint_sha256": inf.PQ_SHA,
        "teacher_commit": inf.TEACHER,
        "revisions": inf.REVISIONS,
        "precision": "fp32",
        "solver": "Euler",
        "steps": 10,
        "seed": 0,
        "guidance": 1.0,
        "duration_s": 30,
        "packages": {
            k: importlib.metadata.version(k)
            for k in ("torch", "diffusers", "transformers", "audiobox-aesthetics")
        },
    }
    save(out / "comparison.json", result)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    run()
