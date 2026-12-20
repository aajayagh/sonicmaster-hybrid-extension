"""Replay V5 B from X and the original unaligned SonicMaster output A0."""
import argparse
import hashlib
import io
import json
from contextlib import ExitStack
from pathlib import Path
import zipfile

import numpy as np
import soundfile as sf
import torch
import torch.nn.functional as F

from .v4_alignment import align_teacher_to_input
from .v4_models import compute_track_norm
from .v5_3_core import FrozenB0, audio, mix
from .v5_envbp_fusion import _blocks, _gain, _gate, _ms, _ratio

SR = 44100
FRAMES = 1320960
CONFIRM_SHA256 = "2dd9808a812324b0abc98ccba1115388eee564750f8b8aefa98c981fef8c0b13"


def load(device):
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    return FrozenB0.load(device)


def wide_mask(s):
    q = _gate(s)
    wide = -F.max_pool1d(-q, kernel_size=7, stride=1, padding=3)
    return F.interpolate(wide, size=s.size(-1), mode="linear", align_corners=False)


@torch.inference_mode()
def render(net, x, teacher):
    """Channel-last float audio. Align S exactly once, before normalization."""
    if x.shape != teacher.shape or x.ndim != 2 or x.shape[1] != 2:
        raise ValueError("Expected two matching arrays of shape (samples, 2)")
    n = len(x)
    if n < SR or not np.isfinite(x).all() or not np.isfinite(teacher).all():
        raise ValueError("Need at least one second of finite samples")
    x, teacher = x.astype(np.float32, copy=False), teacher.astype(np.float32, copy=False)
    aligned = align_teacher_to_input(x.T.copy(), teacher.T.copy())
    device = next(net.parameters()).device
    x, s = [torch.from_numpy(a.copy())[None].to(device) for a in (x.T, aligned)]
    xn, sn, scale, stats = compute_track_norm(x, s)
    starts, pad, size = _blocks(n, 8 * SR, 4 * SR)
    if pad:
        xn, sn = [F.pad(t, (pad, pad), mode="reflect") for t in (xn, sn)]
    win = torch.hann_window(size, device=device) if pad else x.new_ones(size)
    acc = x.new_zeros(1, 2, n + 2 * pad)
    weight = x.new_zeros(n + 2 * pad)
    for start in starts:
        sl = slice(start, start + size)
        b = net.parts(xn[..., sl], sn[..., sl], stats)
        acc[..., sl] += win * audio(mix(b, b.u, b.u), size)
        weight[sl] += win
    raw = acc[..., pad:pad+n] / weight[pad:pad+n] * scale
    z = _ms(raw * _ratio(raw, s))
    wet = audio(z * _gain(z, _ms(s), 0.5), n)
    pre = wet * _ratio(wet, s)
    mask = wide_mask(s)
    y = mask * pre.clamp(-1, 1) + (1 - mask) * s
    if not torch.isfinite(y).all():
        raise FloatingPointError("Non-finite V5 B output")
    return y[0].T.contiguous().cpu().numpy()


def read_audio(path, frames=-1):
    data, rate = sf.read(path, frames=frames, dtype="float32", always_2d=True)
    if rate != SR or data.shape[1] not in (1, 2) or (frames > 0 and len(data) != frames):
        raise ValueError(f"Expected 44.1 kHz mono/stereo with requested length, got {rate} Hz {data.shape}")
    return np.repeat(data, 2, axis=1) if data.shape[1] == 1 else data


def save(path, y):
    fmt = {".flac": "FLAC", ".wav": "WAV"}.get(path.suffix.lower())
    if not fmt:
        raise ValueError("Use a .flac or .wav output")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        sf.write(stream, y, SR, format=fmt, subtype="PCM_24")
    print(f"B | {len(y)} frames | {path}", flush=True)


def confirm(net, manifest, output, shard, limit):
    """Read the original Confirm layout without clean files or scorer weights."""
    root = manifest.parent
    payload = manifest.read_bytes()
    if hashlib.sha256(payload).hexdigest() != CONFIRM_SHA256:
        raise ValueError("Expected the original Confirm kaggle_manifest.json")
    rows = json.loads(payload)
    sources = sorted({r["source_id"] for r in rows})
    if len(sources) != 280 or len(rows) != 1960 or len({r["sample_id"] for r in rows}) != 1960:
        raise ValueError("Expected the 1960-ID Confirm manifest")
    index = {name: i % 4 for i, name in enumerate(sources)}
    count = 0
    for lane in range(4) if shard is None else [shard]:
        archive = root / f"audio-{lane}.zip"
        with ExitStack() as stack:
            arc = stack.enter_context(zipfile.ZipFile(archive)) if archive.exists() else None
            for r in rows:
                if index[r["source_id"]] != lane:
                    continue
                sid = r["sample_id"]
                if not sid.replace("_", "").isalnum() or r["frames"] != FRAMES:
                    raise ValueError(f"Unexpected ID or length for {sid!r}")
                dest = output / (sid + ".flac")
                if dest.exists():
                    raise FileExistsError(dest)
                pair = []
                for name in ("input", "A0"):
                    member = r["paths"][name]
                    if arc:
                        data = arc.read(member)
                    else:
                        path = root / f"audio-{lane}" / member
                        if not path.exists():
                            path = root / member
                        if not path.resolve().is_relative_to(root.resolve()):
                            raise ValueError("Audio path outside dataset")
                        data = path.read_bytes()
                    if hashlib.sha256(data).hexdigest() != r["sha256"][name]:
                        raise ValueError(f"Digest mismatch for {sid} {name}")
                    pair.append(read_audio(io.BytesIO(data), FRAMES))
                save(dest, render(net, *pair))
                count += 1
                if limit and count >= limit:
                    return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda" if torch.cuda.is_available() else "cpu")
    modes = parser.add_subparsers(dest="mode", required=True)
    pair = modes.add_parser("pair", help="Render a single input and A0 pair")
    for name in ("input", "a0", "output"):
        pair.add_argument(name, type=Path)
    pair.add_argument("--benchmark", action="store_true", help="Read the first 1,320,960 samples as in Val/Confirm")
    batch = modes.add_parser("confirm", help="Render the private Confirm manifest or one shard")
    batch.add_argument("manifest", type=Path)
    batch.add_argument("output", type=Path)
    batch.add_argument("--shard", choices=range(4), type=int)
    batch.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.mode == "pair":
        if args.output.exists():
            raise FileExistsError(args.output)
        n = FRAMES if args.benchmark else -1
        x, s = read_audio(args.input, n), read_audio(args.a0, n)
        save(args.output, render(load(args.device), x, s))
    else:
        if args.limit is not None and args.limit < 1:
            parser.error("--limit must be positive")
        confirm(load(args.device), args.manifest, args.output, args.shard, args.limit)


if __name__ == "__main__":
    main()
