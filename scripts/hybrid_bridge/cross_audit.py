"""Audit float WAVs against independent score formulas and the D028 workers."""

import argparse
import ast
import json
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from skimage.metrics import structural_similarity

from hyb_Dbranch_handoff.src import eq_m2

from .assets import HANDOFF, pcm_sha
from .cross_score import NEW, PARENTS, dev_wav, previous, validate
from .engine import SR, Bridge
from .evaluate import cohort
from .expanded_report import require

COMPONENTS = (
    "checked",
    "rms_np",
    "router_features",
    "interp_weights",
    "getz",
    "band_db",
    "eqfeat",
    "EQNet",
    "eq_predict",
    "MasterNet",
    "envelope",
    "dsp_controls",
    "d028_eq",
    "d028_master",
    "d028_level",
    "eq_blend",
)


def worker_parity():
    # Parse the Python definitions only. Never import or execute a Kaggle worker.
    def parsed(path):
        return {
            n.name: n
            for n in ast.parse(path.read_text()).body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))
        }

    src = parsed(HANDOFF / "src/eq_m2.py")
    for worker in ("D028A", "D028B"):
        ref = parsed(HANDOFF / "workers" / (worker + "_worker.py"))
        for name in COMPONENTS:
            require(ast.dump(ref[name]) == ast.dump(src[name]), f"{worker} drift: {name}")
        if worker == "D028B":
            expr = [
                ast.unparse(k.value)
                for k in ast.walk(ref["new_methods"])
                if isinstance(k, ast.keyword) and k.arg == "EQ100_LEVEL_DYN"
            ]
            require(expr == ["d028_master(e, 1.0, 'LEVEL_DYN')"], "D028B treatment drift")
    return len(COMPONENTS)


def features(y):
    power = librosa.feature.melspectrogram(
        y=y.mean(0), sr=44100, n_fft=2048, hop_length=512, n_mels=128
    )
    m = librosa.power_to_db(power, ref=np.max)
    dist = m.mean(1)
    return (
        (m - m.min()) / (np.ptp(m) + 1e-8),
        dist / (dist.sum() + 1e-10),
        np.sqrt(np.mean(np.square(y, dtype=np.float64))),
    )


def check_scores(y, ref, scores):
    clean, p, rms = ref
    m, q, level = features(y)
    measured = dict(
        ssim=float(structural_similarity(clean, m, data_range=1.0)),
        kl1000=1000 * float(np.sum(p * np.log((p + 1e-10) / (q + 1e-10)))),
        abs_rms_db=abs(20 * np.log10((level + 1e-12) / (rms + 1e-12))),
        above_full_scale=int(np.sum((y > 1) | (y < -1))),
        peak=float(max(-y.min(), y.max())),
        rms=float(level),
    )
    require(set(scores) == set(measured), "Wrong score fields")
    err = max(abs(float(v) - scores[k]) for k, v in measured.items())
    require(err <= 1e-10, f"Recomputed metric drift {err}")
    return err


@torch.no_grad()
def masked_master(blend):
    """Bypass d028_master. Mask the four controls explicitly as in D028B."""
    f = torch.from_numpy(eq_m2.router_features(blend).astype(np.float32)[None])
    u = ((f - eq_m2.MASTER_MU) / eq_m2.MASTER_SD).clamp(-8, 8)
    controls = eq_m2.MASTER_NET(u)
    mask = controls.new_tensor([[1, 1, 1, 0, 0, 0, 0]])
    return eq_m2.dsp_controls(torch.from_numpy(blend[None]), controls * mask)[0].numpy()


def read_checked(path, frames, expected):
    with sf.SoundFile(path) as f:
        require(
            (f.samplerate, f.channels, len(f), f.subtype) == (SR, 2, frames, "FLOAT"),
            "Incorrect WAV format: " + path.name,
        )
        y = np.ascontiguousarray(f.read(dtype="float32").T)
    require(np.isfinite(y).all() and pcm_sha(y) == expected, "WAV changed: " + path.name)
    return y


def audit_clip(bridge, data, wav, row, old, obj, replay):
    validate(obj, row, old)
    sid = row["sample_id"]
    files = wav / sid
    require(
        {p.name for p in files.glob("*.wav")} == {k + ".wav" for k in NEW},
        "Wrong file inventory: " + sid,
    )
    if replay:
        x, teacher = (dev_wav(data, row, k) for k in ("input", "A0"))
        bases, _ = bridge.parents(x, teacher)
        for key in PARENTS:
            require(pcm_sha(bases[key]) == old["pcm_sha256"][key], "Parent mismatch: " + sid)
    ref = features(dev_wav(data, row, "clean"))
    err = 0.0
    for p in PARENTS:
        group = {}
        for key, (parent, mode) in NEW.items():
            if parent != p:
                continue
            y = read_checked(files / (key + ".wav"), row["frames"], obj["pcm_sha256"][key])
            err = max(err, check_scores(y, ref, obj["scores"][key]))
            group[mode] = y
        blend = group["EQ_BLEND"]
        require(
            np.array_equal(masked_master(blend), group["EQ100_LEVEL_DYN"]),
            "Level and dynamics mismatch: " + sid + p,
        )
        require(
            pcm_sha(eq_m2.restore(blend, "M2", SR)) == old["pcm_sha256"][p + "_eq_m2"],
            "Full M2 anchor mismatch: " + sid + p,
        )
        if replay:
            for mode in ("EQ32", "EQ_BLEND"):
                direct = eq_m2.restore(bases[p], mode, SR)
                require(np.array_equal(direct, group[mode]), "Direct EQ mismatch: " + sid + p)
    return dict(
        sample_id=sid,
        wavs=len(NEW),
        score_error=err,
        level_masks=2,
        full_m2=2,
        direct_eq=4 if replay else 0,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "wav", "scores", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--all-parents", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.manual_seed(0)
    print("Worker definitions:", worker_parity())
    bridge = Bridge()
    rows = cohort()
    records = previous(rows)
    results = []
    for i, (row, old) in enumerate(zip(rows, records, strict=True)):
        obj = json.loads((args.scores / (row["sample_id"] + ".json")).read_text())
        result = audit_clip(
            bridge,
            args.data,
            args.wav,
            row,
            old,
            obj,
            args.all_parents or i % 7 == (i // 7) % 7,
        )
        results.append(result)
        print(result, flush=True)
    with args.out.open("x") as f:
        json.dump(results, f, allow_nan=False, indent=2)


if __name__ == "__main__":
    main()
