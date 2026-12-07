"""Build pinned 26-shard manifest (3,640 clips: dev_280 + pilot_val + pilot_train) for Step 0.3."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"d:\SonicMaster_Reproducing")
GDRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")


def resolve_input(rel_or_path: str) -> Path:
    dp = ROOT / rel_or_path
    if dp.is_file():
        return dp
    gp = GDRIVE / rel_or_path
    if gp.is_file():
        return gp
    raise FileNotFoundError(f"Missing required asset file on D: and G:: {rel_or_path}")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def save_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def build_manifest() -> Path:
    lock_path = ROOT / "artifacts/11_path_a/step0_lock/run_lock.json"
    splits_path = ROOT / "artifacts/10_extension/v4/pilot_splits.json"
    csv_path = resolve_input("artifacts/10_extension/inputs_manifest.csv")

    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    assert hashlib.sha256(splits_path.read_bytes()).hexdigest() == lock["splits_sha256"]

    pilot = splits["pilot"]
    dev_srcs = sorted(pilot["test_sources"])
    val_srcs = sorted(pilot["val_sources"])
    train_srcs = sorted(pilot["train_sources"])
    locked_srcs = sorted(pilot["locked_confirm_sources"])

    assert len(dev_srcs) == 40
    assert len(val_srcs) == 80
    assert len(train_srcs) == 400
    assert len(locked_srcs) == 280
    assert not (set(dev_srcs) & set(locked_srcs))
    assert not (set(val_srcs) & set(locked_srcs))
    assert not (set(train_srcs) & set(locked_srcs))
    assert not (set(dev_srcs) & set(val_srcs))
    assert not (set(dev_srcs) & set(train_srcs))
    assert not (set(val_srcs) & set(train_srcs))

    source_to_split: dict[str, str] = {}
    for s in dev_srcs:
        source_to_split[s] = "dev_280"
    for s in val_srcs:
        source_to_split[s] = "pilot_val"
    for s in train_srcs:
        source_to_split[s] = "pilot_train"

    rows_by_source: dict[str, list[dict[str, str]]] = defaultdict(list)
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            src = row["source_id"]
            if src in source_to_split:
                rows_by_source[src].append(row)
            else:
                assert src in locked_srcs or src not in source_to_split

    assert len(rows_by_source) == 520, f"Expected 520 sources, got {len(rows_by_source)}"
    total_clips = sum(len(v) for v in rows_by_source.values())
    assert total_clips == 3640, f"Expected 3,640 clips, got {total_clips}"

    # Load exact HF parquet & SHA-256 index from all jobs s01..s16 stage_progress.json
    stage_assets: dict[str, dict] = {}
    for jobs_root in (
        ROOT / "artifacts/14_run7000/autopilot/jobs",
        GDRIVE / "artifacts/14_run7000/autopilot/jobs",
    ):
        if jobs_root.is_dir():
            for sp_file in sorted(jobs_root.glob("s*/stage_progress.json")):
                assets = json.loads(sp_file.read_text(encoding="utf-8")).get("assets", {})
                for k, v in assets.items():
                    if k not in stage_assets:
                        stage_assets[k] = v

    # Verify every clean & degraded file exists on G:/D:, and any missing from G: has HF parquet fallback
    for src in list(dev_srcs) + list(val_srcs) + list(train_srcs):
        srows = sorted(rows_by_source[src], key=lambda r: r["sample_id"])
        assert len(srows) == 7, f"Expected 7 variants for {src}, got {len(srows)}"
        clean_paths = {r["path_clean"] for r in srows}
        assert len(clean_paths) == 1, f"Multiple clean paths for {src}: {clean_paths}"
        c_rel = srows[0]["path_clean"].replace("\\", "/")
        resolve_input(c_rel)
        c_meta = stage_assets.get(f"clean:{src}", {})
        assert (GDRIVE / c_rel).is_file() or (
            c_meta.get("parquet") and c_meta.get("flac_sha256")
        ), f"Missing on G: and missing parquet info for clean:{src}"
        for r in srows:
            x_rel = r["path_x"].replace("\\", "/")
            resolve_input(x_rel)
            x_meta = stage_assets.get(f"input:{r['sample_id']}", {})
            assert (GDRIVE / x_rel).is_file() or (
                x_meta.get("parquet") and x_meta.get("flac_sha256")
            ), f"Missing on G: and missing parquet info for input:{r['sample_id']}"
            assert r["prompt"].strip(), f"Empty prompt for {r['sample_id']}"

    def make_shards(split_name: str, src_list: list[str], start_idx: int) -> list[dict]:
        assert len(src_list) % 20 == 0
        shards = []
        for off in range(0, len(src_list), 20):
            s_idx = start_idx + off // 20
            sub_srcs = src_list[off : off + 20]
            clips = []
            clean_map = {}
            clean_pq = {}
            for src in sub_srcs:
                srows = sorted(rows_by_source[src], key=lambda r: r["sample_id"])
                clean_rel = srows[0]["path_clean"].replace("\\", "/")
                c_meta = stage_assets.get(f"clean:{src}", {})
                clean_map[src] = clean_rel
                if c_meta.get("parquet") and c_meta.get("flac_sha256"):
                    clean_pq[src] = {
                        "parquet": c_meta["parquet"],
                        "flac_sha256": c_meta["flac_sha256"],
                        "wav_sha256": c_meta.get("sha256", ""),
                    }
                for r in srows:
                    x_meta = stage_assets.get(f"input:{r['sample_id']}", {})
                    clips.append(
                        {
                            "sample_id": r["sample_id"],
                            "source_id": src,
                            "variant": r["variant"],
                            "n_degradations": int(r["n_degradations"]),
                            "degradation_groups": r["degradation_groups"],
                            "degradation_types": r["degradation_types"],
                            "prompt": r["prompt"],
                            "prompt_sha256": sha256_text(r["prompt"]),
                            "path_x": r["path_x"].replace("\\", "/"),
                            "parquet_x": x_meta.get("parquet"),
                            "flac_sha256_x": x_meta.get("flac_sha256"),
                            "wav_sha256_x": x_meta.get("sha256", ""),
                            "path_clean": clean_rel,
                            "path_s_archived": r["path_s"].replace("\\", "/"),
                            "sha256_s_archived": r["sha256_s"],
                        }
                    )
            shards.append(
                {
                    "shard_id": f"shard_{s_idx:02d}",
                    "shard_idx": s_idx,
                    "split": split_name,
                    "n_sources": len(sub_srcs),
                    "n_clips": len(clips),
                    "source_ids": sub_srcs,
                    "clean_paths": clean_map,
                    "clean_parquet": clean_pq,
                    "clips": clips,
                }
            )
        return shards

    shards = (
        make_shards("dev_280", dev_srcs, 0)
        + make_shards("pilot_val", val_srcs, 2)
        + make_shards("pilot_train", train_srcs, 6)
    )
    assert len(shards) == 26
    assert sum(s["n_clips"] for s in shards) == 3640

    pinned_assets = dict(lock["pinned_assets"])
    pinned_assets["dataset_repo"] = "amaai-lab/SonicMasterDataset"
    pinned_assets["dataset_revision"] = "04cc0dd51ff748b41373308d9ee152796c840233"

    out_path = ROOT / "artifacts/11_path_a/step0_3_cache/step0_3_manifest.json"
    manifest = {
        "schema": "path_a_step0_3_manifest_v1",
        "splits_sha256": lock["splits_sha256"],
        "pinned_assets": pinned_assets,
        "split_summary": {
            "dev_280": {"n_sources": 40, "n_clips": 280, "shards": ["shard_00", "shard_01"]},
            "pilot_val": {"n_sources": 80, "n_clips": 560, "shards": ["shard_02", "shard_03", "shard_04", "shard_05"]},
            "pilot_train": {
                "n_sources": 400,
                "n_clips": 2800,
                "shards": [f"shard_{i:02d}" for i in range(6, 26)],
            },
            "locked_confirm_excluded": {"n_sources": len(locked_srcs), "overlap": 0},
        },
        "total_shards": len(shards),
        "total_sources": 520,
        "total_clips": 3640,
        "shards": shards,
    }
    save_json(out_path, manifest)
    print(f"Saved {out_path} ({len(shards)} shards, 520 sources, 3640 clips)")
    return out_path


if __name__ == "__main__":
    build_manifest()
