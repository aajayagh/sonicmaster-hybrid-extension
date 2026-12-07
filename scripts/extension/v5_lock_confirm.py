"""Freeze Confirm protocol from metadata, then resolve its audio without changing IDs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "artifacts/10_extension"
OUT = EXT / "v5/confirm_1960"
DRIVE = Path(r"G:\My Drive\SonicMaster_Reproducing")
CHECKPOINTS = {
    "base_ctf": EXT / "v5/v5_base_ctf/out/v5_base_ctf/best.pt",
    "blind_route_v3": EXT / "v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt",
}
SCORERS = (
    "scripts/extension/v4_rescore_dev.py", "scripts/extension/v4_rescore_perceptual.py",
    "scripts/extension/v4_clap.py", "scripts/extension/v4_runtime.py", "scripts/extension/eval_dev.py",
    "scripts/neural_codec_bypass/fallback_attributes.py",
    "SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py",
    "tmp/rescore_failure_segments/630k-audioset-best.pt",
    "tmp/rescore_failure_segments/roberta_config.json",
    "tmp/rescore_failure_segments/audiobox_checkpoint.pt",
)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lock_json(path, data):
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != data:
            raise ValueError(f"Existing lock differs: {path}")
        return
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def lock():
    split_path = EXT / "v4/pilot_splits.json"
    test_path = ROOT / "data/manifests/test_manifest.jsonl"
    pilot = json.loads(split_path.read_text(encoding="utf-8"))["pilot"]
    sources = set(pilot["locked_confirm_sources"])
    overlaps = {key: sorted(sources & set(pilot[key])) for key in ("train_sources", "val_sources", "test_sources")}
    if len(sources) != 280 or any(overlaps.values()):
        raise ValueError("Unexpected Confirm source count or overlap")
    with test_path.open(encoding="utf-8") as stream:
        raw = [json.loads(line) for line in stream]
    rows = sorted((dict(sample_id=r["id"], source_id=r["source_id"], prompt=r["prompt"],
                        degradations=r["degradations_specifics"])
                   for r in raw if r["source_id"] in sources), key=lambda r: r["sample_id"])
    if Counter(r["source_id"] for r in rows) != dict.fromkeys(sources, 7) or len({r["sample_id"] for r in rows}) != 1960:
        raise ValueError("Expected seven unique variants for each Confirm source")
    OUT.mkdir(parents=True, exist_ok=True)
    lock_json(OUT / "protocol.json", {
        "arms": ["input", "A0", *CHECKPOINTS], "reference": "clean",
        "sources": len(sources), "clips": len(rows), "source_overlap": overlaps,
        "inputs": {p.relative_to(ROOT).as_posix(): sha256(p) for p in (split_path, test_path)},
        "selection": rows,
        "checkpoints": {k: {"path": p.relative_to(ROOT).as_posix(), "sha256": sha256(p)} for k, p in CHECKPOINTS.items()},
        "inference": {"sample_rate": 44100, "max_common_frames": 1320960, "chunk_sec": 8.0, "overlap": 0.5,
                      "alignment_max_samples": 512, "gate_bias_init": -3.5, "hop": 512, "v3_deadzone": [0.25, 0.57],
                      "v3_rms_match": True, "base_ctf_rms_match": False, "export": "FLAC PCM_16 (lossless)"},
        "teacher": {"commit": "ab32b2d456e461b6bbc188d666caf2eabefa2f31", "steps": 10, "sampler": "Euler", "seed": 0, "precision": "fp32", "prompts": "selection[].prompt"},
        "scorers_sha256": {p: sha256(ROOT / p) for p in SCORERS},
        "metrics": ["ssim", "kl1000", "fad_clap", "pq", "reverb_msd"],
        "clap": "Center up to 10s, mono 48 kHz, pool clip embeddings, sample covariance (N-1)",
        "pq": "Common full extent, preserve level", "subsets": ["all", "reverb", "non_reverb", "clip", "single", "multiple"],
        "reverb_tags": ["small", "big", "mix", "real"],
        "guards": {"min_n": 10, "max_normalized_delta": 0.05, "baseline": "A0", "denominator": "mean input error"},
        "bootstrap": {"seed": 20261119, "replicates": 2000, "unit": "source_id", "interval": "95% percentile, paired draws; recompute pooled FAD"},
        "primary": {"blind_route_v3_vs_base_ctf": {"reverb": ["pq"]},
                    "blind_route_v3_vs_A0": {"all": ["ssim", "kl1000", "fad_clap", "pq"]}},
    })
    print(f"Locked {len(rows)} IDs, {len(sources)} sources, protocol SHA-256 {sha256(OUT / 'protocol.json')}", flush=True)


def resolve():
    import soundfile as sf

    protocol = json.loads((OUT / "protocol.json").read_text(encoding="utf-8"))
    relative = Path("artifacts/10_extension/inputs_manifest.csv")
    manifest = ROOT / relative
    if not manifest.is_file():
        manifest = DRIVE / relative
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        inventory = {r["sample_id"]: r for r in csv.DictReader(stream)}
    @lru_cache(maxsize=4096)
    def inspect(path):
        information = sf.info(path)
        if information.samplerate != 44100 or information.channels not in (1, 2):
            raise ValueError(f"Unexpected audio format: {path}")
        return sha256(path), information.frames

    def resolve_one(row):
        sid = row["sample_id"]
        item = inventory.get(sid, {})
        paths = {}
        for arm, field in (("input", "path_x"), ("A0", "path_s"), ("clean", "path_clean")):
            if item.get(field):
                paths[arm] = next((p for base in (ROOT, DRIVE) if (p := base / item[field]).is_file()), None)
            else:
                paths[arm] = None
        if any(p is None for p in paths.values()):
            return None, dict(sample_id=sid, roles=[k for k, p in paths.items() if p is None])
        if item["prompt"] != row["prompt"] or item["source_id"] != row["source_id"]:
            raise ValueError(f"Metadata mismatch for {sid}")
        audio = {k: inspect(path) for k, path in paths.items()}
        if audio["A0"][0] != item["sha256_s"]:
            raise ValueError(f"Teacher hash mismatch for {sid}")
        frames = min(protocol["inference"]["max_common_frames"], *(n for _, n in audio.values()))
        if frames <= 0:
            raise ValueError(f"Empty audio for {sid}")
        return dict(row, frames=frames, paths={k: str(p) for k, p in paths.items()},
                    sha256={k: h for k, (h, _) in audio.items()}), None

    records, missing = [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for count, (record, issue) in enumerate(pool.map(resolve_one, protocol["selection"]), 1):
            if issue is None:
                records.append(record)
            else:
                missing.append(issue)
            if count % 100 == 0:
                print(f"Checked Confirm audio {count}/1960 ({len(missing)} missing)", flush=True)
    if missing:
        lock_json(OUT / "missing_inputs.json", missing)
        raise FileNotFoundError(f"Missing audio for {len(missing)} Confirm clips")
    lock_json(OUT / "inputs.json", records)
    print(f"Verified audio for {len(records)} Confirm clips", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("lock", "resolve"))
    {"lock": lock, "resolve": resolve}[parser.parse_args().step]()
