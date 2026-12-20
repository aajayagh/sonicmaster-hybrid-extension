"""Add three D028 treatments per primary restoration on the pinned Dev cohort."""

import argparse
import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import soundfile as sf
import torch

from hyb_Dbranch_handoff.src import eq_m2
from scripts.extension.eval_dev import logmel

from .__main__ import read_wav, stats
from .assets import pcm_sha, sha
from .engine import SR, Bridge, audio
from .evaluate import ASSETS, EXPECTED, cohort, score, validate_measurements, validate_record
from .expanded_report import BASE, BASE_SHA, read_records, require

PARENTS = ("v3", "v4")
TREATMENTS = ("EQ100_LEVEL_DYN", "EQ32", "EQ_BLEND")
NEW = {f"{p}_{m.lower()}": (p, m) for p in PARENTS for m in TREATMENTS}
ANCHORS = (*PARENTS, "v3_eq_m2", "v4_eq_m2")
PROTOCOL = "sc203-four-v1"


def process(parent):
    """Apply the D028A/B formulas to one whole parent clip at its native level."""
    x = audio(parent)
    n = x.shape[1]
    eq = audio(eq_m2.restore(x, "EQ32", SR), n)
    tf = audio(eq_m2.restore(x, "EQ_TF32", SR), n)
    blend = audio(0.5 * eq + 0.5 * tf, n)
    # D028B new_methods: full blend, then level, envelope and transient only.
    level = audio(eq_m2.d028_master(blend, 1.0, group="LEVEL_DYN"), n)
    full = audio(eq_m2.d028_master(blend), n)
    return {"EQ100_LEVEL_DYN": level, "EQ32": eq, "EQ_BLEND": blend, "EQ_M2": full}


def cross(parents):
    require(set(parents) == set(PARENTS), "Expected V3-Blind and V4-8 A1")
    n = audio(parents["v3"]).shape[1]
    return {
        f"{p}_{mode.lower()}": y
        for p in PARENTS
        for mode, y in process(audio(parents[p], n)).items()
    }


def previous(rows):
    require(sha(BASE.read_bytes().replace(b"\r\n", b"\n")) == BASE_SHA, "Base changed")
    return read_records(BASE, rows)


def validate(obj, row, old):
    validate_record(old, row)
    sid = row["sample_id"]
    require(
        all(obj.get(k) == row[k] for k in ("sample_id", "source_id", "frames"))
        and obj.get("protocol") == PROTOCOL
        and obj.get("assets") == ASSETS
        and obj.get("manifest") == EXPECTED
        and obj.get("anchors") == {k: old["pcm_sha256"][k] for k in ANCHORS},
        "Wrong inputs, restored audio or checkpoint on " + sid,
    )
    validate_measurements(obj["scores"], obj["pcm_sha256"], row, NEW)


def dev_wav(folder, r, key):
    stem = r["source_id"] if key == "clean" else r["sample_id"]
    path = folder / f"{stem}_{key}.wav"
    data = path.read_bytes()
    require(sha(data) == r["sha256"][key], f"Changed source {path.name}")
    return read_wav(data, r["frames"])


def write_wavs(dest, signals):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "audio"
        stage.mkdir()
        for name, y in signals.items():
            path = stage / (name + ".wav")
            sf.write(path, y.T, SR, subtype="FLOAT")
            require(pcm_sha(read_wav(path.read_bytes())) == pcm_sha(y), "WAV mismatch: " + name)
        stage.rename(dest)


def measure(bridge, folder, row, old, wav=None):
    sid = row["sample_id"]
    x, s = (dev_wav(folder, row, k) for k in ("input", "A0"))
    parents, trace = bridge.parents(x, s)
    require(trace["v3_source"] == old["trace"]["v3_source"], "Changed V3 route: " + sid)
    signals = {**parents, **cross(parents)}
    digests = {k: pcm_sha(y) for k, y in signals.items()}
    anchors = {k: digests[k] for k in ANCHORS}
    require(anchors == {k: old["pcm_sha256"][k] for k in ANCHORS}, "PCM drift: " + sid)
    # No reference, label or score is used to produce any of the six signals.
    clean = dev_wav(folder, row, "clean")
    target, rms = logmel(clean.mean(0)), stats(clean)["rms"]
    obj = dict(
        sample_id=sid,
        source_id=row["source_id"],
        frames=row["frames"],
        protocol=PROTOCOL,
        manifest=EXPECTED,
        assets=bridge.hashes,
        anchors=anchors,
        pcm_sha256={k: digests[k] for k in NEW},
        scores={k: score(signals[k], target, rms) for k in NEW},
    )
    validate(obj, row, old)
    if wav is not None:
        write_wavs(wav / sid, {k: signals[k] for k in NEW})
    return obj


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--wav", type=Path, help="Optional private per-clip float WAV directory")
    p.add_argument("--index", type=int, default=0)
    p.add_argument("--shards", type=int, default=1)
    a = p.parse_args()
    if not 0 <= a.index < a.shards:
        p.error("Invalid shard")
    torch.set_num_threads(2)
    torch.manual_seed(0)
    bridge = Bridge()
    rows = cohort()
    core = previous(rows)
    a.out.mkdir(parents=True, exist_ok=True)
    for i in range(a.index, len(rows), a.shards):
        row, old = rows[i], core[i]
        sid = row["sample_id"]
        path = a.out / (sid + ".json")
        start = time.monotonic()
        if path.is_file():
            obj = json.loads(path.read_text())
            validate(obj, row, old)
            if a.wav:
                for k in NEW:
                    y = read_wav((a.wav / sid / (k + ".wav")).read_bytes(), row["frames"])
                    require(pcm_sha(y) == obj["pcm_sha256"][k], "Changed audio: " + sid)
            continue
        obj = measure(bridge, a.data, row, old, a.wav)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, allow_nan=False) + "\n")
        tmp.replace(path)
        print(sid, old["trace"]["v3_source"], round(time.monotonic() - start, 2), flush=True)


if __name__ == "__main__":
    main()
