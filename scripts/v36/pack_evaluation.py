"""Build private evaluation packages after validating V36's scientific gates."""

import argparse
import json

from package_job import ROOT, build

DEV = "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
W4 = "artifacts/v36/blind_prompt/protocol.json"
PARITY = "artifacts/v36/parity/result.json"
CPU_PARITY = "artifacts/v36/parity/medley_cpu_result.json"
GAMMA = "artifacts/v36/medley/gamma_gate.json"
VAL = "artifacts/v36/val/"
OWNER = "maitvng"
WAVS = [OWNER + "/sc203-v36-dev280-inputs", OWNER + "/sc203-v36-dev280-a0"]
ASSETS = "aajayagh/sc203-frozen-assets-20261104"
SCORERS = OWNER + "/sc203-v36-scorer-assets-r1"
MEDLEY = OWNER + "/sc203-v36-medley-stage-r1"
HYBRID = [
    "scripts/extension/" + name + ".py"
    for name in (
        "branch_r",
        "v4_alignment",
        "v4_models",
        "v4_8_phase_utility",
        "v5_core",
    )
]
INFERENCE = ["scripts/v36/inference.py", "scripts/v36/dev_infer.py"]
METRICS = [
    *INFERENCE,
    "scripts/v36/scorer_assets.py",
    "scripts/neural_codec_bypass/fallback_attributes.py",
    *[
        "scripts/extension/" + name + ".py"
        for name in (
            "a1_followup_score",
            "eval_dev",
            "v4_runtime",
            "v4_clap",
            "v4_rescore_dev",
            "v4_rescore_perceptual",
        )
    ],
]
ASSIGNED = ["maitvng", "maitvng", "doanemily", "doanemily", "hoangan269"]


def pack(cmd, shard, version, part, panel, kind, refs, plain, cpu=False):
    if (ROOT / "STOP").is_file():
        raise RuntimeError("V36 hard stop")
    owner = OWNER
    datasets = []
    kernels = []
    gpu = False
    if cpu and not (
        cmd in ("w4", "medley") or (cmd == "score" and part == "perceptual")
    ):
        raise ValueError(
            "--cpu applies to Dev or MedleyDB inference and perceptual scoring"
        )
    parity_path = CPU_PARITY if cpu else PARITY
    if cmd in ("w4", "medley", "val"):
        proof = json.loads((ROOT / parity_path).read_text())
        if (
            not proof["passed"]
            or len(proof["rows"]) != 10
            or proof["config"].get("backend", "cuda") != ("cpu" if cpu else "cuda")
        ):
            raise ValueError("Expected passed A0/v3 parity")
    if cmd == "w4":
        shards = 3 if cpu else 2
        if shard not in range(shards):
            raise ValueError(f"Expected one of {shards} source-disjoint W4 shards")
        name = f"w4-cpu-s{shard}" if cpu else f"w4-s{shard}"
        entry = "scripts/v36/dev_infer.py"
        files = [
            "scripts/v36/inference.py",
            "scripts/v36/gamma_one.py",
            *HYBRID,
            DEV,
            W4,
            parity_path,
        ]
        args = [
            "w4",
            "--shard",
            str(shard),
            "--shards",
            str(shards),
            "--out",
            f"/kaggle/working/w4_s{shard}",
        ]
        datasets = [ASSETS, *WAVS]
        if cpu:
            args.append("--cpu")
        gpu = not cpu
    elif cmd == "medley":
        name = f"medley-cpu-s{shard}" if cpu else "medley-infer"
        entry = "scripts/v36/medley_infer.py"
        files = [
            *INFERENCE,
            "scripts/v36/medley_cases.py",
            "artifacts/v36/medley/sample_manifest.json",
            "scripts/v36/gamma_one.py",
            *HYBRID,
            parity_path,
        ]
        args = ["--out", "/kaggle/working/medley_infer"]
        if cpu:
            if shard not in (0, 1):
                raise ValueError("CPU MedleyDB uses two disjoint source shards")
            args.extend(["--cpu-shard", str(shard)])
        if not plain:
            gate = json.loads((ROOT / GAMMA).read_text())
            if not gate["passed"]:
                raise ValueError("B2 gate failed; plain mode is available")
            files.append(GAMMA)
            args.extend(["--gamma-proof", GAMMA])
        datasets = [ASSETS]
        kernels = refs or [MEDLEY]
        gpu = not cpu
    elif cmd == "score":
        name = f"{panel}-{part}"
        entry = "scripts/v36/score_worker.py"
        files = [*METRICS, DEV]
        args = [panel, part, "--out", f"/kaggle/working/{panel}_{part}"]
        if not refs:
            raise ValueError("Supply actual completed inference ref(s) with --ref")
        kernels = [*refs]
        if panel == "dev":
            datasets = WAVS
        else:
            kernels.append(MEDLEY)
        if part == "perceptual":
            gpu = not cpu
            if cpu:
                name += "-cpu"
                args.append("--cpu")
            kernels.append(SCORERS)
    elif cmd == "summary":
        name = panel + "-summary"
        entry = "scripts/v36/summarize_scores.py"
        files = [DEV, W4]
        args = [panel, "--out", f"/kaggle/working/{panel}_summary"]
        if len(refs) != 2:
            raise ValueError("Supply both fresh scoring jobs")
        args.extend(["--summary-ref", f"{owner}/sc203-v36-{name}-r{version}"])
        for ref in refs:
            args.extend(["--score-ref", ref])
        kernels = [*refs]
        if panel == "medley":
            kernels.append(MEDLEY)
    elif cmd == "val":
        owner = ASSIGNED[shard]
        name = f"val-a0-{kind}-s{shard}"
        entry = "scripts/v36/val_infer.py"
        files = [
            *INFERENCE,
            PARITY,
            *(
                VAL + n
                for n in (
                    "val_manifest.csv",
                    "clean_splits_audit.json",
                    "native_input_refs.json",
                    f"ready_s{shard}.json",
                )
            ),
        ]
        if kind == "blind":
            files.append(VAL + "gt_dataset_receipt.json")
        args = [
            "--kind",
            kind,
            "--shard",
            str(shard),
            "--out",
            f"/kaggle/working/val_{kind}_s{shard}",
        ]
        ready = json.loads((ROOT / (VAL + f"ready_s{shard}.json")).read_text())
        if (
            ready["owner"],
            ready["shard"],
            ready["private"],
            ready["total"],
            ready["n_sources"],
        ) != (owner, shard, True, 700, 100):
            raise ValueError("Input stage is incomplete")
        if refs and refs != [ready["kernel"]]:
            raise ValueError("Reference differs from verified input stage")
        datasets = [ASSETS, ready["dataset"]]
        kernels = [ready["kernel"]]
        gpu = True
    elif cmd == "gamma-summary":
        name = "gamma-gate"
        entry = "scripts/v36/gamma_recheck.py"
        files = [
            *INFERENCE,
            DEV,
            W4,
            "scripts/v36/summarize_scores.py",
            "artifacts/10_extension/v5/oracle_b2_dev280/pq.json",
            "artifacts/10_extension/v5/oracle_b2_dev280/spectral.json",
        ]
        args = ["--aggregate", "--out", "/kaggle/working/gamma_gate"]
        kernels = refs or [owner + f"/sc203-v36-gamma-dev-s{s}-r1" for s in range(2)]
    else:
        from val_delivery import api_for, private_version

        name = f"val-verify-{kind}"
        entry = "scripts/v36/val_verify.py"
        files = ["scripts/v36/inference.py", VAL + "val_manifest.csv", PARITY]
        dataset = owner + "/sc203-v36-val-a0-" + kind
        dataset_version = private_version(api_for(owner), dataset)
        args = ["--ref", dataset, "--dataset-version", str(dataset_version)]
        datasets = [dataset]
    slug = f"sc203-v36-{name}-r{version}"
    build(
        owner,
        slug,
        slug.replace("-", " ").title(),
        entry,
        files,
        args,
        datasets,
        kernels,
        gpu,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "job",
        choices=("w4", "medley", "score", "summary", "val", "verify", "gamma-summary"),
    )
    p.add_argument("--shard", type=int, choices=range(5), default=0)
    p.add_argument("--version", type=int, default=1)
    p.add_argument("--part", choices=("spectral", "perceptual"), default="spectral")
    p.add_argument("--panel", choices=("dev", "medley"), default="dev")
    p.add_argument("--kind", choices=("gt", "blind"), default="gt")
    p.add_argument("--ref", action="append", default=[])
    p.add_argument("--plain", action="store_true", help="MedleyDB without gamma=1")
    p.add_argument(
        "--cpu",
        "--cpu-medley",
        dest="cpu",
        action="store_true",
        help="Use CPU for matched Dev/Medley inference or perceptual scoring",
    )
    a = p.parse_args()
    pack(a.job, a.shard, a.version, a.part, a.panel, a.kind, a.ref, a.plain, a.cpu)
