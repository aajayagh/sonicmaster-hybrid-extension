"""Re-extract Confirm CLAP from verified archives; keep reconstructed and historical arrays distinct."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from scripts.extension.v4_clap import matched_embeddings
from scripts.extension import v4_rescore_perceptual as scorer
from scripts.extension.v5_lock_confirm import OUT, sha256


def run(args):
    proto = json.loads((OUT / "protocol.json").read_text())
    cohort = proto["selection"]
    rows = json.loads(args.manifest.read_text())
    if [(r["sample_id"], r["source_id"]) for r in rows] != [
        (r["sample_id"], r["source_id"]) for r in cohort
    ]:
        raise ValueError("Re-extraction requires all frozen IDs in order")
    expected = proto["scorers_sha256"]
    files = ("630k-audioset-best.pt", "roberta_config.json")
    weight_hashes = {name: sha256(args.weights / name) for name in files}
    if any(
        weight_hashes[name] != expected["tmp/rescore_failure_segments/" + name]
        for name in files
    ):
        raise ValueError("Wrong CLAP asset")
    scorer.CHECKPOINTS = args.weights
    torch.set_num_threads(args.threads)
    model = scorer.load_clap(torch, args.device)
    args.output.mkdir(parents=True, exist_ok=True)
    ar = args.arm
    keys = [(r["sha256"][ar], r["frames"]) for r in rows]
    first = {}
    for r, key in zip(rows, keys, strict=True):
        first.setdefault(key, r)
    unique = list(first)
    tmp = args.output / ("clap_" + ar + ".partial.npz")
    state = args.output / ("clap_" + ar + ".state.json")
    fingerprint = dict(
        arm=ar,
        manifest=sha256(args.manifest),
        weights=weight_hashes,
        device=args.device,
        torch=str(torch.__version__),
        batch=8,
        crop="canonical center 10s",
        unique=len(unique),
    )
    mat = np.empty((0, 512), dtype=np.float64)
    if (
        tmp.exists()
        and state.is_file()
        and json.loads(state.read_text()) == fingerprint
    ):
        with np.load(tmp, allow_pickle=False) as z:
            mat = z["data"]
        if (
            len(mat) > len(unique)
            or mat.shape[1:] != (512,)
            or not np.isfinite(mat).all()
        ):
            raise ValueError("Invalid partial CLAP cache")
    else:
        if tmp.exists():
            tmp.unlink()
        state.write_text(json.dumps(fingerprint, indent=2, allow_nan=False) + "\n")
    for start in range(len(mat), len(unique), 64):
        selected = unique[start : start + 64]
        paths = [Path(first[key]["paths"][ar]) for key in selected]
        for path, (digest, frames) in zip(paths, selected, strict=True):
            if sha256(path) != digest:
                raise ValueError("Scoring input changed: " + str(path))
        with torch.inference_mode():
            data = matched_embeddings(model, paths, [n for _, n in selected]).astype(
                np.float64
            )
        if data.shape != (len(selected), 512) or not np.isfinite(data).all():
            raise ValueError("Invalid CLAP vectors")
        mat = np.concatenate([mat, data])
        scratch = tmp.with_name(tmp.name + ".part")
        with scratch.open("wb") as f:
            np.savez(f, data=mat)
        scratch.replace(tmp)
        print(ar, len(mat), "/", len(unique), flush=True)
    idx = {key: i for i, key in enumerate(unique)}
    array = mat[[idx[k] for k in keys]]
    target = args.output / (ar + ".npz")
    with target.with_suffix(".part").open("wb") as f:
        np.savez(f, ids=np.array([r["sample_id"] for r in rows]), **{ar: array})
    target.with_suffix(".part").replace(target)
    fingerprint["array_sha256"] = hashlib.sha256(array.tobytes()).hexdigest()
    fingerprint["ordered_inputs_sha256"] = hashlib.sha256(
        json.dumps(
            [
                (r["sample_id"], r["source_id"], r["frames"], r["sha256"][ar])
                for r in rows
            ],
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    fingerprint["protocol_sha256"] = sha256(OUT / "protocol.json")
    (args.output / (ar + ".json")).write_text(json.dumps(fingerprint, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument(
        "--arm", choices=("clean", "A0", "blind_route_v3"), required=True
    )
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda", "mps"))
    parser.add_argument("--threads", type=int, default=3)
    run(parser.parse_args())
