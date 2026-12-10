"""Build or verify the 5 s C3 training crops for the locked source split."""

import argparse
import csv
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.extension.v5_lock_confirm import ROOT, sha256

C2 = ROOT / "artifacts/10_extension/v5/clean_retrain/clean_splits.json"
TARGETS = C2.with_name("clean_targets.json")
C1 = ROOT / "artifacts/v36/val"
SHAPE = (2, 220500)


def roster():
    split = json.loads(C2.read_bytes())
    roles = {}
    for role, count in (("train", 420), ("val", 80)):
        sources = split[role + "_sources"]
        if (
            len(sources) != count
            or len(set(sources)) != count
            or roles.keys() & set(sources)
        ):
            raise ValueError("Invalid clean split")
        roles.update(dict.fromkeys(sources, role))
    return split, roles


def build(inputs, a0, clean, out, workers):
    import soundfile as sf
    from scripts.extension.v4_stage_pilot_kaggle import stage_source_crops

    split, roles = roster()
    targets = json.loads(TARGETS.read_bytes())
    if targets["split_sha256"] != sha256(C2) or set(targets["sources"]) != roles.keys():
        raise ValueError("Reference registration differs from C2")
    csv_paths = [C1 / name for name in ("val_manifest.csv", "gt_a0_manifest.csv")]
    tables = []
    expected = {f"{s}_deg{i}": s for s in roles for i in range(1, 8)}
    for path in csv_paths:
        if (
            sha256(path)
            != split["inputs"]["c1_manifests_sha256"][path.relative_to(ROOT).as_posix()]
        ):
            raise ValueError("Changed C1 manifest: " + path.name)
        with path.open(newline="") as f:
            rows = list(csv.DictReader(f))
        if (
            len(rows) != len(expected)
            or {r["sample_id"]: r["source_id"] for r in rows} != expected
        ):
            raise ValueError("C1 registration differs from C2")
        tables.append({r["sample_id"]: r for r in rows})
    val, teacher = tables

    def checked(path, digest, frames):
        if sha256(path) != digest:
            raise ValueError("Raw FLAC digest differs: " + str(path))
        info = sf.info(path)
        if (info.format, info.channels, info.samplerate, info.frames) != (
            "FLAC",
            2,
            44100,
            frames,
        ):
            raise ValueError("Unexpected FLAC format: " + str(path))
        return str(path.resolve())

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(f"Output exists. Use verify to read it: {out}")
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "data"
        for shard in range(5):
            for kind in ("clips", "clean"):
                (stage / f"s{shard}" / kind).mkdir(parents=True)

        def prepare(source):
            c = checked(
                clean / (source + ".flac"),
                targets["sources"][source]["sha256"],
                1323000,
            )
            ids = [f"{source}_deg{i}" for i in range(1, 8)]
            shards = {int(val[sid]["shard"]) for sid in ids}
            if len(shards) != 1 or not shards <= set(range(5)):
                raise ValueError("Inconsistent C1 source shard: " + source)
            shard = shards.pop()
            folder = stage / f"s{shard}"
            files = []
            for sid in ids:
                r = teacher[sid]
                if (
                    r["shard"] != str(shard)
                    or r["prompt"] != val[sid]["prompt"]
                    or int(r["frames"]) != 1320960
                ):
                    raise ValueError("Expected original-prompt C1 teacher: " + sid)
                s = a0 / r["path"]
                if not s.is_file():
                    s = a0 / (sid + ".flac")
                files.append(
                    dict(
                        sample_id=sid,
                        path_clean=c,
                        path_x=checked(
                            inputs / (sid + ".flac"), r["input_sha256"], 1323000
                        ),
                        path_s=checked(s, r["sha256"], 1320960),
                    )
                )
            offset = stage_source_crops(
                source, files, folder / "clean", folder / "clips"
            )
            crops = [
                dict(
                    source_id=source,
                    sample_id=sid,
                    sha256=sha256(folder / "clips" / (sid + ".npz")),
                )
                for sid in ids
            ]
            ref = dict(
                shard=shard,
                start_frame=offset,
                sha256=sha256(folder / "clean" / (source + ".npy")),
            )
            return source, ref, crops

        meta = dict(
            split_sha256=sha256(C2),
            targets_sha256=sha256(TARGETS),
            val_manifest_sha256=sha256(csv_paths[0]),
            a0_manifest_sha256=sha256(csv_paths[1]),
            a0_dataset="maitvng/sc203-v36-val-a0-gt/versions/1",
            sample_rate=44100,
            crop_frames=SHAPE[1],
            common_frames=1320960,
            sources={},
            train_rows=[],
            val_rows=[],
        )
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for n, (source, ref, crops) in enumerate(
                pool.map(prepare, sorted(roles)), 1
            ):
                meta["sources"][source] = ref
                meta[roles[source] + "_rows"].extend(crops)
                if n % 50 == 0:
                    print("Prepared sources", n, "/", len(roles), flush=True)
        (stage / "clean_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
        stage.rename(out)


def verify(root, expected_sha):
    manifest = root / "clean_meta.json"
    if sha256(manifest) != expected_sha:
        raise ValueError("Unexpected mounted crop manifest")
    meta = json.loads(manifest.read_bytes())
    split, roles = roster()
    if (
        (
            meta["split_sha256"],
            meta["targets_sha256"],
            meta["a0_manifest_sha256"],
            meta["val_manifest_sha256"],
        )
        != (
            sha256(C2),
            sha256(TARGETS),
            split["inputs"]["c1_manifests_sha256"][
                "artifacts/v36/val/gt_a0_manifest.csv"
            ],
            split["inputs"]["c1_manifests_sha256"][
                "artifacts/v36/val/val_manifest.csv"
            ],
        )
        or set(meta["sources"]) != roles.keys()
        or meta["a0_dataset"] != "maitvng/sc203-v36-val-a0-gt/versions/1"
        or (meta["crop_frames"], meta["sample_rate"], meta["common_frames"])
        != (SHAPE[1], 44100, 1320960)
    ):
        raise ValueError("C3 input provenance differs")

    def waveform(data, path):
        if (
            data.shape != SHAPE
            or data.dtype != np.float16
            or not np.isfinite(data).all()
            or not np.any(data)
        ):
            raise ValueError("Invalid staged waveform: " + str(path))

    def contents(path, expected_digest):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected_digest:
            raise ValueError("Staged file checksum differs: " + str(path))
        return io.BytesIO(data)

    def check_reference(item):
        source, ref = item
        if (
            set(ref) != {"shard", "start_frame", "sha256"}
            or ref["shard"] not in range(5)
            or not 0
            <= ref["start_frame"]
            <= meta["common_frames"] - meta["crop_frames"]
        ):
            raise ValueError("Invalid crop location for " + source)
        path = root / f"s{ref['shard']}" / "clean" / (source + ".npy")
        waveform(np.load(contents(path, ref["sha256"]), allow_pickle=False), path)
        return path

    def check_clip(row):
        if set(row) != {"sample_id", "source_id", "sha256"}:
            raise ValueError("Unexpected training metadata")
        sid = row["sample_id"]
        path = (
            root
            / f"s{meta['sources'][row['source_id']]['shard']}"
            / "clips"
            / (sid + ".npz")
        )
        with np.load(contents(path, row["sha256"]), allow_pickle=False) as z:
            if set(z.files) != {"x", "s", "rms_x", "rms_s"}:
                raise ValueError("Unexpected stored features: " + sid)
            for key in ("x", "s"):
                waveform(z[key], path)
            for key in ("rms_x", "rms_s"):
                rms = z[key]
                if (
                    rms.shape != ()
                    or rms.dtype != np.float32
                    or not np.isfinite(rms)
                    or rms <= 1e-8
                ):
                    raise ValueError("Invalid full-track RMS: " + sid)
        return path

    with ThreadPoolExecutor(6) as pool:
        expected_paths = set(pool.map(check_reference, meta["sources"].items()))
    counts = {}
    for role in ("train", "val"):
        rows = meta[role + "_rows"]
        expected = {
            f"{s}_deg{i}": s for s, r in roles.items() if r == role for i in range(1, 8)
        }
        if (
            len(rows) != len(expected)
            or {r["sample_id"]: r["source_id"] for r in rows} != expected
        ):
            raise ValueError("Crop roster differs from C2: " + role)
        with ThreadPoolExecutor(6) as pool:
            expected_paths.update(pool.map(check_clip, rows))
        counts[role] = {"sources": len(set(expected.values())), "clips": len(rows)}
    if set(root.rglob("*.npy")) | set(root.rglob("*.npz")) != expected_paths:
        raise ValueError("Unexpected training arrays in the dataset")
    return dict(
        complete=True,
        manifest_sha256=expected_sha,
        split_sha256=meta["split_sha256"],
        targets_sha256=meta["targets_sha256"],
        a0_manifest_sha256=meta["a0_manifest_sha256"],
        groups=counts,
        array_files=len(expected_paths),
        checked_waveforms=len(roles) + 2 * sum(x["clips"] for x in counts.values()),
        missing_files=0,
        nonfinite_waveforms=0,
        silent_waveforms=0,
        sample_rate=44100,
        crop_frames=SHAPE[1],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    make = cmds.add_parser("build")
    for name in ("inputs", "a0", "clean", "out"):
        make.add_argument("--" + name, type=Path, required=True)
    make.add_argument("--workers", type=int, default=4)
    check = cmds.add_parser("verify")
    check.add_argument(
        "--data", type=Path, help="Defaults to the mounted Kaggle dataset"
    )
    check.add_argument("--manifest-sha256", required=True)
    check.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if args.command == "build":
        build(args.inputs, args.a0, args.clean, args.out, args.workers)
    else:
        if args.data is None:
            (manifest,) = Path("/kaggle/input").rglob("clean_meta.json")
            args.data = manifest.parent
        result = verify(args.data, args.manifest_sha256)
        output = json.dumps(result, indent=2) + "\n"
        if args.receipt:
            args.receipt.write_text(output)
        print(output, flush=True)
