"""Compare historical replay against the saved Dev metric rows."""
import csv
import json
import numpy as np
import soundfile as sf
from time import perf_counter

from audit import OUT, ROOT, resolve_path, save
from scripts.extension.branch_p import apply_branch_p
from scripts.extension.eval_dev import kl_div, load_stereo, logmel, mel_ssim


def main():
    manifest = {row["sample_id"]: row for row in csv.DictReader((OUT / "inputs_manifest.csv").open(encoding="utf-8-sig"))}
    saved_path = ROOT / "artifacts/10_extension/dev/hybrid_v2/scores_per_sample.csv"
    saved = {row["sample_id"]: row for row in csv.DictReader(saved_path.open(encoding="utf-8-sig")) if row["variant"] == "out_wav"}
    cases = []
    for case in json.loads((OUT / "historical_smoke.json").read_text()):
        sid = case["id"]
        row = manifest[sid]
        start = perf_counter()
        clean = logmel(np.mean(load_stereo(resolve_path(row["path_clean"])), axis=1))
        results = {}
        for name, path in (("A0", resolve_path(row["path_s"])), ("PA1", ROOT / case["wav"])):
            mel = logmel(np.mean(load_stereo(path), axis=1))
            results[name] = {"ssim": mel_ssim(mel, clean), "kl_x1000": 1000 * kl_div(mel, clean)}
        full_p_path = ROOT / case["wav"]
        if case["route"] != "full_mix_P":
            x, rate_x = sf.read(resolve_path(row["path_x"]), dtype="float32", always_2d=True)
            s, rate_s = sf.read(resolve_path(row["path_s"]), dtype="float32", always_2d=True)
            assert rate_x == rate_s == 44100
            n = min(len(x), len(s))
            full, _ = apply_branch_p(x[:n], s[:n], sr=rate_s)
            full_p_path = full_p_path.with_suffix(".full_p.wav")
            sf.write(full_p_path, np.clip(full, -1, 1), rate_s, subtype="PCM_16")
        mel = logmel(np.mean(load_stereo(full_p_path), axis=1))
        results["always_full_P"] = {"ssim": mel_ssim(mel, clean), "kl_x1000": 1000 * kl_div(mel, clean)}
        errors = {key: abs(value - float(saved[sid][key])) for key, value in results["PA1"].items()}
        cases.append({"id": sid, "route": case["route"], "scores": results, "archived_pa1_abs_error": errors,
                      "historical_metrics_match_1e_6": max(errors.values()) < 1e-6,
                      "seconds_scoring_both_including_io": perf_counter() - start})
    save("historical_counterfactual_scores.json", cases)


if __name__ == "__main__":
    main()


