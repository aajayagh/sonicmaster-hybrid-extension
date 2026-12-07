"""Evaluate fixed versus adaptive biquad inside the full DSP chain."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import soundfile as sf
import torch

from guided_parametric_eq import CAP_DB, BANDS, INITIAL_EVALUATIONS, REFINE_EVALUATIONS, design, render
from xband_dev_replay import ROOT, RATE, fit, logmel, kl_div, mel_ssim, match_eq_fir
from scripts.extension.branch_p import apply_branch_p, match_dynamics, match_stereo, match_volume_lufs
from scripts.neural_codec_bypass.fallback_attributes import evaluator

OUT = ROOT / "artifacts/generative_guided_eq/dev_v1"
CACHE = ROOT / "artifacts/xband_generic"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pcm(y):
    stream = io.BytesIO()
    sf.write(stream, np.clip(y, -1, 1), RATE, format="WAV", subtype="PCM_16")
    stream.seek(0)
    return sf.read(stream, always_2d=True)[0]


def rms_match(x, s):
    rx, rs = (np.sqrt(np.mean(w.astype(np.float64)**2)) for w in (x, s))
    return (x.astype(np.float64) * ((rs+1e-9)/(rx+1e-9))).astype(np.float32)


def finish(y, target):
    y, mode = match_dynamics(y, target, sr=RATE)
    y, width = match_stereo(y, target)
    y, loudness = match_volume_lufs(y, target, sr=RATE)
    return y, {"dynamics": mode, "stereo": width, "lufs_adjustment_db": loudness}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--routing-cache", action="store_true")
    parser.add_argument('--limits-cache', action='store_true')
    args = parser.parse_args()
    torch.set_num_threads(1)
    cache = ROOT / "artifacts/xband_routing_diagnostic" if args.routing_cache else CACHE
    out = OUT / "other_eq" if args.routing_cache else OUT
    out.mkdir(parents=True, exist_ok=True)
    if args.limits_cache:
        cache = OUT.parent / "limits_cache"
        out = OUT / "limits"
        out.mkdir(exist_ok=True)
    if args.routing_cache or args.limits_cache:
        manifest = json.loads((cache / "manifest.json").read_text(encoding="utf-8-sig"))
        rows = [dict(id=r["sample_id"], source=r["source_id"], degradation=r["degradation_types"])
                for r in manifest if args.limits_cache or r["family"] == "eq"]
    else:
        rows = [dict(id=r["id"], source=r["source"], degradation="xband")
                for r in json.loads((CACHE / "scores.json").read_text(encoding="utf-8-sig"))]
        history = json.loads((out / "replay/scores.json").read_text(encoding="utf-8-sig"))
        expected = {r["id"]: r["generic"] for r in json.loads((CACHE / "scores.json").read_text(encoding="utf-8-sig"))}
        deviations = {r["id"]: max(abs(v-expected[r["id"]][method][metric])
                                   for method, metrics in r["generic"].items()
                                   for metric, v in metrics.items()) for r in history}
        assert len(deviations) == 9 and max(deviations.values()) < 1e-5
        (out / "replay_audit.json").write_text(json.dumps(deviations, indent=2))

    for row in rows:
        sid = row["id"]
        paths = {key: cache / f"{sid}_{suffix}.wav"
                 for key, suffix in (("clean","path_clean"), ("x","path_x"), ("s","cuda_s"))}
        receipt = json.loads(paths["s"].with_suffix(".json").read_text(encoding="utf-8-sig"))
        hashes = {key: digest(path) for key, path in paths.items()}
        assert receipt["input_sha256"] == hashes["x"] and receipt["output_sha256"] == hashes["s"]
        assert receipt["prompt"] == "Make it sound better!" and receipt["precision"] == "fp32"
        row.update(paths={k: str(p.relative_to(ROOT)) for k,p in paths.items()}, sha256=hashes, receipt=receipt)
    (out / "manifest.json").write_text(json.dumps(rows, indent=2))
    (out / "protocol.json").write_text(json.dumps({
        "unit": "Dev source", "primary": "cosine_abs_error_after for xband", "eq_cap_db": CAP_DB,
        "bands": BANDS, "initial_evaluations": INITIAL_EVALUATIONS, "refine_evaluations": REFINE_EVALUATIONS,
        "bootstrap": {"seed": 20261122, "resamples": 2000},
        "decision": "SonicMaster is primary. KL ratio cap 1.10. No confirmation claim on these Dev clips.",
        "version_hashes": {p.name: digest(p) for p in (
            Path(__file__), Path(__file__).with_name("guided_parametric_eq.py"),
            ROOT / "scripts/extension/branch_p.py", ROOT / "scripts/extension/eval_dev.py")},
    }, indent=2))
    evaluate = evaluator()
    for row in rows[:args.limit]:
        sid = row["id"]
        deg = row["degradation"]
        clip_dir = out / sid
        clip_dir.mkdir(exist_ok=True)
        waves = [sf.read(ROOT / row["paths"][k], always_2d=True) for k in ("clean", "x", "s")]
        assert all(rate == RATE and y.shape[1] == 2 for y, rate in waves)
        n = min(len(y) for y, _ in waves)
        c, x, s = (y[:n] for y, _ in waves)
        cm, xm = c.mean(axis=1), x.mean(axis=1)
        mc = logmel(cm)

        def score(y):
            mono = y.mean(axis=1)
            mel = logmel(mono)
            attr = evaluate(cm, xm, mono, [deg], c, x, y)[deg]
            return dict(ssim=mel_ssim(mel, mc), kl1000=1000*kl_div(mel, mc),
                        attribute={k: float(v) for k,v in attr.items() if k.endswith("abs_error_after") and np.isfinite(v)},
                        peak=float(abs(y).max()), clipped_fraction=float(np.mean(abs(y)>1)))

        scores = {"A0": {"final": score(x)}, "A1": {"final": score(s)}}
        u = rms_match(x, s)
        fir, _ = match_eq_fir(u, s, eq_clamp_db=CAP_DB)
        fir_final, _ = finish(fir, s)
        old, _ = apply_branch_p(x,s)
        assert np.array_equal(old, fir_final)
        scores["F0"] = {"eq": score(fir), "final": score(pcm(fir_final)), "float": score(fir_final)}
        for name, bands_per_octave in (("F1",3),("F2",6)):
            v, _ = match_eq_fir(u, s, eq_clamp_db=CAP_DB, bands_per_octave=bands_per_octave, smooth=False)
            final, _ = finish(v,s)
            scores[name] = {"eq": score(v), "float": score(final), "final": score(pcm(final))}
        p0 = fit(u,s)
        p0_final, _ = finish(p0.astype(np.float32),s)
        scores["P0"] = {"eq": score(p0), "float": score(p0_final), "final": score(pcm(p0_final))}
        start = perf_counter()
        designs = design(u,s,RATE)
        joint_fit_seconds = perf_counter()-start
        for name, (params, cost, evaluations) in designs.items():
            start = perf_counter()
            y, response = render(u, params, RATE)
            final, post = finish(y,s)
            render_seconds = perf_counter()-start
            sf.write(clip_dir / f"{name}.wav", np.clip(final,-1,1), RATE, subtype="PCM_16")
            scores[name] = {"eq": score(y), "float": score(final), "final": score(pcm(final)),
                            "response": response, "post": post, "cost": cost, "evaluations": evaluations,
                            "render_post_seconds": render_seconds}
        fitted_to_s = y
        for name, target in (("s",s), ("clean",c)):
            source = rms_match(x,target)
            fir, _ = match_eq_fir(source,target,eq_clamp_db=CAP_DB)
            biquad = render(source, design(source,target,RATE)["P2"][0], RATE)[0] if name == "clean" else fitted_to_s
            scores[f"diagnostic_{name}"] = {"fir": score(fir), "biquad": score(biquad)}
        report = dict(**row, frames=n, joint_fit_seconds=joint_fit_seconds, scores=scores)
        (clip_dir / "scores.json").write_text(json.dumps(report,indent=2,allow_nan=False))
        print(sid, {key: scores[key]["final"]["attribute"] for key in ("A1","F0","P1","P2")}, flush=True)


if __name__ == "__main__":
    main()



