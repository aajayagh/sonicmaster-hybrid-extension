"""Generate fixed-prompt SonicMaster audio for the staged X-band Dev inputs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--cuda", action="store_true")
parser.add_argument("--vae-cuda", action="store_true", help="Alternate FP32 flow and VAE on the GPU.")
parser.add_argument("--directory", type=Path, default=ROOT / "artifacts/xband_generic")
args = parser.parse_args()
if args.cuda:
    sys.path.insert(0, str(ROOT / "tools/extension-env/Lib/site-packages"))
    import torch
    import torchvision
    import torchaudio
    sys.path.pop(0)

sys.path.insert(0, str(ROOT / "scripts/pa1_audio_router"))
from make_s import AutoencoderOobleck, PROMPT, load_flow, torch

OUT = args.directory.resolve()


@torch.inference_mode()
def main():
    torch.set_num_threads(4)
    device = "cuda" if args.cuda else "cpu"
    start = perf_counter()
    flow = load_flow()
    vae = AutoencoderOobleck.from_pretrained(str(ROOT / "tmp/decoder_assets"), local_files_only=True).eval()
    states, mask = flow.encode_text([PROMPT])
    states, mask = states.to(device), mask.to(device)
    flow.encode_text = lambda _prompt: (states, mask)
    modules = (flow.transformer, flow.fc_text, flow.fc_text_audio, flow.duration_emebdder)
    if not args.vae_cuda:
        for module in modules:
            module.to(device)
    print(f"Setup {device}: {perf_counter()-start:.1f}s", flush=True)
    for source in sorted(OUT.glob("*_path_x.wav")):
        sid = source.name.removesuffix("_path_x.wav")
        target = OUT / f"{sid}_{device}_s.wav"
        receipt = target.with_suffix(".json")
        if receipt.is_file() and target.is_file():
            continue
        start = perf_counter()
        wave, rate = sf.read(source, dtype="float32", always_2d=True)
        assert rate == 44100 and wave.shape == (30 * rate, 2), (source, wave.shape)
        vae_device = device if args.vae_cuda else "cpu"
        audio = torch.from_numpy(wave.T.copy())[None]
        vae.to(vae_device)
        z = vae.encode(audio.to(vae_device)).latent_dist.mode()
        if args.vae_cuda:
            vae.to("cpu")
            torch.cuda.empty_cache()
            for module in modules:
                module.to(device)
        restore = flow.inference_flow(z.transpose(1, 2), PROMPT, num_inference_steps=10,
                                      guidance_scale=1.0, duration=30, seed=0, solver="Euler",
                                      disable_progress=True)
        if args.vae_cuda:
            for module in modules:
                module.to("cpu")
            torch.cuda.empty_cache()
            vae.to(vae_device)
        output = vae.decode(restore.to(vae_device).transpose(1, 2)).sample[0].T.cpu().numpy()
        assert output.shape == (1320960, 2) and np.isfinite(output).all()
        temporary = target.with_suffix(".part")
        sf.write(temporary, np.clip(output, -1, 1), rate, format="WAV", subtype="PCM_16")
        temporary.replace(target)
        record = {"id": sid, "prompt": PROMPT, "flow_device": device, "vae_device": vae_device,
                  "precision": "fp32", "seconds": perf_counter()-start,
                  "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                  "output_sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
        receipt.write_text(json.dumps(record, indent=2), encoding="utf8")
        print(record, flush=True)


if __name__ == "__main__":
    main()






