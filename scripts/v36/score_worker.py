"""Fresh, same-pass scoring of all arms for one Dev or MedleyDB panel on Kaggle."""

import argparse
import importlib.metadata
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scripts.v36 import inference as inf
from scripts.v36.dev_infer import MANIFEST, ROOT, STAGE, extract, save
from scripts.v36.scorer_assets import LOCK

SPECTRAL_LIBS = ["librosa==0.11.0", "scikit-image==0.25.2"]
DEV_ARMS = ("input", "A0_gt", "v3_gt", "A0_blind", "v3_blind")
MEDLEY_ARMS = ("input", "A0", "v3", "v3_gamma1")


def configure(part):
    os.environ["USE_TF"] = "0"
    if part == "spectral":
        deps = SPECTRAL_LIBS
    else:
        deps = [
            "transformers==4.57.1",
            "audiobox-aesthetics==0.0.4",
            "librosa==0.11.0",
            "torchlibrosa==0.1.0",
            "braceexpand",
            "ftfy",
            "webdataset",
            "wget",
            "wandb",
            "progressbar",
            "setuptools<81",
        ]
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "--disable-pip-version-check",
            *deps,
        ],
        check=True,
    )
    if part == "perceptual":
        # Kaggle Python 3.13 ships NumPy 2. The CLAP audio encoder uses the installed numeric stack.
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "-q",
                "--no-deps",
                "laion-clap==1.1.7",
            ],
            check=True,
        )


def get_listing(panel):
    if panel == "dev":
        rows = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])
        ids = {r["sample_id"] for r in rows}
        if len(rows) != 280 or len(ids) != 280:
            raise ValueError("Incomplete Dev registration")
        extract("dev", rows, ids)
        extract("a0", rows, ids)
        arms = DEV_ARMS

        def originals(row):
            return STAGE / (row["source_id"] + "_clean.wav"), {
                "input": STAGE / (row["sample_id"] + "_input.wav"),
                "A0_gt": STAGE / (row["sample_id"] + "_A0.wav"),
            }

        receipt_name = "infer_receipt.json"
    else:
        (manifest,) = Path("/kaggle/input").rglob("medley/manifest.json")
        rows = json.loads(manifest.read_text())
        if len(rows) not in (16, 40) or len({r["source_id"] for r in rows}) * 8 != len(
            rows
        ):
            raise ValueError("Unexpected MedleyDB panel")
        arms = MEDLEY_ARMS

        def originals(row):
            return manifest.parent / "clean" / (row["source_id"] + ".wav"), {
                "input": manifest.parent / "input" / (row["sample_id"] + ".wav")
            }

        receipt_name = "medley_infer.json"
    derived = {}
    radar = {}
    inference_runs = set()
    receipt_hashes = []
    registered = {r["sample_id"]: r for r in rows}
    dev_hash = inf.sha(MANIFEST) if panel == "dev" else None
    for p in Path("/kaggle/input").rglob(receipt_name):
        rec = json.loads(p.read_text())
        if panel == "dev" and rec["mode"] != "w4":
            continue
        if (
            panel == "dev"
            and "expected_clips" in rec
            and (
                not rec.get("complete")
                or rec["expected_clips"] != len(rec["rows"])
                or rec["expected_sources"] != len({r["source_id"] for r in rec["rows"]})
                or rec["blind_prompt"] != inf.BLIND
                or rec["dev_manifest_sha256"] != dev_hash
            )
        ):
            raise ValueError("Incomplete or differently registered W4 inference")
        if panel == "medley" and rec["manifest_sha256"] != inf.sha(manifest):
            raise ValueError("Inference and scoring use different MedleyDB manifests")
        inference_runs.add(
            (rec["config"].get("backend", "cuda"), rec.get("parity_sha256"))
        )
        receipt_hashes.append(inf.sha(p))
        for r in rec["rows"]:
            sid = r["sample_id"]
            if sid not in registered or r["source_id"] != registered[sid]["source_id"]:
                raise ValueError("Different source registration: " + sid)
            if panel == "dev" and r["frames"] != registered[sid]["frames"]:
                raise ValueError("Different Dev scoring interval: " + sid)
            if sid in derived:
                raise ValueError("Duplicated infer record " + sid)
            derived[sid] = {}
            radar[sid] = {}
            for arm, data in r["arms"].items():
                if arm not in arms:
                    continue
                path = p.parent / arm / (sid + ".flac")
                if (
                    inf.sha(path) != data["sha256"]
                    or sf.info(path).frames != data["frames"]
                ):
                    raise ValueError("Changed inference output: " + sid + "/" + arm)
                derived[sid][arm] = path
                if "u_loc_mean" in data:
                    radar[sid][arm] = {k: data[k] for k in ("u_eff_mean", "u_loc_mean")}
    if set(derived) != registered.keys() or len(inference_runs) != 1:
        raise ValueError(
            "Inference must cover the panel with one backend and parity receipt"
        )
    if panel == "medley" and all(
        "v3_gamma1" not in arms_for_id for arms_for_id in derived.values()
    ):
        arms = ("input", "A0", "v3")
    listing = []
    for row in rows:
        sid = row["sample_id"]
        clean, paths = originals(row)
        for key, p in (("clean", clean), ("input", paths["input"])):
            if inf.sha(p) != row["sha256"][key]:
                raise ValueError("Changed reference: " + sid)
        paths.update(derived[sid])
        if set(paths) != set(arms):
            raise ValueError("Incomplete matched arms for " + sid)
        n = min(
            row["frames"],
            sf.info(clean).frames,
            *(sf.info(p).frames for p in paths.values()),
        )
        if panel == "dev" and n != row["frames"]:
            raise ValueError("Changed Dev scoring support")
        listing.append((row, n, paths["input"], clean, paths))
    backend, proof = inference_runs.pop()
    return (
        listing,
        arms,
        radar,
        {
            "inference_backend": backend,
            "parity_sha256": proof,
            "inference_receipt_sha256": sorted(receipt_hashes),
        },
    )


def link_scoring_weights():
    (manifest,) = Path("/kaggle/input").rglob("v36_scorers.json")
    weights = ROOT / "tmp/rescore_failure_segments"
    weights.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, (_, expected, _) in LOCK.items():
        src = manifest.parent / name
        actual = inf.sha(src)
        if actual != expected:
            raise ValueError("Scorer hash mismatch: " + name)
        (weights / name).symlink_to(src)
        hashes[name] = actual
    return hashes


def run_spectrum(listing, out):
    from scripts.extension import a1_followup_score as original

    name = "evaluation/evaluate_control_multiple_degs_mass.py"
    source = inf.fetch(
        "https://raw.githubusercontent.com/AMAAI-Lab/SonicMaster/"
        + inf.TEACHER
        + "/"
        + name,
        ROOT / "SonicMaster" / name,
        "c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456",
    )
    original.spectrum(listing, out)
    return inf.sha(source)


def run(panel, part, out, cpu=False):
    if not Path("/kaggle/working").is_dir():
        raise RuntimeError("Scoring requires Kaggle")
    if cpu and part != "perceptual":
        raise ValueError("The spectral scorer already runs on CPU")
    out.mkdir(parents=True, exist_ok=False)
    listing, arms, radar, measured_on = get_listing(panel)
    run = {
        "panel": panel,
        "part": part,
        "arms": arms,
        "sources": len({x[0]["source_id"] for x in listing}),
        "clips": len(listing),
        **measured_on,
        "ids": [x[0]["sample_id"] for x in listing],
        "scoring_frames": [x[1] for x in listing],
    }
    if part == "spectral":
        run["attribute_source_sha256"] = run_spectrum(listing, out)
        save(out / "radar.json", radar)
        packages = ("numpy", "scipy", "librosa", "scikit-image", "soundfile")
    else:
        import torch
        from scripts.extension import a1_followup_score as original
        from scripts.extension.v4_clap import matched_embeddings
        from scripts.extension.v4_rescore_perceptual import load_clap

        device = "cpu" if cpu else "cuda"
        if device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("Perceptual score requires GPU")
        if cpu and torch.cuda.is_available():
            raise ValueError("Use a CPU worker so Audiobox and CLAP share the backend")
        run["weight_sha256"] = link_scoring_weights()
        original.score_pq(listing, out)
        torch.cuda.empty_cache()
        model = load_clap(torch, device)
        frames = run["scoring_frames"]
        arrays = {}
        with torch.inference_mode():
            for arm in ("clean", *arms):
                paths = [x[3] if arm == "clean" else x[4][arm] for x in listing]
                arr = matched_embeddings(model, paths, frames, batch_size=8)
                if arr.shape != (len(listing), 512) or not np.isfinite(arr).all():
                    raise ValueError("Invalid CLAP embeddings for " + arm)
                arrays[arm] = arr
                print("CLAP", arm, arr.shape, flush=True)
        np.savez(out / "embeddings.npz", ids=np.array(run["ids"]), **arrays)
        run["embeddings_sha256"] = inf.sha(out / "embeddings.npz")
        run["backend"] = device
        run["gpu"] = torch.cuda.get_device_name(0) if device == "cuda" else None
        packages = (
            "numpy",
            "scipy",
            "torch",
            "torchaudio",
            "audiobox-aesthetics",
            "laion-clap",
            "transformers",
            "soundfile",
        )
    run["packages"] = {k: importlib.metadata.version(k) for k in packages}
    save(out / "score_provenance.json", run)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("panel", choices=("dev", "medley"))
    p.add_argument("part", choices=("spectral", "perceptual"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cpu", "--cpu-medley", dest="cpu", action="store_true")
    a = p.parse_args()
    configure(a.part)
    run(a.panel, a.part, a.out, a.cpu)
