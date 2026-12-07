"""Score Input/A0 PQ on Kaggle using only the locked Confirm dataset."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from subprocess import check_call
from urllib.request import urlretrieve
from zipfile import ZipFile


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def score(shards):
    from importlib.metadata import PackageNotFoundError, version

    try:
        installed = version("audiobox-aesthetics")
    except PackageNotFoundError:
        installed = None
    if installed != "0.0.4":
        check_call([sys.executable, "-m", "pip", "install", "--no-deps", "audiobox-aesthetics==0.0.4"])

    import numpy as np
    import soundfile as sf
    import torch
    from audiobox_aesthetics.infer import initialize_predictor

    if not torch.cuda.is_available():
        raise RuntimeError("Confirm PQ requires the Kaggle GPU accelerator")
    torch.set_num_threads(2)
    protocol_path, = Path("/kaggle/input").rglob("protocol.json")
    source = protocol_path.parent
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    manifest = json.loads((source / "kaggle_manifest.json").read_text(encoding="utf-8"))
    if [(r["sample_id"], r["source_id"]) for r in manifest] != [
        (r["sample_id"], r["source_id"]) for r in protocol["selection"]
    ]:
        raise ValueError("Manifest differs from the frozen selection")
    source_ids = sorted({r["source_id"] for r in manifest})
    assignments = {s: i % 4 for i, s in enumerate(source_ids)}
    rows = [r for r in manifest if assignments[r["source_id"]] in shards]
    scratch = Path("/kaggle/temp/confirm_pq")
    scratch.mkdir(parents=True, exist_ok=True)
    checkpoint_hash = protocol["scorers_sha256"]["tmp/rescore_failure_segments/audiobox_checkpoint.pt"]
    mounted = list(Path("/kaggle/input").rglob("baseline-pq-checkpoint.pt"))
    if mounted:
        ckpt, = mounted
        if digest(ckpt) != checkpoint_hash:
            raise ValueError("Mounted Audiobox checkpoint differs from the locked SHA-256")
    else:
        ckpt = scratch / "audiobox_checkpoint.pt"
        for url in ("https://dl.fbaipublicfiles.com/audiobox-aesthetics/checkpoint.pt",
                    "https://huggingface.co/facebook/audiobox-aesthetics/resolve/main/checkpoint.pt"):
            try:
                urlretrieve(url, ckpt)
                if digest(ckpt) == checkpoint_hash:
                    break
            except OSError:
                continue
        else:
            raise ValueError("Official checkpoint download did not match the locked SHA-256")
    predictor = initialize_predictor(str(ckpt))
    scores = {}
    started = time.monotonic()
    with ExitStack() as stack:
        archives = {}
        for shard in shards:
            archive = source / f"audio-{shard}.zip"
            if archive.is_file():
                archives[shard] = stack.enter_context(ZipFile(archive))

        def load(row, arm):
            shard = assignments[row["source_id"]]
            name = row["paths"][arm]
            if shard in archives:
                data = archives[shard].read(name)
            else:
                expanded = source / f"audio-{shard}" / name
                data = (expanded if expanded.is_file() else source / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != row["sha256"][arm]:
                raise ValueError(f"Staged audio hash differs: {name}")
            samples, sr = sf.read(io.BytesIO(data), frames=row["frames"], always_2d=True)
            if len(samples) != row["frames"] or sr != 44100 or not np.isfinite(samples).all():
                raise ValueError(f"Unexpected audio shape or values: {name}")
            if samples.shape[1] == 1:
                samples = np.repeat(samples, 2, axis=1)
            return dict(path=torch.from_numpy(samples.T.astype(np.float32)), sample_rate=sr)

        for arm in ("input", "A0"):
            values = []
            for i in range(0, len(rows), 3):
                batch = rows[i:i + 3]
                pred = predictor.forward([load(row, arm) for row in batch])
                values.extend(float(p["PQ"]) for _, p in zip(batch, pred, strict=True))
                if i % 60 == 0 or len(values) == len(rows):
                    print(f"PQ {arm} {len(values)}/{len(rows)} ({time.monotonic()-started:.1f}s)", flush=True)
            if not all(map(math.isfinite, values)):
                raise ValueError(f"Unexpected nonfinite scores for {arm}")
            scores[arm] = values
    out = Path("/kaggle/working/pq_baseline.json")
    out.write_text(json.dumps(dict(protocol_sha256=digest(protocol_path), checkpoint_sha256=checkpoint_hash,
                                   ids=[r["sample_id"] for r in rows], scores=scores, shards=shards,
                                   gpu=torch.cuda.get_device_name(), torch=torch.__version__), allow_nan=False),
                   encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shards", type=int, nargs="+")
    score(parser.parse_args().shards)
