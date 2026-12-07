"""Export DSP-only and vocal-mask control arms on the matched Dev manifest."""
from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import istft, sosfilt, stft
from scipy.ndimage import uniform_filter1d

from scripts.extension.branch_r import estimate_lag_samples
from scripts.extension.mask import compute_separator_mask

ROOT = Path(__file__).resolve().parents[2]
V4 = ROOT / "artifacts/10_extension/v4"
OUT = V4 / "a1_followup"
DRIVE = Path("G:/My Drive/SonicMaster_Reproducing/artifacts/10_extension")
A1 = V4 / "matched_dev_v4_8_a1_deadzone/out_wav"
REVERB = {"small", "big", "mix", "real"}
SHELVES = {
    "bright": ("high", 6000, 10), "dark": ("high", 6000, -10),
    "airy": ("high", 10000, 15), "warm": ("low", 400, 13),
    "boom": ("low", 120, 15), "clarity": ("high", 4000, 8),
}
RATE = 44100
FFT = 2048
HOP = 512


def load(path, frames):
    samples, rate = sf.read(path, frames=frames, dtype="float32", always_2d=True)
    if rate != RATE or len(samples) != frames or samples.shape[1] not in (1, 2):
        raise ValueError(f"Unexpected support: {path} {rate} {samples.shape} expected {frames}")
    return samples if samples.shape[1] == 2 else np.repeat(samples, 2, axis=1)


def db_gain(db):
    return 10.0 ** (db / 20)


def eq(samples, kind, freq, gain_db, q=0.707):
    """Cookbook biquad with fixed physical-unit settings."""
    amplitude = np.sqrt(db_gain(gain_db))
    omega = 2 * np.pi * freq / RATE
    cosine = np.cos(omega)
    alpha = np.sin(omega) / (2 * q)
    above, below = amplitude + 1, amplitude - 1
    root = 2 * np.sqrt(amplitude) * alpha
    if kind == "low":
        b = amplitude * np.array([above - below*cosine + root, 2*(below - above*cosine), above - below*cosine - root])
        a = np.array([above + below*cosine + root, -2*(below + above*cosine), above + below*cosine - root])
    elif kind == "high":
        b = amplitude * np.array([above + below*cosine + root, -2*(below + above*cosine), above + below*cosine - root])
        a = np.array([above - below*cosine + root, 2*(below - above*cosine), above - below*cosine - root])
    else:
        b = np.array([1 + alpha*amplitude, -2*cosine, 1 - alpha*amplitude])
        a = np.array([1 + alpha/amplitude, -2*cosine, 1 - alpha/amplitude])
    return sosfilt(np.r_[b/a[0], a/a[0]][None, :], samples, axis=0).astype("float32")


def dsp(samples, labels):
    """Use only x and the names of applied effects, with no paired target."""
    tags = set(labels)
    result = samples
    applied = []
    # Reverse amplitude/stereo effects, EQ, then dynamics. Unsupported tags are logged.
    if "volume" in tags:
        result = result * db_gain(6)
        applied.append("volume")
    if "stereo" in tags:
        mid = result.mean(axis=1, keepdims=True)
        side = result - mid
        if np.sqrt(np.mean(side ** 2)) > 1e-5:
            result = mid + 1.5 * side
            applied.append("stereo")
    for tag, settings in SHELVES.items():
        if tag in tags:
            result = eq(result, *settings)
            applied.append(tag)
    if "mud" in tags:
        result = eq(result, "peak", 320, -8, q=0.9)
        applied.append("mud")
    if tags & {"comp", "punch"}:
        time_step = RATE // 100
        padded = np.pad(result, ((0, (-len(result)) % time_step), (0, 0)))
        envelope = np.sqrt(np.mean(padded.reshape(-1, time_step, 2) ** 2, axis=(1, 2)))
        short = 20 * np.log10(envelope + 1e-5)
        long = uniform_filter1d(short, size=17, mode="nearest")
        scale = np.interp(np.arange(len(result)), np.arange(len(short))*time_step+time_step/2,
                          np.clip(0.35*(short-long), -3, 3))
        result = result * db_gain(scale[:, None])
        applied.extend(sorted(tags & {"comp", "punch"}))
    if applied:
        result = result * min(1.0, 0.99 / max(float(np.max(np.abs(result))), 1e-12))
    return result.astype("float32"), applied


def save_audio(path, samples):
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) > 1.0:
        raise ValueError(f"Invalid audio: {path}")
    provisional = path.with_suffix(".tmp")
    sf.write(provisional, samples, RATE, format="WAV", subtype="PCM_16")
    provisional.replace(path)


def export_dsp(record):
    sid, frames = record["sample_id"], record["frames"]
    x = load(ROOT / record["paths"]["input"], frames)
    y, applied = dsp(x, record["degradations"])
    save_audio(OUT / "dsp_only/out_wav" / f"{sid}.wav", y)
    return {"sample_id": sid, "applied": applied,
            "unsupported": sorted(set(record["degradations"]) - set(applied))}


def shift(samples, lag):
    if lag == 0:
        return samples
    aligned = np.zeros_like(samples)
    if lag > 0:
        aligned[:-lag] = samples[lag:]
    else:
        aligned[-lag:] = samples[:lag]
    return aligned


def export_vocal(record):
    sid, frames = record["sample_id"], record["frames"]
    x = load(ROOT / record["paths"]["input"], frames)
    a0 = load(ROOT / record["paths"]["A0"], frames)
    a1 = load(A1 / f"{sid}.wav", frames)
    lag, _ = estimate_lag_samples(x, a0, max_lag=512)
    a0 = shift(a0, lag)
    stem_dir = DRIVE / "kaggle_kernel_p1_out/out/dev_stems_flac"
    v = shift(load(stem_dir / f"{sid}_voc.flac", frames), lag)
    a = shift(load(stem_dir / f"{sid}_acc.flac", frames), lag)
    mask = compute_separator_mask(v, a, clamp_min=0.0, clamp_max=1.0)
    weights = mask.mean(axis=(1, 2))
    _, _, z0 = stft(a0.T, fs=RATE, nperseg=FFT, noverlap=FFT-HOP)
    _, _, z1 = stft(a1.T, fs=RATE, nperseg=FFT, noverlap=FFT-HOP)
    for arm, weight in (("vocal_mask", mask), ("constant_mix", weights[:, None, None])):
        z = z1 + weight * (z0-z1)
        _, result = istft(z, fs=RATE, nperseg=FFT, noverlap=FFT-HOP)
        save_audio(OUT / f"vocal/{arm}" / f"{sid}.wav", np.clip(result.T[:frames], -1, 32767/32768))
    return {"sample_id": sid, "lag_a0": lag, "mean_mask_l": float(weights[0]), "mean_mask_r": float(weights[1])}


def choose_vocal(records):
    with (DRIVE / "inputs_manifest.csv").open(encoding="utf-8", newline="") as f:
        vocals = {r["sample_id"]: r["vocalinstrumental"] for r in csv.DictReader(f) if r["split_ext"] == "dev"}
    selected = []
    explicit = {"vocal", "instrumental"}
    if not explicit <= set(vocals.values()):
        raise ValueError(set(vocals.values()))
    groups = {
        "vocal_imbalance": lambda tags, kind: "vocal" in tags,
        "vocal_reverb": lambda tags, kind: kind == "vocal" and bool(tags & REVERB),
        "vocal_clipping": lambda tags, kind: kind == "vocal" and "clip" in tags,
        "other_vocal": lambda tags, kind: kind == "vocal" and not (tags & (REVERB | {"clip", "vocal"})),
        "instrumental": lambda tags, kind: kind == "instrumental",
    }
    chosen = set()
    for group, rule in groups.items():
        sources = set()
        for record in records:
            sid = record["sample_id"]
            source = record["source_id"]
            if sid in chosen or not rule(set(record["degradations"]), vocals[sid]):
                continue
            if group != "vocal_imbalance" and (source in sources or len(sources) >= 12):
                continue
            chosen.add(sid)
            sources.add(source)
            selected.append({**record, "vocal_group": group})
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=("dsp", "vocal"))
    args = parser.parse_args()
    records = json.loads((V4 / "matched_dev_recheck/manifest.json").read_text(encoding="utf-8"))
    assert len(records) == 280 and len({r["source_id"] for r in records}) == 40
    if args.arm == "dsp":
        folder = OUT / "dsp_only"
        (folder / "out_wav").mkdir(parents=True, exist_ok=True)
        render = export_dsp
    else:
        records = choose_vocal(records)
        folder = OUT / "vocal"
        for name in ("vocal_mask", "constant_mix"):
            (folder / name).mkdir(parents=True, exist_ok=True)
        render = export_vocal
        (folder / "manifest.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    details = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i, item in enumerate(pool.map(render, records), 1):
            details.append(item)
            if i % 20 == 0 or i == len(records):
                print(args.arm, i, "/", len(records), flush=True)
    (folder / "export.json").write_text(json.dumps(details, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
