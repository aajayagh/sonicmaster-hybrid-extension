"""Frozen A0 and V5 inference paths shared by parity, W4, Medley and validation."""

import hashlib
import io
import json
import os
import sys
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

BASE = "1a47f1cfa5d5e113781c5c61265fb0a4aa5dd374"
TEACHER = "ab32b2d456e461b6bbc188d666caf2eabefa2f31"
REVISIONS = {
    "sonicmaster": "93c7fa73c4dd446c9e656af34524b5f6a416afda",
    "vae": "f21265c1e2710b3bd2386596943f0007f55f802e",
    "text": "0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a",
}
V3 = "af4e8e2f180ecedf156d8e89d3d08fb388012a0c1dd0d5078cae77a7d2c45bde"
RADAR = "eb02cc4890c6b8b8e1b479f80e4b08b54597014563e1f9ef172bf25ce4bc0702"
PQ_SHA = "a4931a7a01c3e6733352e9d85371835f03bf9135f8b31e1583c23538811d4a32"
PQ_URL = "https://huggingface.co/facebook/audiobox-aesthetics/resolve/9b1dd8e5df9af7216e836a98974fe3b82c56ded6/checkpoint.pt"
BLIND = "Restore and master this music track"
TEMP = Path("/kaggle/temp/sc203_v36_assets")
SR = 44100


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url, path, digest, size=None):
    if path.is_file() and sha(path) == digest:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".partial")
    with requests.Session() as http, part.open("wb") as f:
        if size is None:
            response = http.get(url, timeout=(15, 90))
            response.raise_for_status()
            f.write(response.content)
        else:
            for start in range(0, size, 8 << 20):
                end = min(size, start + (8 << 20)) - 1
                for attempt in range(3):
                    try:
                        r = http.get(
                            url,
                            params={"range": f"{start}-{end}"},
                            headers={"Range": f"bytes={start}-{end}"},
                            timeout=(20, 100),
                        )
                        r.raise_for_status()
                        if (
                            r.status_code != 206
                            or r.headers.get("Content-Range")
                            != f"bytes {start}-{end}/{size}"
                        ):
                            raise ValueError("Unexpected file range")
                        content = r.content
                        if len(content) != end - start + 1:
                            raise ValueError("Incomplete file range")
                        break
                    except (ValueError, requests.RequestException):
                        if attempt == 2:
                            raise
                f.write(content)
    if sha(part) != digest:
        raise ValueError("Hash mismatch for " + path.name)
    os.replace(part, path)
    return path


def load_teacher(device="cuda"):
    import torch
    import yaml
    from diffusers import AutoencoderOobleck
    from safetensors.torch import load_file

    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("A0 requires Kaggle GPU")
    (lock,) = Path("/kaggle/input").rglob("SC203_ASSETS.json")
    if sha(lock) != "db7ec26647a678a0d1b7a757bedc81500765514fd0548ba39f740b8208bc22e1":
        raise ValueError("Unexpected frozen asset manifest")
    assets = json.loads(lock.read_text())
    if {k: v["revision"] for k, v in assets["models"].items()} != REVISIONS:
        raise ValueError("Unexpected model revisions")
    for entry in assets["files"]:
        target = TEMP / entry["role"] / entry["path"]
        original = lock.parent / entry["file"]
        if sha(original) != entry["sha256"]:
            raise ValueError("Changed mounted asset " + entry["file"])
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.symlink_to(original)
    repo = TEMP / "teacher-code"
    source = "https://raw.githubusercontent.com/AMAAI-Lab/SonicMaster/" + TEACHER + "/"
    for name, digest in {
        "model.py": "b0c16cb6bf9c32f9106ca9385041ef2994e52e1cc1f571b89a84844af91aebde",
        "utils.py": "b3472274f579492ccae71fe8e706d7725525f69b84c33086beb4a67e7e6595cb",
        "configs/tangoflux_config.yaml": "1517de3d342d23fe0e10b801d6bf7b823e7f49ecd48583b44eee9080b85f0200",
    }.items():
        fetch(source + name, repo / name, digest)
    sys.path.insert(0, str(repo))
    from model import TangoFlux

    config = yaml.safe_load((repo / "configs/tangoflux_config.yaml").read_text())
    model = TangoFlux(config["model"], text_encoder_dir=str(TEMP / "text"))
    weights = load_file(str(TEMP / "sonicmaster/model.safetensors"))
    missing, unexpected = model.load_state_dict(weights, strict=False)
    if set(missing) - {"text_encoder.encoder.embed_tokens.weight"} or unexpected:
        raise ValueError("Teacher state mismatch")
    if (
        model.text_encoder.shared.weight.data_ptr()
        != model.text_encoder.encoder.embed_tokens.weight.data_ptr()
    ):
        raise ValueError("Teacher text embedding no longer tied")
    del weights
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    vae = AutoencoderOobleck.from_pretrained(
        str(TEMP / "vae/vae"), local_files_only=True
    )
    return model.to(device).eval(), vae.to(device).eval()


def array(path, frames=-1):
    data, rate = sf.read(path, frames=frames, dtype="float32", always_2d=True)
    if (
        rate != SR
        or data.shape[1] not in (1, 2)
        or (frames >= 0 and len(data) != frames)
    ):
        raise ValueError("Invalid rate, channel count or frame count: " + str(path))
    if not np.isfinite(data).all() or not np.any(data):
        raise ValueError("Invalid or silent audio: " + str(path))
    return np.repeat(data, 2, axis=1) if data.shape[1] == 1 else data


def write_audio(path, y):
    if not np.isfinite(y).all() or not np.any(y):
        raise ValueError("Refusing to export invalid or silent audio")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = io.BytesIO()
    sf.write(tmp, np.clip(y, -1, 1), SR, format="WAV", subtype="PCM_16")
    if path.suffix == ".wav":
        path.write_bytes(tmp.getvalue())
    else:
        tmp.seek(0)
        pcm, _ = sf.read(tmp, dtype="int16", always_2d=True)
        sf.write(path, pcm, SR, subtype="PCM_16")
    return {"sha256": sha(path), "frames": len(y)}


def a0(teacher, x, prompt):
    import torch

    model, vae = teacher
    tensor = torch.tensor(
        x.T, dtype=torch.float32, device=model.transformer.device
    ).unsqueeze(0)
    with torch.inference_mode():
        z = vae.encode(tensor).latent_dist.mode()
        output = model.inference_flow(
            z.transpose(1, 2),
            prompt,
            audiocond_latents=None,
            num_inference_steps=10,
            timesteps=None,
            guidance_scale=1.0,
            duration=30,
            seed=0,
            disable_progress=True,
            num_samples_per_prompt=1,
            callback_on_step_end=None,
            solver="Euler",
        )
        return (
            vae.decode(output.transpose(2, 1))
            .sample.cpu()
            .clamp(-1, 1)
            .squeeze(0)
            .numpy()
            .T
        )


def load_v3(gamma_one=False, device="cuda"):
    import torch
    from scripts.extension.v5_core import V5BlindRouteNet

    root = (
        "https://raw.githubusercontent.com/aajayagh/sonicmaster-hybrid-extension/"
        + BASE
        + "/artifacts/10_extension/v5/"
    )
    path = fetch(
        root + "v5_blind_route_v3/out/v5_blind_route_v3/best.pt", TEMP / "v3.pt", V3
    )
    fetch(
        root + "v5_stage1_u/out/v5_stage1_u/standalone_u.pt", TEMP / "radar.pt", RADAR
    )
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    cfg = ckpt["inference_config"]
    if (
        cfg.get("hop", 512),
        cfg.get("gate_bias_init", -3.5),
        cfg.get("chunk_sec", 8),
        cfg["u_deadzone_lo"],
        cfg["u_deadzone_hi"],
        cfg.get("use_iter_gamma", False),
    ) != (512, -3.5, 8, 0.25, 0.57, False):
        raise ValueError("Unexpected frozen v3 configuration")
    if gamma_one:
        from scripts.v36.gamma_one import GammaOneV5

        cls = GammaOneV5
    else:
        cls = V5BlindRouteNet
    model = cls(
        hop=512,
        gate_bias_init=-3.5,
        u_deadzone_lo=0.25,
        u_deadzone_hi=0.57,
        gamma_init_hi=cfg["gamma_init_hi"],
    )
    model.load_state_dict(ckpt["model"], strict=True)
    return model.to(device).eval()


def hybrid(model, x, s, check_chunk=False):
    import torch
    from scripts.extension.v4_alignment import align_teacher_to_input
    from scripts.extension.v4_models import compute_track_norm

    aligned = align_teacher_to_input(x.T.copy(), s.T.copy(), max_lag=512)
    xt, st = (
        torch.from_numpy(a.copy()).unsqueeze(0).to(next(model.parameters()).device)
        for a in (x.T, aligned)
    )
    with torch.inference_mode():
        diff = None
        if check_chunk:
            xc, sc = xt[..., : 8 * SR], st[..., : 8 * SR]
            xi, si, scale, stats = compute_track_norm(xc, sc)
            ref = model.forward_normalized(xi, si, stats)[0] * scale
            rs, rr = (torch.sqrt(a.float().square().mean() + 1e-12) for a in (sc, ref))
            if rs > 1e-6 and rr > 1e-6:
                ref = ref * (rs / rr).to(ref.dtype)
            observed = model.forward_track(xc, sc, chunk_sec=8.0, overlap_ratio=0.5)[0]
            diff = float((ref - observed).abs().max())
        y, diag = model.forward_track(xt, st, chunk_sec=8.0, overlap_ratio=0.5)
    return (
        y.squeeze(0).cpu().numpy().T,
        {k: float(diag[k]) for k in ("u_loc_mean", "u_eff_mean")},
        diff,
    )


def pq_predictor():
    from audiobox_aesthetics.infer import initialize_predictor

    markers = list(Path("/kaggle/input").rglob("v36_scorers.json"))
    if markers:
        (marker,) = markers
        path = marker.parent / "audiobox_checkpoint.pt"
    else:
        path = fetch(PQ_URL, TEMP / "audiobox_checkpoint.pt", PQ_SHA, 415520834)
    digest = sha(path)
    if digest != PQ_SHA:
        raise ValueError("Unexpected PQ checkpoint")
    return initialize_predictor(str(path)), digest
