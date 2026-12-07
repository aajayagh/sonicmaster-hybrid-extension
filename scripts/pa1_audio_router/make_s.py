"""Generate a fixed-prompt SonicMaster cache on 30-second benchmark excerpts."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/research_pilots"))
from decoder_mixed_latent_pilot import load_flow, torch
from diffusers import AutoencoderOobleck

PROMPT = "Make it sound better!"


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve() or args.output.exists():
        parser.error("Output must be a new path.")
    wave, rate = sf.read(args.input, dtype="float32", always_2d=True)
    frames = len(wave)
    if rate != 44100 or not 0 < frames <= rate * 30 or wave.shape[1] not in (1, 2):
        parser.error("Expected a mono or stereo 44.1 kHz clip of up to 30 seconds.")
    if wave.shape[1] == 1:
        wave = np.repeat(wave, 2, axis=1)
    wave = np.pad(wave, ((0, rate * 30 - frames), (0, 0)))
    torch.set_num_threads(4)
    start = perf_counter()
    flow = load_flow()
    vae = AutoencoderOobleck.from_pretrained(str(ROOT / "tmp/decoder_assets"), local_files_only=True).eval()
    setup = perf_counter() - start
    start = perf_counter()
    latent = vae.encode(torch.from_numpy(wave.T.copy())[None]).latent_dist.mode()
    restored = flow.inference_flow(latent.transpose(1, 2), PROMPT, num_inference_steps=10,
                                   guidance_scale=1.0, duration=30, seed=0, solver="Euler",
                                   disable_progress=True)
    output = vae.decode(restored.transpose(1, 2)).sample[0].T.numpy()[:frames]
    assert np.isfinite(output).all() and output.shape[1] == 2
    sf.write(args.output, np.clip(output, -1, 1), rate, subtype="PCM_16")
    record = {"prompt": PROMPT, "device": "CPU", "setup_seconds": setup,
              "inference_write_seconds": perf_counter() - start, "input_frames": frames,
              "padded_frames": len(wave), "output_frames": len(output),
              "input_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
              "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
              "steps": 10, "solver": "Euler", "seed": 0, "guidance": 1.0}
    args.output.with_suffix(".json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
