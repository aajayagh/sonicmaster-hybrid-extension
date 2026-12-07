"""Reconcile a finished Kaggle panel with its two scoring passes before reporting it."""

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path

from job_result import check_private_package, inspect, keep_bytes
from kaggle_control import ROOT, check_workspace
from pack_evaluation import DEV, OWNER
from pack_evaluation import W4 as PROTOCOL
from report_scores import blind, medley
from report_scores import main as render
from val_delivery import api_for


def outputs(api, ref, folder, names):
    check_private_package(api, ref)
    if str(api.kernels_status(ref).status).split(".")[-1] != "COMPLETE":
        raise ValueError("Expected a completed private score job: " + ref)
    base = ROOT / ".git/v36-jobs" / ref / "outputs" / folder
    if (
        any(not (base / name).is_file() for name in names)
        and inspect(ref, [folder + "/" + name for name in names]) != "COMPLETE"
    ):
        raise ValueError("Kaggle job is incomplete: " + ref)
    if any(not (base / name).is_file() for name in names):
        raise ValueError("Missing score evidence: " + ref)
    return base


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(panel, ref, manifest=None):
    check_workspace()
    prefix = f"{OWNER}/sc203-v36-{panel}-"
    if not re.fullmatch(prefix + r"summary-r[0-9]+", ref):
        raise ValueError("Unexpected panel summary reference")
    area = ROOT / "artifacts/v36" / ("blind_prompt" if panel == "dev" else "medley")
    if manifest is None:
        manifest = ROOT / DEV if panel == "dev" else area / "sample_manifest.json"
    api = api_for(OWNER)
    base = outputs(api, ref, panel + "_summary", ("summary.json", "per_clip.csv"))
    d = json.loads((base / "summary.json").read_text())
    protocol = json.loads((ROOT / PROTOCOL).read_text())
    if (
        d["panel"],
        d["summary_kernel"],
        d["bootstrap"],
        d["manifest_sha256"],
        d["per_clip_sha256"],
    ) != (
        panel,
        ref,
        protocol["bootstrap"],
        digest(manifest),
        digest(base / "per_clip.csv"),
    ):
        raise ValueError("Summary hashes, panel or bootstrap differ from registration")
    roster = json.loads(manifest.read_text())
    registered = {r["sample_id"]: r for r in roster}
    all_group = d["groups"]["all"]
    if (len(roster), len(registered), len({r["source_id"] for r in roster})) != (
        all_group["clips"],
        all_group["clips"],
        all_group["sources"],
    ):
        raise ValueError("Cohort differs from the registered manifest")
    raw = {}
    score_hashes = {}
    for source in d["score_kernels"]:
        match = re.fullmatch(prefix + r"(spectral|perceptual)(?:-cpu)?-r[0-9]+", source)
        if not match or match[1] in raw:
            raise ValueError("Invalid or repeated scorer reference")
        part = match[1]
        files = ("spectral.json", "radar.json") if part == "spectral" else ("pq.json",)
        folder = outputs(
            api, source, f"{panel}_{part}", (*files, "score_provenance.json")
        )
        pr = json.loads((folder / "score_provenance.json").read_text())
        if pr != d["provenance"][part] or (pr["panel"], pr["part"]) != (panel, part):
            raise ValueError("Summary and scorer provenance disagree")
        if len(pr["ids"]) != len(roster) or set(pr["ids"]) != registered.keys():
            raise ValueError("Scorer IDs differ from registration")
        raw[part] = {}
        for name in files:
            payload = (folder / name).read_bytes()
            score_hashes[name] = hashlib.sha256(payload).hexdigest()
            raw[part][name] = json.loads(payload)
            archive = area / f"{part}_{source.rsplit('-', 1)[1]}" / name
            if archive.is_file() and digest(archive) != score_hashes[name]:
                raise ValueError("Scorer differs from its archived output: " + name)
    if set(raw) != {"spectral", "perceptual"}:
        raise ValueError("Both fresh scorers are required")
    spectral, perceptual = (d["provenance"][k] for k in ("spectral", "perceptual"))
    score_hashes["embeddings.npz"] = perceptual["embeddings_sha256"]
    if "score_file_sha256" in d and d["score_file_sha256"] != score_hashes:
        raise ValueError("Summary used different raw scoring files")
    for field in (
        "ids",
        "arms",
        "scoring_frames",
        "inference_backend",
        "parity_sha256",
        "inference_receipt_sha256",
    ):
        if spectral[field] != perceptual[field]:
            raise ValueError("Scoring passes disagree on " + field)
    locks = json.loads(
        (ROOT / "artifacts/v36/blind_prompt/scorer_assets.json").read_text()
    )
    if perceptual["weight_sha256"] != {k: v["sha256"] for k, v in locks.items()}:
        raise ValueError("Different perceptual scorer weights")
    proof = (
        ROOT
        / "artifacts/v36/parity"
        / (
            "medley_cpu_result.json"
            if spectral["inference_backend"] == "cpu"
            else "result.json"
        )
    )
    if spectral["parity_sha256"] != digest(proof):
        raise ValueError("Different inference parity receipt")
    if panel == "dev":
        index = json.loads((area / "inference.json").read_text())
        if (index["dev_manifest_sha256"], index["parity_sha256"]) != (
            digest(manifest),
            digest(proof),
        ):
            raise ValueError("Different registered Dev inference inputs")
        expected_hashes = [s["inference_receipt_sha256"] for s in index["shards"]]
    elif manifest == area / "sample_manifest.json":
        expected_hashes = [digest(area / f"infer_s{s}.json") for s in range(2)]
    else:
        expected_hashes = None
    if expected_hashes is not None and sorted(expected_hashes) != sorted(
        spectral["inference_receipt_sha256"]
    ):
        raise ValueError(
            "Scorers used different inference shards from the verified panel"
        )
    arms = protocol["arms"] if panel == "dev" else ["input", "A0", "v3", "v3_gamma1"]
    if spectral["arms"] != arms or set(all_group["arms"]) != set(arms):
        raise ValueError("Missing registered score arm")
    frames = dict(zip(spectral["ids"], spectral["scoring_frames"], strict=True))
    seen = set()
    with (base / "per_clip.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            sid, arm = r["sample_id"], r["arm"]
            if (sid, arm) in seen or sid not in registered or arm not in arms:
                raise ValueError("Unregistered or duplicate score row")
            if (
                r["source_id"] != registered[sid]["source_id"]
                or int(r["frames"]) != frames[sid]
            ):
                raise ValueError("Score row has a different source or interval")
            sp = raw["spectral"]["spectral.json"][sid][arm]
            rd = raw["spectral"]["radar.json"].get(sid, {}).get(arm, {})
            values = {
                "ssim": sp["ssim"],
                "kl1000": sp["kl1000"],
                "reverb_msd": sp.get("msd"),
                "pq": raw["perceptual"]["pq.json"][sid][arm],
                "u_loc": rd.get("u_loc_mean"),
                "u_eff": rd.get("u_eff_mean"),
            }
            for k, value in values.items():
                if value is None:
                    if r[k] != "":
                        raise ValueError(f"Unexpected {sid}/{arm}/{k}")
                elif not math.isfinite(value) or float(r[k]) != value:
                    raise ValueError(f"Scorer and CSV differ on {sid}/{arm}/{k}")
            seen.add((sid, arm))
    if len(seen) != len(registered) * len(arms):
        raise ValueError("Incomplete per-clip score table")
    # Exercise every report table before promoting the verified result files.
    (blind if panel == "dev" else medley)(d)
    check_workspace()
    names = ("per_clip.csv", "summary.json")
    for name in names:
        dest = area / name
        if dest.exists() and digest(dest) != digest(base / name):
            raise ValueError("Conflicting recorded evidence: " + name)
    for name in names:
        keep_bytes(area / name, (base / name).read_bytes())
    render(panel)
    print(
        "Recorded",
        panel,
        all_group["sources"],
        "sources,",
        len(registered),
        "clips,",
        len(seen),
        "scored rows",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", choices=("dev", "medley"))
    parser.add_argument("ref")
    parser.add_argument("--manifest", type=Path)
    a = parser.parse_args()
    record(a.panel, a.ref, a.manifest)
