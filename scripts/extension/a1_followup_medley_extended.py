"""Prepare the five-song MedleyDB pilot and run the frozen restoration systems."""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from math import gcd

import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly

from scripts.extension import a1_followup_medley as audio
from scripts.extension.a1_followup_dev import OUT, RATE, eq, load, save_audio
from scripts.extension.run_hybrid_v3_confirm import process_one

PILOT = OUT / "medley_extended"
CASES = {
    "bright": (["bright"], "Restore the high frequencies to brighten this music."),
    "dark": (["dark"], "Reduce the excessive treble for a darker tonal balance."),
    "boom": (["boom"], "Restore the missing low bass frequencies in this music."),
    "volume": (["volume"], "Increase the volume of this quiet recording."),
    "stereo": (["stereo"], "Restore the stereo width of this narrow mix."),
    "clip": (["clip"], "Repair clipping and reduce distortion in this music."),
    "mix": (["mix"], "Reduce the excessive room reverb and echo."),
    "bright_mix": (["bright", "mix"], "Reduce the excessive room reverb and restore the high frequencies."),
}
ORIGINAL = ("LizNelson_Rainfall", "Phoenix_ScotchMorris")
V3_PASS = {"S", "S_guard"}
FRAMES = 30 * RATE


def degrade(x, tags):
    y = x.copy()
    ops = []
    if "mix" in tags:
        y = audio.make_reverb(y)
        ops.append({"effect": "stereo_reverberation", "decay_seconds": 0.60, "seed": 4122})
    for label, shelf, fc, db in (("bright", "high", 6000, -10), ("dark", "high", 6000, 8),
                                 ("boom", "low", 120, -12)):
        if label in tags:
            y = eq(y, shelf, fc, db)
            ops.append({"effect": shelf + "_shelf", "hz": fc, "gain_db": db})
    if "volume" in tags:
        y *= 10 ** (-12 / 20)
        ops.append({"effect": "volume", "gain_db": -12})
    if "stereo" in tags:
        mid = y.mean(1, keepdims=True)
        y = mid + 0.15 * (y-mid)
        ops.append({"effect": "stereo_width", "side_multiplier": 0.15})
    if "clip" in tags:
        y = np.clip(y*3, -0.85, 0.85)
        ops.append({"effect": "hard_clipping", "gain": 3, "threshold": 0.85})
    gain = min(1., .99/max(float(np.abs(y).max()), 1e-8))
    if gain < 1:
        y *= gain
        ops.append({"effect": "peak_protection", "scale": gain})
    return y, ops


def prepare():
    previous = OUT / "medley"
    old_manifest = json.loads((previous / "manifest.json").read_text("utf-8"))
    external = json.loads((PILOT / "source_mixes/provenance.json").read_text("utf-8"))
    assert len(external) == 3
    sources = [
        (name, previous / "clean" / f"{name}.wav",
         {"archive": "https://zenodo.org/records/1438309",
          "member": next(r["source_member"] for r in old_manifest if r["source_id"] == name),
          "start": next(r["source_start"] for r in old_manifest if r["source_id"] == name)})
        for name in ORIGINAL
    ]
    sources.extend((entry["name"], PILOT / "source_mixes" / f"{entry['name']}.wav", entry) for entry in external)
    for name in ("clean", "input", "A0", "A1", "v3_label", "latents"):
        (PILOT / name).mkdir(parents=True, exist_ok=True)
    rows = []
    for name, path, provenance in sources:
        raw, sample_rate = sf.read(path, dtype="float32", always_2d=True)
        assert raw.shape[1] == 2 and len(raw) == 30 * sample_rate
        if sample_rate != RATE:
            factor = gcd(RATE, sample_rate)
            raw = resample_poly(raw, RATE//factor, sample_rate//factor, axis=0)
        raw = raw[:FRAMES]
        raw *= .65 / float(np.max(np.abs(raw)))
        ref_path = PILOT / "clean" / f"{name}.wav"
        save_audio(ref_path, raw)
        x = load(ref_path, FRAMES)
        for case, (tags, prompt) in CASES.items():
            sid = f"{name}_{case}"
            altered, operations = degrade(x, tags)
            save_audio(PILOT / "input" / f"{sid}.wav", altered)
            rows.append({"sample_id": sid, "source_id": name, "case": case, "frames": FRAMES,
                         "degradations": tags, "prompt": prompt, "operations": operations, "source": provenance})
    assert len({r["sample_id"] for r in rows}) == 40
    (PILOT / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Prepared 40 clips from five MedleyDB mixes", flush=True)


def run_v3(rows):
    output = PILOT / "v3_label"

    def render(record):
        sid = record["sample_id"]
        path = output / f"{sid}.wav"
        if path.exists():
            raise ValueError(f"V3 output already exists, check previous export: {path}")
        route = process_one({"sample_id": sid, "degradation_types": "|".join(record["degradations"]),
                             "path_x": str(PILOT / "input" / f"{sid}.wav"),
                             "path_s": str(PILOT / "A0" / f"{sid}.wav")},
                            str(PILOT), str(output))
        if route not in V3_PASS | {"peq_P"}:
            raise ValueError(f"Unexpected route {route} for {sid}")
        print(f"V3 {sid}: {route}", flush=True)
        return sid, route

    torch.set_num_threads(2)
    with ThreadPoolExecutor(max_workers=3) as pool:
        routes = dict(pool.map(render, rows))
    (PILOT / "v3_routes.json").write_text(json.dumps(routes, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("prepare", "infer", "decode", "hybrid", "v3"))
    args = parser.parse_args()
    if args.task == "prepare":
        prepare()
        return
    rows = json.loads((PILOT / "manifest.json").read_text("utf-8"))
    torch.set_num_threads(4)
    audio.MEDLEY = PILOT
    {"infer": audio.infer, "decode": audio.decode, "hybrid": audio.hybrid, "v3": run_v3}[args.task](rows)


if __name__ == "__main__":
    main()
