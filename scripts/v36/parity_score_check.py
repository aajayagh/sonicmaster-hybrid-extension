"""Check the production scorers on the ten registered examples and archived A0."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.v36 import inference as inf
from scripts.v36.dev_infer import MANIFEST, ROOT, STAGE, extract, save


def selection():
    rows = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])[:10]
    spec = json.loads((ROOT / "artifacts/v36/parity/selection.json").read_text())
    if inf.sha(MANIFEST) != spec["manifest_sha256"] or [
        r["sample_id"] for r in rows
    ] != [r["sample_id"] for r in spec["clips"]]:
        raise ValueError("Parity selection changed")
    return rows, spec["clips"]


def score_archived_a0(rows):
    os.environ["USE_TF"] = "0"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "--disable-pip-version-check",
            "audiobox-aesthetics==0.0.4",
        ],
        check=True,
    )
    import torch
    from audiobox_aesthetics.infer import initialize_predictor

    extract("a0", rows, {r["sample_id"] for r in rows})
    (lock,) = Path("/kaggle/input").rglob("v36_scorers.json")
    path = lock.parent / "audiobox_checkpoint.pt"
    if inf.sha(path) != inf.PQ_SHA:
        raise ValueError("PQ checkpoint changed")
    torch.set_num_threads(3)
    predictor = initialize_predictor(str(path))
    out = []
    with torch.inference_mode():
        for i in range(0, len(rows), 3):
            batch = rows[i : i + 3]
            samples = [
                torch.from_numpy(
                    inf.array(
                        STAGE / (r["sample_id"] + "_A0.wav"), r["frames"]
                    ).T.copy()
                )
                for r in batch
            ]
            pred = predictor.forward(
                [{"path": a, "sample_rate": 44100} for a in samples]
            )
            for r, v in zip(batch, pred, strict=True):
                out.append(
                    {
                        "sample_id": r["sample_id"],
                        "frames": r["frames"],
                        "pq": float(v["PQ"]),
                    }
                )
            if (i + len(batch)) % 30 == 0:
                print("A0 PQ", i + len(batch), len(rows), flush=True)
    return out, {
        "weight_sha256": inf.PQ_SHA,
        "torch": str(torch.__version__),
        "device": str(predictor.device),
    }


def run():
    rows, clips = selection()
    out, provenance = score_archived_a0(rows)
    for r, clip in zip(out, clips, strict=True):
        r["historical_pq"] = clip["pq_A0"]
        r["delta"] = r["pq"] - clip["pq_A0"]
    save(
        Path("/kaggle/working/archived_a0_pq.json"),
        {
            **provenance,
            "rows": out,
            "max_abs_delta": max(abs(r["delta"]) for r in out),
        },
    )


def check_spectrum():
    from scripts.v36.score_worker import configure, run_spectrum

    configure("spectral")
    rows, _ = selection()
    ids = {r["sample_id"] for r in rows}
    for kind in ("dev", "a0"):
        extract(kind, rows, ids)
    listing = []
    for r in rows:
        sid = r["sample_id"]
        x = STAGE / (sid + "_input.wav")
        clean = STAGE / (r["source_id"] + "_clean.wav")
        listing.append(
            (r, r["frames"], x, clean, {"input": x, "A0": STAGE / (sid + "_A0.wav")})
        )
    out = Path("/kaggle/working/spectral_check")
    out.mkdir(exist_ok=False)
    evaluator = run_spectrum(listing, out)
    measured = json.loads((out / "spectral.json").read_text())
    archive = ROOT / "artifacts/10_extension/v5/oracle_b2_dev280/spectral.json"
    old = {
        (r["sample_id"], r["arm"]): r
        for r in json.loads(archive.read_text())
        if r["sample_id"] in ids and r["arm"] in ("input", "A0")
    }
    if set(measured) != ids or len(old) != 2 * len(ids):
        raise ValueError("Different spectral registration")
    deltas, missing, counts = {}, [], {}
    for sid in sorted(ids):
        for arm in ("input", "A0"):
            new, ref = measured[sid][arm], old[sid, arm]
            values = {k: new[k] for k in ("ssim", "kl1000", "msd") if k in new}
            baseline = {
                k: ref[k] for k in ("ssim", "kl1000", "msd") if ref.get(k) is not None
            }
            values.update({"guard/" + k: v for k, v in new["guard_errors"].items()})
            baseline.update({"guard/" + k: v for k, v in ref["errors"].items()})
            if values.keys() != baseline.keys():
                missing.append(
                    {
                        "sample_id": sid,
                        "arm": arm,
                        "only_measured": sorted(values.keys() - baseline.keys()),
                        "only_archived": sorted(baseline.keys() - values.keys()),
                    }
                )
            for key in values.keys() & baseline.keys():
                counts[key] = counts.get(key, 0) + 1
                deltas[key] = max(
                    deltas.get(key, 0.0), abs(values[key] - baseline[key])
                )
    save(
        out / "comparison.json",
        {
            "clips": len(ids),
            "sources": len({r["source_id"] for r in rows}),
            "arms": ["input", "A0"],
            "sample_ids": sorted(ids),
            "counts": counts,
            "max_abs_delta": deltas,
            "coverage_differences": missing,
            "attribute_source_sha256": evaluator,
            "archived_spectral_sha256": inf.sha(archive),
            "measured_spectral_sha256": inf.sha(out / "spectral.json"),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--spectral", action="store_true")
    if parser.parse_args().spectral:
        check_spectrum()
    else:
        run()
