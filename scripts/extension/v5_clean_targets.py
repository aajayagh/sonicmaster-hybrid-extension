"""Recover registered C2 reference FLACs from the publisher's pinned Parquet files."""

import argparse
import csv
import hashlib
import io
import json
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from scripts.extension.v5_clean_splits import OUTPUT, VAL_DIR
from scripts.extension.v5_lock_confirm import sha256
from scripts.v36.val_catalog import sidecar
from scripts.v36.val_manifest import REV
from scripts.v36.val_parquet_stage import read_selected


def recover(out, source_ids=None, workers=3):
    lock = json.loads(OUTPUT.read_bytes())
    manifest = VAL_DIR / "val_manifest.csv"
    locations = json.loads((VAL_DIR / "locations.json").read_bytes())
    raw = manifest.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    # The C1 location job packaged this CSV with LF. C2 registered the original CRLF bytes.
    location_hashes = {digest, hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()}
    if (
        locations["dataset_revision"] != REV
        or locations["val_manifest_sha256"] not in location_hashes
        or lock["inputs"]["dataset_revision"] != REV
        or lock["inputs"]["c1_manifests_sha256"]["artifacts/v36/val/val_manifest.csv"]
        != digest
    ):
        raise ValueError("C2 / C1 registration mismatch")
    pool = set(lock["train_sources"] + lock["val_sources"])
    selected = pool if source_ids is None else set(source_ids)
    if not selected <= pool:
        raise ValueError("Requested source outside C2")
    with manifest.open(newline="") as f:
        rows = {r["sample_id"]: r for r in csv.DictReader(f)}
    (out / "receipts").mkdir(parents=True, exist_ok=True)
    pending = defaultdict(dict)
    for source in sorted(selected):
        sid = source + "_deg1"
        row = rows[sid]
        bounds = {
            tuple(
                rows[f"{source}_deg{i}"][k]
                for k in (
                    "source_id",
                    "split",
                    "clean_filename",
                    "clip_start",
                    "clip_end",
                )
            )
            for i in range(1, 8)
        }
        if bounds != {
            (source, "val", source + ".flac", row["clip_start"], row["clip_end"])
        }:
            raise ValueError(
                "Variants do not share the registered reference: " + source
            )
        address = locations["rows"][sid]
        registration = dict(
            revision=REV,
            source_id=source,
            sample_id=sid,
            parquet=address["parquet"],
            ordinal=address["ordinal"],
            sidecar_sha256=address["sidecar_sha256"],
            column="gt_flac",
        )
        path, receipt = out / (source + ".flac"), out / "receipts" / (source + ".json")
        if receipt.is_file() and path.is_file():
            prior = json.loads(receipt.read_bytes())
            if prior == {**registration, "sha256": sha256(path)}:
                continue
            raise ValueError("Existing clean receipt or audio differs: " + source)
        pending[address["parquet"]][sid] = registration

    def fetch(group):
        part, wanted = group
        records, ids, side_hash = sidecar(int(Path(part).stem))
        for sid, reg in wanted.items():
            i = reg["ordinal"]
            meta = records[i]["meta"]
            if (
                side_hash,
                ids[i],
                meta["split"],
                str(meta["source_id"]),
                records[i]["gt_sr"],
            ) != (
                reg["sidecar_sha256"],
                sid,
                "val",
                reg["source_id"],
                44100,
            ):
                raise ValueError("Official source or row changed: " + sid)
        table = read_selected(part, wanted, signal="gt")
        if sorted(table.column("id").to_pylist()) != sorted(wanted):
            raise ValueError("Reference lookup returned a different set of IDs")
        for item in table.to_pylist():
            reg = wanted[item["id"]]
            source = reg["source_id"]
            payload = item["gt_flac"]
            if isinstance(payload, dict):
                payload = payload["bytes"]
            with sf.SoundFile(io.BytesIO(payload)) as f:
                if (f.format, f.frames, f.channels, f.samplerate, item["gt_sr"]) != (
                    "FLAC",
                    1323000,
                    2,
                    44100,
                    44100,
                ):
                    raise ValueError("Unexpected official reference format: " + source)
                samples = f.read(dtype="float32", always_2d=True)
                if (
                    samples.shape != (1323000, 2)
                    or not np.isfinite(samples).all()
                    or not np.any(samples)
                ):
                    raise ValueError("Invalid reference samples: " + source)
            receipt = {**reg, "sha256": hashlib.sha256(payload).hexdigest()}
            with TemporaryDirectory(dir=out) as tmp:
                target = Path(tmp) / "audio.flac"
                target.write_bytes(payload)
                destination = out / (source + ".flac")
                try:
                    os.link(target, destination)
                except FileExistsError:
                    if sha256(destination) != receipt["sha256"]:
                        raise ValueError(
                            "Existing clean waveform differs: " + source
                        ) from None
                record = Path(tmp) / "record.json"
                record.write_text(json.dumps(receipt, indent=2) + "\n")
                destination = out / "receipts" / (source + ".json")
                try:
                    os.link(record, destination)
                except FileExistsError:
                    if json.loads(destination.read_bytes()) != receipt:
                        raise ValueError(
                            "Existing clean receipt differs: " + source
                        ) from None
        return len(wanted)

    done = len(selected) - sum(map(len, pending.values()))
    print(
        "Registered clean references",
        len(selected),
        "already verified",
        done,
        flush=True,
    )
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in as_completed(
            [pool.submit(fetch, item) for item in pending.items()]
        ):
            done += future.result()
            print("Verified clean references", done, "/", len(selected), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument(
        "--source-ids", type=Path, help="Optional JSON array of C2 source IDs"
    )
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    recover(
        args.out,
        json.loads(args.source_ids.read_bytes()) if args.source_ids else None,
        args.workers,
    )
