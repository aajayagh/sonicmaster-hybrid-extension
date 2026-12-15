"""Crossed mid and side interventions. Unquantized stereo inputs only, private Kaggle."""
import numpy as np
import torch

from .method13 import guard

# P averages the two polarities without a channel exchange. Q averages the
# other two restored views. F is the original four-view waveform mean.
COMPONENTS = {
    'b100k5': ('full', 'polarity'),
    'e100k5': ('power', 'polarity'),
    'reverse17': ('polarity', 'full'),
    'power17': ('power', 'full'),
    'teacher17': ('full', 'teacher'),
}


def components(wave):
    lr = wave.astype(np.float64, copy=False)
    left, right = lr[:, 0], lr[:, 1]
    return (left + right) * .5, (left - right) * .5


def combine(mid, side):
    return np.column_stack((mid + side, mid - side)).astype(np.float32)


def power_mid(p, q, smoke):
    """Pool STFT power in the sum channel. A zero phasor stays at zero."""
    guard()
    x = torch.from_numpy(np.stack((p, q)).astype(np.float32))
    win = torch.hann_window(2048, periodic=True)
    opts = dict(n_fft=2048, hop_length=512, win_length=2048, window=win, center=True)
    a, b = torch.stft(x, return_complex=True, **opts)
    magnitude = ((a.abs().square() + b.abs().square()) * .5).sqrt()
    z = a + b
    nz = z.abs() > (2 * torch.finfo(x.dtype).eps) * magnitude
    u = z / torch.where(nz, z.abs(), torch.ones_like(magnitude))
    pooled = u * magnitude
    assert torch.isfinite(pooled).all()
    if smoke:
        assert torch.allclose(pooled.abs(), magnitude * nz, atol=1e-5, rtol=1e-5)
        assert torch.allclose(a, torch.stft(x[0], return_complex=True, **opts), atol=1e-5, rtol=1e-5)
    return torch.istft(pooled, length=x.shape[-1], **opts).numpy().astype(np.float64)


@torch.inference_mode()
def intervene(original, inverted, exchanged, both, teacher, role, smoke):
    guard()
    assert role in COMPONENTS
    arrays = (original, inverted, exchanged, both, teacher)
    assert all(x.shape == (1320960, 2) and x.dtype == np.float32 for x in arrays)
    assert all(np.isfinite(x).all() for x in arrays)
    a, b, c, d = (v.astype(np.float64) for v in arrays[:4])
    p = ((a + b) * .5).astype(np.float32)
    q = ((c + d) * .5).astype(np.float32)
    f = ((a + b + c + d) * .25).astype(np.float32)
    mp, sp = components(p)
    mf, sf = components(f)
    mk, sk = COMPONENTS[role]
    mid = power_mid(mp, components(q)[0], smoke) if mk == 'power' else (mp if mk == 'polarity' else mf)
    side = {'full': sf, 'polarity': sp, 'teacher': components(teacher)[1]}[sk]
    wave = combine(mid, side)
    assert np.isfinite(wave).all() and np.any(wave)
    gap = None
    if smoke:
        def error(x, y):
            return float(np.max(np.abs(x - y)))
        m, s = components(wave)
        gap = max(error(m, mid), error(s, side), error(combine(mp, sp), p),
                  error(combine(mf, sf), f), error((d + c + b + a) * .25, f))
        if mk == 'power':
            gap = max(gap, error(power_mid(mp, mp, False), mp))
            assert not np.any(power_mid(mp, -mp, False))
        assert gap <= 1e-5
    return wave, gap, (p, q, f)
