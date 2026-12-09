"""Check the Confirm statistic against SciPy and keep historical cache entries isolated."""

import json

import numpy as np
from scipy import linalg, stats

from scripts.extension import v5_confirm_score as score


def test_paired_source_bca_and_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(score, "OUT", tmp_path)
    (tmp_path / "protocol.json").write_text("{}")
    rng = np.random.default_rng(71)
    n, variants, B = 32, 3, 299
    x = rng.normal(size=(n * variants, 3))
    emb = dict(
        clean=x,
        A0=x + rng.normal(0.3, 0.4, x.shape),
        blind_route_v3=x + rng.normal(0.1, 0.4, x.shape),
    )
    clusters = np.arange(len(x)).reshape(n, variants)
    draws = np.random.default_rng(19).integers(n, size=(B, n))
    legacy = {"key": score.fad_cache_key(emb), "ci95": [12, 13]}
    (tmp_path / "fad_bootstrap_cache.json").write_text(json.dumps(legacy))
    observed = score.paired_fad_interval(emb, clusters, draws, reuse_precomputed=True)

    def fad(a, b):
        ac, bc = np.cov(a.T), np.cov(b.T)
        return np.sum((a.mean(0) - b.mean(0)) ** 2) + np.trace(
            ac + bc - 2 * linalg.sqrtm(ac @ bc).real
        )

    def delta(sources):
        ix = clusters[sources].ravel()
        return fad(x[ix], emb["blind_route_v3"][ix]) - fad(x[ix], emb["A0"][ix])

    ref = stats.bootstrap(
        (np.arange(n),),
        delta,
        method="BCa",
        vectorized=False,
        n_resamples=B,
        rng=np.random.default_rng(19),
    )
    np.testing.assert_allclose(observed["delta"], delta(np.arange(n)), atol=1e-10)
    assert observed["method"] == "paired source BCa"
    np.testing.assert_allclose(observed["ci95"], ref.confidence_interval, atol=1e-10)
    assert (
        score.paired_fad_interval(emb, clusters, draws, reuse_precomputed=True)
        == observed
    )
    assert json.loads((tmp_path / "fad_bootstrap_cache.json").read_text()) == legacy


def test_bca_boundary_reports_distinct_delete_group_estimator(tmp_path, monkeypatch):
    from scripts.v36 import summarize_scores

    monkeypatch.setattr(score, "OUT", tmp_path)
    (tmp_path / "protocol.json").write_text("{}")
    rng = np.random.default_rng(74)
    n = 40
    x = rng.normal(size=(n * 2, 3))
    a = x + rng.normal(0.22, 0.41, x.shape)
    b = x + rng.normal(0.1, 0.28, x.shape)
    clusters = np.arange(n * 2).reshape(n, 2)
    draws = rng.integers(n, size=(99, n))
    monkeypatch.setattr(
        summarize_scores,
        "bca",
        lambda point, boot, jack: {"ci95": [float(boot.min()), float(boot.max())]},
    )
    result = score.paired_fad_interval(
        {"clean": x, "A0": a, "blind_route_v3": b}, clusters, draws
    )

    def reference(ix):
        def fad(y):
            p, q = np.cov(x[ix].T), np.cov(y[ix].T)
            return np.sum((x[ix].mean(0) - y[ix].mean(0)) ** 2) + np.trace(
                p + q - 2 * linalg.sqrtm(p @ q).real
            )

        return fad(b) - fad(a)

    ix = np.arange(n * 2)
    point = reference(ix)
    groups = np.split(np.random.default_rng(20261119).permutation(n), 20)
    pseudo = np.array(
        [
            20 * point - 19 * reference(np.setdiff1d(ix, clusters[group]))
            for group in groups
        ]
    )
    assert result["method"] == "paired delete-group jackknife t"
    np.testing.assert_allclose(result["jackknife_estimate"], pseudo.mean(), atol=1e-10)
    np.testing.assert_allclose(
        result["ci95"],
        stats.t.interval(0.95, 19, loc=pseudo.mean(), scale=stats.sem(pseudo)),
        atol=1e-10,
    )
