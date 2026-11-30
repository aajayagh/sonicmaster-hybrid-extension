"""Unit tests for V4-8 Phase-Utility module."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))

from scripts.extension.v4_8_phase_utility import (  # noqa: E402
    GlobalClipPhaseHead,
    LocalPhaseUtilityHead,
    build_band_map_4,
    compute_high_mod_targets,
    compute_mag_targets,
    extract_blind_window_features,
    upsample_gate_to_stft,
)


def test_shapes_grad_and_silence_safety() -> None:
    torch.manual_seed(0)
    bsz, n_samp, n_frames, n_win = 2, 22050 * 4, 173, 4
    x_in = torch.randn(bsz, 2, n_samp) * 0.2
    s_in = torch.randn(bsz, 2, n_samp) * 0.2
    x_in[1].zero_()
    s_in[1].zero_()
    zx = torch.randn(bsz, 2, 1025, n_frames, dtype=torch.complex64)
    zs = torch.randn(bsz, 2, 1025, n_frames, dtype=torch.complex64)
    zx[1].zero_()
    zs[1].zero_()
    h = torch.randn(bsz, n_frames, 24, 64)

    feats = extract_blind_window_features(x_in, s_in, zx, zs, h)
    assert feats.shape == (bsz, n_win, 4, 70)
    assert torch.isfinite(feats).all()

    local_head = LocalPhaseUtilityHead()
    global_head = GlobalClipPhaseHead()
    out_loc = local_head(feats)
    out_glb = global_head(feats)
    assert out_loc.shape == (bsz, n_win, 4)
    assert out_glb.shape == (bsz, n_win, 4)
    assert torch.allclose(out_glb, out_glb[:, :1, :1].expand_as(out_glb))

    loss = torch.sigmoid(out_loc).mean() + torch.sigmoid(out_glb).mean()
    loss.backward()
    for name, p in list(local_head.named_parameters()) + list(global_head.named_parameters()):
        assert p.grad is not None and torch.isfinite(p.grad).all(), f"Bad grad on {name}"

    bmap = build_band_map_4()
    assert bmap.shape == (1025,)
    u_stft = upsample_gate_to_stft(torch.sigmoid(out_loc.detach()), n_frames=n_frames, band_map_4=bmap)
    assert u_stft.shape == (bsz, 1, 1025, n_frames)
    assert float(u_stft.min()) >= 0.0 and float(u_stft.max()) <= 1.0


def test_blind_invariance_and_target_silence_downweight() -> None:
    torch.manual_seed(1)
    bsz, n_samp, n_frames, n_win = 2, 22050 * 8, 345, 8
    x_in = torch.randn(bsz, 2, n_samp) * 0.25
    s_in = torch.randn(bsz, 2, n_samp) * 0.25
    zx = torch.randn(bsz, 2, 1025, n_frames, dtype=torch.complex64)
    zs = torch.randn(bsz, 2, 1025, n_frames, dtype=torch.complex64)
    h = torch.randn(bsz, n_frames, 24, 64)

    feats_a = extract_blind_window_features(x_in, s_in, zx, zs, h)
    feats_b = extract_blind_window_features(x_in, s_in, zx, zs, h)
    assert feats_a.shape == (bsz, n_win, 4, 70)
    assert torch.allclose(feats_a, feats_b)

    y_p = torch.randn(bsz, 2, n_samp) * 0.2
    y_s = torch.randn(bsz, 2, n_samp) * 0.2
    c = torch.randn(bsz, 2, n_samp) * 0.2
    c[1].zero_()
    targs = compute_high_mod_targets(y_p, y_s, c)
    for k, v in targs.items():
        assert v.shape == (bsz, n_win, 4), f"{k}: {v.shape}"
        assert torch.isfinite(v).all(), f"Non-finite {k}"
    assert float(targs["weights"][1].max()) < 1e-4
    assert float(targs["weights"][0].mean()) > 0.1


def test_compute_mag_targets() -> None:
    torch.manual_seed(2)
    bsz, n_frames, n_win = 3, 431, 10
    mag_c = torch.rand(bsz, 2, 1025, n_frames) + 0.1
    mag_c[2].zero_()
    mag_p = torch.rand(bsz, 2, 1025, n_frames) + 0.1
    mag_s = torch.rand(bsz, 2, 1025, n_frames) + 0.1
    # Row 0: S matches clean -> u_star > 0.9; Row 1: P matches clean -> u_star < 0.1
    mag_s[0] = mag_c[0].clone()
    mag_p[1] = mag_c[1].clone()

    targs = compute_mag_targets(mag_p, mag_s, mag_c, n_win=n_win)
    for k, v in targs.items():
        assert v.shape == (bsz, n_win, 4), f"{k}: {v.shape}"
        assert torch.isfinite(v).all(), f"Non-finite {k}"

    assert float(targs["weights"][2].max()) == 0.0
    assert float(targs["weights"][0].mean()) > 0.5
    assert float(targs["u_star"][0].min()) > 0.9
    assert float(targs["u_star"][1].max()) < 0.1
