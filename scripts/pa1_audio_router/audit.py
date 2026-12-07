"""Audit source splits and replay the locked PA1 runner on historical audio."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.extension.run_hybrid_v2_confirm import process_one, resolve_path, load_audio

OUT = ROOT / "artifacts/pa1_audio_router/pilot"
EXT = Path("artifacts/10_extension")
FALLBACK = {"real", "clip", "xband", "small", "big", "mix", "mud"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2), encoding="utf-8")


def main():
    rows = list(csv.DictReader((OUT / "inputs_manifest.csv").open(encoding="utf-8-sig")))
    splits = {}
    for row in rows:
        splits.setdefault(row["split_ext"], set()).add(row["source_id"])
    assert len({row["sample_id"] for row in rows}) == len(rows)
    assert not splits["dev"] & splits["confirm"]
    declared = json.loads((OUT / "splits.json").read_text(encoding="utf-8-sig"))
    assert splits["dev"] == set(declared["dev_sources"])
    originals = {}
    with (ROOT / "artifacts/14_run7000/manifest7000.jsonl").open(encoding="utf-8-sig") as stream:
        for line in stream:
            entry = json.loads(line)
            originals[entry["sample_id"]] = entry["prompt"]
    save("inventory.json", {
        "rows": dict(Counter(r["split_ext"] for r in rows)),
        "sources": {key: len(value) for key, value in splits.items()},
        "dev_confirm_source_overlap": [],
        "manifest_sha256": digest(OUT / "inputs_manifest.csv"),
        "split_sha256": digest(OUT / "splits.json"),
        "matches_run7000_prompt_count": sum(originals.get(r["sample_id"]) == r["prompt"] for r in rows),
        "historical_prompt_examples": [r["prompt"] for r in rows[:3]],
        "hash_audit": "S checked per smoke sample; cross-split clean content audit pending",
    })
    (OUT / "smoke_wav").mkdir(exist_ok=True)
    selected = []
    for row in rows:
        if row["split_ext"] != "dev":
            continue
        degs = set(row["degradation_types"].split("|"))
        predicted = "S" if degs & FALLBACK else "vocal_mask_P" if "vocal" in degs else "full_mix_P"
        category = predicted, len(degs) > 1
        if category in {tuple(r["category"]) for r in selected}:
            continue
        sid = row["sample_id"]
        archived = resolve_path(EXT / "dev/hybrid_v2/out_wav" / f"{sid}.wav")
        stems = resolve_path(EXT / "kaggle_kernel_p1_out/out/dev_stems_flac" / f"{sid}_voc.flac").parent
        paths = [resolve_path(row[key]) for key in ("path_x", "path_s", "path_clean")]
        if not all(path.is_file() for path in paths):
            continue
        if predicted == "vocal_mask_P" and not all((stems / f"{sid}_{stem}.flac").is_file() for stem in ("voc", "acc")):
            continue
        if digest(paths[1]) != row["sha256_s"]:
            raise ValueError(f"Historical S SHA256 mismatch for {sid}")
        # Unique destination lets the original runner execute on every replay.
        replay = OUT / "smoke_wav" / f"replay_{len(list((OUT / 'smoke_wav').iterdir())):03d}"
        replay.mkdir()
        start = perf_counter()
        route = process_one(row, str(stems), str(replay))
        seconds = perf_counter() - start
        output = replay / f"{sid}.wav"
        audio, rate = load_audio(output)
        assert rate == 44100 and audio.shape[1] == 2 and np.isfinite(audio).all()
        reference, reference_rate = load_audio(archived if archived.is_file() else paths[1])
        selected.append({
            "id": sid, "category": category, "route": route, "seconds_including_io": seconds,
            "output_frames": len(audio), "rate": rate, "peak": float(np.max(np.abs(audio))),
            "clean_sha256": digest(paths[2]), "s_sha256": row["sha256_s"],
            "baseline_archived": archived.is_file(),
            "pcm_matches": rate == reference_rate and np.array_equal(audio, reference),
            "comparison": "archived PA1" if archived.is_file() else "S",
            "wav": str(output.relative_to(ROOT)),
        })
        save("historical_smoke.json", selected)
        if len(selected) == 5:
            break
    print(json.dumps(selected, indent=2))


if __name__ == "__main__":
    main()
