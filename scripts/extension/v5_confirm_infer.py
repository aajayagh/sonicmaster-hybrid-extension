"""Render the frozen Confirm arms in a Kaggle kernel from verified PCM inputs."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(bundle: Path, out: Path, shard: int, shards: int):
    import numpy as np
    import soundfile as sf
    import torch

    sys.path.insert(0, str(bundle))
    from scripts.extension.v4_alignment import align_teacher_to_input
    from scripts.extension.v4_models import compute_track_norm
    from scripts.extension.v5_core import V5BaseCTFNet, V5BlindRouteNet

    protocol = json.loads((bundle / "protocol.json").read_text(encoding="utf-8"))
    manifest = json.loads((bundle / "kaggle_manifest.json").read_text(encoding="utf-8"))
    selection = protocol["selection"]
    if [(r["sample_id"], r["source_id"]) for r in manifest] != [(r["sample_id"], r["source_id"]) for r in selection]:
        raise ValueError("Kaggle inputs differ from the locked selection")
    sources = sorted({r["source_id"] for r in selection})
    selected = set(sources[shard::shards])
    rows = [r for r in manifest if r["source_id"] in selected]
    if not torch.cuda.is_available():
        raise RuntimeError("Confirm requires the Kaggle GPU accelerator")
    torch.set_num_threads(2)
    spec = protocol["inference"]
    out.mkdir(parents=True, exist_ok=True)

    def load_audio(row, arm):
        path = bundle / row["paths"][arm]
        if digest(path) != row["sha256"][arm]:
            raise ValueError(f"Input hash mismatch: {path}")
        samples, sr = sf.read(path, frames=row["frames"], dtype="float32", always_2d=True)
        if sr != spec["sample_rate"] or len(samples) != row["frames"] or not np.isfinite(samples).all():
            raise ValueError(f"Invalid sample extent or data: {path}")
        if not np.any(samples):
            raise ValueError(f"Silent input: {path}")
        return samples.T.copy() if samples.shape[1] == 2 else np.repeat(samples.T, 2, axis=0)

    models, metadata = {}, {}
    for arm, model_class in (("base_ctf", V5BaseCTFNet), ("blind_route_v3", V5BlindRouteNet)):
        path = bundle / f"{arm}.pt"
        if digest(path) != protocol["checkpoints"][arm]["sha256"]:
            raise ValueError(f"Checkpoint hash mismatch: {arm}")
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        cfg = ckpt["inference_config"]
        options = dict(hop=cfg.get("hop", 512), gate_bias_init=cfg.get("gate_bias_init", -3.5))
        if (options["hop"], options["gate_bias_init"], cfg.get("chunk_sec", 8.0)) != (
            spec["hop"], spec["gate_bias_init"], spec["chunk_sec"]
        ):
            raise ValueError(f"Checkpoint inference settings differ: {arm}: {cfg}")
        if arm == "blind_route_v3":
            if [cfg["u_deadzone_lo"], cfg["u_deadzone_hi"]] != spec["v3_deadzone"] or cfg.get("use_iter_gamma", False):
                raise ValueError("Expected the locked v3 router")
            options.update(u_deadzone_lo=cfg["u_deadzone_lo"], u_deadzone_hi=cfg["u_deadzone_hi"],
                           gamma_init_hi=cfg["gamma_init_hi"])
        model = model_class(**options).cuda().eval()
        model.load_state_dict(ckpt["model"], strict=True)
        models[arm] = model
        metadata[arm] = {"epoch": ckpt["epoch"], "config": cfg}
        (out / arm).mkdir(exist_ok=True)

    results = []
    with torch.inference_mode():
        for index, row in enumerate(rows):
            sid = row["sample_id"]
            x = load_audio(row, "input")
            s = align_teacher_to_input(x, load_audio(row, "A0"), max_lag=spec["alignment_max_samples"])
            x, s = (torch.from_numpy(a).unsqueeze(0).cuda() for a in (x, s))
            output = {"sample_id": sid, "source_id": row["source_id"], "arms": {}}
            for arm, model in models.items():
                options = dict(chunk_sec=spec["chunk_sec"], overlap_ratio=spec["overlap"])
                if index == 0:
                    length = int(spec["chunk_sec"] * spec["sample_rate"])
                    x0, s0 = x[..., :length], s[..., :length]
                    xi, si, scale, stats = compute_track_norm(x0, s0)
                    ref = model.forward_normalized(xi, si, stats)[0] * scale
                    if arm == "blind_route_v3":
                        rms_s, rms_ref = (torch.sqrt(a.float().square().mean() + 1e-12) for a in (s0, ref))
                        if rms_s > 1e-6 and rms_ref > 1e-6:
                            ref = ref * (rms_s / rms_ref).to(ref.dtype)
                    observed = model.forward_track(x0, s0, **options)[0]
                    difference = float((ref - observed).abs().max())
                    if not difference < 1e-4:
                        raise ValueError(f"Single-chunk parity failed for {arm}: {difference}")
                    metadata[arm]["parity_max_abs_diff"] = difference
                y = model.forward_track(x, s, **options)[0].squeeze(0).cpu().numpy().T
                if len(y) != row["frames"] or not np.isfinite(y).all() or not np.any(y):
                    raise ValueError(f"Invalid output for {sid}/{arm}")
                path = out / arm / f"{sid}.flac"
                # Quantize using the historical WAV export before lossless storage.
                pcm = io.BytesIO()
                sf.write(pcm, np.clip(y, -1.0, 1.0), spec["sample_rate"], format="WAV", subtype="PCM_16")
                pcm.seek(0)
                samples, _ = sf.read(pcm, dtype="int16", always_2d=True)
                sf.write(path, samples, spec["sample_rate"], subtype="PCM_16")
                output["arms"][arm] = {"sha256": digest(path), "frames": len(y)}
            results.append(output)
            if index == 0 or (index + 1) % 35 == 0 or index + 1 == len(rows):
                print(f"Shard {shard}: {index + 1}/{len(rows)}", flush=True)
    (out / "infer_meta.json").write_text(json.dumps(dict(
        protocol_sha256=digest(bundle / "protocol.json"), shard=shard, shards=shards, gpu=torch.cuda.get_device_name(),
        torch_version=torch.__version__, models=metadata, results=results,
    ), indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    args = parser.parse_args()
    run(args.bundle, args.out, args.shard, args.shards)
