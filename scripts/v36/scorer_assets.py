"""Prepare and hash the shared scoring models on a private Kaggle CPU worker."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.v36.inference import PQ_SHA, PQ_URL, fetch, sha

LOCK = {
    "audiobox_checkpoint.pt": (PQ_URL, PQ_SHA, 415520834),
    "630k-audioset-best.pt": (
        "https://huggingface.co/lukewys/laion_clap/resolve/b3708341862f581175dba5c356a4ebf74a9b6651/630k-audioset-best.pt",
        "8053c9775516af2f4902e1e8281e356cc1bf7a85e8b761908170767b77c3f037",
        1863587645,
    ),
    "roberta_config.json": (
        "https://huggingface.co/FacebookAI/roberta-base/resolve/e2da8e2f811d1448a5b465c236feacd80ffbac7b/config.json",
        "ef0185e2aae6e06c5f105a285006952c340e20c7dbf43c86ec82601b13fc45e9",
        None,
    ),
}


def main():
    out = Path("/kaggle/working/scorers")
    out.mkdir(exist_ok=False)

    def retrieve(item):
        name, (url, digest, size) = item
        path = fetch(url, out / name, digest, size)
        print("Verified", name, flush=True)
        return name, {
            "file": name,
            "url": url,
            "sha256": sha(path),
            "bytes": path.stat().st_size,
        }

    with ThreadPoolExecutor(3) as pool:
        assets = dict(pool.map(retrieve, LOCK.items()))
    (out / "v36_scorers.json").write_text(json.dumps(assets, indent=2) + "\n")


if __name__ == "__main__":
    main()
