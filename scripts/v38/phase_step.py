"""One constrained phase step for a pair of complex spectra. Kaggle only."""
from pathlib import Path

import numpy as np
import torch
from scripts.extension.v4_models import stft_ms, istft_ms


MODES = ('fixed', 'joint', 'mirror', 'independent')


def guard():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')


def phasor(c):
    """Fix the phase at a tie. Do not divide by zero, even transiently."""
    guard()
    length = np.abs(c)
    return np.divide(c, length, out=np.ones_like(c), where=length != 0)


def rotate(target, replay, mode):
    """The first dimension is left/right. Compute each complex inner product in double."""
    guard()
    if (mode not in MODES or target.shape != replay.shape or target.ndim != 3
            or target.shape[0] != 2 or not target.size
            or any(z.dtype != np.complex64 or not np.isfinite(z).all() for z in (target, replay))):
        raise ValueError('Expected finite complex64 stereo spectra and a known mode')
    if mode == 'fixed':
        return target.copy()
    t = target.astype(np.complex128)
    correlation = t.conj() * replay
    if mode != 'independent':
        correlation = correlation.sum(axis=0)
    u = phasor(correlation)
    if mode == 'mirror':
        u = u.conj()
    z = (t * u).astype(np.complex64)
    if not np.isfinite(z).all():
        raise ValueError('Nonfinite output')
    return z


def inverse(z, n):
    guard()
    assert z.shape == (2, 1025, n // 512 + 1) and z.dtype == np.complex64
    assert np.all(z[:, [0, -1]].imag == 0)
    return istft_ms(torch.from_numpy(z)[None], length=n)[0].T.contiguous().numpy()


def feedback(target, n):
    guard()
    first = inverse(target, n)
    w = stft_ms(torch.from_numpy(first.T.copy())[None])[0].contiguous().numpy()
    assert np.isfinite(w).all() and w.shape == target.shape
    return first, w
