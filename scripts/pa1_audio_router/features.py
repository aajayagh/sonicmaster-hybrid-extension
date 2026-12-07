"""Extract router features from paired audio, independent of paths and metadata."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import soundfile as sf
from scipy.signal import welch

BAND_EDGES = (20, 60, 200, 500, 2000, 4000, 6000, 10000, 20000)


def describe(wave, rate):
    rms = np.sqrt(np.mean(np.square(wave, dtype=np.float64)))
    mid = wave.mean(axis=1)
    side = (wave[:, 0] - wave[:, 1]) * 0.5
    width = 10 * np.log10((np.mean(side ** 2) + 1e-12) / (np.mean(mid ** 2) + 1e-12))
    size = min(len(wave), max(1, round(rate * 0.05)))
    blocks = wave[:len(wave) // size * size].reshape(-1, size, 2)
    energy_db = 10 * np.log10(np.mean(blocks ** 2, axis=(1, 2)) + 1e-12)
    low, high = np.percentile(energy_db, [10, 90])
    freqs, power = welch(wave, fs=rate, nperseg=min(4096, len(wave)), axis=0)
    power = power.mean(axis=1)
    total = power.sum()
    bands = [10 * np.log10((power[(freqs >= lower) & (freqs < upper)].sum() + 1e-12) /
                            (total + 1e-12)) for lower, upper in zip(BAND_EDGES, BAND_EDGES[1:])]
    return [20 * np.log10(rms + 1e-9), width, high - low, *bands]


def features(x, s, rate):
    length = min(len(x), len(s))
    if length < 2 or x.shape[1] != 2 or s.shape[1] != 2 or rate != 44100:
        raise ValueError("Expected aligned stereo audio sampled at 44.1 kHz.")
    a = np.asarray(describe(x[:length], rate))
    b = np.asarray(describe(s[:length], rate))
    return np.concatenate((a, b, b - a))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("sonicmaster", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    x, rate_x = sf.read(args.input, dtype="float32", always_2d=True)
    s, rate_s = sf.read(args.sonicmaster, dtype="float32", always_2d=True)
    if rate_x != rate_s:
        parser.error("Sample rates differ.")
    start = perf_counter()
    values = features(x, s, rate_x)
    elapsed = perf_counter() - start
    assert np.isfinite(values).all()
    assert np.array_equal(values, features(x.copy(), s.copy(), rate_x))
    args.output.write_text(json.dumps({"seconds_excluding_io": elapsed, "features": values.tolist(),
                                       "same_samples_same_features": True}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
