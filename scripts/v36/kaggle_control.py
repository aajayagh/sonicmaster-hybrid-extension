"""One-shot workstation controller for explicitly leased SC203 private jobs."""
import argparse
import contextlib
import fcntl
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "bao/v5-blindprompt-ext-valgen"
AUTH = Path.home() / "Documents/ChatGPT/sc203/.worktrees/research-v5-panel/scripts/v24"
FINAL = {"COMPLETE", "ERROR", "CANCELLED", "CANCELED"}
ACTIVE = {"RUNNING", "QUEUED", "SUBMITTED", "STARTING", "PENDING"}
sys.path.insert(0, str(AUTH))
from kaggle_access import authenticate, quota


def check_workspace():
    if (ROOT / "STOP").is_file() or shutil.disk_usage(ROOT).free < 50_000_000_000:
        raise RuntimeError("V36 hard stop")
    branch = subprocess.check_output(["git", "-C", str(ROOT), "branch", "--show-current"], text=True).strip()
    if branch != BRANCH:
        raise RuntimeError("Unexpected checkout")


def snapshot(api):
    listed = {}
    for page in range(1, 1001):
        batch = api.kernels_list(mine=True, page=page, page_size=100, sort_by="dateRun")
        # Kaggle can include an empty profile placeholder dated 2010-04-01.
        if any(not k.ref and str(k.last_run_time) != "2010-04-01 00:00:00" for k in batch):
            raise RuntimeError("Unidentified kernel in account inventory")
        refs = {k.ref for k in batch if k.ref}
        if len(batch) == 100 and not (refs - listed.keys()):
            raise RuntimeError("Cannot verify complete Kaggle pagination")
        listed.update({k.ref:k for k in batch if k.ref})
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Incomplete kernel inventory")
    def state(ref):
        return ref, str(api.kernels_status(ref).status).split(".")[-1].upper()
    with ThreadPoolExecutor(4) as pool:
        states = dict(pool.map(state, listed))
    active = {ref:state for ref,state in states.items() if state not in FINAL}
    return {"time_utc": datetime.now(timezone.utc).isoformat(), "quota":quota(api),
            "active":active, "count":len(states), "status_counts":dict(Counter(states.values()))}, states


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("owner")
    p.add_argument("--package", type=Path, help="Local private package with kernel-metadata.json")
    args = p.parse_args()
    check_workspace()
    if args.owner == "aajayagh":
        raise ValueError("Controller is only for compute lease owners")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        api = authenticate(args.owner)
    with (ROOT / ".git/v36-control.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        info, states = snapshot(api)
        print(args.owner, json.dumps(info), flush=True)
        if args.package is None:
            return
        package = args.package.resolve()
        meta = json.loads((package / "kernel-metadata.json").read_text())
        ref = meta["id"]
        if not re.fullmatch(re.escape(args.owner) + r"/sc203-v36-[a-z0-9-]+", ref):
            raise ValueError("Unexpected owner or kernel slug")
        if meta.get("is_private") not in (True, "true") or ref in states:
            raise ValueError("Expected a new, private, versioned V36 kernel")
        code = (package / meta["code_file"]).resolve()
        if code.parent != package or not code.is_file():
            raise ValueError("Invalid entry point")
        gpu = meta.get("enable_gpu") in (True, "true")
        counts = Counter()
        for other, state in info["active"].items():
            receipt = ROOT / ".git/v36-jobs" / other.split("/")[0] / other.split("/")[1] / "receipt.json"
            if state not in ACTIVE or not other.startswith(args.owner + "/sc203-v36-") or not receipt.is_file():
                raise RuntimeError(f"Account occupied or unresolved session: {other}")
            counts[json.loads(receipt.read_text())["gpu"]] += 1
        if counts[gpu] >= (2 if gpu else 5) or (gpu and info["quota"]["available_hours"] <= 0):
            raise RuntimeError("Insufficient capacity on assigned account")
        receipt = ROOT / ".git/v36-jobs" / args.owner / ref.split("/")[1] / "receipt.json"
        if receipt.exists():
            raise RuntimeError("Previous submission intent exists; reconcile this exact ref")
        entry = {"ref":ref,"gpu":gpu,"request_sha256":hashlib.sha256(code.read_bytes()).hexdigest(),**info}
        receipt.parent.mkdir(parents=True, exist_ok=True)
        check_workspace()
        with (ROOT / "docs/v36/LEASE.md").open("a") as f:
            f.write(f"\n- {info['time_utc']} — {ref} ({'GPU' if gpu else 'CPU'}), "
                    f"{info['quota']['available_hours']:.2f} GPU-giờ còn lại, "
                    f"{len(info['active'])} kernel đang hoạt động.\n")
        receipt.write_text(json.dumps({**entry, "stage":"submitting"},indent=2))
        response = api.kernels_push(str(package))
        if getattr(response, "error", ""):
            raise RuntimeError("Kaggle rejected the private package")
        receipt.write_text(json.dumps({**entry, "stage":"submitted"},indent=2))
        print("SUBMITTED", ref, flush=True)


if __name__ == "__main__":
    main()
