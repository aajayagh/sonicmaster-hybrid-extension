"""Run A0/v3 parity or the preregistered inference arms on matched Dev only."""

import argparse
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import numpy as np
from scripts.v36 import inference as inf

ROOT = Path(__file__).resolve().parents[2]
STAGE = Path("/kaggle/temp/v36-dev")
MANIFEST = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"


def setup():
    os.environ["USE_TF"] = "0"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "--disable-pip-version-check",
            "diffusers==0.35.1",
            "transformers==4.57.1",
            "accelerate==1.11.0",
            "sentencepiece",
            "datasets",
            "safetensors",
            "audiobox-aesthetics==0.0.4",
        ],
        check=True,
    )


def extract(kind, rows, all_ids):
    (marker,) = Path("/kaggle/input").rglob("v36_" + kind + "_bundle.json")
    index = json.loads(marker.read_text())
    if set(index["clip_ids"]) != all_ids or len(index["clip_ids"]) != len(all_ids):
        raise ValueError("Bundle registration mismatch")
    wanted = {}
    for row in rows:
        if kind == "a0":
            wanted[row["sample_id"] + "_A0.wav"] = row["sha256"]["A0"]
        else:
            wanted[row["sample_id"] + "_input.wav"] = row["sha256"]["input"]
            wanted[row["source_id"] + "_clean.wav"] = row["sha256"]["clean"]
    if any(index["files"].get(n) != h for n, h in wanted.items()):
        raise ValueError("File registration mismatch")
    archive = marker.parent / index["archive"]
    STAGE.mkdir(parents=True, exist_ok=True)
    # The platform may expand TARs on mounting. Both layouts use original file hashes.
    if archive.is_file():
        if inf.sha(archive) != index["archive_sha256"]:
            raise ValueError("Mounted archive hash mismatch")
        with tarfile.open(archive, "r:*") as tar:
            for name in wanted:
                m = tar.getmember(name)
                if not m.isfile() or m.name != name:
                    raise ValueError("Unexpected archive member")
                with tar.extractfile(m) as src, (STAGE / name).open("wb") as dest:
                    shutil.copyfileobj(src, dest)
    else:
        found = {}
        for src in marker.parent.rglob("*.wav"):
            if src.name in wanted:
                if src.name in found:
                    raise ValueError("Duplicate mounted WAV: " + src.name)
                found[src.name] = src
        if set(found) != set(wanted):
            raise ValueError("Incomplete mounted WAV set")
        for name, src in found.items():
            dest = STAGE / name
            if not dest.exists():
                dest.symlink_to(src)
    if any(inf.sha(STAGE / n) != h for n, h in wanted.items()):
        raise ValueError("Mounted PCM differs from Dev manifest")


def save(path, doc):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def provenance(torch):
    return {
        "teacher_commit": inf.TEACHER,
        "revisions": inf.REVISIONS,
        "weight_sha256": "d6af20753f79824321b62a797780ff04ff277590804793f56bd83a2f3b7a5ed4",
        "v3_sha256": inf.V3,
        "radar_sha256": inf.RADAR,
        "torch": str(torch.__version__),
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0),
        "device_count": torch.cuda.device_count(),
        "tf32_matmul": torch.backends.cuda.matmul.allow_tf32,
        "tf32_cudnn": torch.backends.cudnn.allow_tf32,
        "steps": 10,
        "solver": "Euler",
        "seed": 0,
        "guidance": 1.0,
        "duration_s": 30,
        "precision": "fp32",
        "packages": {
            k: importlib.metadata.version(k)
            for k in (
                "diffusers",
                "transformers",
                "accelerate",
                "audiobox-aesthetics",
                "soundfile",
            )
        },
    }


def run(mode, shard, shards, out):
    import torch

    protocol = json.loads(
        (ROOT / "artifacts/v36/blind_prompt/protocol.json").read_text()
    )
    if (
        inf.sha(MANIFEST) != protocol["dev_manifest_sha256"]
        or inf.BLIND != protocol["prompt"]
    ):
        raise ValueError("Plan or manifest changed")
    rows = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])
    if (
        len(rows) != 280
        or len({r["source_id"] for r in rows}) != 40
        or not 0 <= shard < shards
    ):
        raise ValueError("Unexpected Dev registration or shard")
    if mode == "parity":
        rows = rows[:10]
        expected = json.loads(
            (ROOT / "artifacts/v36/parity/selection.json").read_text()
        )["clips"]
        if [r["sample_id"] for r in rows] != [
            r["sample_id"] for r in expected
        ] or shards != 1:
            raise ValueError("Wrong parity selection")
    if mode == "w4":
        proof = json.loads((ROOT / "artifacts/v36/parity/result.json").read_text())
        if not proof["passed"] or len(proof["rows"]) != 10:
            raise ValueError("Passed Dev parity is required before W4")
    all_ids = {r["sample_id"] for r in rows}
    sources = set(sorted({r["source_id"] for r in rows})[shard::shards])
    rows = [r for r in rows if r["source_id"] in sources]
    out.mkdir(parents=True, exist_ok=False)
    extract("dev", rows, all_ids)
    extract("a0", rows, all_ids)
    if not torch.cuda.is_available():
        raise RuntimeError("Kaggle GPU required")
    torch.set_num_threads(2)
    teacher = inf.load_teacher()
    receipt = {
        "mode": mode,
        "shard": shard,
        "shards": shards,
        "config": provenance(torch),
        "rows": [],
    }
    v3 = inf.load_v3()
    for i, row in enumerate(rows):
        sid = row["sample_id"]
        n = row["frames"]
        x = inf.array(STAGE / (sid + "_input.wav"))
        old = STAGE / (sid + "_A0.wav")
        a0_gt = inf.array(old, n)
        measured = {
            "sample_id": sid,
            "source_id": row["source_id"],
            "frames": n,
            "arms": {},
        }
        prompt = row["prompt"] if mode == "parity" else inf.BLIND
        raw = inf.a0(teacher, x, prompt)
        a_name = "A0_regenerated" if mode == "parity" else "A0_blind"
        a_path = out / a_name / (sid + (".wav" if mode == "parity" else ".flac"))
        measured["arms"][a_name] = inf.write_audio(a_path, raw)
        actual = inf.array(a_path, n)
        old_full = inf.array(old)
        if mode == "parity":
            measured.update(
                byte_equal=inf.sha(a_path) == row["sha256"]["A0"],
                original_frames=len(old_full),
                new_frames=len(raw),
                pcm_max_abs=float(np.max(np.abs(actual - a0_gt))),
            )
            systems = [("v3_gt", v3, actual)]
        else:
            systems = [
                ("v3_gt", v3, a0_gt),
                ("v3_blind", v3, actual),
            ]
        for arm, model, base in systems:
            y, radar, diff = inf.hybrid(
                model, x[:n], base, check_chunk=(mode == "parity" or i == 0)
            )
            if len(y) != n:
                raise ValueError(f"Wrong V5 output extent {sid}")
            path = out / arm / (sid + ".flac")
            measured["arms"][arm] = {
                **inf.write_audio(path, y),
                **radar,
                "chunk_parity_max_abs": diff,
            }
        receipt["rows"].append(measured)
        save(out / "infer_receipt.json", receipt)
        print(mode, i + 1, len(rows), sid, flush=True)
    if mode == "parity":
        hist = {r["sample_id"]: r["pq_A0"] for r in expected}
        del teacher, v3
        torch.cuda.empty_cache()
        changed = [r for r in receipt["rows"] if not r["byte_equal"]]
        if changed:
            predictor, receipt["pq_checkpoint_sha256"] = inf.pq_predictor()
            with torch.inference_mode():
                for r in changed:
                    sid, n = r["sample_id"], r["frames"]
                    pairs = [
                        inf.array(p, n)
                        for p in (
                            out / "A0_regenerated" / (sid + ".wav"),
                            STAGE / (sid + "_A0.wav"),
                        )
                    ]
                    values = predictor.forward(
                        [
                            {"path": torch.from_numpy(a.T.copy()), "sample_rate": 44100}
                            for a in pairs
                        ]
                    )
                    r["pq_regenerated"], r["pq_original_rescored"] = [
                        float(v["PQ"]) for v in values
                    ]
                    r["pq_historical"] = hist[sid]
                    r["delta_pq"] = r["pq_regenerated"] - hist[sid]
        for r in receipt["rows"]:
            r["teacher_pass"] = r["byte_equal"] or abs(r["delta_pq"]) <= 0.01
        receipt["passed"] = all(
            r["teacher_pass"] and r["arms"]["v3_gt"]["chunk_parity_max_abs"] < 1e-4
            for r in receipt["rows"]
        )
        save(out / "infer_receipt.json", receipt)
    print("COMPLETE", mode, len(rows), receipt.get("passed"), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("parity", "w4"))
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--shards", type=int, default=1)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    setup()
    run(a.mode, a.shard, a.shards, a.out)
