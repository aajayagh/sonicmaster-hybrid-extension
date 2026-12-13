
"""Restore only the local C3d inputs that are still missing and finish scoring them."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from tempfile import TemporaryDirectory

from scripts.extension.v5_c3d_collect_kaggle import RUN, RECOVERY, client, read, write

CACHE = Path("tmp/c3c_audio")
FETCH = Path("tmp/c3d_local_restore")
WEIGHTS = Path("tmp/c3d_scorer_assets/scorers")
PYTHON = Path("tools/extension-env/Scripts/python.exe")
A0 = "maitvng/sc203-v36-val-a0-gt"
REFERENCES = "maitvng/sc203-v5-c3-references-r2/1"
SCORERS = "maitvng/sc203-v36-scorer-assets-r1/1"
CHECKPOINTS = (
    ("maitvng/sc203-v5-c3-learned-r1/1", "checkpoint", "learned/out/c4_v3_learned/best.pt"),
    ("maitvng/sc203-v5-c3-base-r1/1", "base_ctf", "base/out/v5_base_ctf/best.pt"),
)
RECEIPT = Path("artifacts/10_extension/v5/clean_retrain/references/c3b_references/c3b_references.json")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_outputs(ref, names, folder):
    folder.mkdir(parents=True, exist_ok=True)
    pattern = r"(?:^|/)(?:" + "|".join(re.escape(name) for name in sorted(names)) + r")$"
    api = client()
    next_page = None
    while True:
        _, next_page = api.kernels_output(ref, str(folder), file_pattern=pattern,
                                         page_token=next_page, page_size=100)
        if not next_page:
            break
    found = {p.name: p for p in folder.rglob("*") if p.is_file() and p.name in names}
    missing = names - set(found)
    if missing:
        raise FileNotFoundError(f"{ref} missing {sorted(missing)}")
    return found


def place(source, destination, expected):
    if destination.is_file() and digest(destination) == expected:
        return
    if digest(source) != expected:
        raise ValueError(f"Hash mismatch: {source.name}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def fetch_checkpoints(protocol):
    for ref, key, relative in CHECKPOINTS:
        target = Path("tmp/c3b_edge_inputs") / relative
        if target.is_file() and digest(target) == protocol[key]:
            continue
        source = download_outputs(ref, {"best.pt"}, FETCH / ref.split("/")[1])["best.pt"]
        place(source, target, protocol[key])
    print("Both registered checkpoints restored", flush=True)


def fetch_scorers(protocol):
    names = set(protocol["perceptual_hashes"]) | {"v36_scorers.json"}
    if (WEIGHTS / "v36_scorers.json").is_file() and all((WEIGHTS / key).is_file()
          and digest(WEIGHTS / key) == sha for key, sha in protocol["perceptual_hashes"].items()):
        return
    files = download_outputs(SCORERS, names, FETCH / "scorers")
    manifest = read(files["v36_scorers.json"])
    assert {key: entry["sha256"] for key, entry in manifest.items()} == protocol["perceptual_hashes"]
    for key, entry in manifest.items():
        place(files[key], WEIGHTS / key, entry["sha256"])
    shutil.copyfile(files["v36_scorers.json"], WEIGHTS / "v36_scorers.json")
    print("Audiobox and CLAP scorer assets restored", flush=True)


def fetch_references(rows):
    known = read(RECEIPT)["files"]
    names = {f"{r['sample_id']}_input.flac" for r in rows} | {f"{r['source_id']}_clean.flac" for r in rows}
    target = CACHE / "references/c3b_references"
    missing = {name for name in names if not (target/name).is_file()
               or digest(target/name) != known[name]}
    if missing:
        results = download_outputs(REFERENCES, missing, FETCH / "references")
        for name, source in results.items():
            place(source, target/name, known[name])
    print(f"Restored {len(names)} input and clean references", flush=True)


def fetch_a0(rows):
    api = client()
    for count, row in enumerate(rows,1):
        path = Path(row["path"])
        target = CACHE / row["sample_id"] / path
        if target.is_file() and digest(target) == row["sha256"]:
            continue
        for attempt in range(4):
            try:
                with TemporaryDirectory(dir=FETCH) as temp:
                    api.dataset_download_file(A0, row["path"], path=temp, unzip=True, quiet=True)
                    found, = Path(temp).rglob(path.name)
                    place(found, target, row["sha256"])
                break
            except (OSError, ValueError) as error:
                if attempt == 3:
                    raise
                print(f"Retry A0 {row['sample_id']}: {type(error).__name__}", flush=True)
            except Exception as error:
                if attempt == 3 or getattr(getattr(error, "response", None), "status_code", None) not in {429, 500, 502, 503, 504}:
                    raise
            time.sleep(10 * (attempt+1))
        if count % 10 == 0:
            print(f"A0 {count}/{len(rows)}", flush=True)
        time.sleep(1.5)
    print(f"Restored A0 for {len(rows)} local clips", flush=True)


def merge(stage, expected, protocol):
    fresh = stage / "c3d"
    if not (fresh/"protocol.json").is_file():
        return
    generated = read(fresh / "protocol.json")
    for field in ("checkpoint", "implementation", "base_ctf", "scorer_hashes", "perceptual_hashes",
                  "perceptual_worker", "sweep"):
        assert generated[field] == protocol[field], field
    for file in (fresh/"clips").glob("*.json"):
        sid = file.stem
        if sid not in expected:
            raise ValueError(f"Unexpected local clip: {sid}")
        case = read(file)
        assert case["sample_id"] == sid and "pq" in case["metrics"]["111"]
        assert len(case["metrics"]["111"]["embedding"]) == 512 and case["parity"]["overlap_add"] <= 2e-6
        feat = stage/"c3d_features"/f"{sid}.npy"
        for source, target in ((feat, RUN/"c3d_features"/feat.name), (file, RUN/"c3d/clips"/file.name)):
            if target.exists():
                continue
            staging = target.with_suffix(".local_part")
            shutil.copyfile(source, staging)
            staging.replace(target)
    count = sum((RUN/"c3d/clips"/f"{sid}.json").is_file() for sid in expected)
    write(RECOVERY/"local_status.json", dict(stage="scoring", completed=count, total=len(expected)))


def main():
    FETCH.mkdir(parents=True, exist_ok=True)
    RECOVERY.mkdir(exist_ok=True)
    if (RECOVERY / "local_disabled").is_file():
        print("Local scoring disabled for this run", flush=True)
        return
    protocol = read(RUN/"c3d/protocol.json")
    stage = FETCH/"selected"
    selected_path = stage/"c3c/registry.json"
    if selected_path.is_file():
        registry = read(selected_path)
        ids = {r["sample_id"] for r in registry["val_manifest.csv"]["rows"]}
    else:
        existing = {p.stem for p in (RUN/"c3d/clips").glob("*.json")}
        ids = set(protocol["ids"][:180]) - existing
        registry = read(RUN/"c3c/registry.json")
        for key in ("val_manifest.csv", "gt_a0_manifest.csv"):
            registry[key]["rows"] = [r for r in registry[key]["rows"] if r["sample_id"] in ids]
        selected_path.parent.mkdir(parents=True, exist_ok=True)
        write(selected_path, registry)
    if not ids:
        return
    print(f"Restoring local data for {len(ids)} clips", flush=True)
    write(RECOVERY/"local_status.json", dict(stage="fetching_inputs", total=len(ids)))
    rows = registry["gt_a0_manifest.csv"]["rows"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(fn, arg) for fn,arg in ((fetch_scorers,protocol),(fetch_checkpoints,protocol),
                (fetch_references,rows),(fetch_a0,rows))]
        for job in jobs:
            job.result()
    command = [str(PYTHON), "-u", "-m", "scripts.extension.v5_c3d_score", "--run", str(stage),
               "--sweep", "--perceptual-dir", str(WEIGHTS)]
    for attempt in range(5):
        if (RECOVERY / "local_disabled").is_file():
            return
        with (RECOVERY/"local_scoring.log").open("a", encoding="utf8") as log:
            worker = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            while worker.poll() is None:
                merge(stage, ids, protocol)
                time.sleep(20)
        merge(stage, ids, protocol)
        if all((RUN/"c3d/clips"/f"{sid}.json").is_file() for sid in ids):
            write(RECOVERY/"local_status.json", dict(stage="complete", total=len(ids), completed=len(ids)))
            print(f"All {len(ids)} missing local clips restored and scored", flush=True)
            return
        print(f"Restarting local scorer after exit {worker.returncode}", flush=True)
        time.sleep(20)
    raise RuntimeError(f"Local scorer did not finish; see {RECOVERY/'local_scoring.log'}")


if __name__ == "__main__":
    main()
