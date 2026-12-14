"""Read the existing C3d.4 Kaggle jobs with an authorized account."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import re
from threading import Thread
import time

from scripts.extension.v5_c3_release import authenticated_client

OWNER = "maitvng"
JOBS = tuple(f"{OWNER}/sc203-v5-c3d-r04-controls-{group}-v2" for group in (1, 2))
TERMINAL = {"COMPLETE", "ERROR", "CANCELLED", "CANCELED", "CANCEL_ACKNOWLEDGED"}


def status(ref):
    api = authenticated_client()
    state = str(api.kernels_status(ref).status).rsplit(".", 1)[-1].upper()
    counts: list[tuple[int, int]] = []
    if state in {"RUNNING", "COMPLETE"} and hasattr(api, "kernels_logs_stream"):
        def tail():
            try:
                for item in authenticated_client().kernels_logs_stream(ref):
                    for match in re.finditer(r"C3d[.]4\s+(\d+)/(\d+)", str(item.get("data", ""))):
                        counts.append((int(match[1]), int(match[2])))
            except (ValueError, OSError):
                return

        reader = Thread(target=tail, daemon=True)
        reader.start()
        reader.join(5)
    scored = max(counts, default=(0, 0))
    progress = f" {scored[0]}/{scored[1]} clips" if scored[1] else ""
    return state, progress


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true", help="Read both jobs every 45 seconds until they finish")
    args = parser.parse_args()
    while True:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(status, JOBS))
        for ref, (state, progress) in zip(JOBS, results, strict=True):
            print(f"{ref} {state}{progress}", flush=True)
        if not args.watch or all(state in TERMINAL for state, _ in results):
            return
        time.sleep(45)


if __name__ == "__main__":
    main()
