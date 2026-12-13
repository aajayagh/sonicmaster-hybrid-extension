
"""Watch the registered C3d jobs and merge complete, validated scorer outputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

RUN = Path("artifacts/10_extension/v5/post_c3b/r04")
RECOVERY = RUN / "c3d_kaggle_collection"
TERMINAL_FAILURE = {"ERROR", "CANCELLED", "CANCELED", "CANCEL_ACKNOWLEDGED"}


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, value):
    staging = path.with_suffix(".part")
    staging.write_text(json.dumps(value, indent=2) + "\n", encoding="utf8")
    staging.replace(path)


def client():
    configured = [line.strip() for line in (Path.home() / ".kaggle/access_token.txt").read_text().splitlines()
                  if line.strip()]
    os.environ["KAGGLE_API_TOKEN"] = configured[4]
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    assert api.config_values.get("username") == "maitvng"
    return api


def verified_merge(api, slug, expected):
    directory = RECOVERY / slug
    directory.mkdir(exist_ok=True)
    receipt = directory / "collection.json"
    if receipt.is_file():
        return read(receipt)
    opt = r"(?:/|^)(?:c3d/protocol\.json|c3d/clips/.*\.json|c3d_features/.*\.npy)$"
    token = None
    while True:
        _, token = api.kernels_output(f"maitvng/{slug}/1", str(directory), file_pattern=opt,
                                      page_token=token, page_size=100)
        if not token:
            break
    protocol_path, = [p for p in directory.rglob("protocol.json") if p.parent.name == "c3d"]
    protocol = read(protocol_path)
    local = read(RUN / "c3d/protocol.json")
    assert protocol["ids"] == expected
    for key in ("checkpoint", "implementation", "base_ctf", "scorer_hashes", "perceptual_hashes",
                "perceptual_worker", "sweep"):
        assert protocol[key] == local[key], key
    cases = {p.stem: p for p in (protocol_path.parent / "clips").glob("*.json")}
    features = {p.stem: p for p in directory.rglob("*.npy") if p.parent.name == "c3d_features"}
    assert set(cases) == set(features) == set(expected)
    new = 0
    for sid, source in cases.items():
        value = read(source)
        assert value["sample_id"] == sid and value["parity"]["overlap_add"] <= 2e-6
        assert "pq" in value["metrics"]["111"] and len(value["metrics"]["111"]["embedding"]) == 512
        for origin, target in ((features[sid], RUN / "c3d_features" / features[sid].name),
                               (source, RUN / "c3d/clips" / source.name)):
            if target.exists():
                continue
            draft = target.with_suffix(".kaggle_part")
            draft.write_bytes(origin.read_bytes())
            try:
                os.rename(draft, target)
                if target.suffix == ".json":
                    new += 1
            except FileExistsError:
                draft.unlink()
    output = {"job": f"maitvng/{slug}/1", "validated": len(expected), "new": new,
              "registry_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest()}
    write(receipt, output)
    return output


def aggregate():
    exe = Path("tools/extension-env/Scripts/python.exe")
    glue = """from pathlib import Path
from scripts.extension.v5_c3d_score import aggregate
from scripts.extension.v5_c3c_harm import read
folder=Path('artifacts/10_extension/v5/post_c3b/r04/c3d')
aggregate(folder,[read(p) for p in sorted((folder/'clips').glob('*.json'))])
"""
    subprocess.run([str(exe), "-c", glue], check=True)
    subprocess.run([str(exe), "-m", "scripts.extension.v5_c3d_fad", "--run", str(RUN)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-recovery", action="store_true")
    parser.add_argument("--wait-local", action="store_true")
    args = parser.parse_args()
    RECOVERY.mkdir(exist_ok=True)
    ids = read(RUN / "c3d/protocol.json")["ids"]
    jobs = {"sc203-v5-c3d-r04-local100-v1": ids[180:280], "sc203-v5-c3d-r04-last280-v1": ids[280:]}
    api = client()
    from requests import RequestException
    pending = dict(jobs)
    statuses = {}
    recovery_pending = args.include_recovery
    while pending or recovery_pending:
        contract = RECOVERY / "remaining_contract.json"
        if recovery_pending and contract.is_file():
            record = read(contract)
            pending[record["slug"]] = record["ids"]
            recovery_pending = False
        for slug, expected in list(pending.items()):
            try:
                state = str(api.kernels_status(f"maitvng/{slug}").status).rsplit(".", 1)[-1].upper()
                if state != statuses.get(slug):
                    print(slug, state, flush=True)
                    statuses[slug] = state
                if state in TERMINAL_FAILURE:
                    del pending[slug]
                elif state == "COMPLETE":
                    output = verified_merge(api, slug, expected)
                    print(output, flush=True)
                    del pending[slug]
            except RequestException as error:
                print(f"{slug} retry: {type(error).__name__}", flush=True)
        write(RECOVERY / "status.json", statuses)
        if pending or recovery_pending:
            time.sleep(40)
    actual = {p.stem for p in (RUN / "c3d/clips").glob("*.json")}
    while args.wait_local and actual != set(ids):
        local_status = RECOVERY / "local_status.json"
        if not local_status.is_file() or read(local_status).get("stage") != "complete":
            time.sleep(30)
            actual = {p.stem for p in (RUN / "c3d/clips").glob("*.json")}
            continue
        # The local segment is complete. Any remaining gap is from a Kaggle failure.
        break
    print(f"{len(actual)}/{len(ids)} validated C3d cases on disk", flush=True)
    if actual == set(ids):
        aggregate()


if __name__ == "__main__":
    main()
