"""Step 0 Lock & Split Audit for Path A (Acoustic Subband Skip Decoding)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(r"d:\SonicMaster_Reproducing")
OUT_DIR = ROOT / "artifacts/11_path_a/step0_lock"
SPLITS_PATH = ROOT / "artifacts/10_extension/v4/pilot_splits.json"
DEV_MANIFEST_PATH = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
PROBE_IDS = ("1144328_deg1", "2166802_deg3", "1150809_deg4")

PINNED_ASSETS = {
    "sonicmaster_repo": "https://github.com/AMAAI-Lab/SonicMaster",
    "sonicmaster_commit": "ab32b2d456e461b6bbc188d666caf2eabefa2f31",
    "sonicmaster_weights_repo": "amaai-lab/SonicMaster",
    "sonicmaster_weights_file": "model.safetensors",
    "sonicmaster_weights_revision": "93c7fa73c4dd446c9e656af34524b5f6a416afda",
    "vae_kaggle_dataset": "aajayagh/sonicmaster-private-vae-f21265c1",
    "vae_repo": "stabilityai/stable-audio-open-1.0",
    "vae_revision": "f21265c1e2710b3bd2386596943f0007f55f802e",
    "text_encoder_repo": "google/flan-t5-large",
    "text_encoder_revision": "0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a",
    "inference_config": {
        "solver": "Euler",
        "num_inference_steps": 10,
        "guidance_scale": 1.0,
        "duration": 30,
        "seed": 0,
        "vae_mode": "mode",
        "dtype": "float32",
        "output_subtype": "PCM_16",
        "input_frames": 1323000,
        "latent_frames": 645,
        "decoded_frames": 1320960,
        "sample_rate": 44100,
        "channels": 2,
    },
}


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


def main() -> None:
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    pilot = splits["pilot"]
    train_s = set(pilot["train_sources"])
    val_s = set(pilot["val_sources"])
    dev_s = set(pilot["test_sources"])
    confirm_s = set(pilot["locked_confirm_sources"])

    assert len(train_s) == 400, len(train_s)
    assert len(val_s) == 80, len(val_s)
    assert len(dev_s) == 40, len(dev_s)
    assert len(confirm_s) == 280, len(confirm_s)

    sets = {
        "pilot_train": train_s,
        "pilot_val": val_s,
        "dev_280": dev_s,
        "locked_confirm": confirm_s,
    }
    names = list(sets)
    overlaps: dict[str, int] = {}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            ov = len(sets[a] & sets[b])
            overlaps[f"{a}__vs__{b}"] = ov
            assert ov == 0, f"Source overlap between {a} and {b}: {ov}"

    dev_manifest = json.loads(DEV_MANIFEST_PATH.read_text(encoding="utf-8"))
    dev_by_id = {r["sample_id"]: r for r in dev_manifest}
    dev_manifest_sources = {r["source_id"] for r in dev_manifest}
    assert dev_manifest_sources == dev_s, "Dev manifest sources do not match pilot_splits.test_sources"
    assert len(dev_manifest) == 280

    probe_clips = []
    probe_sources = set()
    for sid in PROBE_IDS:
        rec = dev_by_id[sid]
        assert rec["source_id"] in dev_s
        assert rec["source_id"] not in probe_sources, "Probe clips must come from distinct sources"
        probe_sources.add(rec["source_id"])

        assets = {}
        for branch in ("clean", "input", "A0"):
            rel_path = rec["paths"][branch]
            abs_path = ROOT / rel_path
            if not abs_path.is_file():
                raise FileNotFoundError(f"Missing {branch} WAV for {sid}: {abs_path}")
            actual_sha = sha256(abs_path)
            expected_sha = rec["sha256"][branch]
            assert actual_sha == expected_sha, f"SHA-256 mismatch for {sid}/{branch}: {actual_sha} != {expected_sha}"
            info = sf.info(abs_path)
            expected_frames = 1320960 if branch == "A0" else 1323000
            assert info.frames == expected_frames, f"{sid}/{branch} frames={info.frames}, expected={expected_frames}"
            assert info.samplerate == 44100 and info.channels == 2
            assets[branch] = {
                "rel_path": rel_path.replace("\\", "/"),
                "sha256": actual_sha,
                "frames": info.frames,
                "samplerate": info.samplerate,
                "channels": info.channels,
                "subtype": info.subtype,
            }

        probe_clips.append(
            {
                "sample_id": sid,
                "source_id": rec["source_id"],
                "prompt": rec["prompt"],
                "degradations": rec["degradations"],
                "role": "primary_parity" if sid == PROBE_IDS[0] else "cross_source_lag",
                "assets": assets,
            }
        )

    run_lock = {
        "schema": "path_a_step0_lock_v1",
        "splits_file": str(SPLITS_PATH.relative_to(ROOT)).replace("\\", "/"),
        "splits_sha256": sha256(SPLITS_PATH),
        "dev_manifest_file": str(DEV_MANIFEST_PATH.relative_to(ROOT)).replace("\\", "/"),
        "dev_manifest_sha256": sha256(DEV_MANIFEST_PATH),
        "split_counts": {k: len(v) for k, v in sets.items()},
        "split_overlaps": overlaps,
        "pinned_assets": PINNED_ASSETS,
        "probe_clips": probe_clips,
    }
    out_path = OUT_DIR / "run_lock.json"
    save_json(out_path, run_lock)
    print(f"Saved {out_path} | splits OK (0 overlaps) | verified {len(probe_clips)} probe clips.", flush=True)


if __name__ == "__main__":
    main()
