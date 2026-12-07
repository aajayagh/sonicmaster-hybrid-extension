"""Replicate B2_gamma1 on archived A0_gt without invoking the teacher."""

import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from scripts.v36 import inference as inf
from scripts.v36.dev_infer import MANIFEST, ROOT, STAGE, extract, save


def score(shard, out):
    os.environ["USE_TF"] = "0"
    check = json.loads((ROOT / "artifacts/v36/parity/v3_cpu_check.json").read_text())
    if (
        check["v3_sha256"] != inf.V3
        or not check["chunk_lt_1e_4"]
        or abs(check["delta_ssim_vs_archived"]) >= 0.02 / 1000
    ):
        raise ValueError("The registered CPU v3 parity has not passed")
    protocol = json.loads(
        (ROOT / "artifacts/v36/blind_prompt/protocol.json").read_text()
    )
    if inf.sha(MANIFEST) != protocol["dev_manifest_sha256"]:
        raise ValueError("Dev registration changed")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "--disable-pip-version-check",
            "librosa==0.11.0",
            "scikit-image==0.25.2",
            "audiobox-aesthetics==0.0.4",
        ],
        check=True,
    )
    import torch
    from audiobox_aesthetics.infer import initialize_predictor
    from scripts.extension.eval_dev import logmel
    from scripts.extension.v4_runtime import spectral_scores

    rows = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])
    all_ids = {r["sample_id"] for r in rows}
    sources = sorted({r["source_id"] for r in rows})
    if len(rows) != 280 or len(sources) != 40:
        raise ValueError("Bad Dev cohort")
    selected = set(sources[shard::2])
    rows = [r for r in rows if r["source_id"] in selected]
    extract("dev", rows, all_ids)
    extract("a0", rows, all_ids)
    out.mkdir(parents=True, exist_ok=False)
    (marker,) = Path("/kaggle/input").rglob("v36_scorers.json")
    pq_file = marker.parent / "audiobox_checkpoint.pt"
    pq_sha = inf.sha(pq_file)
    if pq_sha != inf.PQ_SHA:
        raise ValueError("Changed PQ checkpoint")
    torch.set_num_threads(3)
    model = inf.load_v3(gamma_one=True, device="cpu")
    predictor = initialize_predictor(str(pq_file))
    result = {
        "arm": "B2_gamma1",
        "backend": "cpu",
        "shard": shard,
        "shards": 2,
        "v3_sha256": inf.V3,
        "radar_sha256": inf.RADAR,
        "pq_checkpoint_sha256": pq_sha,
        "teacher": "archived A0_gt; per-file SHA verified",
        "torch": str(torch.__version__),
        "rows": [],
    }
    with torch.inference_mode():
        for start in range(0, len(rows), 3):
            measured = []
            inputs = []
            for row in rows[start : start + 3]:
                sid, n = row["sample_id"], row["frames"]
                x = inf.array(STAGE / (sid + "_input.wav"), n)
                s = inf.array(STAGE / (sid + "_A0.wav"), n)
                y, diag, diff = inf.hybrid(
                    model, x, s, check_chunk=(not result["rows"] and not measured)
                )
                if diff is not None and diff >= 1e-4:
                    raise ValueError("Gamma-one chunk parity failed")
                path = out / "audio" / (sid + ".flac")
                audio_meta = inf.write_audio(path, y)
                pcm = inf.array(path, n)
                clean = inf.array(STAGE / (row["source_id"] + "_clean.wav"), n)
                ssim, kl = spectral_scores(logmel(clean.mean(1)), pcm.T)
                inputs.append(
                    {"path": torch.from_numpy(pcm.T.copy()), "sample_rate": 44100}
                )
                measured.append(
                    {
                        "sample_id": sid,
                        "source_id": row["source_id"],
                        "frames": n,
                        "ssim": float(ssim),
                        "kl1000": float(kl),
                        "u_eff": diag["u_eff_mean"],
                        "output_sha256": audio_meta["sha256"],
                        "chunk_max_abs": diff,
                    }
                )
            for item, pred in zip(measured, predictor.forward(inputs), strict=True):
                item["pq"] = float(pred["PQ"])
            result["rows"].extend(measured)
            save(out / "v36_gamma_scores.json", result)
            print("B2_GAMMA1", shard, len(result["rows"]), len(rows), flush=True)
    result["complete"] = len(result["rows"]) == 140
    save(out / "v36_gamma_scores.json", result)


def aggregate(out):
    from scripts.v36.summarize_scores import bca, make_weights

    manifest = json.loads(MANIFEST.read_text())
    ids = {r["sample_id"]: r["source_id"] for r in manifest}
    reports = [
        json.loads(p.read_text())
        for p in Path("/kaggle/input").rglob("v36_gamma_scores.json")
    ]
    if (
        len(reports) != 2
        or {r["shard"] for r in reports} != {0, 1}
        or not all(r.get("complete") for r in reports)
    ):
        raise ValueError("Need both complete gamma shards")
    for r in reports:
        if (r["arm"], r["v3_sha256"], r["pq_checkpoint_sha256"]) != (
            "B2_gamma1",
            inf.V3,
            inf.PQ_SHA,
        ):
            raise ValueError("Gamma or scorer lock mismatch")
    rows = sorted([v for r in reports for v in r["rows"]], key=lambda r: r["sample_id"])
    if len(rows) != 280 or {r["sample_id"]: r["source_id"] for r in rows} != ids:
        raise ValueError("Different Dev registration")
    archived = ROOT / "artifacts/10_extension/v5/oracle_b2_dev280"
    old_pq = json.loads((archived / "pq.json").read_text())
    pq_by_id = dict(zip(old_pq["ids"], old_pq["scores"]["B2_gamma1"], strict=True))
    ssim_by_id = {
        r["sample_id"]: r["ssim"]
        for r in json.loads((archived / "spectral.json").read_text())
        if r["arm"] == "B2_gamma1"
    }
    if set(pq_by_id) != set(ids) or set(ssim_by_id) != set(ids):
        raise ValueError("Archived comparison has different Dev IDs")
    for r in rows:
        sid = r["sample_id"]
        r["historical_pq"] = pq_by_id[sid]
        r["delta_pq_vs_history"] = r["pq"] - pq_by_id[sid]
        r["historical_ssim"] = ssim_by_id[sid]
        r["delta_ssim_vs_history"] = r["ssim"] - ssim_by_id[sid]
    registered = json.loads(
        (ROOT / "artifacts/v36/blind_prompt/protocol.json").read_text()
    )["bootstrap"]
    n, seed = registered["B"], registered["seed"]
    w = make_weights(rows, n, seed)
    result = {
        "n": len(rows),
        "n_sources": len(set(ids.values())),
        "arm": "B2_gamma1",
        "backend": "cpu",
        "pq_checkpoint_sha256": inf.PQ_SHA,
        "v3_sha256": inf.V3,
        "B": n,
        "seed": seed,
    }
    for key in ("pq", "ssim"):
        a = (w @ np.array([r[key] for r in rows])) / w.sum(1)
        result[key] = float(a[0])
        result[key + "_ci95"] = bca(a[0], a[1 : n + 1], a[n + 1 :])["ci95"]
    result["passed"] = (
        abs(result["pq"] - 7.5982) <= 0.01 and abs(result["ssim"] - 0.7910) <= 0.002
    )
    result["reference"] = {
        "All_PQ": 7.5982,
        "All_Mel_SSIM": 0.7910,
        "pq_tolerance": 0.01,
        "ssim_tolerance": 0.002,
        "pq_source_sha256": inf.sha(archived / "pq.json"),
        "spectral_source_sha256": inf.sha(archived / "spectral.json"),
    }
    result["max_abs_per_clip_vs_archived"] = {
        key: max(abs(r["delta_" + key + "_vs_history"]) for r in rows)
        for key in ("pq", "ssim")
    }
    out.mkdir(parents=True, exist_ok=False)
    save(out / "gamma_gate.json", result)
    with (out / "gamma_dev_scores.csv").open("x", newline="") as f:
        fields = [
            "sample_id",
            "source_id",
            "frames",
            "pq",
            "ssim",
            "kl1000",
            "u_eff",
            "output_sha256",
            "chunk_max_abs",
            "historical_pq",
            "delta_pq_vs_history",
            "historical_ssim",
            "delta_ssim_vs_history",
        ]
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(result), flush=True)


def compare_to_a0(out):
    from scripts.v36.parity_score_check import score_archived_a0
    from scripts.v36.summarize_scores import bca, make_weights

    (gate_path,) = Path("/kaggle/input").rglob("gamma_gate.json")
    gate = json.loads(gate_path.read_text())
    scored = gate_path.with_name("gamma_dev_scores.csv")
    with scored.open(newline="") as f:
        gamma = list(csv.DictReader(f))
    rows = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])
    protocol = json.loads(
        (ROOT / "artifacts/v36/blind_prompt/protocol.json").read_text()
    )
    if (
        not gate["passed"]
        or gate["n"] != len(rows)
        or gate["n"] != 280
        or gate["n_sources"] != 40
        or gate["pq_checkpoint_sha256"] != inf.PQ_SHA
        or gate["v3_sha256"] != inf.V3
        or gate["backend"] != "cpu"
        or inf.sha(MANIFEST) != protocol["dev_manifest_sha256"]
    ):
        raise ValueError("Unexpected gamma gate or Dev registration")
    for g, r in zip(gamma, rows, strict=True):
        if (g["sample_id"], g["source_id"], int(g["frames"])) != (
            r["sample_id"],
            r["source_id"],
            r["frames"],
        ):
            raise ValueError("Gamma and A0 have different IDs or scoring intervals")
    baseline, provenance = score_archived_a0(rows)
    if provenance["device"] != "cpu":
        raise ValueError("Both PQ measurements require the same CPU backend")
    paired = []
    for g, a in zip(gamma, baseline, strict=True):
        if g["sample_id"] != a["sample_id"]:
            raise ValueError("Unmatched baseline ID")
        value = float(g["pq"])
        paired.append(
            {
                "sample_id": a["sample_id"],
                "source_id": g["source_id"],
                "frames": a["frames"],
                "pq_gamma1": value,
                "pq_a0": a["pq"],
                "delta_pq": value - a["pq"],
            }
        )
    B, seed = protocol["bootstrap"]["B"], protocol["bootstrap"]["seed"]
    w = make_weights(rows, B, seed)
    result = {
        "n": len(rows),
        "n_sources": len({r["source_id"] for r in rows}),
        "bootstrap": protocol["bootstrap"],
        "scorer": provenance,
        "gamma_gate_sha256": inf.sha(gate_path),
        "gamma_scores_sha256": inf.sha(scored),
        "dev_manifest_sha256": inf.sha(MANIFEST),
        "acceptance_delta": protocol["acceptance_delta_pq_vs_own_A0"],
    }
    for field in ("pq_gamma1", "pq_a0", "delta_pq"):
        values = w @ np.array([r[field] for r in paired]) / w.sum(axis=1)
        result[field] = bca(values[0], values[1 : B + 1], values[B + 1 :])
    if abs(result["pq_gamma1"]["estimate"] - gate["pq"]) > 1e-9:
        raise ValueError("Different aggregate gamma PQ")
    result["meets_point_threshold"] = (
        result["delta_pq"]["estimate"] >= result["acceptance_delta"]
    )
    out.mkdir(parents=True, exist_ok=False)
    save(out / "gamma_vs_a0.json", result)
    with (out / "gamma_vs_a0.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, list(paired[0]))
        writer.writeheader()
        writer.writerows(paired)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--shard", type=int, choices=(0, 1))
    mode.add_argument("--aggregate", action="store_true")
    mode.add_argument("--compare-to-a0", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.compare_to_a0:
        compare_to_a0(a.out)
    elif a.aggregate:
        aggregate(a.out)
    else:
        score(a.shard, a.out)
