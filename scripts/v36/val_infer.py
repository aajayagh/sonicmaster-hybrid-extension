"""Generate registered A0 validation FLACs, seven variants per source and shard."""

import argparse
import csv
import hashlib
import io
import json
import shutil
import tarfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scripts.v36 import inference as inf
from scripts.v36.dev_infer import ROOT, provenance, save, setup


def inputs(shard, val, rows):
    native = json.loads((val / "native_input_refs.json").read_text())["rows"]
    all_ids = {r["sample_id"] for r in rows}
    allowed = all_ids & set(native)
    root = Path("/kaggle/input")
    (p,) = root.rglob(f"v36_val_native_s{shard}.json")
    n = json.loads(p.read_text())
    if (
        n["shard"] != shard
        or set(n["files"]) != allowed
        or n["manifest_sha256"] != inf.sha(val / "val_manifest.csv")
        or any(n["files"][sid] != native[sid]["sha256"] for sid in allowed)
    ):
        raise ValueError("Native registration mismatch")
    dest = Path("/kaggle/temp/v36-val-native")
    dest.mkdir(exist_ok=True)
    archive = p.parent / n["archive"]
    paths = {}
    if archive.is_file():
        if inf.sha(archive) != n["archive_sha256"]:
            raise ValueError("Native tar changed")
        with tarfile.open(archive, "r:*") as tar:
            for sid in sorted(allowed):
                m = tar.getmember(sid + ".flac")
                if not m.isfile():
                    raise ValueError("Invalid archive member")
                target = dest / m.name
                with tar.extractfile(m) as src, target.open("wb") as f:
                    shutil.copyfileobj(src, f)
                paths[sid] = (target, n["files"][sid])
    else:
        for path in p.parent.rglob("*.flac"):
            sid = path.stem
            if sid in allowed:
                if sid in paths:
                    raise ValueError("Duplicate mounted val input: " + sid)
                paths[sid] = (path, n["files"][sid])
        if set(paths) != allowed:
            raise ValueError("Incomplete native input mount")
    candidates = [
        (q, json.loads(q.read_text())) for q in root.rglob("v36_val_hf_inputs.json")
    ]
    ((hf, h),) = [(q, j) for q, j in candidates if j["shard"] == shard]
    ready = json.loads((val / f"ready_s{shard}.json").read_text())
    if inf.sha(hf) != ready["hf_receipt_sha256"]:
        raise ValueError("Mounted HF input receipt differs from the verified stage")
    if h["revision"] != "04cc0dd51ff748b41373308d9ee152796c840233":
        raise ValueError("Unknown validation source revision")
    if {x["sample_id"] for x in h["rows"]} != all_ids - allowed or len(
        h["rows"]
    ) != len(all_ids - allowed):
        raise ValueError("HF stage coverage mismatch")
    for r in h["rows"]:
        sid = r["sample_id"]
        paths[sid] = (hf.parent / "inputs" / (sid + ".flac"), r["sha256"])
    for sid, (path, digest) in paths.items():
        if inf.sha(path) != digest:
            raise ValueError("Incorrect input file " + sid)
    return paths


def run(shard, kind, out):
    import torch

    val = ROOT / "artifacts/v36/val"
    proof = json.loads((ROOT / "artifacts/v36/parity/result.json").read_text())
    audit = json.loads((val / "clean_splits_audit.json").read_text())
    if (
        not proof["passed"]
        or len(proof["rows"]) != 10
        or not audit["valid_for_a0"]
        or audit["val_intersect_test"]
        or audit["val_intersect_train"]
    ):
        raise ValueError("A0 or data gate failed")
    manifest = val / "val_manifest.csv"
    parity_frames = {r["new_frames"] for r in proof["rows"]}
    if inf.sha(manifest) != audit["manifest_sha256"]:
        raise ValueError("Manifest changed")
    if kind == "blind":
        original = json.loads((val / "gt_dataset_receipt.json").read_text())
        if not (
            original["complete"] and original["n_files"] == 3500 and original["private"]
        ):
            raise ValueError("Verify complete original-prompt dataset first")
    rows = [r for r in csv.DictReader(manifest.open()) if int(r["shard"]) == shard]
    by_source = {}
    for r in rows:
        by_source.setdefault(r["source_id"], set()).add(r["variant"])
    if (
        len(rows) != 700
        or len(by_source) != 100
        or any(v != set(f"deg{i}" for i in range(1, 8)) for v in by_source.values())
    ):
        raise ValueError("Incomplete source groups")
    files = inputs(shard, val, rows)
    torch.set_num_threads(2)
    teacher = inf.load_teacher()
    out.mkdir(parents=True, exist_ok=False)
    result = {
        "kind": kind,
        "shard": shard,
        "config": provenance(torch),
        "val_manifest_sha256": audit["manifest_sha256"],
        "parity_receipt_sha256": inf.sha(ROOT / "artifacts/v36/parity/result.json"),
        "rows": [],
    }
    for i, row in enumerate(rows):
        sid = row["sample_id"]
        source, input_sha = files[sid]
        x = inf.array(source)
        if x.shape != (1323000, 2):
            raise ValueError("Wrong full-length A0 input " + sid)
        # The original stage feeds a PCM16 WAV. This round-trip also defines the path for higher-bit native FLACs.
        tmp = io.BytesIO()
        sf.write(tmp, x, 44100, format="WAV", subtype="PCM_16")
        tmp.seek(0)
        x = inf.array(tmp)
        prompt = row["prompt"] if kind == "gt" else inf.BLIND
        y = inf.a0(teacher, x, prompt)
        f = out / "audio" / (sid + ".flac")
        meta = inf.write_audio(f, y)
        info = sf.info(f)
        pcm, sr = sf.read(f, dtype="int16", always_2d=True)
        if (
            info.subtype != "PCM_16"
            or sr != 44100
            or len(pcm) != meta["frames"]
            or len(pcm) not in parity_frames
            or pcm.shape[1] != 2
            or not np.any(pcm)
        ):
            raise ValueError("Invalid encoded A0 " + sid)
        result["rows"].append(
            dict(
                sample_id=sid,
                source_id=row["source_id"],
                prompt=prompt,
                input_sha256=input_sha,
                **meta,
                pcm_sha256=hashlib.sha256(pcm.tobytes()).hexdigest(),
                peak_pcm=int(np.abs(pcm.astype("int32")).max()),
                path="audio/" + f.name,
            )
        )
        if (i + 1) % 25 == 0 or i == 0:
            save(out / "v36_val_generation.json", result)
            print(kind, shard, i + 1, len(rows), flush=True)
    if len(list((out / "audio").glob("*.flac"))) != 700:
        raise ValueError("Incomplete shard")
    result["complete"] = True
    save(out / "v36_val_generation.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--shard", required=True, type=int, choices=range(5))
    p.add_argument("--kind", choices=("gt", "blind"), default="gt")
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    setup()
    run(a.shard, a.kind, a.out)
