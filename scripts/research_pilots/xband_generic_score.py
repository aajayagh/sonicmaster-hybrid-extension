"""Score the three fixed-prompt X-band outputs in the original Dev pilot."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from xband_dev_replay import ROOT, RATE, fit, kl_div, logmel, match_eq_fir, mel_ssim
from scripts.neural_codec_bypass.fallback_attributes import evaluator

OUT = ROOT / "artifacts/xband_generic"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=OUT)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    score_attribute = evaluator()
    historical = json.loads((ROOT / "artifacts/xband_dev_replay.json").read_text())
    rows = []
    for ref in historical:
        sid = ref["id"]
        s_path = next((p for p in (OUT / f"{sid}_cuda_s.wav", OUT / f"{sid}_cpu_s.wav")
                       if p.with_suffix(".json").exists() and p.is_file()), None)
        if s_path is None:
            continue
        paths = (OUT / f"{sid}_path_clean.wav", OUT / f"{sid}_path_x.wav", s_path)
        receipt = json.loads(s_path.with_suffix(".json").read_text())
        for key, path in zip(("input_sha256", "output_sha256"), paths[1:]):
            assert hashlib.sha256(path.read_bytes()).hexdigest() == receipt[key]
        waves = []
        for path in paths:
            wave, rate = sf.read(path, always_2d=True)
            assert rate == RATE
            waves.append(wave)
        n = min(map(len, waves))
        c, x, s = (w[:n] for w in waves)
        cm, xm = c.mean(axis=1), x.mean(axis=1)
        clean_mel = logmel(cm)

        def score(y):
            ym = y.mean(axis=1)
            mel = logmel(ym)
            attr = score_attribute(cm, xm, ym, ["xband"], c, x, y)["xband"]
            return dict(ssim=mel_ssim(mel, clean_mel), kl1000=1000*kl_div(mel, clean_mel),
                        cosine=float(attr["cosine_abs_error_after"]))

        fir, _ = match_eq_fir(x, s, eq_clamp_db=18)
        scores = {"S": score(s), "S_fir": score(fir), "S_biquad": score(fit(x, s))}
        rows.append({"id": sid, "source": ref["source"], "generic": scores,
                     "historical": {key: ref["scores"][key] for key in scores}, "receipt": receipt})
        print(sid, scores, flush=True)
    (args.output_dir / "scores.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    if not rows:
        return
    with (args.output_dir / "paired_metrics.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("id", "source", "condition", "method", "ssim", "kl1000", "cosine"))
        for row in rows:
            for condition in ("generic", "historical"):
                for method, metrics in row[condition].items():
                    writer.writerow((row["id"], row["source"], condition, method, *metrics.values()))


if __name__ == "__main__":
    main()

