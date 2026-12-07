"""Inspect PCM, alignment and spectral changes in the ten completed A0 renders."""

import argparse
import json
import statistics
from pathlib import Path

import numpy as np
import soundfile as sf
from scripts.v36 import inference as inf
from scripts.v36.dev_infer import ROOT, STAGE, extract, save
from scripts.v36.parity_score_check import selection
from scripts.v36.score_worker import configure


def run():
    configure("spectral")
    from scripts.extension.branch_r import estimate_lag_samples
    from scripts.extension.eval_dev import logmel
    from scripts.extension.v4_runtime import spectral_scores

    rows, locked = selection()
    (source,) = Path("/kaggle/input").rglob("parity/infer_receipt.json")
    registered = ROOT / "artifacts/v36/parity/medley_cpu_result.json"
    if inf.sha(source) != inf.sha(registered):
        raise ValueError("Different parity source")
    proof = json.loads(source.read_text())
    ids = {r["sample_id"] for r in rows}
    for kind in ("dev", "a0"):
        extract(kind, rows, ids)
    measured = []
    for r, expected, prior in zip(rows, locked, proof["rows"], strict=True):
        sid = r["sample_id"]
        if (prior["sample_id"], expected["prompt"]) != (sid, r["prompt"]):
            raise ValueError("Different clip or prompt registration")
        x_path = STAGE / (sid + "_input.wav")
        original = STAGE / (sid + "_A0.wav")
        fresh = source.parent / "A0_regenerated" / (sid + ".wav")
        if inf.sha(fresh) != prior["arms"]["A0_regenerated"]["sha256"]:
            raise ValueError("Changed regenerated WAV")
        formats = {}
        for label, path in (
            ("input", x_path),
            ("archive", original),
            ("regenerated", fresh),
        ):
            info = sf.info(path)
            formats[label] = [info.samplerate, info.channels, info.frames, info.subtype]
        if formats["archive"] != formats["regenerated"] or formats["archive"] != [
            inf.SR,
            2,
            r["frames"],
            "PCM_16",
        ]:
            raise ValueError("Unexpected output PCM support")
        old_pcm, _ = sf.read(original, dtype="int16", always_2d=True)
        new_pcm, _ = sf.read(fresh, dtype="int16", always_2d=True)
        diff = new_pcm.astype(np.int32) - old_pcm
        old, new = (a.astype(np.float32) / 32768 for a in (old_pcm, new_pcm))
        x = inf.array(x_path, r["frames"])
        clean = inf.array(STAGE / (r["source_id"] + "_clean.wav"), r["frames"])
        mel = logmel(clean.mean(axis=1))
        old_ssim, old_kl = spectral_scores(mel, old.T)
        new_ssim, new_kl = spectral_scores(mel, new.T)
        max_lsb = int(np.max(np.abs(diff)))
        if max_lsb / 32768 != prior["pcm_max_abs"]:
            raise ValueError("Decoded PCM disagrees with the parity receipt")
        measured.append(
            {
                "sample_id": sid,
                "source_id": r["source_id"],
                "registered_prompt": r["prompt"],
                "formats_sr_channels_frames_subtype": formats,
                "lag_archive_to_new": int(
                    estimate_lag_samples(old, new, max_lag=512)[0]
                ),
                "lag_input_to_archive": int(
                    estimate_lag_samples(x, old, max_lag=512)[0]
                ),
                "lag_input_to_new": int(estimate_lag_samples(x, new, max_lag=512)[0]),
                "max_abs_lsb": max_lsb,
                "rms_lsb": float(np.sqrt(np.mean(diff.astype(np.float64) ** 2))),
                "delta_ssim": float(new_ssim - old_ssim),
                "delta_kl1000": float(new_kl - old_kl),
                "delta_pq_vs_history": prior.get("delta_pq", 0.0),
                "pq_rescore_drift": prior.get("pq_original_rescored", expected["pq_A0"])
                - expected["pq_A0"],
                "chunk_max_abs": prior["arms"]["v3_gt"]["chunk_parity_max_abs"],
            }
        )
    result = {
        "backend": "cpu",
        "parity_sha256": inf.sha(registered),
        "rows": measured,
        "max_abs_delta_pq": max(abs(r["delta_pq_vs_history"]) for r in measured),
        "above_0_05_over_1000": [
            r["sample_id"]
            for r in measured
            if abs(r["delta_pq_vs_history"]) > 0.05 / 1000
        ],
        "max_abs_delta_ssim": max(abs(r["delta_ssim"]) for r in measured),
        "max_abs_rescorer_drift": max(abs(r["pq_rescore_drift"]) for r in measured),
        "max_rms_lsb": max(r["rms_lsb"] for r in measured),
        "same_hybrid_alignment": all(
            r["lag_input_to_new"] == r["lag_input_to_archive"] for r in measured
        ),
        "all_direct_lags_zero": all(r["lag_archive_to_new"] == 0 for r in measured),
    }
    save(Path("/kaggle/working/cpu_audio_diagnostics.json"), result)


def summarize():
    (p,) = Path("/kaggle/input").rglob("cpu_audio_diagnostics.json")
    registered = ROOT / "artifacts/v36/parity/cpu_audio_diagnostics.json"
    if inf.sha(p) != inf.sha(registered):
        raise ValueError("Different numeric diagnostic")
    d = json.loads(p.read_text())
    values = [r["delta_pq_vs_history"] for r in d["rows"]]
    if len(values) != 10 or len({r["sample_id"] for r in d["rows"]}) != len(values):
        raise ValueError("Incomplete parity diagnosis")
    save(
        Path("/kaggle/working/cpu_parity_summary.json"),
        {
            "diagnostic_sha256": inf.sha(p),
            "parity_sha256": d["parity_sha256"],
            "n": len(values),
            "n_sources": len({r["source_id"] for r in d["rows"]}),
            "mean_signed_delta_pq": statistics.fmean(values),
            "mean_abs_delta_pq": statistics.fmean(abs(x) for x in values),
            "max_abs_delta_pq": max(abs(x) for x in values),
            "max_abs_delta_ssim": d["max_abs_delta_ssim"],
            "above_quick_screen": d["above_0_05_over_1000"],
            "quick_screen_pq": 0.05 / 1000,
            "pq_tolerance_per_clip": 0.01,
            "all_direct_lags_zero": d["all_direct_lags_zero"],
            "same_hybrid_alignment": d["same_hybrid_alignment"],
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--summarize", action="store_true")
    if parser.parse_args().summarize:
        summarize()
    else:
        run()
