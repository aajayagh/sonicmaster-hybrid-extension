"""Render a locked experimental arm on the same Dev 280 inputs and capture file hashes."""

import argparse
import json
from pathlib import Path
import time
from zipfile import ZipFile, ZIP_STORED

import numpy as np
import torch

from scripts.extension.v4_alignment import align_teacher_to_input
from scripts.extension.v4_models import HybridV4Net
from scripts.extension.v5_core import V5BaseCTFNet, V5BlindRouteNet
from scripts.extension.v5_global_radar import GlobalRouteNet
from scripts.v36 import dev_infer, inference as inf


def render(checkpoint, arm, out, audio_dir=None, teacher_dir=None, device="cuda"):
    rows = json.loads(dev_infer.MANIFEST.read_text())
    ids = {r["sample_id"] for r in rows}
    if len(rows) != 280 or len(ids) != 280 or len({r["source_id"] for r in rows}) != 40:
        raise ValueError("Invalid Dev roster")
    data = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if arm == "b3":
        model = HybridV4Net(**data["config"])
        if model.has_teacher:
            raise ValueError("B3 must run with x alone")
    elif arm == "base_ctf":
        cfg = data["inference_config"]
        model = V5BaseCTFNet(hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"])
    else:
        cfg = data["inference_config"]
        cls = GlobalRouteNet if cfg.get("global_radar") else V5BlindRouteNet
        model = cls(
            hop=cfg["hop"],
            gate_bias_init=cfg["gate_bias_init"],
            gamma_init_hi=cfg["gamma_init_hi"],
            u_deadzone_lo=cfg["u_deadzone_lo"],
            u_deadzone_hi=cfg["u_deadzone_hi"],
        )
    model.load_state_dict(data["model"], strict=True)
    if audio_dir is None:
        dev_infer.extract("dev", rows, ids)
        audio_dir = dev_infer.STAGE
    if arm != "b3" and teacher_dir is None:
        dev_infer.extract("a0", rows, ids)
        teacher_dir = dev_infer.STAGE
    model.to(device).eval()
    out.mkdir(parents=True, exist_ok=True)
    local = out / (arm + "_renders")
    local.mkdir(exist_ok=True)
    records = []
    start = time.monotonic()
    with (
        torch.inference_mode(),
        ZipFile(
            out / (arm + "_dev.zip"), "w", compression=ZIP_STORED, allowZip64=True
        ) as z,
    ):
        for i, r in enumerate(rows):
            sid, frames = r["sample_id"], r["frames"]
            fp = audio_dir / (sid + "_input.wav")
            if inf.sha(fp) != r["sha256"]["input"]:
                raise ValueError("Changed x on " + sid)
            x = inf.array(fp, frames).T.copy()
            s = None
            if arm != "b3":
                tp = teacher_dir / (sid + "_A0.wav")
                if inf.sha(tp) != r["sha256"]["A0"]:
                    raise ValueError("Changed A0 on " + sid)
                s = align_teacher_to_input(
                    x, inf.array(tp, frames).T.copy(), max_lag=512
                )
                s = torch.from_numpy(s.copy())[None].to(device)
            y, _ = model.forward_track(
                torch.from_numpy(x)[None].to(device),
                s,
                chunk_sec=8.0,
                overlap_ratio=0.5,
            )
            signal = y[0].T.cpu().numpy()
            if (
                signal.shape != (frames, 2)
                or not np.isfinite(signal).all()
                or not np.any(signal)
            ):
                raise ValueError("Invalid render " + sid)
            file = local / (sid + ".flac")
            info = inf.write_audio(file, signal)
            z.write(file, file.name)
            records.append(dict(sample_id=sid, source_id=r["source_id"], **info))
            file.unlink()
            if (i + 1) % 40 == 0:
                print(arm, i + 1, "of", len(rows), flush=True)
    receipt = dict(
        arm=arm,
        dev_manifest_sha256=inf.sha(dev_infer.MANIFEST),
        checkpoint_sha256=inf.sha(checkpoint),
        selected_epoch=data["epoch"],
        parameters=sum(p.numel() for p in model.parameters()),
        elapsed_seconds=time.monotonic() - start,
        device=device,
        rows=records,
    )
    (out / (arm + "_dev.json")).write_text(
        json.dumps(receipt, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkpoint", type=Path, required=True)
    cli.add_argument("--arm", required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--audio-dir", type=Path)
    cli.add_argument("--teacher-dir", type=Path)
    cli.add_argument("--device", default="cuda")
    a = cli.parse_args()
    render(a.checkpoint, a.arm, a.out, a.audio_dir, a.teacher_dir, a.device)
