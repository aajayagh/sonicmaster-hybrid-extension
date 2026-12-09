"""Evaluate the Base-CTF volume guard after matching the aligned teacher's stereo RMS."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from scripts.extension.v4_alignment import align_teacher_to_input
from scripts.extension.v5_core import V5BaseCTFNet
from scripts.extension.v5_lock_confirm import ROOT, OUT, sha256

DEV = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
V5 = OUT.parent


def audio(path, frames, digest):
    if sha256(path) != digest:
        raise ValueError(f"SHA-256 mismatch: {path}")
    y, sr = sf.read(path, frames=frames, dtype="float32", always_2d=True)
    if sr != 44100 or y.shape[0] != frames or y.shape[1] not in (1, 2) or not np.isfinite(y).all():
        raise ValueError(f"Invalid audio: {path}")
    return np.repeat(y, 2, axis=1) if y.shape[1] == 1 else y


def pcm16(y):
    buf = io.BytesIO()
    sf.write(buf, np.clip(y, -1, 1), 44100, format="WAV", subtype="PCM_16")
    buf.seek(0)
    return sf.read(buf, dtype="float32", always_2d=True)[0]


def mono_rms(y):
    mono = y.mean(axis=1, dtype=np.float64)
    return np.sqrt(np.mean(mono ** 2))


def stereo_rms(y):
    return np.sqrt(np.mean(y ** 2, dtype=np.float64) + 1e-12)


def run(args):
    protocol = json.loads((OUT / "protocol.json").read_text())
    dev = args.split == "dev"
    manifest = args.manifest or (DEV if dev else OUT / "manifest.json")
    rows = json.loads(manifest.read_text())
    expected = (280, 40, 22) if dev else (1960, 280, 117)
    if (len({r["sample_id"] for r in rows}), len({r["source_id"] for r in rows}),
        sum("volume" in r["degradations"] for r in rows)) != expected or len(rows) != expected[0]:
        raise ValueError("Unexpected cohort")
    if dev:
        if sha256(manifest) != json.loads((ROOT / "artifacts/v36/blind_prompt/protocol.json").read_text())["dev_manifest_sha256"]:
            raise ValueError("Unexpected Dev manifest")
    else:
        if [(r["sample_id"], r["source_id"], r["degradations"]) for r in rows] != [
            (r["sample_id"], r["source_id"], r["degradations"]) for r in protocol["selection"]
        ]:
            raise ValueError("Mismatch with frozen Confirm manifest")
    model = None
    checkpoint = protocol["checkpoints"]["base_ctf"]
    if args.render_dev:
        if not dev:
            raise ValueError("Saved Confirm renders required")
        path = ROOT / checkpoint["path"]
        if sha256(path) != checkpoint["sha256"]:
            raise ValueError("Incorrect Base-CTF checkpoint")
        bundle = torch.load(path, map_location="cpu", weights_only=True)
        cfg = bundle["inference_config"]
        model = V5BaseCTFNet(hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"]).eval()
        model.load_state_dict(bundle["model"], strict=True)
    records = []
    for i, row in enumerate(rows, 1):
        sid, src, frames = row["sample_id"], row["source_id"], row["frames"]
        def load(role, folder, basename):
            path = folder / basename if folder else ROOT / row["paths"][role].replace("\\", "/")
            return audio(path, frames, row["sha256"][role])
        x = load("input", args.audio_dir, sid + "_input.wav")
        teacher = load("A0", args.teacher_dir, sid + "_A0.wav")
        aligned = align_teacher_to_input(x.T.copy(), teacher.T.copy(), max_lag=512)
        if model is None:
            raw = load("base_ctf", None, "")
        else:
            with torch.inference_mode():
                y, _ = model.forward_track(torch.from_numpy(x.T.copy())[None], torch.from_numpy(aligned)[None],
                                           chunk_sec=8.0, overlap_ratio=0.5)
            raw = pcm16(y.squeeze(0).T.contiguous().numpy())
        rs, ry = stereo_rms(aligned), stereo_rms(raw)
        if min(rs, ry) <= 1e-6:
            raise ValueError(f"Silent render or teacher for {sid}")
        gain = rs / ry
        matched = pcm16(raw * gain)
        record = dict(sample_id=sid, source_id=src, gain=float(gain),
                      raw_pcm_sha256=hashlib.sha256(np.ascontiguousarray((raw * 32768).astype("<i2")).tobytes()).hexdigest(),
                      input=None, A0=None, base_ctf=None, base_ctf_rms=None)
        if "volume" in row["degradations"]:
            clean = load("clean", args.audio_dir, src + "_clean.wav")
            reference = mono_rms(clean)
            for name, signal in (("input", x), ("A0", teacher), ("base_ctf", raw), ("base_ctf_rms", matched)):
                record[name] = float(abs(reference - mono_rms(signal)))
        records.append(record)
        if i == 1 or i % 20 == 0:
            print(f"{i}/{len(rows)} clips", flush=True)
    scores = [r for r in records if r["input"] is not None]
    means = {k: float(np.mean([row[k] for row in scores])) for k in ("input", "A0", "base_ctf", "base_ctf_rms")}
    if dev:
        published = json.loads((V5 / "matched_dev_v5_base_ctf/summary.json").read_text())["guards"]["volume"]
        reference = {k: published[m] for k, m in (("input", "input_err"), ("A0", "A0_err"), ("base_ctf", "cand_err"))}
    else:
        reference = json.loads((OUT / "guard_audit.json").read_text())["volume"]["errors"]
    errors = {k: abs(means[k] - reference[k]) for k in ("input", "A0", "base_ctf")}
    if max(errors.values()) > 1e-5:
        raise ValueError(f"Unmatched original guard means: {errors}")
    normalized = {k: (means[k] - means["A0"]) / means["input"] for k in ("base_ctf", "base_ctf_rms")}
    receipt = dict(split=args.split, manifest_sha256=sha256(manifest), clips=len(rows), sources=expected[1],
                   volume_clips=len(scores), source_of_base="frozen checkpoint re-render, CPU then PCM16" if model else "saved PCM16",
                   checkpoint_sha256=checkpoint["sha256"], guard_mean_abs_error=means,
                   normalized_vs_a0=normalized, threshold=protocol["guards"]["max_normalized_delta"],
                   max_abs_diff_from_archived_unmatched_means=max(errors.values()), torch_version=str(torch.__version__),
                   scope="Volume guard; full split RMS transforms, tagged clips enter the guard.")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / f"w1_{args.split}.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    (args.out / f"w1_{args.split}.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "confirm"), required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--audio-dir", type=Path)
    parser.add_argument("--teacher-dir", type=Path)
    parser.add_argument("--render-dev", action="store_true", help="Reconstruct missing Dev Base-CTF renders from the frozen checkpoint")
    parser.add_argument("--out", type=Path, default=V5 / "plan_followup")
    parser.add_argument("--threads", type=int, default=3)
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    run(args)
