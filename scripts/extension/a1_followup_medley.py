"""Run a controlled cross-dataset pilot on the official MedleyDB sample."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
import tarfile
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf
import torch
from scipy.signal import fftconvolve, resample_poly

from scripts.extension.a1_followup_dev import OUT, RATE, dsp, eq, load, save_audio
from scripts.extension.v4_8_a1_infer_dev_gpu import (
    HybridV4Net, LocalPhaseUtilityHead, align_teacher_to_input, build_band_map_4,
    checkpoint_inference_config, forward_track_a1_deadzone,
)

ROOT = Path(__file__).resolve().parents[2]
MEDLEY = OUT / "medley"
ARCHIVE = MEDLEY / "MedleyDB_Sample.tar.gz"
LOCKED_MD5 = "dbb5b4ff5122233915d04cab4486ead1"
FRAMES = 30 * RATE
CASES = (
    ("bright", ["bright"], "Brighten this song by restoring the high frequencies."),
    ("clip", ["clip"], "Repair clipping and reduce distortion in this music."),
    ("mix", ["mix"], "Reduce the excessive room reverb and echo."),
    ("bright_mix", ["bright", "mix"], "Reduce excessive room reverb and restore high frequencies."),
)


def make_reverb(samples):
    """Stereo early reflections plus exponentially decaying diffuse tail."""
    rng = np.random.default_rng(4122)
    time_axis = np.arange(RATE, dtype=np.float64) / RATE
    tail = rng.standard_normal((RATE, 2)) * np.exp(-time_axis[:, None] * np.log(1000) / 0.60)
    tail[:int(0.025*RATE)] = 0
    tail *= (0.36 / np.linalg.norm(tail, axis=0))[None, :]
    tail[0] = 1
    tail[int(.040*RATE), 0] += .30
    tail[int(.056*RATE), 1] += .30
    return fftconvolve(samples, tail, axes=0)[:len(samples)].astype("float32")


def prepare():
    with ARCHIVE.open("rb") as stream:
        assert hashlib.file_digest(stream, "md5").hexdigest() == LOCKED_MD5
    for arm in ("clean", "input", "dsp", "A0", "A1", "latents"):
        (MEDLEY / arm).mkdir(parents=True, exist_ok=True)
    rows = []
    with tarfile.open(ARCHIVE) as archive:
        mixes = sorted((m for m in archive.getmembers() if m.isfile() and m.name.endswith("_MIX.wav")
                        and not Path(m.name).name.startswith("._")),
                       key=lambda m: m.name)
        for member in mixes:
            source = Path(member.name).name.removesuffix("_MIX.wav")
            with archive.extractfile(member) as stream:
                payload = io.BytesIO(stream.read())
            with sf.SoundFile(payload) as wav:
                need = round(FRAMES * wav.samplerate / RATE)
                if wav.frames < need:
                    continue
                source_start = (wav.frames - need) // 2
                wav.seek(source_start)
                x = wav.read(need, dtype="float32", always_2d=True)
                source_rate = wav.samplerate
            if x.shape[1] == 1:
                x = np.repeat(x, 2, axis=1)
            assert x.shape[1] == 2
            if source_rate != RATE:
                gcd = math.gcd(source_rate, RATE)
                x = resample_poly(x, RATE//gcd, source_rate//gcd, axis=0)
            x = x[:FRAMES]
            assert len(x) == FRAMES
            x *= 0.85 / max(float(np.max(np.abs(x))), 1e-8)
            save_audio(MEDLEY / "clean" / f"{source}.wav", x)
            for key, tags, prompt in CASES:
                y = x.copy()
                if "mix" in tags:
                    y = make_reverb(y)
                if "bright" in tags:
                    y = eq(y, "high", 6000, -10)
                if "clip" in tags:
                    y = np.clip(y * 3.0, -0.85, 0.85)
                if np.max(np.abs(y)) > 0.99:
                    y *= 0.99 / float(np.max(np.abs(y)))
                sid = f"{source}_{key}"
                save_audio(MEDLEY / "input" / f"{sid}.wav", y)
                z, applied = dsp(load(MEDLEY / "input" / f"{sid}.wav", FRAMES), tags)
                save_audio(MEDLEY / "dsp" / f"{sid}.wav", z)
                rows.append({"sample_id": sid, "source_id": source, "case": key, "degradations": tags,
                             "prompt": prompt, "frames": FRAMES, "source_start": source_start,
                             "source_rate": source_rate, "source_member": member.name, "dsp_applied": applied})
    if not rows:
        raise RuntimeError("No eligible MedleyDB mix")
    (MEDLEY / "manifest.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"Prepared {len(rows)} variants from {len({r['source_id'] for r in rows})} MedleyDB songs", flush=True)


def model_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def load_flow(prompts, device):
    import yaml
    from accelerate import init_empty_weights
    from safetensors.torch import load_file
    from transformers import T5Config, T5EncoderModel

    sys.path.insert(0, str(ROOT / "SonicMaster"))
    from model import TangoFlux

    text = ROOT / "tmp/stem_models/text"
    config = yaml.safe_load((ROOT / "SonicMaster/configs/tangoflux_config.yaml").read_text())
    with init_empty_weights(), patch.object(T5EncoderModel, "from_pretrained",
                                            side_effect=lambda *args, **kwargs: T5EncoderModel(T5Config.from_pretrained(text))):
        model = TangoFlux(config["model"], text_encoder_dir=str(text))
    state = load_file(str(ROOT / "tmp/stem_models/sonicmaster.safetensors"))
    state["text_encoder.encoder.embed_tokens.weight"] = state["text_encoder.shared.weight"]
    model.load_state_dict(state, strict=True, assign=True)
    del state
    model.eval().requires_grad_(False)
    encoded = {p: tuple(t.contiguous().to(device) for t in model.encode_text([p])) for p in sorted(set(prompts))}
    # All prompts have been encoded in fp32. Keep the flow in fp32 on the GPU.
    del model.text_encoder
    model.encode_text = lambda p: encoded[p[0]]
    return model.to(device)


def load_vae(device):
    from diffusers import AutoencoderOobleck
    return AutoencoderOobleck.from_pretrained(str(ROOT / "tmp/decoder_assets"), local_files_only=True).eval().to(device)


@torch.no_grad()
def infer(rows):
    device = model_device()
    t0 = time.monotonic()
    vae = load_vae(device)
    for row in rows:
        sid = row["sample_id"]
        path = MEDLEY / "latents" / f"{sid}_input.pt"
        if path.is_file():
            continue
        x = load(MEDLEY / "input" / f"{sid}.wav", row["frames"])
        latent = vae.encode(torch.from_numpy(x.T.copy())[None].to(device)).latent_dist.mode()
        torch.save(latent.cpu(), path)
        print(f"Encoded {sid} {time.monotonic()-t0:.1f}s", flush=True)
    del vae
    torch.cuda.empty_cache()

    flow = load_flow([r["prompt"] for r in rows], device)
    for row in rows:
        sid = row["sample_id"]
        path = MEDLEY / "latents" / f"{sid}_restored.pt"
        if path.is_file():
            continue
        latent = torch.load(MEDLEY / "latents" / f"{sid}_input.pt", weights_only=True).to(device)
        restored = flow.inference_flow(latent.transpose(1, 2), row["prompt"], num_inference_steps=10,
                                       guidance_scale=1.0, duration=30, seed=0, disable_progress=True, solver="Euler")
        torch.save(restored.transpose(1, 2).cpu(), path)
        print(f"SonicMaster flow {sid} {time.monotonic()-t0:.1f}s", flush=True)
    del flow
    torch.cuda.empty_cache()
    decode(rows)


def decode_tiled(vae, latent, tile=96, context=32):
    """Decode bounded windows and retain only the center, keeping clip edges intact."""
    samples_per_frame = math.prod(vae.config.downsampling_ratios)
    parts = []
    for start in range(0, latent.shape[-1], tile):
        stop = min(start + tile, latent.shape[-1])
        left = max(0, start - context)
        right = min(latent.shape[-1], stop + context)
        part = vae.decode(latent[..., left:right]).sample
        parts.append(part[..., (start-left)*samples_per_frame:(stop-left)*samples_per_frame].cpu())
    return torch.cat(parts, dim=-1)


@torch.no_grad()
def decode(rows):
    device = model_device()
    vae = load_vae(device)
    for i, row in enumerate(rows):
        sid = row["sample_id"]
        latent = torch.load(MEDLEY / "latents" / f"{sid}_restored.pt", weights_only=True).to(device)
        if i == 0:
            probe = latent[..., :128]
            tiled = decode_tiled(vae, probe, tile=64)
            one = vae.decode(probe).sample.cpu()
            error = (tiled-one).abs().max().item()
            (MEDLEY / "decoder_parity.json").write_text(json.dumps({"max_abs": error, "latent_frames": 128}), encoding="utf-8")
            print(f"VAE tiled/full sample parity max abs: {error:.8g}", flush=True)
            if error > 2e-4:
                raise RuntimeError("Tiled VAE parity exceeded tolerance")
        result = decode_tiled(vae, latent)[0].T.numpy()
        save_audio(MEDLEY / "A0" / f"{sid}.wav", np.clip(result, -1, 32767/32768))
        print(f"Decoded {sid}", flush=True)
    del vae
    torch.cuda.empty_cache()


@torch.no_grad()
def hybrid(rows):
    device = model_device()
    ckpt = torch.load(ROOT / "artifacts/10_extension/v4/kaggle_out_v4_7c/out/v4_7c/best.pt",
                      map_location="cpu", weights_only=False)
    config = checkpoint_inference_config(ckpt, "v4_7c")
    backbone = HybridV4Net("v4_7c", hop=config["hop"], gate_bias_init=config["gate_bias_init"]).to(device)
    backbone.load_state_dict(ckpt["model"])
    backbone.eval()
    head = LocalPhaseUtilityHead().to(device)
    head.load_state_dict(torch.load(ROOT / "artifacts/10_extension/v4/v4_8_step2_pilot/out/v4_8_step2/local_head.pt",
                                    map_location="cpu", weights_only=False)["state_dict"])
    head.eval()
    bands = build_band_map_4(n_freqs=1025, sr=RATE).to(device)
    for row in rows:
        sid = row["sample_id"]
        a0 = MEDLEY / "A0" / f"{sid}.wav"
        n = min(row["frames"], sf.info(a0).frames)
        x = load(MEDLEY / "input" / f"{sid}.wav", n).T.copy()
        s = align_teacher_to_input(x, load(a0, n).T.copy())
        y, _ = forward_track_a1_deadzone(backbone, head, bands, torch.from_numpy(x)[None].to(device),
                                         torch.from_numpy(s)[None].to(device), chunk_sec=config["chunk_sec"],
                                         overlap_ratio=0.5)
        save_audio(MEDLEY / "A1" / f"{sid}.wav", np.clip(y[0].T.cpu().numpy(), -1, 32767/32768))
        print(f"A1 {sid} {n} frames", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("prepare", "infer", "decode", "hybrid"))
    args = parser.parse_args()
    torch.set_num_threads(4)
    if args.task == "prepare":
        prepare()
    else:
        rows = json.loads((MEDLEY / "manifest.json").read_text(encoding="utf-8"))
        {"infer": infer, "decode": decode, "hybrid": hybrid}[args.task](rows)


if __name__ == "__main__":
    main()
