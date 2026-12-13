"""Unit tests for V5 Core: MultiBandSpectralRatioLoss, low_mod + v5 counterfactual targets, standalone blind features, and V5BaseCTFNet."""
from __future__ import annotations

from pathlib import Path

import torch

from scripts.extension.v5_core import (
    LocalUtilityComplexLoss,
    MultiBandSpectralRatioLoss,
    StandaloneBlindUtilityNet,
    V5BaseCTFNet,
    V5BlindRouteNet,
    V5IterUtilityNet,
    compute_v5_action_targets,
    compute_v5_counterfactual_targets,
    extract_standalone_blind_features,
)
from scripts.extension.v4_losses import HybridV4Loss
from scripts.extension.v4_models import compress_stft, compute_track_norm, count_parameters_breakdown, lr_to_ms, stft_ms


def test_multiband_eq_loss_zero_and_grad() -> None:
    loss_fn = MultiBandSpectralRatioLoss()
    y = torch.randn(2, 2, 44100 * 2, requires_grad=True)
    y_hat = y * 1.05 + 0.01 * torch.randn_like(y)
    l_id = loss_fn(y.detach(), y.detach())
    assert float(l_id.item()) < 1e-6
    l_diff = loss_fn(y_hat, y.detach())
    assert float(l_diff.item()) > 0.0 and torch.isfinite(l_diff)
    l_diff.backward()
    assert y.grad is not None and torch.isfinite(y.grad).all()


def test_v5_counterfactual_targets_5s_8s_and_silence() -> None:
    torch.manual_seed(7)
    n5 = 44100 * 5
    t = torch.linspace(0.0, 5.0, n5).view(1, 1, -1)
    # Clean signal: sharp transient pulses
    pulse = torch.sin(2.0 * torch.pi * 440.0 * t) * torch.exp(-((t % 0.5) * 20.0))
    c = pulse.repeat(2, 2, 1)
    # P has reverberant smearing on clip 0, exact clean on clip 1
    y_p = c.clone()
    y_p[0] = 0.4 * c[0] + 0.6 * torch.sin(2.0 * torch.pi * 440.0 * t[0])
    y_s = c.clone()

    t5 = compute_v5_counterfactual_targets(y_p, y_s, c)
    assert t5["u_star"].shape == (2, 10, 4)
    assert float(t5["s_rel"][0].mean().item()) > 0.1
    assert float(t5["u_star"][0].mean().item()) > float(t5["u_star"][1].mean().item())

    # 8s track -> W=16
    c8 = c[:1].repeat(1, 1, 2)[:, :, : 44100 * 8]
    t8 = compute_v5_counterfactual_targets(c8, c8, c8)
    assert t8["u_star"].shape == (1, 16, 4)

    # Pure silence -> weights strictly 0
    z0 = torch.zeros(1, 2, n5)
    tz = compute_v5_counterfactual_targets(z0, z0, z0)
    assert float(tz["weights"].abs().max().item()) == 0.0
    assert torch.isfinite(tz["u_star"]).all()


def test_standalone_blind_features_and_head() -> None:
    torch.manual_seed(11)
    n5 = 44100 * 5
    x = 0.2 * torch.randn(2, 2, n5)
    s = 0.2 * torch.randn(2, 2, n5)
    zx = stft_ms(lr_to_ms(x), n_fft=2048, hop=512).to(torch.complex64)
    zs = stft_ms(lr_to_ms(s), n_fft=2048, hop=512).to(torch.complex64)

    feats = extract_standalone_blind_features(x, s, zx, zs)
    assert feats.shape == (2, 10, 4, 28)
    assert torch.isfinite(feats).all()

    net = StandaloneBlindUtilityNet()
    n_params = sum(p.numel() for p in net.parameters())
    assert 50_000 < n_params < 200_000
    logits = net(feats)
    assert logits.shape == (2, 10, 4)
    loss = logits.pow(2).mean()
    loss.backward()
    for p in net.parameters():
        assert p.grad is not None and torch.isfinite(p.grad).all()

    # Silence input must produce finite logits
    z_in = torch.zeros(1, 2, n5)
    zz = stft_ms(lr_to_ms(z_in)).to(torch.complex64)
    f_z = extract_standalone_blind_features(z_in, z_in, zz, zz)
    assert torch.isfinite(f_z).all()
    assert torch.isfinite(net(f_z)).all()

    # 8s shape check
    n8 = 44100 * 8
    x8 = 0.2 * torch.randn(1, 2, n8)
    zx8 = stft_ms(lr_to_ms(x8)).to(torch.complex64)
    f8 = extract_standalone_blind_features(x8, x8, zx8, zx8)
    assert f8.shape == (1, 16, 4, 28)
    assert net(f8).shape == (1, 16, 4)


def test_v5_base_ctf_parity_and_params() -> None:
    torch.manual_seed(19)
    model = V5BaseCTFNet().eval()
    bk = count_parameters_breakdown(model)
    assert 1_800_000 < bk["total"] < 2_100_000

    x = 0.2 * torch.randn(1, 2, 44100 * 5)
    s = 0.2 * torch.randn(1, 2, 44100 * 5)
    with torch.no_grad():
        scale = torch.sqrt(torch.mean(s.float() ** 2) + 1e-8).clamp(min=1e-8)
        rx = torch.sqrt(torch.mean(x.float() ** 2) + 1e-8)
        g_align = float(torch.clamp(scale / rx, 0.1, 16.0).item())
        x_in = (x * g_align) / scale
        s_in = s / scale
        gain_norm = float(torch.clamp(20.0 * torch.log10(scale / rx) / 24.0, -2.0, 2.0).item())
        raw_stats = torch.tensor([[torch.log(rx + 1e-8), torch.log(scale + 1e-8), gain_norm]], dtype=torch.float32)

        y_norm, diag = model.forward_normalized(x_in, s_in, raw_stats)
        y_a = y_norm * scale
        y_b, _ = model.forward_track(x, s, chunk_sec=8.0, overlap_ratio=0.5)
        diff = float(torch.max(torch.abs(y_a - y_b)).item())
        assert diff < 1e-5
        assert "g_mean_M" in diag and "g_ph_mean_M" not in diag


def test_v5_blind_route_freeze_grad_and_parity() -> None:
    torch.manual_seed(29)
    ckpt_path = Path("artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/standalone_u.pt")
    assert ckpt_path.is_file()

    model = V5BlindRouteNet(gate_bias_init=-3.5)
    model.load_utility_checkpoint(ckpt_path)
    model.train(True)

    # utility_net must remain strictly frozen & eval even after model.train(True)
    assert not model.utility_net.training
    for p in model.utility_net.parameters():
        assert not p.requires_grad

    # Construct 4s audio where clip 0 smears transients (high modulation contrast -> triggers utility_net > 0.25)
    n4 = 44100 * 4
    t = torch.linspace(0.0, 4.0, n4).view(1, 1, -1)
    pulse = torch.sin(2.0 * torch.pi * 440.0 * t) * torch.exp(-((t % 0.25) * 24.0))
    s = (0.25 * pulse).repeat(2, 2, 1)
    # Clip 0 has dense late reverberant energy across 10-80 Hz modulation; clip 1 is close to clean
    x = s.clone()
    x[0] = 0.25 * torch.sin(2.0 * torch.pi * 440.0 * t[0]) + 0.08 * torch.randn_like(s[0])
    c = s.clone()
    x_in, s_in, sc, raw_st = compute_track_norm(x, s)
    c_in = c / sc

    criterion = HybridV4Loss()
    eq_loss = MultiBandSpectralRatioLoss()
    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(trainable, lr=1e-3)

    # Run 2 steps so zero-init decoder projection weights become nonzero and propagate to encoder/blocks
    for step in range(2):
        opt.zero_grad()
        y_hat, diag = model.forward_normalized(x_in, s_in, raw_st)
        loss, _ = criterion(
            y_hat,
            c_in,
            diag,
            stage=2,
            lambda_ms=0.45,
            lambda_g=0.002,
            lambda_w=0.005,
            lambda_kl=0.25,
            lambda_hf=0.0,
            lambda_br=0.0,
            w_comp=0.5,
            w_wav=0.5,
            lambda_mod=0.25,
            rev_target=diag["u_eff_clip"].detach(),
            lambda_rev=0.0,
        )
        loss = loss + 0.40 * eq_loss(y_hat.float(), c_in.float())
        loss.backward()
        if step == 0:
            opt.step()

    assert any(p.grad is not None and p.grad.abs().sum().item() > 0 and torch.isfinite(p.grad).all() for p in model.encoder.parameters())
    assert any(p.grad is not None and p.grad.abs().sum().item() > 0 and torch.isfinite(p.grad).all() for p in model.blocks.parameters())
    assert any(p.grad is not None and p.grad.abs().sum().item() > 0 and torch.isfinite(p.grad).all() for p in model.decoder.parameters())
    assert model.gamma_band_logits.grad is not None and torch.isfinite(model.gamma_band_logits.grad).all()
    assert float(model.gamma_band_logits.grad.abs().sum().item()) > 0.0
    for p in model.utility_net.parameters():
        assert p.grad is None

    # Parity check between forward_normalized (+ teacher rms match) and forward_track
    model.eval()
    with torch.no_grad():
        x1, s1 = x[:1], s[:1]
        x1_in, s1_in, sc1, raw1 = compute_track_norm(x1, s1)
        y_norm, _ = model.forward_normalized(x1_in, s1_in, raw1)
        y_a = y_norm * sc1
        rms_s = torch.sqrt(torch.mean(s1.float() ** 2) + 1e-12)
        rms_y = torch.sqrt(torch.mean(y_a.float() ** 2) + 1e-12)
        if rms_s > 1e-6 and rms_y > 1e-6:
            y_a = y_a * (rms_s / rms_y).to(y_a.dtype)
        y_b, _ = model.forward_track(x1, s1, chunk_sec=8.0, overlap_ratio=0.5)
        diff = float(torch.max(torch.abs(y_a - y_b)).item())
        assert diff < 1e-5


def test_local_utility_complex_loss_and_v5_ueff_tf() -> None:
    torch.manual_seed(37)
    loss_fn = LocalUtilityComplexLoss(n_fft=2048, hop=512, eta=0.8)
    y_hat = torch.randn(2, 2, 44100 * 2, requires_grad=True)
    target = torch.randn(2, 2, 44100 * 2)

    zh = compress_stft(stft_ms(lr_to_ms(y_hat.detach()), n_fft=2048, hop=512))
    zt = compress_stft(stft_ms(lr_to_ms(target), n_fft=2048, hop=512))
    unweighted = float((torch.nn.functional.l1_loss(zh.real, zt.real) + torch.nn.functional.l1_loss(zh.imag, zt.imag)).item())

    u_zero = torch.zeros(2, 1, zh.shape[-2], zh.shape[-1])
    l_zero = float(loss_fn(y_hat, target, u_zero).item())
    assert abs(l_zero - unweighted) < 1e-6

    u_one = torch.ones(2, 1, 10, 4)  # Tests bilinear interpolation + non-cancellation
    l_one_t = loss_fn(y_hat, target, u_one)
    assert abs(float(l_one_t.item()) - 0.2 * unweighted) < 1e-5
    l_one_t.backward()
    assert y_hat.grad is not None and torch.isfinite(y_hat.grad).all()

    ckpt_path = Path("artifacts/10_extension/v5/v5_stage1_u/out/v5_stage1_u/standalone_u.pt")
    assert ckpt_path.is_file()
    model = V5BlindRouteNet(gate_bias_init=-3.5, u_deadzone_lo=0.25, u_deadzone_hi=0.57, gamma_init_hi=1.2657).eval()
    model.load_utility_checkpoint(ckpt_path)
    x = 0.2 * torch.randn(1, 2, 44100 * 4)
    s = 0.2 * torch.randn(1, 2, 44100 * 4)
    with torch.no_grad():
        x_in, s_in, sc, raw_st = compute_track_norm(x, s)
        y_norm, diag = model.forward_normalized(x_in, s_in, raw_st)
        assert "u_eff_tf" in diag and diag["u_eff_tf"].ndim == 4
        assert diag["u_eff_tf"].shape[0] == 1 and diag["u_eff_tf"].shape[2] == 1025
        y_a = y_norm * sc
        rms_s = torch.sqrt(torch.mean(s.float() ** 2) + 1e-12)
        rms_y = torch.sqrt(torch.mean(y_a.float() ** 2) + 1e-12)
        if rms_s > 1e-6 and rms_y > 1e-6:
            y_a = y_a * (rms_s / rms_y).to(y_a.dtype)
        y_b, _ = model.forward_track(x, s, chunk_sec=8.0, overlap_ratio=0.5)
        assert float(torch.max(torch.abs(y_a - y_b)).item()) < 1e-4


def test_uniform_complex_loss_uses_each_clips_mean_weight() -> None:
    generator = torch.Generator().manual_seed(6)
    prediction = torch.randn(2, 2, 1024, generator=generator, requires_grad=True)
    target = torch.randn(2, 2, 1024, generator=generator)
    utility = torch.zeros(2, 1, 33, 65, requires_grad=True)
    with torch.no_grad():
        utility[0, :, :8] = 1.0
        utility[1, :, :16] = 0.75

    eta = 0.8
    loss_fn = LocalUtilityComplexLoss(n_fft=64, hop=16, eta=eta, uniform=True)
    unweighted_fn = LocalUtilityComplexLoss(n_fft=64, hop=16, eta=0.0)
    unweighted = torch.stack([
        unweighted_fn(y, clean, u)
        for y, clean, u in zip(prediction.split(1), target.split(1), utility.split(1), strict=True)
    ])
    weights = (1.0 - eta * utility.detach()).mean(dim=(1, 2, 3))
    loss = loss_fn(prediction, target, utility)

    torch.testing.assert_close(loss, (weights * unweighted).mean())
    loss.backward()
    assert prediction.grad is not None and prediction.grad.isfinite().all()
    assert utility.grad is None


def test_v5_iter_action_targets_and_cond_gamma() -> None:
    torch.manual_seed(43)
    n5 = 44100 * 5
    t = torch.linspace(0.0, 5.0, n5).view(1, 1, -1)
    pulse = torch.sin(2.0 * torch.pi * 440.0 * t) * torch.exp(-((t % 0.5) * 20.0))
    c = (0.25 * pulse).repeat(2, 2, 1)

    y_a1 = c.clone()
    y_a1[0] = 0.1 * c[0] + 0.2 * torch.sin(2.0 * torch.pi * 440.0 * t[0])  # smeared transient
    y_a3 = c.clone()
    y_a4 = c.clone()
    y_a4[1] = y_a4[1] * 0.5  # unchanged clean clip vs smeared clip 0

    targs = compute_v5_action_targets(y_a1, y_a3, y_a4, c)
    for k in ("u_act", "g_act", "s_route", "s_mag", "w_route", "w_mag"):
        assert targs[k].shape == (2, 10, 4)
        assert torch.isfinite(targs[k]).all()
    assert float(targs["u_act"][0].mean().item()) > float(targs["u_act"][1].mean().item())

    z0 = torch.zeros(1, 2, n5)
    tz = compute_v5_action_targets(z0, z0, z0, z0)
    assert float(tz["w_route"].abs().max().item()) == 0.0
    assert float(tz["w_mag"].abs().max().item()) == 0.0

    net = V5IterUtilityNet(in_dim=28, hid=64)
    feats = torch.randn(2, 10, 4, 28)
    u_log, g_log = net.forward_dual(feats)
    assert u_log.shape == (2, 10, 4) and g_log.shape == (2, 10, 4)
    (u_log.pow(2).mean() + g_log.pow(2).mean()).backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in net.parameters())

    with torch.no_grad():
        net.out_proj.bias.fill_(1.0)
        net.gamma_proj.bias.fill_(0.5)

    model = V5BlindRouteNet(
        gate_bias_init=-3.5,
        u_deadzone_lo=0.25,
        u_deadzone_hi=0.57,
        gamma_init_hi=1.2657,
        use_iter_gamma=True,
    )
    model.load_utility_checkpoint({"state_dict": net.state_dict()})
    model.train(True)
    assert not model.utility_net.training
    assert all(not p.requires_grad for p in model.utility_net.parameters())

    n4 = 44100 * 4
    x4 = 0.2 * torch.randn(2, 2, n4)
    s4 = (0.25 * pulse[:, :, :n4]).repeat(2, 2, 1)
    c4 = s4.clone()
    x_in, s_in, sc, raw_st = compute_track_norm(x4, s4)
    c_in = c4 / sc
    criterion = HybridV4Loss()
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-3)
    for step in range(2):
        opt.zero_grad()
        y_hat, diag = model.forward_normalized(x_in, s_in, raw_st)
        loss, _ = criterion(y_hat, c_in, diag, stage=2, w_comp=0.5, w_wav=0.5, lambda_kl=0.25, lambda_mod=0.25)
        loss.backward()
        if step == 0:
            opt.step()

    assert model.gamma_band_logits.grad is not None and float(model.gamma_band_logits.grad.abs().sum().item()) > 0.0
    assert model.gamma_cond_scale.grad is not None and torch.isfinite(model.gamma_cond_scale.grad).all()
    assert all(p.grad is None for p in model.utility_net.parameters())

    model.eval()
    with torch.no_grad():
        x1, s1 = x4[:1], s4[:1]
        x1_in, s1_in, sc1, raw1 = compute_track_norm(x1, s1)
        y_norm, _ = model.forward_normalized(x1_in, s1_in, raw1)
        y_a = y_norm * sc1
        rms_s = torch.sqrt(torch.mean(s1.float() ** 2) + 1e-12)
        rms_y = torch.sqrt(torch.mean(y_a.float() ** 2) + 1e-12)
        if rms_s > 1e-6 and rms_y > 1e-6:
            y_a = y_a * (rms_s / rms_y).to(y_a.dtype)
        y_b, _ = model.forward_track(x1, s1, chunk_sec=8.0, overlap_ratio=0.5)
        assert float(torch.max(torch.abs(y_a - y_b)).item()) < 1e-4
