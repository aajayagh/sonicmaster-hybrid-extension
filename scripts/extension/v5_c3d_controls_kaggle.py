"""Submit private C3d.4 shards, then validate and aggregate their controls."""
from __future__ import annotations

import argparse
import ast
import base64
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import time
import zipfile
import zlib

from scripts.extension.v5_c3d_collect_kaggle import RECOVERY, RUN, client, read, write

FOLDER = RUN / "c3d_controls"
JOB_ROOT = RECOVERY / "controls_jobs"
TEMPLATE = RECOVERY / "template"
PREDECESSORS = ("sc203-v5-c3d-r04-local100-v1", "sc203-v5-c3d-r04-last280-v1",
                "sc203-v5-c3d-r04-recover-local-v1")
CONTROL_FILE = Path("scripts/extension/v5_c3d_controls_run.py")
ARMS = ("zero", "average", "shift42", "shift43", "shift44", "shuffle42", "shuffle43", "shuffle44")


def build():
    template = read(TEMPLATE / "kernel-metadata.json")
    source = (TEMPLATE / template["code_file"]).read_text(encoding="utf-8-sig")
    encoded, = (
        node.args[0].value for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr == "b64decode" and isinstance(node.args[0], ast.Constant)
    )
    files = json.loads(zlib.decompress(base64.b64decode(encoded)))
    spectral_path = "artifacts/10_extension/v5/clean_retrain/c3b/spectral.json"
    spectral = json.loads(base64.b64decode(files[spectral_path]))
    arm = "c4_v3_learned_gamma1"
    parity = {sid: {arm: {"ssim": values[arm]["ssim"]}} for sid, values in spectral.items()}
    files[spectral_path] = base64.b64encode(json.dumps(parity, separators=(",", ":")).encode()).decode()
    registry = (RUN / "c3c/registry.json").read_bytes()
    files["c3d_registry.json"] = base64.b64encode(registry).decode()
    files[CONTROL_FILE.as_posix()] = base64.b64encode(CONTROL_FILE.read_bytes()).decode()
    packed = base64.b64encode(zlib.compress(json.dumps(files).encode(), 9)).decode()
    source = source.replace(encoded, packed, 1)
    assert source.count("score.main()") == 1
    packages = []
    for group, (start, end) in enumerate(((0, 280), (280, 560)), 1):
        slug = f"sc203-v5-c3d-r04-controls-{group}-v2"
        directory = JOB_ROOT / slug
        directory.mkdir(parents=True, exist_ok=True)
        program = source.replace("score.main()", "from scripts.extension.v5_c3d_controls_run import run as run_controls\n"
                                 f"run_controls(work, learned, weights, ({start}, {end}))")
        preflight = ast.parse(program)
        call = preflight.body[-1].value
        bound = {
            name.id for statement in preflight.body[:-1] if isinstance(statement, ast.Assign)
            for target in statement.targets for name in ast.walk(target) if isinstance(name, ast.Name)
        }
        if any(isinstance(arg, ast.Name) and arg.id not in bound for arg in call.args):
            raise ValueError("Control driver passed an unbound Kaggle input")
        compile(program, "kernel.py", "exec")
        if len(program.encode()) > 900_000:
            raise ValueError("Kaggle script exceeds the source size limit")
        (directory / "kernel.py").write_text(program, encoding="utf8")
        meta = dict(id=f"maitvng/{slug}", title=slug, code_file="kernel.py", language="python", kernel_type="script",
                    is_private=True, enable_gpu=True, enable_tpu=False, enable_internet=False,
                    dataset_sources=template["dataset_sources"], competition_sources=[],
                    kernel_sources=[ref + "/1" for ref in template["kernel_sources"]]
                                   + [f"maitvng/{ref}/1" for ref in PREDECESSORS])
        assert all(ref.startswith("maitvng/") for ref in meta["dataset_sources"] + meta["kernel_sources"])
        write(directory / "kernel-metadata.json", meta)
        packages.append((directory, start, end))
    return packages


def submit(api, directory):
    receipt = directory / "submission.json"
    if receipt.is_file():
        return read(receipt)
    response = api.kernels_push(str(directory), acc="NvidiaTeslaT4", timeout=43200)
    if response.error or response.invalid_kernel_sources or response.invalid_dataset_sources:
        raise RuntimeError(f"Kaggle submission rejected: {response.error or response.invalid_kernel_sources or response.invalid_dataset_sources}")
    ref = read(directory / "kernel-metadata.json")["id"]
    job = {"ref": ref, "version": response.version_number}
    write(receipt, job)
    print(f"Submitted {ref} v{job['version']}", flush=True)
    return job


def fetch(api, directory, job, expected):
    output = directory / "download"
    page = None
    while True:
        _, page = api.kernels_output(f"{job['ref']}/{job['version']}", str(output), page_token=page,
                                     page_size=100, file_pattern=r"(?:^|/)c3d_controls/(cases\.zip|contract\.json)$")
        if not page:
            break
    contract_path, = output.rglob("contract.json")
    contract = read(contract_path)
    assert contract["ids"] == expected
    assert contract["arms"] == list(ARMS)
    original = read(RUN / "c3d/protocol.json")
    assert contract["checkpoint_sha256"] == original["checkpoint"]
    assert contract["audiobox_sha256"] == original["perceptual_hashes"]["audiobox_checkpoint.pt"]
    assert contract["protocol_sha256"] == original["registry"]
    assert contract["implementation_sha256"] == hashlib.sha256(CONTROL_FILE.read_bytes()).hexdigest()
    with zipfile.ZipFile(contract_path.with_name("cases.zip")) as archive:
        assert sorted(archive.namelist()) == sorted(f"{sid}.json" for sid in expected)
        cases = [json.loads(archive.read(f"{sid}.json")) for sid in expected]
    for sid, case in zip(expected, cases, strict=True):
        assert case["sample_id"] == sid
        assert case["identity_max_abs"] <= 2e-6 and case["ola_max_abs"] <= 2e-6
        assert case["donors"] == {f"shuffle{seed}": mapping[sid] for seed, mapping in contract["donors"].items()}
        assert set(case["routing"]) == {"111", *ARMS}
    write(directory / "collection.json", {"validated": len(cases), **job})
    return cases


def aggregate(cases):
    import numpy as np
    assert len(cases) == len({case["sample_id"] for case in cases}) == 560
    sources, groups = np.unique([case["source_id"] for case in cases], return_inverse=True)
    assert len(sources) == 80
    draws = np.random.default_rng(42).multinomial(80, np.full(80, 1 / 80), size=10_000)
    weights = draws[:, groups]
    counts = weights.sum(axis=1)

    def paired(values):
        values = np.asarray(values)
        return {"mean_delta": float(values.mean()), "ci95": np.quantile((weights @ values) / counts, [.025, .975]).tolist()}

    rows, summaries = [], {}
    for arm in ARMS:
        current = []
        guards = defaultdict(list)
        for idx, case in enumerate(cases):
            metrics = case["controls"]
            a, b = metrics[arm], metrics["111"]
            routes = case["routing"]
            result = {"sample_id": case["sample_id"], "source_id": case["source_id"], "arm": arm,
                      "delta_mrstft": a["mrstft"] - b["mrstft"], "delta_pq": a["pq"] - b["pq"],
                      "delta_a0_mag": routes[arm]["a0_magnitude"] - routes["111"]["a0_magnitude"],
                      "delta_a0_phase": routes[arm]["a0_phase"] - routes["111"]["a0_phase"]}
            current.append(result)
            for tag, denominator in metrics["input"]["errors"].items():
                if tag in metrics["A0"]["errors"] and tag in a["errors"] and tag in b["errors"]:
                    reference = metrics["A0"]["errors"][tag]
                    guards[tag].append((idx, denominator, a["errors"][tag]-reference, a["errors"][tag]-b["errors"][tag]))
        summary = {key: paired([row[key] for row in current]) for key in
                   ("delta_mrstft", "delta_pq", "delta_a0_mag", "delta_a0_phase")}
        report = {}
        for tag, entries in guards.items():
            idx, denom, raw, delta = map(np.array, zip(*entries, strict=True))
            if len(idx) < 10 or denom.sum() <= 0:
                continue
            subset = weights[:, idx]
            valid = (subset @ denom) > 0
            denom_draw = subset[valid] @ denom
            report[tag] = {"clips": len(idx), "guard": float(raw.sum()/denom.sum()),
                           "delta_vs_m0": float(delta.sum()/denom.sum()),
                           "delta_ci95": np.quantile((subset[valid] @ delta)/denom_draw,[.025,.975]).tolist()}
        summary["guards"] = report
        summaries[arm] = summary
        rows.extend(current)
    FOLDER.mkdir(exist_ok=True)
    with (FOLDER / "controls.csv").open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write(FOLDER / "control_summary.json", {
        "clips": 560, "sources": len(sources), "arms": summaries,
        "identity_max_abs": max(case["identity_max_abs"] for case in cases),
        "m0_ssim_max_delta": max(abs(case["m0_ssim_delta"]) for case in cases),
        "shifts_and_donors": {case["sample_id"]: {"shift": case["shifts_samples"], "donors": case["donors"]} for case in cases},
    })
    print("C3d.4 complete: checked 560 clips and saved controls.csv and control_summary.json", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    packages = build()
    if args.prepare_only:
        print(f"Built {len(packages)} offline Kaggle shards", flush=True)
        return
    api = client()
    ids = read(RUN / "c3d/protocol.json")["ids"]
    jobs = [(submit(api, directory), directory, ids[first:last]) for directory, first, last in packages]
    from requests import RequestException
    status = {}
    while True:
        for job, _, _ in jobs:
            ref = job["ref"]
            try:
                value = str(api.kernels_status(ref).status).rsplit(".", 1)[-1].upper()
            except RequestException as error:
                print(f"{ref}: {type(error).__name__}; retrying", flush=True)
                continue
            if value != status.get(ref):
                status[ref] = value
                print(ref, value, flush=True)
            if value in {"ERROR", "CANCELLED", "CANCELED", "CANCEL_ACKNOWLEDGED"}:
                raise RuntimeError(f"{ref} ended with {value}")
        write(JOB_ROOT / "status.json", status)
        if all(status.get(job["ref"]) == "COMPLETE" for job, _, _ in jobs):
            break
        time.sleep(40)
    all_cases = [case for job, directory, expected in jobs for case in fetch(api, directory, job, expected)]
    dump = FOLDER / "merged.zip"
    FOLDER.mkdir(exist_ok=True)
    with zipfile.ZipFile(dump, "w", zipfile.ZIP_DEFLATED) as archive:
        for case in all_cases:
            archive.writestr(f"{case['sample_id']}.json", json.dumps(case, allow_nan=False))
    code = ("import json,zipfile; from scripts.extension.v5_c3d_controls_kaggle import aggregate; "
            f"archive=zipfile.ZipFile({str(dump)!r}); aggregate([json.loads(archive.read(n)) for n in archive.namelist()]); "
            "archive.close()")
    subprocess.run(["tools/extension-env/Scripts/python.exe", "-u", "-c", code], check=True)


if __name__ == "__main__":
    main()
