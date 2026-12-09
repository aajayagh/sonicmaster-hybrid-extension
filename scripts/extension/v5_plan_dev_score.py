"""Measure a verified Dev panel with the frozen Mel, CLAP, PQ, and attribute scorers."""

import argparse
import csv
from importlib import metadata
import json
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import soundfile as sf
import torch

from scripts.extension import a1_followup_score as original
from scripts.extension import v4_rescore_perceptual as perceptual
from scripts.extension.v4_clap import matched_embeddings
from scripts.extension.v5_lock_confirm import ROOT, sha256
from scripts.v36.summarize_scores import GUARDS

DEV = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
PROTOCOL = ROOT / "artifacts/v36/blind_prompt/protocol.json"
LOCK = ROOT / "artifacts/v36/blind_prompt/scorer_assets.json"
ATTRIBUTE_SHA = "c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456"


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as out:
        json.dump(value, out, indent=2, allow_nan=False)
        out.write("\n")
    Path(out.name).replace(path)


def atomic_vectors(path, **arrays):
    with NamedTemporaryFile("wb", dir=path.parent, delete=False) as out:
        np.savez(out, **arrays)
    Path(out.name).replace(path)


def verify_assets(weights, attribute_file):
    hashes = {n: sha256(weights / n) for n in json.loads(LOCK.read_text())}
    if hashes != {
        n: info["sha256"] for n, info in json.loads(LOCK.read_text()).items()
    }:
        raise ValueError("Unexpected scoring weights")
    upstream = ROOT / "SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py"
    if not upstream.exists():
        if not attribute_file or sha256(attribute_file) != ATTRIBUTE_SHA:
            raise ValueError("Supply the registered upstream attribute evaluator")
        upstream.parent.mkdir(parents=True, exist_ok=True)
        upstream.symlink_to(attribute_file.resolve())
    if sha256(upstream) != ATTRIBUTE_SHA:
        raise ValueError(
            "The upstream attribute evaluator differs from the frozen version"
        )
    return hashes


def registered_rows():
    rows = json.loads(DEV.read_text())
    if sha256(DEV) != json.loads(PROTOCOL.read_text())["dev_manifest_sha256"]:
        raise ValueError("Dev manifest differs from the frozen reference")
    if (
        len(rows) != 280
        or len({r["source_id"] for r in rows}) != 40
        or len({r["sample_id"] for r in rows}) != 280
    ):
        raise ValueError("Dev coverage differs")
    return rows


def collect_arm(arm, cfg, rows):
    if arm in ("input", "A0"):
        folder = cfg.audio if arm == "input" else cfg.teacher
        paths = {
            r["sample_id"]: folder / (r["sample_id"] + "_" + arm + ".wav") for r in rows
        }
        hashes = {r["sample_id"]: r["sha256"][arm] for r in rows}
        return paths, hashes, {"role": arm, "source": "frozen Dev manifest"}
    receipt_path = cfg.renders / (arm + "_dev.json")
    receipt = json.loads(receipt_path.read_text())
    expected = {r["sample_id"]: (r["source_id"], r["frames"]) for r in rows}
    actual = {r["sample_id"]: (r["source_id"], r["frames"]) for r in receipt["rows"]}
    if (
        receipt["arm"] != arm
        or receipt["dev_manifest_sha256"] != sha256(DEV)
        or len(receipt["rows"]) != len(expected)
        or actual != expected
    ):
        raise ValueError("Mismatched render receipt for " + arm)
    receipt_sha = sha256(receipt_path)
    target = cfg.cache / "renders" / arm / receipt_sha
    target.mkdir(parents=True, exist_ok=True)
    hashes = {r["sample_id"]: r["sha256"] for r in receipt["rows"]}
    paths = {}
    with ZipFile(cfg.renders / (arm + "_dev.zip")) as z:
        if sorted(z.namelist()) != sorted(sid + ".flac" for sid in expected):
            raise ValueError("Inconsistent ZIP membership")
        for sid, (_, n) in expected.items():
            path = target / (sid + ".flac")
            if not path.exists() or sha256(path) != hashes[sid]:
                with (
                    z.open(path.name) as src,
                    NamedTemporaryFile("wb", dir=target, delete=False) as dest,
                ):
                    shutil.copyfileobj(src, dest)
                tmp = Path(dest.name)
                if sha256(tmp) != hashes[sid]:
                    tmp.unlink()
                    raise ValueError("Unverified render: " + sid)
                tmp.replace(path)
            info = sf.info(path)
            if (info.frames, info.samplerate, info.channels, info.subtype) != (
                n,
                44100,
                2,
                "PCM_16",
            ):
                raise ValueError("Unexpected render extent or encoding: " + sid)
            paths[sid] = path
    return (
        paths,
        hashes,
        {k: v for k, v in receipt.items() if k != "rows"}
        | {"receipt_sha256": receipt_sha},
    )


def measure(cfg):
    rows = registered_rows()
    ids = [r["sample_id"] for r in rows]
    assets = verify_assets(cfg.weights, cfg.attribute_source)
    perceptual.CHECKPOINTS = cfg.weights
    torch.set_num_threads(cfg.threads)
    audio = {r["sample_id"]: cfg.audio / (r["sample_id"] + "_input.wav") for r in rows}
    clean = {r["source_id"]: cfg.audio / (r["source_id"] + "_clean.wav") for r in rows}
    expected_refs = {audio[r["sample_id"]]: r["sha256"]["input"] for r in rows}
    expected_refs.update({clean[r["source_id"]]: r["sha256"]["clean"] for r in rows})
    for path, digest in expected_refs.items():
        if sha256(path) != digest:
            raise ValueError("Changed reference: " + str(path))
    cache = cfg.cache / "measured"
    cache.mkdir(parents=True, exist_ok=True)
    packages = {
        n: metadata.version(n)
        for n in (
            "numpy",
            "scipy",
            "torch",
            "torchaudio",
            "librosa",
            "scikit-image",
            "laion-clap",
            "audiobox-aesthetics",
        )
    }
    common = dict(
        dev_manifest_sha256=sha256(DEV),
        weights=assets,
        attribute_sha256=ATTRIBUTE_SHA,
        packages=packages,
        device="cpu",
        scope="full common span for waveform/PQ; canonical middle 10 s for CLAP",
    )
    clap = None
    clean_out = cache / "clean.npz"
    common_path = cache / "protocol.json"
    if common_path.exists() and json.loads(common_path.read_text()) != common:
        raise ValueError("Choose a fresh cache for a different Dev scoring protocol")
    atomic_json(common_path, common)
    if not clean_out.exists():
        clap = perceptual.load_clap(torch, "cpu")
        unique = list(dict.fromkeys((clean[r["source_id"]], r["frames"]) for r in rows))
        with torch.inference_mode():
            vectors = matched_embeddings(
                clap, [p for p, n in unique], [n for p, n in unique]
            )
        index = {key: i for i, key in enumerate(unique)}
        all_clean = vectors[[index[clean[r["source_id"]], r["frames"]] for r in rows]]
        if all_clean.shape != (280, 512) or not np.isfinite(all_clean).all():
            raise ValueError("Invalid clean CLAP")
        atomic_vectors(clean_out, ids=np.array(ids), clean=all_clean)
    for arm in cfg.arms:
        paths, hashes, info = collect_arm(arm, cfg, rows)
        folder = cache / arm
        folder.mkdir(exist_ok=True)
        fingerprint = dict(render=info, common_sha256=sha256(common_path))
        registration = folder / "inputs.json"
        if (
            registration.exists()
            and json.loads(registration.read_text()) != fingerprint
        ):
            raise ValueError("Cached arm and requested input differ: " + arm)
        atomic_json(registration, fingerprint)
        for sid, path in paths.items():
            if sha256(path) != hashes[sid]:
                raise ValueError("Scoring input differs: " + sid)
        listing = [
            (
                r,
                r["frames"],
                audio[r["sample_id"]],
                clean[r["source_id"]],
                {arm: paths[r["sample_id"]]},
            )
            for r in rows
        ]
        if not (folder / "spectral.json").is_file():
            original.spectrum(listing, folder)
        if not (folder / "pq.json").is_file():
            from audiobox_aesthetics import infer

            pq_rows = [
                dict(
                    r,
                    paths={arm: str(paths[r["sample_id"]])},
                    sha256={arm: hashes[r["sample_id"]]},
                )
                for r in rows
            ]
            initialize = infer.initialize_predictor

            def record_predictor(path):
                model = initialize(path)
                atomic_json(
                    folder / "devices.json",
                    dict(
                        waveform="cpu",
                        clap="cpu",
                        audiobox_pq=str(model.device),
                        evidence="AudioBox predictor.device at scoring time",
                    ),
                )
                return model

            with patch.object(infer, "initialize_predictor", record_predictor):
                perceptual.score_pq(pq_rows, ids, torch, out=folder, arms=(arm,))
        if not (folder / "embeddings.npz").is_file():
            if clap is None:
                clap = perceptual.load_clap(torch, "cpu")
            with torch.inference_mode():
                vectors = matched_embeddings(
                    clap, [paths[sid] for sid in ids], [r["frames"] for r in rows]
                )
            if vectors.shape != (280, 512) or not np.isfinite(vectors).all():
                raise ValueError("Invalid arm CLAP")
            atomic_vectors(folder / "embeddings.npz", ids=np.array(ids), values=vectors)
        spec = json.loads((folder / "spectral.json").read_text())
        pq = json.loads((folder / "pq.json").read_text())
        if (
            set(spec) != set(ids)
            or pq["ids"] != ids
            or len(pq["scores"][arm]) != len(ids)
        ):
            raise ValueError("Score coverage differs")
        points = []
        for r, quality in zip(rows, pq["scores"][arm], strict=True):
            sid = r["sample_id"]
            sr = spec[sid][arm]
            values = dict(ssim=sr["ssim"], kl1000=sr["kl1000"], pq=quality)
            if "msd" in sr:
                values["reverb_msd"] = sr["msd"]
            if not all(
                np.isfinite(v) for v in [*values.values(), *sr["guard_errors"].values()]
            ):
                raise ValueError("Nonfinite score: " + sid)
            points.append(
                dict(
                    sample_id=sid,
                    source_id=r["source_id"],
                    **values,
                    **sr["guard_errors"],
                )
            )
        with NamedTemporaryFile("w", dir=folder, delete=False, newline="") as out:
            writer = csv.DictWriter(
                out,
                fieldnames=[
                    "sample_id",
                    "source_id",
                    "ssim",
                    "kl1000",
                    "pq",
                    "reverb_msd",
                    *GUARDS,
                ],
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(points)
        Path(out.name).replace(folder / "per_clip.csv")
        print(arm, "verified", len(points), "Dev scores", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--arms", nargs="+", required=True)
    cli.add_argument(
        "--audio",
        type=Path,
        required=True,
        help="Flat directory of registered clean and input WAVs",
    )
    cli.add_argument(
        "--teacher",
        type=Path,
        required=True,
        help="Flat directory of registered A0 WAVs",
    )
    cli.add_argument(
        "--renders",
        type=Path,
        required=True,
        help="Directory containing <arm>_dev.json and <arm>_dev.zip",
    )
    cli.add_argument("--weights", type=Path, required=True)
    cli.add_argument("--attribute-source", type=Path)
    cli.add_argument("--cache", type=Path, required=True)
    cli.add_argument("--threads", type=int, default=3)
    measure(cli.parse_args())
