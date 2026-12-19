"""Make a single-file, offline Web Audio comparison of the public replay."""

import argparse
import base64
import io
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from .assets import pcm_sha, sha

NAMES = [
    ("input", "Đầu vào", "Bản suy hao EQ"),
    ("A0", "SonicMaster", "Bản tham chiếu A0"),
    ("v3", "Hybrid V3", "EQ và xử lý phổ"),
    ("v4", "Hybrid V4", "V4-8 A1"),
    ("d028", "D028", "EQ/M2 trên đầu vào"),
    ("v3_d028", "V3 + D028", "DSP rồi mastering"),
    ("v4_d028", "V4 + D028", "Lọc phổ rồi mastering"),
]


def verify_audio(folder, info):
    track = info["trace"]["route"]
    if track not in ("v3_d028", "v4_d028"):
        raise ValueError("Unknown route")
    signals = info["signals"]
    for key in [r[0] for r in NAMES] + ["hybrid", "route_only"]:
        raw = (folder / (key + ".wav")).read_bytes()
        if sha(raw) != signals[key]["sha256"]:
            raise ValueError(f"Unverified file {key}")
        data, rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
        if (
            rate != 44100
            or data.shape != (info["frames"], 2)
            or pcm_sha(data.T) != signals[key]["pcm_sha256"]
        ):
            raise ValueError(f"Unmatched signal {key}")
    for alias, source in [("hybrid", track), ("route_only", track.split("_")[0])]:
        if signals[alias]["pcm_sha256"] != signals[source]["pcm_sha256"]:
            raise ValueError(f"Route mismatch for {alias}")
    return track


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", type=Path)
    p.add_argument("html", type=Path)
    args = p.parse_args()
    info = json.loads((args.audio / "run.json").read_text())
    if info["sample"] != "1027669_deg1" or info["sample_rate"] != 44100:
        raise ValueError("Only the bundled replay may be packaged here")
    track = verify_audio(args.audio, info)
    gain = 0.9 / max(d["peak"] for d in info["signals"].values())
    rows = []
    for name, label, sub in NAMES:
        path = args.audio / (name + ".wav")
        y, sr = sf.read(path)
        buf = io.BytesIO()
        sf.write(buf, y * gain, sr, format="FLAC", subtype="PCM_16")
        env = [round(float(np.max(abs(x))), 4) for x in np.array_split(y, 265)]
        rows.append(
            dict(
                title=label,
                sub=sub,
                chosen=track == name,
                rms=info["signals"][name]["rms"],
                env=env,
                data=base64.b64encode(buf.getvalue()).decode(),
            )
        )
    template = Path(__file__).with_name("listen.html").read_text(encoding="utf-8")
    args.html.write_text(
        template.replace("/*DATA*/[]", json.dumps(rows, ensure_ascii=False)), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
