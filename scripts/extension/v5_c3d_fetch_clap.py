
"""Restore the public CLAP scorer checkpoint by verified byte ranges."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from pathlib import Path
import time

import requests

URL = "https://huggingface.co/lukewys/laion_clap/resolve/b3708341862f581175dba5c356a4ebf74a9b6651/630k-audioset-best.pt"
SHA = "8053c9775516af2f4902e1e8281e356cc1bf7a85e8b761908170767b77c3f037"
SIZE = 1863587645
PART = 16 * 1024 * 1024
TARGET = Path("tmp/c3d_scorer_assets/scorers/630k-audioset-best.pt")


def matches(path):
    if not path.is_file() or path.stat().st_size != SIZE:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == SHA


def download_range(folder, start):
    end = min(SIZE - 1, start + PART - 1)
    destination = folder / f"{start}.bin"
    expected = end - start + 1
    if destination.is_file() and destination.stat().st_size == expected:
        return destination
    for attempt in range(5):
        try:
            response = requests.get(f"{URL}?download=true&part={start}-{end}",
                                    headers={"Range":f"bytes={start}-{end}"}, timeout=(12,45))
            response.raise_for_status()
            assert response.headers.get("Content-Range") == f"bytes {start}-{end}/{SIZE}"
            assert len(response.content) == expected
            partial = destination.with_suffix(".part")
            partial.write_bytes(response.content)
            partial.replace(destination)
            return destination
        except (AssertionError, OSError, requests.RequestException):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def main():
    if matches(TARGET):
        return
    split = Path("tmp/c3d_local_restore/clap_ranges")
    split.mkdir(parents=True, exist_ok=True)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(download_range, split, start) for start in range(0,SIZE,PART)]
        for index,future in enumerate(as_completed(jobs),1):
            future.result()
            if index % 12 == 0 or index == len(jobs):
                print(f"CLAP checkpoint: {index}/{len(jobs)} ranges",flush=True)
    staged = TARGET.with_suffix(".public_part")
    with staged.open("wb") as out:
        import shutil
        for start in range(0,SIZE,PART):
            with (split/f"{start}.bin").open("rb") as chunk:
                shutil.copyfileobj(chunk,out)
    if not matches(staged):
        raise ValueError("CLAP checkpoint SHA-256 mismatch")
    staged.replace(TARGET)
    print("Verified public CLAP checkpoint",flush=True)


if __name__ == "__main__":
    main()
