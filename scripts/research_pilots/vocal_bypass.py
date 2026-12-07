"""Restore the separated accompaniment for the 1283374 volume diagnostic."""
import argparse
import gc
import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf
import torch
import yaml
from accelerate import init_empty_weights
from diffusers import AutoencoderOobleck
from safetensors.torch import load_file
from transformers import T5Config, T5EncoderModel

sys.path.insert(0, str(Path("SonicMaster").resolve()))
from model import TangoFlux

OUT = Path("outputs/stem_bypass_1283374")
ASSETS = Path("tmp/stem_models")
SOURCE = Path("outputs/audio_visual_review_10_20261110")
ID = "1283374_deg2"
STEMS = OUT/"stems"/"htdemucs_ft"/(ID+"_input")
HOP = 2048


def vae_stage(data, decode=False):
    """Tile on latent frame boundaries with 32 frames of context on either side."""
    vae = AutoencoderOobleck.from_pretrained("tmp/decoder_assets", local_files_only=True).eval()
    frames = data.shape[-1] if decode else data.shape[-1] // HOP
    parts = []
    for lo in range(0, frames, 64):
        hi = min(frames, lo+64)
        left, right = max(0, lo-32), min(frames, hi+32)
        if decode:
            wave = vae.decode(data[...,left:right]).sample
            parts.append(wave[..., (lo-left)*HOP:(hi-left)*HOP].clone())
        else:
            end = data.shape[-1] if right == frames else right*HOP
            latent = vae.encode(data[...,left*HOP:end]).latent_dist.mode()
            parts.append(latent[...,lo-left:hi-left].clone())
    return torch.cat(parts, dim=-1)


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", default=ID)
    sid = parser.parse_args().sample
    out = Path("outputs") / ("stem_bypass_" + sid.split("_")[0])
    stems = out/"stems"/"htdemucs_ft"/(sid+"_input")
    torch.set_num_threads(4)
    audio, sr = sf.read(stems/"no_vocals.wav",dtype="float32",always_2d=True)
    assert sr == 44100 and audio.shape == (30*sr,2)
    latent = vae_stage(torch.from_numpy(audio.T.copy())[None]).transpose(1,2)
    print("encoded",latent.shape,flush=True)
    text_dir = ASSETS/"text"
    config = yaml.safe_load(Path("SonicMaster/configs/tangoflux_config.yaml").read_text())
    # The project checkpoint already contains the full text encoder.
    with init_empty_weights(), patch.object(T5EncoderModel,"from_pretrained",
            side_effect=lambda *a,**k:T5EncoderModel(T5Config.from_pretrained(text_dir))):
        model = TangoFlux(config["model"],text_encoder_dir=str(text_dir))
    state = load_file(str(ASSETS/"sonicmaster.safetensors"))
    state["text_encoder.encoder.embed_tokens.weight"] = state["text_encoder.shared.weight"]
    model.load_state_dict(state,strict=True,assign=True)
    model.eval()
    assert all(p.device.type == "cpu" for p in model.parameters())
    with Path("data/metadata/SonicMasterdataset.jsonl").open(encoding="utf8") as stream:
        prompt = next(r["prompt"] for r in map(json.loads,stream) if r["id"] == sid)
    restored = model.inference_flow(latent, prompt, num_inference_steps=10, guidance_scale=1.,
                                    duration=30,seed=0,solver="Euler")
    del state, model
    gc.collect()
    wave = vae_stage(restored.transpose(1,2),decode=True)[0].T.numpy()
    assert np.isfinite(wave).all()
    sf.write(out/"restored_backing.wav",np.clip(wave,-1,1),sr,subtype="FLOAT")
    print("finished",wave.shape,prompt,flush=True)


if __name__ == "__main__":
    main()
