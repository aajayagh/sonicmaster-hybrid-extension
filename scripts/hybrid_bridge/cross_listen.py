"""Render V3/V4 with four alternatives, and package only the checked public example."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch

from .__main__ import read_wav, stats
from .assets import ROOT, pcm_sha, sha
from .cross_report import TREATMENT_ORDER
from .cross_score import PARENTS, cross, write_wavs
from .engine import STRENGTHS, Bridge
from .expanded_report import NAMES, require
from .listen import encode, verify_audio

PIN = ROOT / "docs/integration/four/sample.json"
TRACKS = [
    (p + ("_" + mode.lower() if mode else ""), NAMES[p], mode or "Bản gốc")
    for p in PARENTS
    for mode in ("", *TREATMENT_ORDER)
]


def render(out, pair=None, frames=None):
    require(not out.exists(), "Use a new audio directory")
    torch.set_num_threads(2)
    torch.manual_seed(0)
    bridge = Bridge()
    if pair is None:
        inputs = {k: bridge.kit.assets["example/" + k + ".wav"] for k in ("input", "A0")}
        frames = bridge.kit.info["frames"]
        sample = bridge.kit.info["id"]
    else:
        inputs = {k: path.read_bytes() for k, path in zip(("input", "A0"), pair, strict=True)}
        sample = "custom"
    xy = {k: read_wav(data, frames) for k, data in inputs.items()}
    bases, trace = bridge.parents(xy["input"], xy["A0"])
    signals = {**xy, **bases, **cross(bases)}
    info = dict(
        sample=sample,
        frames=xy["input"].shape[1],
        sample_rate=44100,
        channels=2,
        sha256={**bridge.hashes, **{k: sha(v) for k, v in inputs.items()}},
        trace={
            **trace,
            "controllers": {
                "eq_m2": STRENGTHS["eq_m2"],
                **{k.lower(): k for k in TREATMENT_ORDER if k != "EQ_M2"},
            },
        },
        signals={},
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "render"
        write_wavs(stage, signals)
        for k, y in signals.items():
            info["signals"][k] = {
                **stats(y),
                "pcm_sha256": pcm_sha(y),
                "sha256": sha((stage / (k + ".wav")).read_bytes()),
            }
        if pair is None:
            anchor = json.loads((ROOT / "docs/integration/expanded/sample.json").read_text())
            for k in ("input", "A0", "v3", "v4", "v3_eq_m2", "v4_eq_m2"):
                require(
                    anchor["signals"][k]["pcm_sha256"] == info["signals"][k]["pcm_sha256"],
                    "Changed public replay: " + k,
                )
        (stage / "run.json").write_text(json.dumps(info, indent=2, allow_nan=False) + "\n")
        stage.rename(out)
    return info


def receipt(info):
    return {
        "sample": info["sample"],
        "frames": info["frames"],
        "assets": info["sha256"],
        "pcm_sha256": {k: v["pcm_sha256"] for k, v in info["signals"].items()},
    }


def package(folder, html):
    info = json.loads((folder / "run.json").read_text())
    require(
        receipt(info) == json.loads(PIN.read_text()),
        "Only the verified public replay is allowed",
    )
    verify_audio(
        folder,
        info,
        ["input", "A0", *[k for k, _, _ in TRACKS]],
        controllers={m.lower(): m for m in TREATMENT_ORDER},
    )
    tracks = encode(folder, info, TRACKS)
    means = json.loads((PIN.parent / "summary.json").read_text())["means"]
    lookup = {r["method"]: r for r in means}
    for t in tracks:
        t["mean"] = lookup[t["key"]]
    template = Path(__file__).with_name("cross.html").read_text()
    html.write_text(
        template.replace(
            "/*DATA*/[]",
            json.dumps(tracks, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--a0", type=Path)
    parser.add_argument("--frames", type=int)
    parser.add_argument("--html", type=Path)
    a = parser.parse_args()
    if bool(a.input) != bool(a.a0) or a.frames is not None and not a.input:
        parser.error("Use a matching input and A0 or the bundled replay")
    if a.html and (a.input or a.html.exists()):
        parser.error("Use a new HTML path with the fixed public replay")
    render(a.out, (a.input, a.a0) if a.input else None, a.frames)
    if a.html:
        package(a.out, a.html)
