"""Step 1 Resumable Trainer for Path A (Arm 1 plain, Arm 2 shared, Arm 2 per-band) on Colab/Kaggle T4."""
from __future__ import annotations

import csv
import gc
import io
import json
import random
import shutil
import time
from collections import OrderedDict, defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from losses import PathALoss
from models import HOP, SR, Scale0bAdapter

CENTER_HOPS = 108  # 221,184 samples (~5.0155s)
CTX_HOPS = 16      # 16 latent frames context on each side -> 4.6e-7 boundary error
TOTAL_HOPS = CENTER_HOPS + 2 * CTX_HOPS  # 140 latent frames -> 286,720 waveform samples
DEC_FRAMES = 1320960
LATENT_FRAMES = 645


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def build_crop_manifest(
    manifest_path: Path,
    cache_dir: Path,
    out_path: Path,
    seed: int = 27,
    identity_ratio: float = 0.20,
) -> Path:
    """Create shared deterministic 80/20 crop schedule for train & val so all 3 arms match."""
    if out_path.is_file():
        return out_path
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rng = random.Random(seed)
    max_start_hop = LATENT_FRAMES - TOTAL_HOPS  # 645 - 140 = 505

    def build_split(split_name: str) -> list[dict]:
        shards = [s for s in manifest["shards"] if s["split"] == split_name]
        deg_items = []
        clean_pool = []
        for sp in shards:
            sid = sp["shard_id"]
            for src_id, c_rel in sp["clean_paths"].items():
                clean_pool.append((sid, src_id, c_rel))
            for clip in sp["clips"]:
                k_start = rng.randint(CTX_HOPS, LATENT_FRAMES - CENTER_HOPS - CTX_HOPS)
                deg_items.append(
                    {
                        "is_identity": False,
                        "shard_id": sid,
                        "sample_id": clip["sample_id"],
                        "source_id": clip["source_id"],
                        "k_center_start": k_start,
                        "path_x": clip["path_x"],
                        "path_clean": clip["path_clean"],
                    }
                )
        n_id = int(round(len(deg_items) * (identity_ratio / (1.0 - identity_ratio))))
        id_items = []
        for idx_i in range(n_id):
            sid, src_id, c_rel = clean_pool[idx_i % len(clean_pool)]
            k_start = rng.randint(CTX_HOPS, LATENT_FRAMES - CENTER_HOPS - CTX_HOPS)
            id_items.append(
                {
                    "is_identity": True,
                    "shard_id": sid,
                    "sample_id": src_id,
                    "source_id": src_id,
                    "k_center_start": k_start,
                    "path_x": c_rel,
                    "path_clean": c_rel,
                }
            )
        combined = deg_items + id_items
        rng.shuffle(combined)
        assert all(CTX_HOPS <= it["k_center_start"] <= CTX_HOPS + max_start_hop for it in combined)
        return combined

    crop_manifest = {
        "schema": "path_a_step1_crop_manifest_v1",
        "seed": seed,
        "center_hops": CENTER_HOPS,
        "ctx_hops": CTX_HOPS,
        "identity_ratio": identity_ratio,
        "train": build_split("pilot_train"),
        "val": build_split("pilot_val"),
    }
    save_json(out_path, crop_manifest)
    return out_path


class CachedCropDataset(torch.utils.data.Dataset):
    """Dataset serving pre-cached latents + exact 140-hop ctx waveforms (zero Drive FUSE overhead)."""

    def __init__(self, items: list[dict], crop_tensors: dict[int, tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]]) -> None:
        self.items = items
        self.crop_tensors = crop_tensors

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int):
        it = self.items[idx]
        x_ctx, c_center, z_x_ctx, z_s_ctx = self.crop_tensors[idx]
        return {
            "x_ctx": x_ctx,
            "c_center": c_center,
            "z_x": z_x_ctx,
            "z_s": z_s_ctx,
            "is_identity": torch.tensor(it["is_identity"], dtype=torch.bool),
        }


class ShardCropDataset(torch.utils.data.Dataset):
    """Low-RAM disk-backed dataset reading per-shard int16/fp16 crop files with bounded LRU cache."""

    def __init__(self, items: list[dict], crops_dir: Path, max_cached_shards: int = 4) -> None:
        self.items = items
        self.crops_dir = Path(crops_dir)
        self.max_cached_shards = max(1, int(max_cached_shards))
        self._cache: OrderedDict[str, dict[int, tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]]] = OrderedDict()

    def clear_cache(self) -> None:
        self._cache.clear()
        gc.collect()

    def _load_shard(self, shard_id: str) -> dict[int, tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]]:
        if shard_id in self._cache:
            self._cache.move_to_end(shard_id)
            return self._cache[shard_id]
        shard_path = self.crops_dir / f"crop_{shard_id}.pt"
        payload = torch.load(shard_path, map_location="cpu", weights_only=False)
        shard_items = payload["items"] if isinstance(payload, dict) and "items" in payload else payload
        self._cache[shard_id] = shard_items
        while len(self._cache) > self.max_cached_shards:
            self._cache.popitem(last=False)
        return shard_items

    def windowed_indices(self) -> list[int]:
        """Group items into shard windows <= max_cached_shards so each shard loads once per epoch."""
        by_shard: dict[str, list[int]] = defaultdict(list)
        for idx, it in enumerate(self.items):
            by_shard[it["shard_id"]].append(idx)
        shard_ids = sorted(by_shard.keys())
        ordered: list[int] = []
        w = self.max_cached_shards
        for start in range(0, len(shard_ids), w):
            window_indices: list[int] = []
            for sid in shard_ids[start : start + w]:
                window_indices.extend(by_shard[sid])
            window_indices.sort()
            ordered.extend(window_indices)
        return ordered

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int):
        it = self.items[idx]
        x_i16, c_i16, zx_f16, zs_f16 = self._load_shard(it["shard_id"])[idx]
        return {
            "x_ctx": x_i16.to(torch.float32) / 32768.0,
            "c_center": c_i16.to(torch.float32) / 32768.0,
            "z_x": zx_f16.to(torch.float32),
            "z_s": zs_f16.to(torch.float32),
            "is_identity": torch.tensor(it["is_identity"], dtype=torch.bool),
        }


def prepare_local_crop_cache(
    crop_manifest: dict,
    manifest: dict,
    cache_dir: Path,
    drive_root: Path,
    local_crop_file: Path,
) -> dict[str, dict[int, tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]]]:
    """Build or load compact float16 crop cache for fast multi-epoch T4 training."""
    if local_crop_file.is_file():
        return torch.load(local_crop_file, map_location="cpu", weights_only=False)

    import soundfile as sf
    from step0_3_cache import _prefetch_shard_missing_flacs

    shard_meta_map = {sp["shard_id"]: sp for sp in manifest["shards"]}
    result: dict[str, dict[int, tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]]] = {"train": {}, "val": {}}

    for split_key in ("train", "val"):
        items = crop_manifest[split_key]
        by_shard: dict[str, list[tuple[int, dict]]] = defaultdict(list)
        for idx, it in enumerate(items):
            by_shard[it["shard_id"]].append((idx, it))

        for sid, pairs in sorted(by_shard.items()):
            sp = shard_meta_map[sid]
            lat = torch.load(cache_dir / f"{sid}.pt", map_location="cpu", weights_only=False)
            clean_flacs, input_flacs = _prefetch_shard_missing_flacs(
                sp, drive_root, manifest["pinned_assets"], local_crop_file.parent / "pq_tmp"
            )
            # Load needed source cleans + clip inputs once per shard
            wav_cache: dict[str, torch.Tensor] = {}
            for _, it in pairs:
                rel_c = it["path_clean"]
                if rel_c not in wav_cache:
                    pc = drive_root / rel_c
                    raw_c = pc.read_bytes() if pc.is_file() else clean_flacs[it["source_id"]]
                    arr, _ = sf.read(io.BytesIO(raw_c), always_2d=True, dtype="float32")
                    if arr.shape[1] == 1:
                        arr = np.repeat(arr, 2, axis=1)
                    wav_cache[rel_c] = torch.from_numpy(arr[:DEC_FRAMES].T.copy()).half()
                rel_x = it["path_x"]
                if rel_x not in wav_cache:
                    px = drive_root / rel_x
                    raw_x = px.read_bytes() if px.is_file() else input_flacs[it["sample_id"]]
                    arr, _ = sf.read(io.BytesIO(raw_x), always_2d=True, dtype="float32")
                    if arr.shape[1] == 1:
                        arr = np.repeat(arr, 2, axis=1)
                    wav_cache[rel_x] = torch.from_numpy(arr[:DEC_FRAMES].T.copy()).half()

            for idx, it in pairs:
                k_c = it["k_center_start"]
                k_lo = k_c - CTX_HOPS
                k_hi = k_c + CENTER_HOPS + CTX_HOPS
                x_ctx = wav_cache[it["path_x"]][:, k_lo * HOP : k_hi * HOP].clone()
                c_center = wav_cache[it["path_clean"]][:, k_c * HOP : (k_c + CENTER_HOPS) * HOP].clone()
                if it["is_identity"]:
                    zc = lat["clean_latents"][it["source_id"]][:, k_lo:k_hi].clone()
                    zx, zs = zc, zc
                else:
                    zx = lat["degraded_latents"][it["sample_id"]][:, k_lo:k_hi].clone()
                    zs = lat["flow_latents"][it["sample_id"]][:, k_lo:k_hi].clone()
                result[split_key][idx] = (x_ctx, c_center, zx, zs)
            del wav_cache, lat, clean_flacs, input_flacs
            gc.collect()
            print(f"[crops] packed {split_key}/{sid} ({len(pairs)} items)", flush=True)

    local_crop_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = local_crop_file.with_suffix(".pt.part")
    torch.save(result, tmp)
    tmp.replace(local_crop_file)
    return result


@torch.no_grad()
def _frozen_vae_prefix(vae: nn.Module, x_ctx: torch.Tensor, z_s: torch.Tensor, need_enc0: bool) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor | None]:
    h_enc0 = vae.encoder.block[0](vae.encoder.conv1(x_ctx)) if need_enc0 else None
    h = vae.decoder.conv1(z_s)
    for bi in range(4):
        h = vae.decoder.block[bi](h)
    s0 = vae.decoder.conv2(vae.decoder.snake1(vae.decoder.block[4](h)))
    return h, s0, h_enc0


def train_arm(
    arm_type: str,
    vae: nn.Module,
    crop_manifest: dict,
    crop_data: dict | None,
    run_dir: Path,
    max_epochs: int = 20,
    microbatch: int = 2,
    grad_accum: int = 4,
    lr: float = 1e-4,
    seed: int = 27,
    train_ds: torch.utils.data.Dataset | None = None,
    val_ds: torch.utils.data.Dataset | None = None,
    max_wall_sec: float | None = None,
) -> dict:
    assert torch.cuda.is_available()
    t_wall0 = time.monotonic()
    device = torch.device("cuda")
    run_dir.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    np.random.seed(seed)
    random.seed(seed)

    adapter = Scale0bAdapter(arm_type).to(device)
    opt = torch.optim.AdamW(adapter.parameters(), lr=lr, weight_decay=0.0)
    scaler = torch.amp.GradScaler("cuda")
    crit = PathALoss().to(device)
    need_enc0 = arm_type == "arm1_plain"

    last_ckpt = run_dir / "last.pt"
    best_ckpt = run_dir / "best.pt"
    start_epoch = 0
    best_val_loss = float("inf")
    history = []

    if last_ckpt.is_file():
        ckpt = torch.load(last_ckpt, map_location=device, weights_only=False)
        adapter.load_state_dict(ckpt["model"])
        opt.load_state_dict(ckpt["opt"])
        scaler.load_state_dict(ckpt["scaler"])
        start_epoch = int(ckpt["epoch"]) + 1
        best_val_loss = float(ckpt["best_val_loss"])
        history = list(ckpt.get("history", []))
        if ckpt.get("rng"):
            torch.set_rng_state(ckpt["rng"]["torch"].cpu())
            torch.cuda.set_rng_state(ckpt["rng"]["cuda"].cpu())
            random.setstate(ckpt["rng"]["py"])
            np.random.set_state(ckpt["rng"]["np"])
        print(f"[{arm_type}] resumed at epoch {start_epoch}/{max_epochs} (best_val={best_val_loss:.4f})", flush=True)

    if train_ds is None:
        assert crop_data is not None, "crop_data required when train_ds is None"
        train_ds = CachedCropDataset(crop_manifest["train"], crop_data["train"])
    if val_ds is None:
        assert crop_data is not None, "crop_data required when val_ds is None"
        val_ds = CachedCropDataset(crop_manifest["val"], crop_data["val"])

    train_sampler = train_ds.windowed_indices() if isinstance(train_ds, ShardCropDataset) else None
    val_sampler = val_ds.windowed_indices() if isinstance(val_ds, ShardCropDataset) else None
    train_loader = torch.utils.data.DataLoader(
        train_ds, batch_size=microbatch, sampler=train_sampler, shuffle=False, drop_last=False
    )
    val_loader = torch.utils.data.DataLoader(
        val_ds, batch_size=microbatch, sampler=val_sampler, shuffle=False, drop_last=False
    )

    stopped_early_for_wall = False
    for epoch in range(start_epoch, max_epochs):
        t_ep = time.monotonic()
        if hasattr(val_ds, "clear_cache"):
            val_ds.clear_cache()
        adapter.train()
        opt.zero_grad(set_to_none=True)
        tr_totals = []
        tr_res = []
        for step_i, batch in enumerate(train_loader):
            x_ctx = batch["x_ctx"].to(device, dtype=torch.float32)
            c_center = batch["c_center"].to(device, dtype=torch.float32)
            zx = batch["z_x"].to(device, dtype=torch.float32)
            zs = batch["z_s"].to(device, dtype=torch.float32)
            is_id = batch["is_identity"].to(device)

            h, s0, h_enc0 = _frozen_vae_prefix(vae, x_ctx, zs, need_enc0)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                y_full, aux = adapter.forward_tail(
                    x_ctx, s0, h, zx, zs,
                    vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2,
                    h_enc0=h_enc0, return_aux=True,
                )
                y_center = y_full[..., CTX_HOPS * HOP : (CTX_HOPS + CENTER_HOPS) * HOP]
            loss, m = crit(y_center, c_center, is_id)
            scaler.scale(loss / grad_accum).backward()
            tr_totals.append(m["total_loss"])
            tr_res.append(float(aux["h_res"].float().square().mean().sqrt().item()))

            if (step_i + 1) % grad_accum == 0 or (step_i + 1) == len(train_loader):
                scaler.unscale_(opt)
                nn.utils.clip_grad_norm_(adapter.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                opt.zero_grad(set_to_none=True)

        if hasattr(train_ds, "clear_cache"):
            train_ds.clear_cache()

        # Validation pass
        adapter.eval()
        val_totals = []
        with torch.no_grad():
            for batch in val_loader:
                x_ctx = batch["x_ctx"].to(device, dtype=torch.float32)
                c_center = batch["c_center"].to(device, dtype=torch.float32)
                zx = batch["z_x"].to(device, dtype=torch.float32)
                zs = batch["z_s"].to(device, dtype=torch.float32)
                is_id = batch["is_identity"].to(device)
                h, s0, h_enc0 = _frozen_vae_prefix(vae, x_ctx, zs, need_enc0)
                y_center = adapter.forward_tail(
                    x_ctx, s0, h, zx, zs,
                    vae.decoder.block[4], vae.decoder.snake1, vae.decoder.conv2, h_enc0=h_enc0,
                )[..., CTX_HOPS * HOP : (CTX_HOPS + CENTER_HOPS) * HOP]
                _, mv = crit(y_center, c_center, is_id)
                val_totals.append(mv["total_loss"])

        if hasattr(val_ds, "clear_cache"):
            val_ds.clear_cache()

        mean_tr = float(np.mean(tr_totals))
        mean_val = float(np.mean(val_totals))
        ep_sec = round(time.monotonic() - t_ep, 1)
        history.append({"epoch": epoch + 1, "train_loss": mean_tr, "val_loss": mean_val, "mean_res_rms": float(np.mean(tr_res)), "sec": ep_sec})
        print(f"[{arm_type}] ep {epoch + 1}/{max_epochs} | tr={mean_tr:.4f} val={mean_val:.4f} ({ep_sec}s)", flush=True)

        state = {
            "arm_type": arm_type,
            "epoch": epoch,
            "best_val_loss": min(best_val_loss, mean_val),
            "model": adapter.state_dict(),
            "opt": opt.state_dict(),
            "scaler": scaler.state_dict(),
            "history": history,
            "rng": {"torch": torch.get_rng_state(), "cuda": torch.cuda.get_rng_state(), "py": random.getstate(), "np": np.random.get_state()},
        }
        tmp_l = last_ckpt.with_suffix(".pt.part")
        torch.save(state, tmp_l)
        tmp_l.replace(last_ckpt)
        if mean_val < best_val_loss:
            best_val_loss = mean_val
            shutil.copy2(last_ckpt, best_ckpt)
        save_json(run_dir / "train_history.json", {"arm_type": arm_type, "best_val_loss": best_val_loss, "history": history})

        if max_wall_sec is not None and (epoch + 1) < max_epochs:
            elapsed = time.monotonic() - t_wall0
            if elapsed + ep_sec * 1.15 > max_wall_sec:
                print(
                    f"[{arm_type}] stopping cleanly after ep {epoch + 1}/{max_epochs} "
                    f"({elapsed:.0f}s elapsed, next ep ~{ep_sec:.0f}s, budget={max_wall_sec:.0f}s)",
                    flush=True,
                )
                stopped_early_for_wall = True
                break

    return {
        "arm_type": arm_type,
        "best_val_loss": best_val_loss,
        "epochs": len(history),
        "target_epochs": max_epochs,
        "complete": len(history) >= max_epochs,
        "stopped_early_for_wall": stopped_early_for_wall,
    }


def run_kaggle_train(
    arm_type: str,
    crops_dir: Path,
    vae_dir: Path,
    out_dir: Path,
    max_epochs: int = 20,
    microbatch: int = 2,
    grad_accum: int = 4,
    lr: float = 1e-4,
    seed: int = 27,
    resume_dir: Path | None = None,
    max_cached_shards: int = 4,
    max_wall_sec: float | None = 30000.0,
) -> dict:
    """Entry point for Kaggle T4 sessions using disk-backed ShardCropDataset."""
    from diffusers import AutoencoderOobleck

    crops_dir = Path(crops_dir)
    vae_dir = Path(vae_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_p = crops_dir / "crop_manifest.json"
    if not manifest_p.is_file() and (crops_dir.parent / "crop_manifest.json").is_file():
        manifest_p = crops_dir.parent / "crop_manifest.json"
    assert manifest_p.is_file(), f"Missing crop_manifest.json under {crops_dir}"
    crop_manifest = json.loads(manifest_p.read_text(encoding="utf-8"))

    first_sid = crop_manifest["train"][0]["shard_id"]
    found_shards = list(crops_dir.rglob(f"crop_{first_sid}.pt"))
    assert found_shards, f"Missing crop_{first_sid}.pt under {crops_dir}"
    shard_dir = found_shards[0].parent

    if resume_dir is not None:
        resume_dir = Path(resume_dir)
        if resume_dir.resolve() != out_dir.resolve():
            for fname in ("last.pt", "best.pt", "train_history.json"):
                src = resume_dir / fname
                dst = out_dir / fname
                if src.is_file() and not dst.is_file():
                    shutil.copy2(src, dst)
                    print(f"[{arm_type}] copied resume {fname} from {resume_dir}", flush=True)

    device = torch.device("cuda")
    vae = AutoencoderOobleck.from_pretrained(str(vae_dir), local_files_only=True).to(device).eval().requires_grad_(False)
    train_ds = ShardCropDataset(crop_manifest["train"], shard_dir, max_cached_shards=max_cached_shards)
    val_ds = ShardCropDataset(crop_manifest["val"], shard_dir, max_cached_shards=max_cached_shards)

    summary = train_arm(
        arm_type=arm_type,
        vae=vae,
        crop_manifest=crop_manifest,
        crop_data=None,
        run_dir=out_dir,
        max_epochs=max_epochs,
        microbatch=microbatch,
        grad_accum=grad_accum,
        lr=lr,
        seed=seed,
        train_ds=train_ds,
        val_ds=val_ds,
        max_wall_sec=max_wall_sec,
    )
    save_json(out_dir / "train_summary.json", summary)
    return summary
