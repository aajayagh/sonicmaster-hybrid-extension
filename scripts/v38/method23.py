"""Stereo gains from frozen paired and quantile processors. Kaggle computation only."""
from collections import Counter
import numpy as np
import torch
from scripts.extension.v4_models import lr_to_ms, ms_to_lr, stft_ms, istft_ms
from .method16 import guard, commands, interpolate, levels
from .frame_contrast import log_factor, LIMIT_DB

AXES = {'shape23': (True, True), 'sum23': (True, False), 'log23': (False, True),
        'median23': (True, True), 'plain23': (True, True)}
USE = {name: 'fitboth' if name != 'plain23' else None for name in AXES}


def power(z):
    return (z.real.double().square() + z.imag.double().square()).sum(1)[0].T.contiguous().numpy()


def gains(p, g, mode):
    guard()
    assert mode in AXES and p.shape == g.shape and p.ndim == 2 and p.shape[1] == 1025
    assert np.isfinite(p).all() and np.isfinite(g).all() and p.min() >= 0
    assert np.abs(g).max() <= 4.00001 * np.log(10.) / 10
    if all(AXES[mode]):
        return log_factor(p, g)
    mask = p > 0
    n = mask.sum(1, keepdims=True)
    if mode == 'log23':
        shift = np.where(mask, g, 0.).sum(1, keepdims=True) / np.maximum(n, 1)
    else:
        assert mode == 'sum23'
        mass = p.sum(1, keepdims=True)
        new_mass = (p * np.exp(g)).sum(1, keepdims=True)
        shift = np.log(np.where(n, new_mass, 1.) / np.where(n, mass, 1.))
    raw = np.where(mask, g - shift, 0.)
    too_large = np.max(np.abs(raw), axis=1, keepdims=True) > LIMIT_DB*np.log(10.)/10.
    solve = n > 1
    return np.where(solve & ~too_large, raw, 0.), dict(
        solved=int(np.sum(solve & ~too_large)), out_of_range=int(np.sum(solve & too_large)),
        degenerate=int(np.sum(~solve)))


def drift(before, after):
    guard()
    active = before > 0
    assert np.isfinite(after).all() and np.array_equal(active, after > 0)
    mass = before.sum(1)
    delta = np.abs(mass - after.sum(1)) / np.where(mass > 0, mass, 1.)
    ratio = np.where(active, after, 1.) / np.where(active, before, 1.)
    dlog = np.abs(np.log(ratio).sum(1) / np.maximum(1, active.sum(1)))
    return float(delta.max()), float(dlog.max())


@torch.inference_mode()
def correct(x, s, paired, model, mode, smoke):
    guard()
    assert (model is None) == (USE[mode] is None)
    def tensor(a):
        assert a.shape == (1320960, 2)
        return torch.from_numpy(a.T.copy()).float()[None]
    a, b, y = map(tensor, (x, s, paired))
    z = stft_ms(lr_to_ms(y))
    xlev = levels(stft_ms(lr_to_ms(a)))
    slev = levels(stft_ms(lr_to_ms(b)))
    base = levels(z)[0]
    if model is None:
        target = .5 * (xlev[0] + slev[0])
        q = torch.stack((target, target, target), 1)
    else:
        q = model(xlev, slev, 'fitboth')
    assert torch.isfinite(q).all() and (q[:, 1:] >= q[:, :-1]).all()
    db = commands(q, base, 'n100k5' if mode == 'median23' else 'h100k5')
    assert db.shape == base.shape and torch.isfinite(db).all() and db.abs().amax() <= 4.000001
    request = interpolate(db)[0].double().T.contiguous().numpy() * (np.log(10.) / 10.)
    p = power(z)
    log_gain = np.empty_like(p)
    counts = Counter()
    for start in range(0, len(p), 128):
        ids = slice(start, start+128)
        log_gain[ids], count = gains(p[ids], request[ids], mode)
        counts.update(count)
    assert sum(counts.values()) == len(p)
    check = np.asarray(AXES[mode], dtype=bool)
    internal = max(np.asarray(drift(p, p*np.exp(log_gain)))[check].tolist())
    assert internal <= 1e-8 and np.isfinite(log_gain).all()
    amp = torch.from_numpy(np.exp(log_gain.T / 2).copy()).float()
    assert torch.isfinite(amp).all() and amp.min() > 0
    out = z * amp[None, None]
    errors = drift(p, power(out))
    required = max(np.asarray(errors)[check].tolist())
    assert required <= 1e-6
    def synth(w):
        return ms_to_lr(istft_ms(w, length=y.size(-1)))
    gap = None
    if smoke:
        gap = float((synth(z)-y).abs().max())
        assert gap <= 1e-5
        for ch in range(2):
            assert torch.allclose(out[:, ch], z[:, ch] * amp, rtol=1e-6, atol=1e-7)
    result = synth(out)
    rms, target = [(v.square().mean()+1e-12).sqrt() for v in (result, b)]
    if rms > 1e-6 and target > 1e-6:
        result = result * (target / rms)
    assert torch.isfinite(result).all() and result.shape == y.shape
    audit = dict(frames=len(p), counts=dict(counts), internal=internal, required=required,
                 relative_energy=errors[0], mean_log=errors[1],
                 gain_min=float(amp.min()), gain_max=float(amp.max()))
    return result[0].T.contiguous().numpy(), gap, audit
