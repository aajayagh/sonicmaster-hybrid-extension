"""Replay every single-X-band Dev item and compare target-guided EQ estimators."""
import ast
import csv
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.optimize import least_squares
from scipy.signal import sosfilt, sosfreqz, welch
from scipy.spatial.distance import cosine

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.extension.branch_p import match_eq_fir
from scripts.extension.eval_dev import logmel, mel_ssim, kl_div
from scripts.extension.run_hybrid_v2_confirm import resolve_path

OUT = ROOT / "artifacts/xband_dev_replay.json"
RATE = 44100
tree = ast.parse((ROOT / "SonicMaster/dataset_scripts/deg_functions.py").read_text(encoding="utf8"))
tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {"peaking_eq", "db_to_gain"}]
namespace = {"np": np}
exec(compile(tree, "<upstream EQ>", "exec"), namespace)


def filters(count, gains):
    centers = np.geomspace(40, 16000, count)
    q = centers[-1] / (centers[-1] - centers[-2]) / 2
    return np.array([namespace["peaking_eq"](f, q, g, RATE) for f, g in zip(centers, gains)])


def spectrum(y):
    f, power = welch(y, RATE, nperseg=8192, axis=0)
    return f, power.mean(axis=1)


def fit(x, target):
    f, px = spectrum(x)
    _, pt = spectrum(target)
    grid = np.geomspace(30, 18000, 180)
    a, b = (np.interp(grid, f, power) for power in (px, pt))
    weights = np.sqrt(a / (a + max(a.max() * 1e-6, 1e-20)))
    desired = np.clip(10*np.log10((b+1e-20)/(a+1e-20)), -18, 18)
    best = None
    for count in range(8, 13):
        def residual(params):
            _, h = sosfreqz(filters(count, params[:-1]), worN=grid, fs=RATE)
            curve = params[-1] + 20*np.log10(abs(h))
            return np.r_[weights*(curve-desired), 10*np.maximum(abs(curve)-18, 0)]
        opt = least_squares(residual, np.zeros(count+1), bounds=(-9, 9), max_nfev=40)
        if best is None or opt.cost < best[0]:
            best = opt.cost, opt.x
    params = best[1]
    return sosfilt(filters(len(params)-1, params[:-1]), x, axis=0) * 10**(params[-1]/20)


def main():
    with (ROOT / "artifacts/14_run7000/manifest7000.jsonl").open(encoding="utf8") as stream:
        meta = {r["sample_id"]: r for r in map(json.loads, stream)}
    with (ROOT / "artifacts/pa1_audio_router/pilot/inputs_manifest.csv").open(encoding="utf-8-sig") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split_ext"] == "dev" and r["degradation_types"] == "xband"]
    results = []
    for r in rows:
        sid = r["sample_id"]
        m = meta[sid]
        count, gains = m["degradation_tracking"]["EQ"][1]
        rec = {"id": sid, "source": r["source_id"], "hidden_clip": m["hidden_clipping"][0]}
        waves = []
        for key in ("path_clean", "path_x", "path_s"):
            y, rate = sf.read(resolve_path(r[key]), always_2d=True)
            assert rate == RATE
            waves.append(y)
        c, x, s = waves
        assert c.shape == x.shape
        sos = filters(count, gains)
        replay = sosfilt(sos, c - c.mean(axis=0), axis=0)
        replay -= replay.mean(axis=0)
        scale = np.sum(replay*x)/np.sum(replay**2)
        err = x-scale*replay
        # Conservative bound for one PCM16 rounding error at either end of the chain.
        impulse = np.zeros(RATE)
        impulse[0] = 1
        tolerance = (1+abs(scale)*abs(sosfilt(sos, impulse)).sum())/32768
        rec.update(scale=float(scale), residual_rms=float(np.mean(err**2)**0.5),
                   tolerance=float(tolerance), peak_residual=float(abs(err).max()),
                   fraction_above_bound=float(np.mean(abs(err)>tolerance)))
        rec["matched"] = not rec["hidden_clip"] and bool(rec["peak_residual"] <= tolerance)
        results.append(rec)
        OUT.write_text(json.dumps(results, indent=2))
        print(sid, rec["matched"], rec["residual_rms"], flush=True)
        if not rec["matched"]:
            continue
        n = min(map(len, waves))
        c, x, s = (w[:n] for w in waves)
        clean_mel = logmel(c.mean(axis=1))
        def score(y):
            mel = logmel(y.mean(axis=1))
            from scripts.neural_codec_bypass.fallback_attributes import evaluator
            stats = evaluator()(c.mean(axis=1), x.mean(axis=1), y.mean(axis=1), ["xband"], c,x,y)["xband"]
            return dict(ssim=mel_ssim(mel, clean_mel), kl1000=1000*kl_div(mel,clean_mel),
                        cosine=float(stats["cosine_abs_error_after"]))
        rec["scores"] = {"input": score(x), "S": score(s)}
        for name, target in (("clean", c), ("S", s)):
            fir, _ = match_eq_fir(x, target, eq_clamp_db=18)
            rec["scores"][name+"_fir"] = score(fir)
            rec["scores"][name+"_biquad"] = score(fit(x,target))
        OUT.write_text(json.dumps(results, indent=2))
    print("Finished",len(results))


if __name__ == "__main__":
    main()


