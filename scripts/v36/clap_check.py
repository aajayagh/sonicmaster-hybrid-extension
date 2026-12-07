"""Exercise the exact CLAP loader and the fixed 10 s crop on one registered Dev WAV."""

import hashlib
import importlib.metadata
import json
from pathlib import Path

import numpy as np
from scripts.v36.dev_infer import MANIFEST, STAGE, extract, save
from scripts.v36.score_worker import configure, link_scoring_weights


def main():
    configure("perceptual")
    import torch
    from scripts.extension.v4_clap import clap_window, matched_embeddings
    from scripts.extension.v4_rescore_perceptual import load_clap

    batch = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])[:10]
    row = batch[0]
    extract("dev", [row], {r["sample_id"] for r in batch})
    weights = link_scoring_weights()
    torch.set_num_threads(3)
    model = load_clap(torch, "cpu")
    with torch.inference_mode():
        data = matched_embeddings(
            model, [STAGE / (row["sample_id"] + "_input.wav")], [row["frames"]]
        )
    if (
        data.shape != (1, 512)
        or not np.isfinite(data).all()
        or np.linalg.norm(data) == 0
    ):
        raise ValueError("CLAP preflight failed")
    save(
        Path("/kaggle/working/clap_check.json"),
        {
            "sample_id": row["sample_id"],
            "frames": row["frames"],
            "crop": clap_window(row["frames"]),
            "weights": weights,
            "embedding_shape": list(data.shape),
            "embedding_sha256": hashlib.sha256(data.tobytes()).hexdigest(),
            "backend": "cpu",
            "package": importlib.metadata.version("laion-clap"),
        },
    )


if __name__ == "__main__":
    main()
