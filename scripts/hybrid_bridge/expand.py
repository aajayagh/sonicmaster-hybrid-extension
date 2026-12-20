"""Render independently paired versions or post-process a batch of named restorations."""

import argparse
import json
import re
import tempfile
from pathlib import Path

import soundfile as sf
import torch

from hyb_Dbranch_handoff.src import eq_m2
from .__main__ import read_wav, stats, pcm_delta
from .assets import pcm_sha, sha, controllers
from .engine import Bridge, SR, STRENGTHS
from .evaluate import cohort
from .versions import HEAD_SHA, global_head, phase_versions, labelled, variants

# SonicMasterdataset.jsonl at 04cc0dd51ff748b41373308d9ee152796c840233.
PUBLIC_ID = "1027669_deg1"
PUBLIC_TAGS = ("clarity",)


def save(out, signals, receipt):
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp) / "audio"
        folder.mkdir()
        info = {}
        for name, y in signals.items():
            f = folder / (name + ".wav")
            sf.write(f, y.T, SR, subtype="FLOAT")
            raw = f.read_bytes()
            digest = pcm_sha(y)
            if pcm_sha(read_wav(raw)) != digest:
                raise ValueError("WAV round trip failed")
            info[name] = dict(**stats(y), sha256=sha(raw), pcm_sha256=digest)
        receipt.update(sample_rate=SR, channels=2, signals=info)
        (folder / "run.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
        folder.rename(out)


def named(items):
    """Restrict filenames and prevent one version from overwriting any other arm."""
    sources = {}
    names = set()
    for entry in items:
        key, sep, path = entry.partition("=")
        if not sep or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}", key) or not path:
            raise ValueError("Use --rendered version=path.wav")
        reserved = {key.lower(), *(key.lower() + "_" + tag for tag in STRENGTHS)}
        if names & reserved:
            raise ValueError("Duplicate name or derivative")
        names |= reserved
        sources[key] = Path(path)
    return sources


def batch(items, out):
    with tempfile.TemporaryDirectory() as tmp:
        hashes = controllers(Path(tmp))
        eq_m2.configure("cpu", Path(tmp))
    inputs = {}
    outputs = {}
    for key, path in named(items).items():
        raw = path.read_bytes()
        inputs[key] = sha(raw)
        outputs.update(variants({key: read_wav(raw)}))
    save(
        out,
        outputs,
        dict(sample="provided", inputs=inputs, sha256=hashes, controllers=STRENGTHS),
    )


def render(args):
    b = Bridge()
    head = global_head(args.head, b.device) if args.head else None
    tags = None
    reference = False
    if args.data:
        row = next((r for r in cohort() if r["sample_id"] == args.sample_id), None)
        if row is None:
            raise ValueError("Unknown Dev clip")
        sid, frames, tags = row["sample_id"], row["frames"], row["degradations"]
        pair = [(args.data / f"{sid}_{role}.wav").read_bytes() for role in ("input", "A0")]
        if any(sha(raw) != row["sha256"][k] for raw, k in zip(pair, ("input", "A0"))):
            raise ValueError("Dev source mismatch")
    elif args.input:
        sid, frames = "custom", args.frames
        pair = [p.read_bytes() for p in (args.input, args.a0)]
    else:
        sid, frames = b.kit.info["id"], b.kit.info["frames"]
        if sid != PUBLIC_ID:
            raise ValueError("Unknown replay")
        pair = [b.kit.assets["example/" + k + ".wav"] for k in ("input", "A0")]
        tags = PUBLIC_TAGS
        reference = True
    x, s = [read_wav(raw, frames) for raw in pair]
    main, trace = b.run(x, s, verify=True)
    parents = {"A0": s}
    if tags:
        labels, trace["labels"] = labelled(x, s, tags, sid, args.stems)
        parents.update(labels)
    phases, trace["phase"] = phase_versions(b, x, s, head)
    parents.update(phases)
    sources = dict(b.hashes, input=sha(pair[0]), A0=sha(pair[1]))
    if head is not None:
        sources["global_head.pt"] = HEAD_SHA
    receipt = dict(
        sample=sid,
        frames=x.shape[-1],
        sha256=sources,
        trace=trace,
        degradations=tags,
        threads=2,
        torch=str(torch.__version__),
    )
    if reference:
        receipt["v4_reference"] = pcm_delta(
            main["v4"], b.kit.assets["example/A1_reference.flac"]
        )
    save(args.out, {"input": x, **main, **dict(variants(parents))}, receipt)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--head", type=Path, help="Verified V4-8 global_head.pt to add Global")
    p.add_argument(
        "--rendered",
        action="append",
        help="Repeat NAME=FILE for existing stereo 44.1 kHz outputs",
    )
    p.add_argument("--data", type=Path, help="Verified Dev files")
    p.add_argument("--sample-id")
    p.add_argument("--stems", type=Path)
    p.add_argument("--input", type=Path)
    p.add_argument("--a0", type=Path)
    p.add_argument("--frames", type=int)
    args = p.parse_args()
    if args.out.exists():
        p.error("Choose a fresh output directory")
    if (
        bool(args.input) != bool(args.a0)
        or bool(args.data) != bool(args.sample_id)
        or (args.frames is not None and (not args.input or args.frames < SR))
        or (args.stems and not args.data)
        or (args.head and args.rendered)
        or sum(map(bool, (args.rendered, args.data, args.input))) > 1
    ):
        p.error("Choose one mode: replay, Dev ID, input/A0 pair, or named WAVs")
    torch.set_num_threads(2)
    torch.manual_seed(0)
    if args.rendered:
        batch(args.rendered, args.out)
    else:
        render(args)
    info = json.loads((args.out / "run.json").read_text())
    print(args.out, len(info["signals"]), "signals:", ", ".join(info["signals"]))


if __name__ == "__main__":
    main()
