"""Step 0.3 Pilot Latent Cache & Dev 280 Baseline Audit (Colab/GPU resumable shard worker)."""
from __future__ import annotations

import gc
import hashlib
import io
import json
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import yaml

SR = 44100
IN_FRAMES = 1323000
DEC_FRAMES = 1320960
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


def _prefetch_shard_missing_flacs(
    sp: dict,
    drive_root: Path,
    pinned: dict,
    parquet_cache_dir: Path,
) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """Fetch any clean/input audio missing from Drive from pinned HF SonicMasterDataset parquets."""
    missing_clean: dict[str, dict] = {}
    for src_id, clean_rel in sp["clean_paths"].items():
        if not (drive_root / clean_rel).is_file():
            missing_clean[src_id] = sp["clean_parquet"][src_id]

    missing_input: dict[str, dict] = {}
    for clip in sp["clips"]:
        if not (drive_root / clip["path_x"]).is_file():
            missing_input[clip["sample_id"]] = clip

    if not missing_clean and not missing_input:
        return {}, {}

    from huggingface_hub import hf_hub_download
    import pyarrow.parquet as pq

    by_parquet: dict[str, dict[str, set[str]]] = defaultdict(lambda: {"clean": set(), "input": set()})
    for src_id, info in missing_clean.items():
        by_parquet[info["parquet"]]["clean"].add(src_id)
    for sample_id, clip in missing_input.items():
        by_parquet[clip["parquet_x"]]["input"].add(sample_id)

    clean_bytes: dict[str, bytes] = {}
    input_bytes: dict[str, bytes] = {}
    parquet_cache_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"  [{sp['shard_id']}] prefetching {len(missing_clean)} clean + {len(missing_input)} input "
        f"from {len(by_parquet)} HF parquets...",
        flush=True,
    )
    for pq_rel, targets in sorted(by_parquet.items()):
        pq_local = Path(
            hf_hub_download(
                repo_id=pinned["dataset_repo"],
                filename=pq_rel,
                repo_type="dataset",
                revision=pinned["dataset_revision"],
                local_dir=str(parquet_cache_dir),
            )
        )
        want_clean = targets["clean"]
        want_input = targets["input"]
        pf = pq.ParquetFile(str(pq_local))
        cols = ["id", "input_flac"] + (["gt_flac"] if want_clean else [])
        for batch in pf.iter_batches(batch_size=32, columns=cols):
            d = batch.to_pydict()
            for i, row_id in enumerate(d["id"]):
                if row_id in want_input and row_id not in input_bytes:
                    raw = d["input_flac"][i]
                    exp_sha = missing_input[row_id]["flac_sha256_x"]
                    assert sha256_bytes(raw) == exp_sha, f"FLAC SHA mismatch for input:{row_id}"
                    input_bytes[row_id] = raw
                src_prefix = row_id.split("_")[0]
                if want_clean and src_prefix in want_clean and src_prefix not in clean_bytes:
                    raw_c = d["gt_flac"][i]
                    if sha256_bytes(raw_c) == missing_clean[src_prefix]["flac_sha256"]:
                        clean_bytes[src_prefix] = raw_c
        pq_local.unlink(missing_ok=True)

    assert len(clean_bytes) == len(missing_clean), (len(clean_bytes), len(missing_clean))
    assert len(input_bytes) == len(missing_input), (len(input_bytes), len(missing_input))
    return clean_bytes, input_bytes


def eval_ssim_kl_np(ref_m: np.ndarray, est_m: np.ndarray) -> dict[str, float]:
    import librosa
    from skimage.metrics import structural_similarity as ssim

    n = min(len(ref_m), len(est_m))
    m1 = librosa.power_to_db(
        librosa.feature.melspectrogram(y=ref_m[:n], sr=SR, n_fft=2048, hop_length=512, n_mels=128), ref=np.max
    )
    m2 = librosa.power_to_db(
        librosa.feature.melspectrogram(y=est_m[:n], sr=SR, n_fft=2048, hop_length=512, n_mels=128), ref=np.max
    )
    s0, s1 = min(m1.shape[0], m2.shape[0]), min(m1.shape[1], m2.shape[1])
    m1, m2 = m1[:s0, :s1], m2[:s0, :s1]
    m1n = (m1 - m1.min()) / (m1.max() - m1.min() + 1e-8)
    m2n = (m2 - m2.min()) / (m2.max() - m2.min() + 1e-8)
    mel_ssim = float(ssim(m1n, m2n, data_range=1.0))
    p = np.mean(m1, axis=1)
    q = np.mean(m2, axis=1)
    p = p / (np.sum(p) + 1e-10)
    q = q / (np.sum(q) + 1e-10)
    kl1000 = 1000.0 * float(np.sum(p * np.log((p + 1e-10) / (q + 1e-10))))
    return {"mel_ssim": mel_ssim, "kl1000": kl1000}


def eval_ssim_kl(ref_bct: torch.Tensor, est_bct: torch.Tensor) -> dict[str, float]:
    return eval_ssim_kl_np(
        ref_bct[0].mean(dim=0).detach().cpu().numpy(),
        est_bct[0].mean(dim=0).detach().cpu().numpy(),
    )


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


def _load_models(
    sm_repo_dir: Path,
    vae_dir: Path,
    model_cache_dir: Path,
    pinned: dict,
    device: torch.device,
):
    from diffusers import AutoencoderOobleck
    from huggingface_hub import hf_hub_download, snapshot_download
    from safetensors.torch import load_file

    assert (sm_repo_dir / "model.py").is_file(), f"Missing SonicMaster/model.py in {sm_repo_dir}"
    assert (vae_dir / "config.json").is_file(), f"Missing cached VAE config.json in {vae_dir}"
    if str(sm_repo_dir) not in sys.path:
        sys.path.insert(0, str(sm_repo_dir))
    from model import TangoFlux

    model_cache_dir.mkdir(parents=True, exist_ok=True)
    sm_dir = model_cache_dir / "sonicmaster"
    text_dir = model_cache_dir / "text"
    sm_dir.mkdir(parents=True, exist_ok=True)
    text_dir.mkdir(parents=True, exist_ok=True)

    print("[models] Fetching pinned SonicMaster weights (public HF)...", flush=True)
    weights_file = Path(
        hf_hub_download(
            repo_id=pinned["sonicmaster_weights_repo"],
            filename=pinned["sonicmaster_weights_file"],
            revision=pinned["sonicmaster_weights_revision"],
            local_dir=str(sm_dir),
        )
    )
    w_sha = sha256_file(weights_file)
    assert w_sha == PINNED_SM_SHA256, f"SonicMaster SHA-256 mismatch: {w_sha}"

    print("[models] Fetching pinned google/flan-t5-large...", flush=True)
    snapshot_download(
        repo_id=pinned["text_encoder_repo"],
        revision=pinned["text_encoder_revision"],
        local_dir=str(text_dir),
        ignore_patterns=["*.msgpack", "*.h5", "*.ot", "*.onnx*"],
    )

    cfg = yaml.safe_load((sm_repo_dir / "configs/tangoflux_config.yaml").read_text(encoding="utf-8"))
    model = TangoFlux(cfg["model"], text_encoder_dir=str(text_dir))
    state = load_file(str(weights_file))
    res = model.load_state_dict(state, strict=False)
    assert set(res.missing_keys) <= {"text_encoder.encoder.embed_tokens.weight"} and not res.unexpected_keys
    assert model.text_encoder.shared.weight.data_ptr() == model.text_encoder.encoder.embed_tokens.weight.data_ptr()
    del state
    gc.collect()

    model = model.to(device).eval().requires_grad_(False)
    vae = AutoencoderOobleck.from_pretrained(str(vae_dir), local_files_only=True).to(device).eval().requires_grad_(False)
    print(f"[models] Ready on {device} ({torch.cuda.get_device_name(0)})", flush=True)
    return model, vae, w_sha


def _is_shard_complete(out_dir: Path, shard_spec: dict) -> bool:
    sid = shard_spec["shard_id"]
    pt_p = out_dir / f"{sid}.pt"
    meta_p = out_dir / f"{sid}_meta.json"
    if not (pt_p.is_file() and meta_p.is_file()):
        return False
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if meta.get("n_failed", -1) != 0 or meta.get("n_ok") != shard_spec["n_clips"]:
            return False
        if len(meta.get("clips", [])) != shard_spec["n_clips"]:
            return False
        if sha256_file(pt_p) != meta.get("shard_pt_sha256"):
            return False
        if shard_spec["split"] == "dev_280" and not (out_dir / f"{sid}_baselines.json").is_file():
            return False
        return True
    except Exception:
        return False


def _aggregate_dev280_baselines(out_dir: Path) -> dict | None:
    b0, b1 = out_dir / "shard_00_baselines.json", out_dir / "shard_01_baselines.json"
    if not (b0.is_file() and b1.is_file()):
        return None
    rows = json.loads(b0.read_text(encoding="utf-8"))["clips"] + json.loads(b1.read_text(encoding="utf-8"))["clips"]
    branches = ("input_vs_clean", "clean_vae_vs_clean", "noisy_vae_vs_input", "noisy_vae_vs_clean", "a0_cached_fp16_vs_clean")

    def summarize(subset: list[dict]) -> dict:
        out = {"n_clips": len(subset), "n_sources": len({r["source_id"] for r in subset})}
        for br in branches:
            ssims = [r[br]["mel_ssim"] for r in subset]
            kls = [r[br]["kl1000"] for r in subset]
            out[br] = {
                "mel_ssim_mean": float(np.mean(ssims)),
                "mel_ssim_std": float(np.std(ssims)),
                "kl1000_mean": float(np.mean(kls)),
                "kl1000_std": float(np.std(kls)),
            }
        return out

    by_group: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        for grp in str(r["degradation_groups"]).split(","):
            g = grp.strip()
            if g:
                by_group[g].append(r)

    summary = {
        "schema": "path_a_dev280_step0_3_baselines_v1",
        "all": summarize(rows),
        "single": summarize([r for r in rows if int(r["n_degradations"]) == 1]),
        "double_triple": summarize([r for r in rows if int(r["n_degradations"]) > 1]),
        "by_degradation_group": {k: summarize(v) for k, v in sorted(by_group.items())},
        "clips": rows,
    }
    save_json(out_dir / "dev280_step0_3_baselines.json", summary)
    return summary


def _update_cache_index(out_dir: Path, manifest: dict, weights_sha256: str) -> dict:
    shards_idx = []
    total_ok = 0
    total_fail = 0
    total_bytes = 0
    all_secs = []
    peak_vram = 0.0
    dz_by_group: dict[str, list[float]] = defaultdict(list)
    dz_single: list[float] = []
    dz_multi: list[float] = []

    for sp in manifest["shards"]:
        sid = sp["shard_id"]
        meta_p = out_dir / f"{sid}_meta.json"
        if _is_shard_complete(out_dir, sp):
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            shards_idx.append(
                {
                    "shard_id": sid,
                    "split": sp["split"],
                    "status": "complete",
                    "n_ok": meta["n_ok"],
                    "n_failed": meta["n_failed"],
                    "shard_pt_sha256": meta["shard_pt_sha256"],
                    "shard_bytes": meta["shard_bytes"],
                    "sec_per_clip": meta["sec_per_clip"],
                    "write_mb_per_sec": meta["write_mb_per_sec"],
                    "peak_vram_mib": meta["peak_vram_mib"],
                }
            )
            total_ok += meta["n_ok"]
            total_fail += meta["n_failed"]
            total_bytes += meta["shard_bytes"]
            all_secs.append(meta["sec_per_clip"])
            peak_vram = max(peak_vram, float(meta["peak_vram_mib"]))
            for c in meta["clips"]:
                l2 = float(c["delta_z_stats"]["l2"])
                (dz_single if int(c["n_degradations"]) == 1 else dz_multi).append(l2)
                for grp in str(c["degradation_groups"]).split(","):
                    g = grp.strip()
                    if g:
                        dz_by_group[g].append(l2)
        else:
            shards_idx.append({"shard_id": sid, "split": sp["split"], "status": "pending"})

    completed = sum(1 for x in shards_idx if x["status"] == "complete")
    mean_spc = float(np.mean(all_secs)) if all_secs else None
    remaining_clips = manifest["total_clips"] - total_ok
    est_rem_hours = round((remaining_clips * mean_spc) / 3600.0, 2) if mean_spc else None

    def dist_stats(vals: list[float]) -> dict | None:
        if not vals:
            return None
        arr = np.asarray(vals, dtype=np.float64)
        return {
            "n": int(len(arr)),
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "p10": float(np.percentile(arr, 10)),
            "p50": float(np.percentile(arr, 50)),
            "p90": float(np.percentile(arr, 90)),
        }

    idx = {
        "schema": "path_a_step0_3_cache_index_v1",
        "dtype": "float16",
        "sonicmaster_weights_sha256": weights_sha256,
        "completed_shards": completed,
        "total_shards": manifest["total_shards"],
        "completed_clips": total_ok,
        "failed_clips": total_fail,
        "total_target_clips": manifest["total_clips"],
        "total_cache_mib": round(total_bytes / (1024**2), 2),
        "mean_sec_per_clip": round(mean_spc, 4) if mean_spc else None,
        "est_remaining_gpu_hours": est_rem_hours,
        "peak_vram_mib": round(peak_vram, 1),
        "delta_z_l2_summary": {
            "single": dist_stats(dz_single),
            "double_triple": dist_stats(dz_multi),
            "by_group": {k: dist_stats(v) for k, v in sorted(dz_by_group.items())},
        },
        "shards": shards_idx,
    }
    save_json(out_dir / "cache_index.json", idx)
    return idx


def run_step0_3_cache(
    drive_root: Path,
    manifest_path: Path,
    out_dir: Path,
    sm_repo_dir: Path,
    vae_dir: Path,
    model_cache_dir: Path = Path("/content/models_cache"),
    local_stage_dir: Path = Path("/content/step0_3_tmp"),
    max_shards: int | None = None,
) -> dict:
    assert torch.cuda.is_available(), "CUDA GPU is required for Step 0.3 cache"
    out_dir.mkdir(parents=True, exist_ok=True)
    local_stage_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pinned = manifest["pinned_assets"]
    inf_cfg = pinned["inference_config"]
    device = torch.device("cuda")

    pending_shards = [sp for sp in manifest["shards"] if not _is_shard_complete(out_dir, sp)]
    print(f"[resume] {len(manifest['shards']) - len(pending_shards)}/{len(manifest['shards'])} shards already complete.", flush=True)
    if not pending_shards:
        _aggregate_dev280_baselines(out_dir)
        return _update_cache_index(out_dir, manifest, PINNED_SM_SHA256)

    model, vae, w_sha = _load_models(sm_repo_dir, vae_dir, model_cache_dir, pinned, device)
    processed_this_run = 0

    for sp in pending_shards:
        if max_shards is not None and processed_this_run >= max_shards:
            break
        sid = sp["shard_id"]
        is_dev = sp["split"] == "dev_280"
        t_shard = time.monotonic()
        torch.cuda.reset_peak_memory_stats(device)
        print(f"\n[{sid}] split={sp['split']} sources={sp['n_sources']} clips={sp['n_clips']}", flush=True)

        clean_latents: dict[str, torch.Tensor] = {}
        degraded_latents: dict[str, torch.Tensor] = {}
        flow_latents: dict[str, torch.Tensor] = {}
        clean_hashes: dict[str, str] = {}
        clean_dev_wavs: dict[str, torch.Tensor] = {}
        clean_dev_vae_metrics: dict[str, dict[str, float]] = {}
        clip_records: list[dict] = []
        dev_baseline_rows: list[dict] = []
        fp16_val_rows: list[dict] = []

        clean_flac_bytes, input_flac_bytes = _prefetch_shard_missing_flacs(
            sp, drive_root, pinned, local_stage_dir / "parquet_tmp"
        )

        # 1. Encode clean track once per source_id
        for src_id, clean_rel in sp["clean_paths"].items():
            c_path = drive_root / clean_rel
            raw_c = c_path.read_bytes() if c_path.is_file() else clean_flac_bytes.pop(src_id)
            c_wav, c_sha = decode_audio_bytes_stereo(raw_c, f"clean:{src_id}", IN_FRAMES)
            del raw_c
            c_gpu = c_wav.to(device)
            with torch.no_grad():
                z_c = vae.encode(c_gpu).latent_dist.mode()
                assert z_c.shape == (1, 64, 645) and torch.isfinite(z_c).all()
                clean_latents[src_id] = z_c.squeeze(0).half().cpu()
                clean_hashes[src_id] = c_sha
                if is_dev:
                    c_cut = c_gpu[..., :DEC_FRAMES]
                    c_vae = vae.decode(z_c).sample
                    clean_dev_wavs[src_id] = c_cut.cpu()
                    clean_dev_vae_metrics[src_id] = eval_ssim_kl(c_cut, c_vae)
                    del c_vae
            del c_wav, c_gpu, z_c

        # 2. Encode x, run TangoFlux flow for z_s, and compute Dev baselines + shard_00 fp16 check
        for idx_c, clip in enumerate(sp["clips"]):
            sample_id = clip["sample_id"]
            src_id = clip["source_id"]
            x_path = drive_root / clip["path_x"]
            raw_x = x_path.read_bytes() if x_path.is_file() else input_flac_bytes.pop(sample_id)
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

                zx_h = z_x.squeeze(0).half().cpu()
                zs_h = z_s.squeeze(0).half().cpu()
                degraded_latents[sample_id] = zx_h
                flow_latents[sample_id] = zs_h
                dz = delta_z_stats(z_x, z_s)

                if sid == "shard_00" and idx_c < 10:
                    s_fp32 = vae.decode(z_s).sample
                    s_fp16 = vae.decode(zs_h.unsqueeze(0).to(device).float()).sample
                    diff = (s_fp16 - s_fp32).float()
                    rms_diff = float(diff.square().mean().sqrt().item())
                    rms_ref = float(s_fp32.square().mean().sqrt().item())
                    c_cut_g = clean_dev_wavs[src_id].to(device)
                    m32 = eval_ssim_kl(c_cut_g, s_fp32)
                    m16 = eval_ssim_kl(c_cut_g, s_fp16)
                    fp16_val_rows.append(
                        {
                            "sample_id": sample_id,
                            "max_abs_diff": float(diff.abs().max().item()),
                            "rms_diff": rms_diff,
                            "snr_db": float(20.0 * np.log10(max(rms_ref, 1e-12) / max(rms_diff, 1e-12))),
                            "mel_ssim_fp32": m32["mel_ssim"],
                            "mel_ssim_fp16": m16["mel_ssim"],
                            "abs_ssim_diff": abs(m16["mel_ssim"] - m32["mel_ssim"]),
                        }
                    )
                    del s_fp32, s_fp16, diff, c_cut_g

                if is_dev:
                    x_cut = x_gpu[..., :DEC_FRAMES]
                    c_cut_g = clean_dev_wavs[src_id].to(device)
                    x_vae = vae.decode(z_x).sample
                    s0_fp16 = vae.decode(zs_h.unsqueeze(0).to(device).float()).sample
                    dev_baseline_rows.append(
                        {
                            "sample_id": sample_id,
                            "source_id": src_id,
                            "n_degradations": clip["n_degradations"],
                            "degradation_groups": clip["degradation_groups"],
                            "input_vs_clean": eval_ssim_kl(c_cut_g, x_cut),
                            "clean_vae_vs_clean": clean_dev_vae_metrics[src_id],
                            "noisy_vae_vs_input": eval_ssim_kl(x_cut, x_vae),
                            "noisy_vae_vs_clean": eval_ssim_kl(c_cut_g, x_vae),
                            "a0_cached_fp16_vs_clean": eval_ssim_kl(c_cut_g, s0_fp16),
                        }
                    )
                    del x_cut, c_cut_g, x_vae, s0_fp16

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
                print(
                    f"  [{sid}] {idx_c + 1}/{sp['n_clips']} ({time.monotonic() - t_shard:.1f}s)",
                    flush=True,
                )

        del clean_dev_wavs
        gc.collect()

        # 3. Atomic write to local staging then atomic .part -> rename on Drive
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
        local_pt = local_stage_dir / f"{sid}.pt"
        torch.save(payload, local_pt)
        pt_sha = sha256_file(local_pt)
        pt_bytes = local_pt.stat().st_size

        t_wr0 = time.monotonic()
        dst_pt = out_dir / f"{sid}.pt"
        dst_part = out_dir / f"{sid}.pt.part"
        shutil.copyfile(local_pt, dst_part)
        dst_part.replace(dst_pt)
        write_sec = max(time.monotonic() - t_wr0, 1e-4)
        local_pt.unlink(missing_ok=True)
        assert sha256_file(dst_pt) == pt_sha

        if sid == "shard_00":
            save_json(
                out_dir / "fp16_validation_shard00.json",
                {
                    "n_clips": len(fp16_val_rows),
                    "mean_snr_db": float(np.mean([r["snr_db"] for r in fp16_val_rows])),
                    "max_abs_diff_worst": float(np.max([r["max_abs_diff"] for r in fp16_val_rows])),
                    "max_abs_ssim_diff": float(np.max([r["abs_ssim_diff"] for r in fp16_val_rows])),
                    "clips": fp16_val_rows,
                },
            )
        if is_dev:
            save_json(out_dir / f"{sid}_baselines.json", {"shard_id": sid, "clips": dev_baseline_rows})

        elapsed_shard = time.monotonic() - t_shard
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
            "elapsed_sec": round(elapsed_shard, 2),
            "sec_per_clip": round(elapsed_shard / len(clip_records), 4),
            "peak_vram_mib": round(torch.cuda.max_memory_allocated(device) / (1024**2), 1),
            "clips": clip_records,
        }
        save_json(out_dir / f"{sid}_meta.json", meta)
        _aggregate_dev280_baselines(out_dir)
        idx = _update_cache_index(out_dir, manifest, w_sha)
        processed_this_run += 1
        print(
            f"  [saved {sid}] {pt_bytes / (1024**2):.1f} MiB in {write_sec:.1f}s | "
            f"overall {idx['completed_clips']}/{idx['total_target_clips']} clips | "
            f"est_rem={idx['est_remaining_gpu_hours']}h",
            flush=True,
        )

    return _update_cache_index(out_dir, manifest, w_sha)
