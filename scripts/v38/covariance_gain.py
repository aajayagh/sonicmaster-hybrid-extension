"""Project one band's proposed power changes onto its normalized stereo moments."""
from pathlib import Path

import numpy as np


def band_power(z, db):
    """Return a common power multiplier per bin, retained contrast and numerical rank."""
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')
    z, db = np.asarray(z), np.asarray(db)
    if (z.ndim != 2 or z.shape[0] != 2 or not z.shape[1] or not np.iscomplexobj(z)
            or db.shape != (z.shape[1],) or db.dtype.kind != 'f'
            or not np.isfinite(z).all() or not np.isfinite(db).all()
            or np.max(np.abs(db)) > 4):
        raise ValueError('Expected two finite complex channels and bounded real dB')
    peak = np.abs(z).max()
    gains = np.ones(len(db), dtype=np.float64)
    if not peak:
        return gains, 1., 0
    if not np.isfinite(peak):
        raise ValueError('Nonrepresentable magnitude')
    left, right = z.astype(np.complex128) / peak
    a, b = abs(left)**2, abs(right)**2
    use = a + b > 0
    energy = (a + b)[use]
    weights = energy / energy.sum()
    root = np.sqrt(weights)
    cross = left[use] * right[use].conj()
    coords = np.column_stack(((a-b)[use], 2*cross.real, 2*cross.imag)) / energy[:, None]
    design = root[:, None] * (coords - weights @ coords)
    proposal = 10.**(db[use].astype(np.float64) / 10.)
    mean = float(weights @ proposal)
    centered = root * (proposal-mean)
    basis, values, _ = np.linalg.svd(design, full_matrices=False)
    rank = int(np.sum(values > 1e-10))
    basis = basis[:, :rank]
    residual = (centered - basis @ (basis.T @ centered)) / root
    # Restore the intercept after roundoff. One contraction preserves all homogeneous moments.
    residual -= weights @ residual
    lower, upper = 10.**(-.4), 10.**.4
    alpha = 1.
    if residual.max() > 0:
        alpha = min(alpha, max(0., upper-mean) / residual.max())
    if residual.min() < 0:
        alpha = min(alpha, max(0., mean-lower) / -residual.min())
    gains[use] = mean + alpha * residual
    if not np.isfinite(gains).all() or gains.min() < lower-1e-12 or gains.max() > upper+1e-12:
        raise ArithmeticError('Power gain outside the declared range')
    return gains, float(alpha), rank
