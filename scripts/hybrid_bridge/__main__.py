"""Run the SC203 bridge with the supplied replay or a matching X / A0 pair."""

import argparse
import io
import json
from pathlib import Path
import platform
import tempfile
import time

import numpy as np
import scipy
import soundfile as sf
import torch

from .assets import pcm_sha, sha
from .engine import SR, Bridge, audio


def read_wav(data, frames=None):
    stream = io.BytesIO(data)
    y, rate = sf.read(
        stream, frames=-1 if frames is None else frames, dtype="float32", always_2d=True
    )
    if rate != SR:
        raise ValueError("Expected 44100 Hz. No automatic resampling.")
    return audio(y.T, frames)


def stats(y):
    return dict(
        peak=float(np.max(abs(y))),
        rms=float(np.sqrt(np.mean(y.astype("float64") ** 2))),
        above_full_scale=int(np.count_nonzero(abs(y) > 1)),
    )


def pcm_delta(y, ref):
    # Only the archived A1 parity check uses the original 16-bit delivery protocol.
    buf = io.BytesIO()
    sf.write(buf, np.clip(y.T, -1, 1), SR, format="WAV", subtype="PCM_16")
    buf.seek(0)
    a = sf.read(buf, dtype="int16", always_2d=True)[0]
    b = sf.read(io.BytesIO(ref), dtype="int16", always_2d=True)[0]
    if a.shape != b.shape:
        raise ValueError("Reference length differs from replay")
    delta = a.astype("int32") - b
    return dict(
        max_pcm_delta=int(abs(delta).max()),
        different_values=int(np.count_nonzero(delta)),
        evaluated_values=int(delta.size),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path)
    p.add_argument("--a0", type=Path, help="SonicMaster output corresponding to --input")
    p.add_argument("--frames", type=int, help="Explicit common frame count from the pair manifest")
    p.add_argument("--out", type=Path, required=True, help="A new directory")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--threads", type=int, default=3)
    args = p.parse_args()
    if bool(args.input) != bool(args.a0) or (args.frames is not None and not args.input):
        p.error("Use both --input and --a0, or neither for the fixed example")
    if args.frames is not None and args.frames < SR:
        p.error("At least 44100 frames are required")
    if args.out.exists():
        p.error("Output already exists")
    if args.threads < 1:
        p.error("--threads must be positive")
    torch.set_num_threads(args.threads)
    torch.manual_seed(0)
    bridge = Bridge(args.device)
    kit = bridge.kit
    if args.input:
        data = [args.input.read_bytes(), args.a0.read_bytes()]
        frames, sample = args.frames, args.input.stem
    else:
        data = [kit.assets["example/" + f] for f in ("input.wav", "A0.wav")]
        frames, sample = kit.info["frames"], kit.info["id"]
    x, s = [read_wav(b, frames) for b in data]
    start = time.perf_counter()
    arms, trace = bridge.run(x, s, verify=True)
    arms["route_only"] = arms[trace["route"].split("_")[0]]
    receipt = dict(
        sample=sample,
        frames=x.shape[1],
        sample_rate=SR,
        channels=2,
        device=args.device,
        python=platform.python_version(),
        torch=str(torch.__version__),
        numpy=np.__version__,
        scipy=scipy.__version__,
        soundfile=sf.__version__,
        seconds=time.perf_counter() - start,
        threads=args.threads,
        trace=trace,
        sha256={**bridge.hashes, "input": sha(data[0]), "A0": sha(data[1])},
        signals={},
    )
    if not args.input:
        receipt["v4_reference"] = pcm_delta(arms["v4"], kit.assets["example/A1_reference.flac"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as stage:
        folder = Path(stage) / "export"
        folder.mkdir()
        for name, y in dict(input=x, A0=s, **arms).items():
            file = folder / (name + ".wav")
            sf.write(file, y.T, SR, subtype="FLOAT")
            raw = file.read_bytes()
            digest = pcm_sha(y)
            if pcm_sha(read_wav(raw)) != digest:
                raise ValueError(f"Float output mismatch for {name}")
            receipt["signals"][name] = stats(y) | {"sha256": sha(raw), "pcm_sha256": digest}
        out = json.dumps(receipt, indent=2, allow_nan=False)
        (folder / "run.json").write_text(out + "\n", encoding="utf-8")
        folder.rename(args.out)
    print(out)


if __name__ == "__main__":
    main()
