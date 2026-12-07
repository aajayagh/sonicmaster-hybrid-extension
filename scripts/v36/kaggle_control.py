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
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "bao/v5-blindprompt-ext-valgen"
AUTH = Path.home() / "Documents/ChatGPT/sc203/.worktrees/research-v5-panel/scripts/v24"
FINAL = {"COMPLETE", "ERROR", "CANCELLED", "CANCELED", "CANCEL_ACKNOWLEDGED"}
ACTIVE = {"RUNNING", "QUEUED", "SUBMITTED", "STARTING", "PENDING", "CANCEL_REQUESTED"}
sys.path.insert(0, str(AUTH))
from kaggle_access import authenticate, quota


def check_workspace():
    if (ROOT / "STOP").is_file() or shutil.disk_usage(ROOT).free < 50_000_000_000:
        raise RuntimeError("V36 hard stop")
    branch = subprocess.check_output(
        ["git", "-C", str(ROOT), "branch", "--show-current"], text=True
    ).strip()
    if branch != BRANCH:
        raise RuntimeError("Unexpected checkout")


def snapshot(api, owner):
    listed = {}
    for page in range(1, 1001):
        batch = api.kernels_list(mine=True, page=page, page_size=100, sort_by="dateRun")
        # Kaggle can include an empty profile placeholder dated 2010-04-01.
        if any(
            not k.ref and str(k.last_run_time) != "2010-04-01 00:00:00" for k in batch
        ):
            raise RuntimeError("Unidentified kernel in account inventory")
        refs = {k.ref for k in batch if k.ref}
        if len(batch) == 100 and not (refs - listed.keys()):
            raise RuntimeError("Cannot verify complete Kaggle pagination")
        listed.update({k.ref: k for k in batch if k.ref})
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Incomplete kernel inventory")
    # A terminal session cannot change without a new version or a new run timestamp.
    # Always refresh live or unknown sessions. Cache only completed version identities.
    cache_path = ROOT / ".git" / ("v36-terminal-" + owner + ".json")
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    states = {}
    try:
        for ref, kernel in listed.items():
            version = [
                kernel.id,
                kernel.current_version_number,
                str(kernel.last_run_time),
            ]
            record = cache.get(ref, {})
            # ListKernels can omit version IDs. This controller submits a new V36
            # slug for each attempt. A completed, receipted run can be identified by
            # that slug and its exact run time from the fresh account listing.
            last = kernel.last_run_time
            older = last is not None and last.replace(
                tzinfo=timezone.utc
            ) < datetime.now(timezone.utc) - timedelta(days=2)
            our_run = (
                last is not None
                and ref.startswith(owner + "/sc203-v36-")
                and (ROOT / ".git/v36-jobs" / ref / "receipt.json").is_file()
            )
            if (
                (kernel.current_version_number or older or our_run)
                and record.get("version") == version
                and record.get("status") in FINAL
            ):
                states[ref] = record["status"]
                continue
            states[ref] = str(api.kernels_status(ref).status).rsplit(".", 1)[-1].upper()
            if states[ref] in FINAL:
                cache[ref] = {"version": version, "status": states[ref]}
            else:
                cache.pop(ref, None)
    finally:
        tmp = cache_path.with_suffix(".partial")
        tmp.write_text(json.dumps(cache))
        tmp.replace(cache_path)
    active = {ref: state for ref, state in states.items() if state not in FINAL}
    return {
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "quota": quota(api),
        "active": active,
        "count": len(states),
        "status_counts": dict(Counter(states.values())),
    }, states


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("owner")
    p.add_argument(
        "--package", type=Path, help="Local private package with kernel-metadata.json"
    )
    args = p.parse_args()
    check_workspace()
    if args.owner == "aajayagh":
        raise ValueError("Controller is only for compute lease owners")
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(args.owner)
    with (ROOT / ".git/v36-control.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for name in (
            "WAKE_READS",
            "STATE",
            "NEXT_ACTIONS",
            "DECISIONS",
            "BLOCKED_FOR_BAO",
            "LEASE",
            "HANDOFF",
        ):
            (ROOT / "docs/v36" / (name + ".md")).read_text()
        info, states = snapshot(api, args.owner)
        for previous in (ROOT / ".git/v36-jobs" / args.owner).glob("*/receipt.json"):
            prior_ref = json.loads(previous.read_text())["ref"]
            if prior_ref not in states:
                status = (
                    str(api.kernels_status(prior_ref).status).split(".")[-1].upper()
                )
                states[prior_ref] = status
                if status not in FINAL:
                    info["active"][prior_ref] = status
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
            receipt = (
                ROOT
                / ".git/v36-jobs"
                / other.split("/")[0]
                / other.split("/")[1]
                / "receipt.json"
            )
            if (
                state not in ACTIVE
                or not other.startswith(args.owner + "/sc203-v36-")
                or not receipt.is_file()
            ):
                raise RuntimeError(f"Account occupied or unresolved session: {other}")
            counts[json.loads(receipt.read_text())["gpu"]] += 1
        if counts[gpu] >= (2 if gpu else 5) or (
            gpu and info["quota"]["available_hours"] <= 0
        ):
            raise RuntimeError("Insufficient capacity on assigned account")
        receipt = (
            ROOT / ".git/v36-jobs" / args.owner / ref.split("/")[1] / "receipt.json"
        )
        if receipt.exists():
            raise RuntimeError(
                "Previous submission intent exists; reconcile this exact ref"
            )
        entry = {
            "ref": ref,
            "gpu": gpu,
            "request_sha256": hashlib.sha256(code.read_bytes()).hexdigest(),
            **info,
        }
        receipt.parent.mkdir(parents=True, exist_ok=True)
        check_workspace()
        local_time = (
            datetime.fromisoformat(info["time_utc"])
            .astimezone(ZoneInfo("Asia/Ho_Chi_Minh"))
            .isoformat(timespec="seconds")
        )
        with (ROOT / "docs/v36/LEASE.md").open("a") as f:
            f.write(
                f"\n- {local_time} — {ref} ({'GPU' if gpu else 'CPU'}), "
                f"{info['quota']['available_hours']:.2f} GPU-giờ còn lại, "
                f"{len(info['active'])} kernel đang hoạt động.\n"
            )
        receipt.write_text(json.dumps({**entry, "stage": "submitting"}, indent=2))
        response = api.kernels_push(str(package))
        if getattr(response, "error", ""):
            raise RuntimeError("Kaggle rejected the private package")
        receipt.write_text(json.dumps({**entry, "stage": "submitted"}, indent=2))
        print("SUBMITTED", ref, flush=True)


if __name__ == "__main__":
    try:
        main()
    except requests.HTTPError as exc:
        if exc.response is None or exc.response.status_code != 429:
            raise
        after = exc.response.headers.get("Retry-After")
        detail = f" Retry-After: {after}." if after else ""
        raise SystemExit(
            "Kaggle rate-limited the request (HTTP 429)." + detail
        ) from None
