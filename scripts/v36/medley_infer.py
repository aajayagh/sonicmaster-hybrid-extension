"""Evaluate the registered MedleyDB mixes with frozen A0, v3 and gated B2."""

import argparse
import json
from pathlib import Path

import soundfile as sf
from scripts.v36 import inference as inf
from scripts.v36.dev_infer import provenance, save, setup
from scripts.v36.medley_cases import CASES


def run(out, proof=None, cpu_shard=None):
    import torch

    device = "cuda" if cpu_shard is None else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("MedleyDB inference requires Kaggle GPU")
    (manifest,) = Path("/kaggle/input").rglob("medley/manifest.json")
    path = Path("artifacts/v36/parity") / (
        "result.json" if device == "cuda" else "medley_cpu_result.json"
    )
    parity = json.loads(path.read_text())
    if (
        not parity.get("passed")
        or len(parity["rows"]) != 10
        or parity["config"].get("backend", "cuda") != device
    ):
        raise ValueError("Teacher and v3 parity required")
    if proof:
        gate = json.loads(proof.read_text())
        if (
            not gate.get("passed")
            or gate["n"] != 280
            or gate["n_sources"] != 40
            or abs(gate["pq"] - 7.5982) > 0.01
            or abs(gate["ssim"] - 0.7910) > 0.002
        ):
            raise ValueError("Dev B2 reproduction required for the gamma-one arm")
    rows = json.loads(manifest.read_text())
    names = {r["source_id"] for r in rows}
    if len(names) == 2 and inf.sha(manifest) != inf.sha(
        Path("artifacts/v36/medley/sample_manifest.json")
    ):
        raise ValueError("Sample inputs differ from the registered two-song stage")
    if (
        len(names) not in (2, 5)
        or len(rows) != len(names) * len(CASES)
        or any(
            {r["case"] for r in rows if r["source_id"] == s} != set(CASES)
            for s in names
        )
    ):
        raise ValueError("Unexpected MedleyDB cohort")
    if cpu_shard is not None:
        selected = set(sorted(names)[cpu_shard::2])
        rows = [r for r in rows if r["source_id"] in selected]
    torch.set_num_threads(3 if device == "cpu" else 2)
    out.mkdir(parents=True, exist_ok=False)
    teacher = inf.load_teacher(device=device)
    v3 = inf.load_v3(device=device)
    g1 = inf.load_v3(gamma_one=True, device=device) if proof else None
    doc = {
        "manifest_sha256": inf.sha(manifest),
        "config": provenance(torch, device),
        "parity_sha256": inf.sha(path),
        "cpu_shard": cpu_shard,
        "b2_proof": inf.sha(proof) if proof else None,
        "rows": [],
    }
    for i, r in enumerate(rows):
        sid = r["sample_id"]
        x_path = manifest.parent / "input" / (sid + ".wav")
        clean = manifest.parent / "clean" / (r["source_id"] + ".wav")
        tags, prompt = CASES[r["case"]]
        if (tags, prompt) != (r["degradations"], r["prompt"]) or any(
            inf.sha(p) != r["sha256"][k]
            for k, p in (("input", x_path), ("clean", clean))
        ):
            raise ValueError("Unexpected example " + sid)
        x = inf.array(x_path)
        a0 = inf.a0(teacher, x, prompt)
        a_path = out / "A0" / (sid + ".flac")
        arms = {"A0": inf.write_audio(a_path, a0)}
        n = min(r["frames"], len(x), len(a0), sf.info(clean).frames)
        s = inf.array(a_path, n)
        for arm, model in (
            [("v3", v3), ("v3_gamma1", g1)] if g1 is not None else [("v3", v3)]
        ):
            y, diag, diff = inf.hybrid(model, x[:n], s, check_chunk=(i == 0))
            if diff is not None and diff >= 1e-4:
                raise ValueError("MedleyDB chunk parity failed")
            arms[arm] = {
                **inf.write_audio(out / arm / (sid + ".flac"), y),
                **diag,
                "chunk_parity_max_abs": diff,
            }
        doc["rows"].append(
            {"sample_id": sid, "source_id": r["source_id"], "frames": n, "arms": arms}
        )
        save(out / "medley_infer.json", doc)
        print("MEDLEY", i + 1, len(rows), sid, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--gamma-proof", type=Path)
    p.add_argument("--cpu-shard", type=int, choices=(0, 1))
    args = p.parse_args()
    setup()
    run(args.out, args.gamma_proof, args.cpu_shard)
