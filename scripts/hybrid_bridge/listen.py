"""Make a single-file, offline Web Audio comparison of the public replay."""

import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from .assets import Replay, pcm_sha, sha
from .engine import ARMS, STRENGTHS, accept_v3

NAMES = [
    ("v3", "V3", "Trước EQ_M2"),
    ("v3_eq_m2", "V3 + EQ_M2", "Mức đầy đủ"),
    ("v3_eq_m2_half", "V3 + EQ_M2", "Mức một nửa"),
    ("v4", "V4", "Trước EQ_M2"),
    ("v4_eq_m2", "V4 + EQ_M2", "Mức đầy đủ"),
    ("v4_eq_m2_half", "V4 + EQ_M2", "Mức một nửa"),
    ("input", "Đầu vào", "Bản suy hao"),
    ("input_eq_m2", "Đầu vào + EQ_M2", "Mức đầy đủ"),
    ("input_eq_m2_half", "Đầu vào + EQ_M2", "Mức một nửa"),
    ("A0", "SonicMaster", "Bản A0 dùng chung"),
]


def verify_audio(folder, info, expected=ARMS, *, controllers=STRENGTHS):
    kit = Replay()
    if (
        info["sample"] != kit.info["id"]
        or info["sample_rate"] != 44100
        or info["frames"] != kit.info["frames"]
        or info["channels"] != 2
    ):
        raise ValueError("Only the bundled replay may be packaged here")
    tr, signals = info["trace"], info["signals"]
    if (
        set(signals) != set(expected)
        or tr["controllers"] != controllers
        or tr["v3_source"] != ("DSP" if accept_v3(tr["v3"]) else "A0")
    ):
        raise ValueError("Invalid replay configuration")
    for key in expected:
        raw = (folder / (key + ".wav")).read_bytes()
        if sha(raw) != signals[key]["sha256"]:
            raise ValueError(f"Unverified file {key}")
        data, rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
        if (
            rate != 44100
            or data.shape != (info["frames"], 2)
            or not np.isfinite(data).all()
            or pcm_sha(data.T) != signals[key]["pcm_sha256"]
            or float(np.max(abs(data))) != signals[key]["peak"]
            or not np.isclose(
                np.sqrt(np.mean(data.astype("float64") ** 2)),
                signals[key]["rms"],
                rtol=1e-12,
                atol=1e-14,
            )
        ):
            raise ValueError(f"Unmatched signal {key}")
        if key in ("input", "A0"):
            source = kit.assets["example/" + key + ".wav"]
            ref, _ = sf.read(
                io.BytesIO(source),
                frames=info["frames"],
                dtype="float32",
                always_2d=True,
            )
            if sha(source) != info["sha256"][key] or not np.array_equal(data, ref):
                raise ValueError("Different audio from bundled replay")
    if tr["v3_source"] == "A0" and signals["v3"]["pcm_sha256"] != signals["A0"]["pcm_sha256"]:
        raise ValueError("Invalid V3 fallback")


def encode(folder, info, names):
    gain = 0.9 / max(d["peak"] for d in info["signals"].values())
    rows = []
    for name, label, sub in names:
        path = folder / (name + ".wav")
        y, sr = sf.read(path)
        buf = io.BytesIO()
        sf.write(buf, y * gain, sr, format="FLAC", subtype="PCM_16")
        env = [round(float(np.max(abs(x))), 4) for x in np.array_split(y * gain, 265)]
        rows.append(
            dict(
                title=label,
                sub=sub,
                key=name,
                rms=info["signals"][name]["rms"],
                env=env,
                data=base64.b64encode(buf.getvalue()).decode(),
            )
        )
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", type=Path)
    p.add_argument("html", type=Path)
    args = p.parse_args()
    info = json.loads((args.audio / "run.json").read_text())
    verify_audio(args.audio, info)
    rows = encode(args.audio, info, NAMES)
    template = Path(__file__).with_name("listen.html").read_text(encoding="utf-8")
    args.html.write_text(
        template.replace("/*DATA*/[]", json.dumps(rows, ensure_ascii=False)),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
