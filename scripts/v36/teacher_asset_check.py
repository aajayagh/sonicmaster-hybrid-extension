"""Verify A0 can load the pinned tensors and tokenizer on the live Kaggle image."""

import importlib.metadata
import json
from pathlib import Path

from scripts.v36 import inference as inf
from scripts.v36.dev_infer import setup


def run():
    setup()
    import torch

    torch.set_num_threads(3)
    model, vae = inf.load_teacher(device="cpu")
    if (
        next(model.parameters()).dtype != torch.float32
        or next(vae.parameters()).dtype != torch.float32
    ):
        raise ValueError("Expected float32 teacher and VAE")
    result = {
        "teacher_commit": inf.TEACHER,
        "revisions": inf.REVISIONS,
        "model_parameters": sum(p.numel() for p in model.parameters()),
        "vae_parameters": sum(p.numel() for p in vae.parameters()),
        "backend": "cpu",
        "forward_calls": 0,
        "dtype": "float32",
        "teacher_weights_sha256": inf.sha(inf.TEMP / "sonicmaster/model.safetensors"),
        "vae_weights_sha256": inf.sha(
            inf.TEMP / "vae/vae/diffusion_pytorch_model.safetensors"
        ),
        "text_weights_sha256": inf.sha(inf.TEMP / "text/model.safetensors"),
        "packages": {
            key: importlib.metadata.version(key)
            for key in ("torch", "diffusers", "transformers", "safetensors")
        },
    }
    Path("/kaggle/working/a0_assets.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    run()
