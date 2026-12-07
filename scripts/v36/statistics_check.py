"""Check paired BCa and the low-rank FAD formula against independent calculations."""

import json
from pathlib import Path

import numpy as np
from scipy import stats
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import PooledFAD, bca, make_weights, verify_fad


def main():
    seed = 20261119
    n, B = 40, 2000
    gen = np.random.default_rng(seed)
    rows = [{"source_id": f"{i:02d}"} for i in range(n) for _ in range(7)]
    source = gen.normal(size=n)
    delta = np.repeat(source, 7) + gen.normal(0, 0.15, size=n * 7)
    w = make_weights(rows, B, seed)
    sampled = (w @ delta) / w.sum(1)
    custom = bca(sampled[0], sampled[1 : B + 1], sampled[B + 1 :])
    ref = stats.bootstrap(
        (delta.reshape(n, 7).mean(1),),
        np.mean,
        method="BCa",
        n_resamples=B,
        confidence_level=0.95,
        rng=np.random.default_rng(seed),
    ).confidence_interval
    ci_error = float(np.max(np.abs(np.array(custom["ci95"]) - [ref.low, ref.high])))
    x = gen.normal(size=(28, 64))
    y = 0.8 * x + 0.2 * gen.normal(size=x.shape)
    unweighted = verify_fad(x, y)
    count = gen.multinomial(len(x), np.ones(len(x)) / len(x))
    expanded = np.repeat(np.arange(len(x)), count)
    weighted_error = abs(
        PooledFAD(x, y)(count)
        - PooledFAD(x[expanded], y[expanded])(np.ones(len(expanded)))
    )
    if ci_error > 1e-10 or weighted_error > 1e-7:
        raise ValueError("Bootstrap mathematics check failed")
    result = {
        "scope": "synthetic software check, no audio or model scores",
        "seed": seed,
        "replicates": B,
        "n_sources": n,
        "bca_max_abs_vs_scipy": ci_error,
        "fad_abs_vs_covariance": unweighted,
        "weighted_fad_abs_vs_explicit_expansion": weighted_error,
        "passed": True,
    }
    Path("/kaggle/working/statistics_check.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        main()
