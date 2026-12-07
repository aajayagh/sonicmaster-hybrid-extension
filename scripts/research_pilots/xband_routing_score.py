"""Measure the potential value of choosing between SonicMaster and biquad."""
import argparse
import itertools
import json

import numpy as np
import soundfile as sf

from xband_dev_replay import ROOT, RATE, fit, logmel, mel_ssim, kl_div
from scripts.neural_codec_bypass.fallback_attributes import evaluator

OUT = ROOT / "artifacts/xband_routing_diagnostic"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    evaluate = evaluator()
    rows = []
    manifest = json.loads((OUT / "manifest.json").read_text())
    for item in manifest:
        sid = item["sample_id"]
        paths = [OUT / f"{sid}_{suffix}.wav" for suffix in ("path_clean", "path_x", "cuda_s")]
        if args.partial and not paths[-1].with_suffix(".json").is_file():
            continue
        waves = []
        for path in paths:
            wave, rate = sf.read(path, always_2d=True)
            assert rate == RATE and wave.shape[1] == 2
            waves.append(wave)
        n = min(map(len, waves))
        c, x, s = (wave[:n] for wave in waves)
        b = fit(x, s)
        cm, xm, sm, bm = (wave.mean(axis=1) for wave in (c, x, s, b))
        clean = logmel(cm)
        degs = item["degradation_types"].split("|")

        def score(y, ym):
            mel = logmel(ym)
            errors = {}
            for deg, values in evaluate(cm, xm, ym, degs, c, x, y).items():
                for key, value in values.items():
                    if key.endswith("abs_error_after") and np.isfinite(value):
                        errors[f"{deg}/{key}"] = float(value)
            return {"ssim": mel_ssim(mel, clean), "kl1000": 1000 * kl_div(mel, clean), "errors": errors}

        a, p = score(s, sm), score(b, bm)
        comparable = set(a["errors"]) == set(p["errors"]) and all(
            any(key.startswith(deg + "/") for key in a["errors"]) for deg in degs
        )
        acceptable = comparable and all(p["errors"][key] <= 1.05 * value + 1e-12
                                        for key, value in a["errors"].items())
        rows.append({"id": sid, "source": item["source_id"], "family": item["family"], "degradations": degs,
                     "sonicmaster": a, "biquad": p, "attribute_guard": acceptable})

    if not rows:
        raise ValueError("No completed audio pairs")
    budget = 1.10 * sum(r["sonicmaster"]["kl1000"] for r in rows)
    candidates = []
    for choices in itertools.product((False, True), repeat=len(rows)):
        if any(use and not row["attribute_guard"] for use, row in zip(choices, rows)):
            continue
        picked = [r["biquad" if use else "sonicmaster"] for use, r in zip(choices, rows)]
        total_kl = sum(v["kl1000"] for v in picked)
        if total_kl <= budget:
            candidates.append((sum(v["ssim"] for v in picked), -total_kl, -sum(choices), choices))
    choices = max(candidates)[-1]
    for row, use in zip(rows, choices):
        row["oracle"] = "biquad" if use else "sonicmaster"
    result = {
        "rows": rows,
        "means": {method: {metric: float(np.mean([
            (r[r["oracle"]] if method == "oracle" else r[method])[metric] for r in rows
        ])) for metric in ("ssim", "kl1000")} for method in ("sonicmaster", "biquad", "oracle")},
        "n_oracle_biquad": sum(choices),
    }
    (OUT / ("scores_partial.json" if args.partial else "scores.json")).write_text(json.dumps(result, indent=2), encoding="utf8")
    print(result["means"], result["n_oracle_biquad"])


if __name__ == "__main__":
    main()

