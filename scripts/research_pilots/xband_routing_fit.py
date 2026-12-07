"""Run a leave-one-source-out feasibility check for audio-only routing."""
import json
import sys

import numpy as np
import soundfile as sf
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from xband_routing_score import OUT, ROOT, RATE

sys.path.insert(0, str(ROOT / "scripts/pa1_audio_router"))
from features import features

FALLBACK = {"real", "clip", "xband", "small", "big", "mix", "mud"}
MIN_GAIN = 0.01


def classifier(x, y):
    estimator = LogisticRegression(C=1.0) if len(set(y)) == 2 else DummyClassifier(strategy="most_frequent")
    return make_pipeline(StandardScaler(), estimator).fit(x, y)


def load_features(rows):
    matrix, gain = [], []
    for row in rows:
        paths = [OUT / f'{row["id"]}_{suffix}.wav' for suffix in ("path_x", "cuda_s")]
        x, s = (sf.read(path, dtype="float32", always_2d=True) for path in paths)
        assert x[1] == s[1] == RATE
        vector = features(x[0], s[0], RATE)
        matrix.append(vector)
        gain.append(vector[2 * (len(vector) // 3)])
    return np.asarray(matrix), np.asarray(gain)


def main():
    diagnostic = json.loads((OUT / "scores.json").read_text())
    rows = diagnostic["rows"]
    means = diagnostic["means"]
    always_biquad_eligible = all(r["attribute_guard"] for r in rows) and (
        means["biquad"]["kl1000"] <= 1.10 * means["sonicmaster"]["kl1000"])
    best = max(means[name]["ssim"] for name in (
        ("sonicmaster", "biquad") if always_biquad_eligible else ("sonicmaster",)
    ))
    proceed = 0 < diagnostic["n_oracle_biquad"] < len(rows) and means["oracle"]["ssim"] - best >= MIN_GAIN
    result = {"oracle_gate_passed": proceed, "always_biquad_eligible": always_biquad_eligible,
              "oracle_ssim_gain_vs_best_eligible_fixed": means["oracle"]["ssim"] - best}
    if proceed:
        x, gain = load_features(rows)
        label = np.array([not (set(r["degradations"]) & (FALLBACK | {"vocal"})) for r in rows])
        attr = np.array([r["attribute_guard"] for r in rows])
        delta = np.array([[r["biquad"]["ssim"] - r["sonicmaster"]["ssim"],
                           r["biquad"]["kl1000"] - 1.10 * r["sonicmaster"]["kl1000"]] for r in rows])
        for train, test in LeaveOneGroupOut().split(x, groups=[r["source"] for r in rows]):
            imitator = classifier(x[train], label[train])
            risk = classifier(x[train], attr[train])
            regression = make_pipeline(StandardScaler(), Ridge(alpha=10.0)).fit(x[train], delta[train])
            predictions = regression.predict(x[test])
            for j, i in enumerate(test):
                guess = bool(imitator.predict(x[i:i+1])[0])
                eligible = bool(risk.predict(x[i:i+1])[0])
                rows[i]["mimic"] = "biquad" if gain[i] <= 24 and guess else "sonicmaster"
                rows[i]["benefit"] = "biquad" if gain[i] <= 24 and eligible and (
                    predictions[j, 0] > 0 and predictions[j, 1] <= 0) else "sonicmaster"
        result["out_of_fold"] = {}
        for name in ("mimic", "benefit"):
            selected = [r[r[name]] for r in rows]
            result["out_of_fold"][name] = {
                "n_biquad": sum(r[name] == "biquad" for r in rows),
                "ssim": float(np.mean([q["ssim"] for q in selected])),
                "kl1000": float(np.mean([q["kl1000"] for q in selected])),
                "wrong_vs_oracle": [r["id"] for r in rows if r[name] != r["oracle"]],
                "attribute_violations": [r["id"] for r in rows if r[name] == "biquad" and not r["attribute_guard"]],
            }
    result["rows"] = rows
    (OUT / "router_diagnostic.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print({k: v for k, v in result.items() if k != "rows"})


if __name__ == "__main__":
    main()

