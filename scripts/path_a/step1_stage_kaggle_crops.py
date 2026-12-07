"""Stage, pack, upload, and share Path A Step 1 train/val crops (shard_02..25) on Kaggle."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
MANIFEST_CANDIDATES = (
    ROOT / "artifacts/11_path_a/step0_3_cache/step0_3_manifest.json",
    GDRIVE / "artifacts/11_path_a/step0_3_cache/step0_3_manifest.json",
)
CACHE_GDRIVE = GDRIVE / "artifacts/11_path_a/step0_3_cache"
OUT_BASE = ROOT / "artifacts/11_path_a/step1_train"
UPLOAD_DIR = OUT_BASE / "kaggle_crops"
KAGGLE_SDK = ROOT / "artifacts/10_extension/v5/confirm_1960/kaggle_sdk"
DATASET_SLUG = "sonicmaster-path-a-step1-crops"
COLLABORATORS = [
    "nthkhanh",
    "vanthinhh",
    "maitvng",
    "lquangnhtt",
    "mnhcutephoomaique",
    "tietietie",
]
TRAIN_VAL_SHARD_IDS = [f"shard_{s:02d}" for s in range(2, 26)]


def resolve_manifest() -> Path:
    for p in MANIFEST_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError(f"Missing step0_3_manifest.json in {MANIFEST_CANDIDATES}")


def resolve_audio(rel_path: str) -> Path:
    dp = ROOT / rel_path
    if dp.is_file():
        return dp
    gp = GDRIVE / rel_path
    if gp.is_file():
        return gp
    raise FileNotFoundError(f"Missing audio on D: and G:: {rel_path}")


def sha256(path: Path) -> str:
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


def kaggle_api(account_line: int):
    sys.path.insert(0, str(KAGGLE_SDK))
    lines = Path(r"C:\Users\ADMIN\.kaggle\access_token.txt").read_text(encoding="utf-8").splitlines()
    tokens = [line.strip() for line in lines if line.strip()]
    os.environ["KAGGLE_API_TOKEN"] = tokens[account_line]
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api, str(api.config_values["username"])


def _verify_source_shards(cache_dir: Path) -> None:
    missing = []
    bad = []
    for sid in TRAIN_VAL_SHARD_IDS:
        pt_p = cache_dir / f"{sid}.pt"
        meta_p = cache_dir / f"{sid}_meta.json"
        if not pt_p.is_file() or not meta_p.is_file():
            missing.append(sid)
            continue
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if meta.get("n_failed") != 0 or sha256(pt_p) != meta["shard_pt_sha256"]:
            bad.append(sid)
    if missing or bad:
        raise RuntimeError(f"Step 0.3 cache incomplete/corrupt in {cache_dir}: missing={missing}, bad={bad}")
    print(f"[stage] verified all {len(TRAIN_VAL_SHARD_IDS)} train/val latent shards in {cache_dir}", flush=True)


def stage(cache_dir: Path = CACHE_GDRIVE, upload_dir: Path = UPLOAD_DIR) -> Path:
    import gc
    import io

    import numpy as np
    import soundfile as sf
    import torch

    scripts_dir = str(Path(__file__).resolve().parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from step1_train import CENTER_HOPS, CTX_HOPS, DEC_FRAMES, HOP, build_crop_manifest

    manifest_path = resolve_manifest()
    _verify_source_shards(cache_dir)

    upload_dir.mkdir(parents=True, exist_ok=True)
    crops_dir = upload_dir / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)

    crop_manifest_path = upload_dir / "crop_manifest.json"
    build_crop_manifest(manifest_path, cache_dir, crop_manifest_path, seed=27, identity_ratio=0.20)
    crop_manifest = json.loads(crop_manifest_path.read_text(encoding="utf-8"))

    by_shard: dict[str, tuple[str, list[tuple[int, dict]]]] = {}
    tmp_groups: dict[str, tuple[str, list[tuple[int, dict]]]] = {}
    for split_key in ("train", "val"):
        for idx, it in enumerate(crop_manifest[split_key]):
            sid = it["shard_id"]
            if sid not in tmp_groups:
                tmp_groups[sid] = (split_key, [])
            else:
                assert tmp_groups[sid][0] == split_key, f"Mixed split in shard {sid}"
            tmp_groups[sid][1].append((idx, it))
    for sid in TRAIN_VAL_SHARD_IDS:
        assert sid in tmp_groups, f"Missing {sid} in crop_manifest"
        by_shard[sid] = tmp_groups[sid]

    summary_shards: dict[str, dict] = {}
    total_bytes = 0
    for s_idx, sid in enumerate(TRAIN_VAL_SHARD_IDS, 1):
        split_key, pairs = by_shard[sid]
        crop_pt = crops_dir / f"crop_{sid}.pt"
        done_json = crops_dir / f"crop_{sid}.json"
        if crop_pt.is_file() and done_json.is_file():
            meta = json.loads(done_json.read_text(encoding="utf-8"))
            if meta.get("n_items") == len(pairs) and meta.get("sha256") == sha256(crop_pt):
                summary_shards[sid] = meta
                total_bytes += crop_pt.stat().st_size
                print(f"[{s_idx}/{len(TRAIN_VAL_SHARD_IDS)}] {sid} ({split_key}) cached ({meta['mib']:.1f} MiB)", flush=True)
                continue

        lat = torch.load(cache_dir / f"{sid}.pt", map_location="cpu", weights_only=False)
        wav_cache: dict[str, torch.Tensor] = {}
        for _, it in pairs:
            for rel_key in ("path_clean", "path_x"):
                rel = it[rel_key]
                if rel not in wav_cache:
                    wp = resolve_audio(rel)
                    arr, sr = sf.read(io.BytesIO(wp.read_bytes()), always_2d=True, dtype="int16")
                    assert sr == 44100 and arr.shape[0] >= DEC_FRAMES, (wp, sr, arr.shape)
                    if arr.shape[1] == 1:
                        arr = np.repeat(arr, 2, axis=1)
                    wav_cache[rel] = torch.from_numpy(arr[:DEC_FRAMES].T.copy())

        packed_items: dict[int, tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]] = {}
        for idx, it in pairs:
            k_c = it["k_center_start"]
            k_lo = k_c - CTX_HOPS
            k_hi = k_c + CENTER_HOPS + CTX_HOPS
            x_ctx = wav_cache[it["path_x"]][:, k_lo * HOP : k_hi * HOP].clone()
            c_center = wav_cache[it["path_clean"]][:, k_c * HOP : (k_c + CENTER_HOPS) * HOP].clone()
            if it["is_identity"]:
                zc = lat["clean_latents"][it["source_id"]][:, k_lo:k_hi].to(torch.float16).clone()
                zx, zs = zc, zc
            else:
                zx = lat["degraded_latents"][it["sample_id"]][:, k_lo:k_hi].to(torch.float16).clone()
                zs = lat["flow_latents"][it["sample_id"]][:, k_lo:k_hi].to(torch.float16).clone()

            assert x_ctx.shape == (2, 286720) and x_ctx.dtype == torch.int16
            assert c_center.shape == (2, 221184) and c_center.dtype == torch.int16
            assert zx.shape == (64, 140) and zx.dtype == torch.float16
            assert zs.shape == (64, 140) and zs.dtype == torch.float16
            packed_items[idx] = (x_ctx, c_center, zx, zs)

        tmp_pt = crop_pt.with_suffix(".pt.part")
        torch.save({"shard_id": sid, "split": split_key, "items": packed_items}, tmp_pt)
        tmp_pt.replace(crop_pt)

        sz = crop_pt.stat().st_size
        meta = {"shard_id": sid, "split": split_key, "n_items": len(pairs), "bytes": sz, "mib": round(sz / (1024**2), 2), "sha256": sha256(crop_pt)}
        save_json(done_json, meta)
        summary_shards[sid] = meta
        total_bytes += sz
        print(f"[{s_idx}/{len(TRAIN_VAL_SHARD_IDS)}] packed {sid} ({split_key}, {len(pairs)} items, {meta['mib']:.1f} MiB)", flush=True)

        del wav_cache, lat, packed_items
        gc.collect()

    for fname in ("models.py", "losses.py", "step1_train.py"):
        shutil.copy2(ROOT / "scripts/path_a" / fname, upload_dir / fname)

    summary = {
        "schema": "path_a_step1_kaggle_crops_v1",
        "upload_dir": str(upload_dir),
        "n_shards": len(summary_shards),
        "total_bytes": total_bytes,
        "total_gib": round(total_bytes / (1024**3), 3),
        "train_items": len(crop_manifest["train"]),
        "val_items": len(crop_manifest["val"]),
        "shards": summary_shards,
    }
    save_json(OUT_BASE / "staged_crops_summary.json", summary)
    print(f"Staged all {len(summary_shards)} shards ({summary['total_gib']:.2f} GiB) -> {upload_dir}", flush=True)
    return OUT_BASE / "staged_crops_summary.json"


def grant(account_line: int, ds_ref: str | None = None) -> None:
    api, owner = kaggle_api(account_line)
    ds_ref = ds_ref or f"{owner}/{DATASET_SLUG}"
    collabs = [{"username": u, "role": "READER"} for u in COLLABORATORS if u != owner]
    meta_dir = OUT_BASE / "collab_meta"
    meta_dir.mkdir(parents=True, exist_ok=True)
    save_json(
        meta_dir / "dataset-metadata.json",
        {
            "title": DATASET_SLUG,
            "subtitle": "",
            "description": "Private Path A Step 1 deterministic crop shards (shard_02..25).",
            "isPrivate": True,
            "keywords": [],
            "licenses": [{"name": "other"}],
            "collaborators": collabs,
            "data": [],
            "expectedUpdateFrequency": "not specified",
            "userSpecifiedSources": "",
        },
    )
    api.dataset_metadata_update(ds_ref, str(meta_dir))
    print(f"Granted READER on {ds_ref} -> {[c['username'] for c in collabs]}", flush=True)


def upload(account_line: int, version_notes: str = "Path A Step 1 train/val crop shards 02..25") -> None:
    assert (UPLOAD_DIR / "crop_manifest.json").is_file(), f"Missing {UPLOAD_DIR / 'crop_manifest.json'}; run stage first"
    for sid in TRAIN_VAL_SHARD_IDS:
        assert (UPLOAD_DIR / "crops" / f"crop_{sid}.pt").is_file(), f"Missing crop_{sid}.pt; run stage first"
    for fname in ("models.py", "losses.py", "step1_train.py"):
        assert (UPLOAD_DIR / fname).is_file(), f"Missing {fname} in {UPLOAD_DIR}"

    # Refresh pinned scripts before upload so latest edits are included
    for fname in ("models.py", "losses.py", "step1_train.py"):
        shutil.copy2(ROOT / "scripts/path_a" / fname, UPLOAD_DIR / fname)

    api, owner = kaggle_api(account_line)
    ds_ref = f"{owner}/{DATASET_SLUG}"
    save_json(
        UPLOAD_DIR / "dataset-metadata.json",
        {
            "id": ds_ref,
            "title": DATASET_SLUG,
            "licenses": [{"name": "other"}],
            "description": "Private Path A Step 1 deterministic crop shards (shard_02..25) + pinned scripts.",
        },
    )

    exists_already = False
    try:
        api.dataset_status(ds_ref, format="json")
        exists_already = True
    except Exception:
        exists_already = False

    ignore = ["crops/*.json", "*.part"]
    if exists_already:
        res = api.dataset_create_version(
            str(UPLOAD_DIR),
            version_notes=version_notes,
            quiet=False,
            convert_to_csv=False,
            delete_old_versions=False,
            dir_mode="zip",
            ignore_patterns=ignore,
        )
    else:
        res = api.dataset_create_new(
            str(UPLOAD_DIR),
            public=False,
            quiet=False,
            convert_to_csv=False,
            dir_mode="zip",
            ignore_patterns=ignore,
        )
    if getattr(res, "error", None):
        raise RuntimeError(f"Dataset upload failed: {res.error}")

    for _ in range(90):
        try:
            st = json.loads(api.dataset_status(ds_ref, format="json")).get("status")
            print(f"Dataset {ds_ref}: {st}", flush=True)
            if st == "ready":
                break
        except Exception as exc:
            print(f"Waiting dataset ({type(exc).__name__})...", flush=True)
        time.sleep(10)
    else:
        raise TimeoutError(f"Dataset {ds_ref} did not become ready")

    grant(account_line, ds_ref)
    save_json(OUT_BASE / f"dataset_intent_{owner}.json", {"dataset": ds_ref, "private": True, "collaborators": COLLABORATORS})


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_st = sub.add_parser("stage")
    p_st.add_argument("--cache-dir", type=Path, default=CACHE_GDRIVE)
    p_up = sub.add_parser("upload")
    p_up.add_argument("--account-line", type=int, default=0)
    p_up.add_argument("--version-notes", default="Path A Step 1 train/val crop shards 02..25")
    p_gr = sub.add_parser("grant")
    p_gr.add_argument("--account-line", type=int, default=0)
    args = ap.parse_args()
    if args.cmd == "stage":
        stage(args.cache_dir)
    elif args.cmd == "upload":
        upload(args.account_line, args.version_notes)
    else:
        grant(args.account_line)


if __name__ == "__main__":
    main()
