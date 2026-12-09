"""Regressions for the input-only predictor and one global utility score per track."""

import numpy as np
import torch

from scripts.extension.v4_models import HybridV4Net
from scripts.extension.v5_b3_predictive import CONFIG, CROP, PilotPredictive
from scripts.extension.v5_core import StandaloneBlindUtilityNet
from scripts.extension.v5_global_radar import GlobalRouteNet


def test_predictive_loader_and_inference_without_teacher(tmp_path):
    torch.set_num_threads(2)
    rng = np.random.default_rng(734)
    x = rng.normal(0.0, 0.12, (2, CROP)).astype("f4")
    (tmp_path / "clean").mkdir()
    (tmp_path / "clips").mkdir()
    np.save(tmp_path / "clean" / "42.npy", x)
    np.savez(tmp_path / "clips" / "42_deg1.npz", x=x, rms_x=np.float32(0.12))
    row = {"source_id": "42", "sample_id": "42_deg1"}
    normalized, target, stats = PilotPredictive(tmp_path, [row], False)[0]
    np.testing.assert_array_equal(normalized, target)
    np.testing.assert_array_equal(stats[1:], np.zeros(2))
    model = HybridV4Net(**CONFIG).eval()
    assert not model.has_teacher
    assert sum(p.numel() for p in model.parameters()) == 1_936_192
    with torch.no_grad():
        raw = torch.from_numpy(x)[None, :, :8192]
        out, _ = model.forward_track(raw)
    assert out.shape == raw.shape and torch.isfinite(out).all()


def test_b5_reuses_one_logit_in_all_overlap_add_windows():
    torch.manual_seed(93)
    torch.set_num_threads(2)
    model = GlobalRouteNet().eval()
    assert (
        sum(p.numel() for p in model.utility_net.parameters())
        == sum(p.numel() for p in StandaloneBlindUtilityNet().parameters())
        == 92_473
    )
    torch.nn.init.normal_(model.utility_net.out_proj.weight, std=0.1)
    observed = []
    hook = model.utility_net.register_forward_hook(
        lambda _, __, output: observed.append(output.detach().clone())
    )
    with torch.inference_mode():
        for amp in (0.03, 0.4):
            x = amp * torch.randn(1, 2, 50000)
            begin = len(observed)
            out, _ = model.forward_track(x, 0.9 * x, chunk_sec=0.5)
            windows = observed[begin:]
            assert len(windows) > 1 and torch.isfinite(out).all()
            assert all(
                torch.equal(v, windows[0].flatten()[0].expand_as(v)) for v in windows
            )
            if begin:
                assert not torch.equal(
                    windows[0].flatten()[0], observed[0].flatten()[0]
                )
    hook.remove()


def test_dev_fad_matches_explicit_paired_resampling():
    from scripts.extension.v5_plan_dev_stats import PooledFAD
    from scripts.extension.v5_confirm_score import fad_from_covariance

    rng = np.random.default_rng(110)
    clean = np.repeat(rng.normal(size=(12, 5)), 3, axis=0)
    candidate = 0.6 * clean + rng.normal(size=clean.shape)
    weights = np.repeat(rng.multinomial(12, np.ones(12) / 12), 3)
    ix = np.repeat(np.arange(len(clean)), weights)
    value = PooledFAD(clean, candidate)(weights)
    np.testing.assert_allclose(
        value, fad_from_covariance(clean[ix], candidate[ix]), atol=1e-8
    )


def test_b1_re_ranks_ties_and_repeated_sources():
    from scipy.stats import spearmanr
    from scripts.extension.v5_b1_radar_audit import correlations

    x = np.array([0.3, 0.2, 0.7, 0.3, 0.7, 0.5, 0.1, 0.3])
    y = np.array([0.1, 0.0, 0.4, 0.1, 0.2, 0.5, 0.2, 0.5])
    source = np.repeat(np.arange(4), 2)
    draws = np.array([[1, 1, 1, 1], [0, 1, 1, 2], [2, 1, 0, 1]])
    pred = correlations(x, y, source, draws)
    expected = []
    for counts in draws:
        ix = np.repeat(np.arange(len(x)), counts[source])
        expected.append(spearmanr(x[ix], y[ix]).statistic)
    np.testing.assert_allclose(pred, expected, atol=1e-12)


def test_undefined_pilot_correlation_is_serializable():
    import json
    import pytest
    from scripts.extension.v5_radar_controls import spearman_point

    y = np.arange(3, dtype=float)
    assert json.dumps(spearman_point(np.ones(3), y), allow_nan=False) == "null"
    assert spearman_point(y[:1], y[:1]) is None
    assert spearman_point(y, -y) == -1
    with pytest.raises(ValueError, match="Nonfinite"):
        spearman_point(np.array([0, np.nan, 1]), y)
