"""Offline Kaggle T4 worker for Step 0.3 latent cache shards (identical schema to step0_3_cache.py)."""
from __future__ import annotations

import gc
import hashlib
import io
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import yaml

SR = 44100
IN_FRAMES = 1323000
PINNED_SM_SHA256 = "d6af20753f79824321b62a797780ff04ff277590804793f56bd83a2f3b7a5ed4"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def decode_audio_bytes_stereo(raw: bytes, label: str, expected_frames: int = IN_FRAMES) -> tuple[torch.Tensor, str]:
    h = sha256_bytes(raw)
    wav, sr = sf.read(io.BytesIO(raw), always_2d=True, dtype="float32")
    assert sr == SR, f"Unexpected sample rate {sr} in {label}"
    if wav.shape[1] == 1:
        wav = np.repeat(wav, 2, axis=1)
    assert wav.shape[0] >= expected_frames and wav.shape[1] == 2, (label, wav.shape)
    wav = wav[:expected_frames]
    assert np.isfinite(wav).all(), f"Non-finite audio in {label}"
    return torch.from_numpy(wav.T.copy()).unsqueeze(0), h


def delta_z_stats(z_x: torch.Tensor, z_s: torch.Tensor) -> dict[str, float]:
    zx = z_x.float()
    zs = z_s.float()
    dz = zs - zx
    l2 = float(dz.norm().item())
    zx_l2 = float(zx.norm().item())
    return {
        "l2": l2,
        "l1": float(dz.abs().sum().item()),
        "mean_abs": float(dz.abs().mean().item()),
        "max_abs": float(dz.abs().max().item()),
        "z_x_l2": zx_l2,
        "z_s_l2": float(zs.norm().item()),
        "rel_l2": float(l2 / max(zx_l2, 1e-8)),
    }


def _load_offline_models(work_dir: Path, pinned: dict, device: torch.device):
    from diffusers import AutoencoderOobleck
    from safetensors.torch import load_file

    sm_repo = work_dir / "SonicMaster"
    assert (sm_repo / "model.py").is_file(), f"Missing SonicMaster/model.py in {sm_repo}"
    if str(sm_repo) not in sys.path:
        sys.path.insert(0, str(sm_repo))
    from model import TangoFlux

    manifests = list(Path("/kaggle/input").rglob("SC203_ASSETS.json"))
    assert len(manifests) == 1, f"Expected SC203_ASSETS.json under /kaggle/input, found {manifests}"
    assets_root = manifests[0].parent
    assets_meta = json.loads(manifests[0].read_text(encoding="utf-8"))
    assert assets_meta["models"]["sonicmaster"]["revision"] == pinned["sonicmaster_weights_revision"]
    assert assets_meta["models"]["text"]["revision"] == pinned["text_encoder_revision"]
    assert assets_meta["models"]["vae"]["revision"] == pinned["vae_revision"]

    staged = Path("/kaggle/temp/frozen_assets")
    text_dir = staged / "text"
    vae_dir = staged / "vae"
    text_dir.mkdir(parents=True, exist_ok=True)
    vae_dir.mkdir(parents=True, exist_ok=True)
    weights_src = None
    for entry in assets_meta["files"]:
        src = assets_root / entry["file"]
        assert src.is_file(), f"Missing asset file: {src}"
        if entry["role"] == "text":
            dst = text_dir / entry["path"]
            if not dst.exists():
                dst.symlink_to(src)
        elif entry["role"] == "vae" and entry["path"].startswith("vae/"):
            dst = vae_dir / Path(entry["path"]).name
            if not dst.exists():
                dst.symlink_to(src)
        elif entry["role"] == "sonicmaster" and entry["path"] == "model.safetensors":
            weights_src = src
    assert weights_src is not None

    cfg = yaml.safe_load((sm_repo / "configs/tangoflux_config.yaml").read_text(encoding="utf-8"))
    model = TangoFlux(cfg["model"], text_encoder_dir=str(text_dir))
    local_weights = staged / "model.safetensors"
    print("[load] copying model.safetensors to /kaggle/temp...", flush=True)
    if not local_weights.exists():
        shutil.copyfile(weights_src, local_weights)
    w_sha = sha256_file(local_weights)
    assert w_sha == PINNED_SM_SHA256, f"Weights SHA-256 mismatch: {w_sha}"
    state = load_file(str(local_weights))
    res = model.load_state_dict(state, strict=False)
    assert set(res.missing_keys) <= {"text_encoder.encoder.embed_tokens.weight"} and not res.unexpected_keys
    assert model.text_encoder.shared.weight.data_ptr() == model.text_encoder.encoder.embed_tokens.weight.data_ptr()
    del state
    local_weights.unlink(missing_ok=True)
    gc.collect()

    model = model.to(device).eval().requires_grad_(False)
    vae = AutoencoderOobleck.from_pretrained(str(vae_dir), local_files_only=True).to(device).eval().requires_grad_(False)
    print(f"[load] Ready on GPU={torch.cuda.get_device_name(0)}", flush=True)
    return model, vae


def run_batch(work_dir: Path, out_dir: Path) -> None:
    t0 = time.monotonic()
    assert torch.cuda.is_available(), "CUDA GPU is required for Step 0.3 Kaggle worker"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((work_dir / "batch_manifest.json").read_text(encoding="utf-8"))
    pinned = manifest["pinned_assets"]
    inf_cfg = pinned["inference_config"]
    device = torch.device("cuda")

    model, vae = _load_offline_models(work_dir, pinned, device)
    audio_dir = work_dir / "audio"

    for sp in manifest["shards"]:
        sid = sp["shard_id"]
        t_shard = time.monotonic()
        torch.cuda.reset_peak_memory_stats(device)
        print(f"\n[{sid}] split={sp['split']} sources={sp['n_sources']} clips={sp['n_clips']}", flush=True)

        clean_latents: dict[str, torch.Tensor] = {}
        degraded_latents: dict[str, torch.Tensor] = {}
        flow_latents: dict[str, torch.Tensor] = {}
        clean_hashes: dict[str, str] = {}
        clip_records: list[dict] = []

        for src_id in sp["source_ids"]:
            raw_c = (audio_dir / f"clean_{src_id}.flac").read_bytes()
            c_wav, c_sha = decode_audio_bytes_stereo(raw_c, f"clean:{src_id}", IN_FRAMES)
            del raw_c
            c_gpu = c_wav.to(device)
            with torch.no_grad():
                z_c = vae.encode(c_gpu).latent_dist.mode()
                assert z_c.shape == (1, 64, 645) and torch.isfinite(z_c).all()
                clean_latents[src_id] = z_c.squeeze(0).half().cpu()
                clean_hashes[src_id] = c_sha
            del c_wav, c_gpu, z_c

        for idx_c, clip in enumerate(sp["clips"]):
            sample_id = clip["sample_id"]
            src_id = clip["source_id"]
            raw_x = (audio_dir / f"input_{sample_id}.flac").read_bytes()
            x_wav, x_sha = decode_audio_bytes_stereo(raw_x, f"input:{sample_id}", IN_FRAMES)
            del raw_x
            x_gpu = x_wav.to(device)
            with torch.no_grad():
                z_x = vae.encode(x_gpu).latent_dist.mode()
                z_s = model.inference_flow(
                    z_x.transpose(1, 2),
                    clip["prompt"],
                    audiocond_latents=None,
                    num_inference_steps=int(inf_cfg["num_inference_steps"]),
                    guidance_scale=float(inf_cfg["guidance_scale"]),
                    duration=int(inf_cfg["duration"]),
                    seed=int(inf_cfg["seed"]),
                    disable_progress=True,
                    solver=str(inf_cfg["solver"]),
                ).transpose(2, 1)
                assert z_x.shape == (1, 64, 645) and z_s.shape == (1, 64, 645)
                assert torch.isfinite(z_x).all() and torch.isfinite(z_s).all()
                degraded_latents[sample_id] = z_x.squeeze(0).half().cpu()
                flow_latents[sample_id] = z_s.squeeze(0).half().cpu()
                dz = delta_z_stats(z_x, z_s)

            clip_records.append(
                {
                    "sample_id": sample_id,
                    "source_id": src_id,
                    "variant": clip["variant"],
                    "n_degradations": clip["n_degradations"],
                    "degradation_groups": clip["degradation_groups"],
                    "degradation_types": clip["degradation_types"],
                    "prompt_sha256": clip["prompt_sha256"],
                    "audio_sha256_x": x_sha,
                    "audio_sha256_clean": clean_hashes[src_id],
                    "cache_key": [
                        src_id,
                        sample_id,
                        x_sha,
                        clip["prompt_sha256"],
                        pinned["sonicmaster_weights_revision"],
                        "Euler10_cfg1_dur30_seed0_mode",
                        "float16",
                    ],
                    "input_frames": IN_FRAMES,
                    "latent_shape": [64, 645],
                    "dtype": "float16",
                    "status": "ok",
                    "delta_z_stats": dz,
                }
            )
            del x_wav, x_gpu, z_x, z_s
            if (idx_c + 1) % 20 == 0 or idx_c + 1 == sp["n_clips"]:
                print(f"  [{sid}] {idx_c + 1}/{sp['n_clips']} ({time.monotonic() - t_shard:.1f}s)", flush=True)

        payload = {
            "schema": "path_a_latent_shard_v1",
            "shard_id": sid,
            "split": sp["split"],
            "model_revision": pinned["sonicmaster_weights_revision"],
            "vae_revision": pinned["vae_revision"],
            "text_encoder_revision": pinned["text_encoder_revision"],
            "inference_config": inf_cfg,
            "dtype": "float16",
            "clean_latents": clean_latents,
            "degraded_latents": degraded_latents,
            "flow_latents": flow_latents,
        }
        t_wr0 = time.monotonic()
        dst_pt = out_dir / f"{sid}.pt"
        part_pt = out_dir / f"{sid}.pt.part"
        torch.save(payload, part_pt)
        part_pt.replace(dst_pt)
        write_sec = max(time.monotonic() - t_wr0, 1e-4)
        pt_sha = sha256_file(dst_pt)
        pt_bytes = dst_pt.stat().st_size

        elapsed = time.monotonic() - t_shard
        meta = {
            "shard_id": sid,
            "split": sp["split"],
            "n_sources": sp["n_sources"],
            "n_ok": len(clip_records),
            "n_failed": 0,
            "shard_pt_sha256": pt_sha,
            "shard_bytes": pt_bytes,
            "write_sec": round(write_sec, 3),
            "write_mb_per_sec": round((pt_bytes / (1024**2)) / write_sec, 2),
            "elapsed_sec": round(elapsed, 2),
            "sec_per_clip": round(elapsed / len(clip_records), 4),
            "peak_vram_mib": round(torch.cuda.max_memory_allocated(device) / (1024**2), 1),
            "clips": clip_records,
        }
        save_json(out_dir / f"{sid}_meta.json", meta)
        print(f"[saved {sid}] {pt_bytes / (1024**2):.1f} MiB in {elapsed:.1f}s", flush=True)

    print(f"BATCH COMPLETE in {time.monotonic() - t0:.1f}s", flush=True)
