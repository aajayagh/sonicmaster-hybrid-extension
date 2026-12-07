"""Unchanged DSP and PCM helpers from a1_followup_{dev,medley,medley_extended} at 1a47f1c."""
import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, sosfilt

RATE = 44100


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


def save_audio(path, samples):
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) > 1.0:
        raise ValueError(f"Invalid audio: {path}")
    provisional = path.with_suffix(".tmp")
    sf.write(provisional, samples, RATE, format="WAV", subtype="PCM_16")
    provisional.replace(path)


def make_reverb(samples):
    """Stereo early reflections plus exponentially decaying diffuse tail."""
    rng = np.random.default_rng(4122)
    time_axis = np.arange(RATE, dtype=np.float64) / RATE
    tail = rng.standard_normal((RATE, 2)) * np.exp(-time_axis[:, None] * np.log(1000) / 0.60)
    tail[:int(0.025*RATE)] = 0
    tail *= (0.36 / np.linalg.norm(tail, axis=0))[None, :]
    tail[0] = 1
    tail[int(.040*RATE), 0] += .30
    tail[int(.056*RATE), 1] += .30
    return fftconvolve(samples, tail, axes=0)[:len(samples)].astype("float32")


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


def degrade(x, tags):
    y = x.copy()
    ops = []
    if "mix" in tags:
        y = make_reverb(y)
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
