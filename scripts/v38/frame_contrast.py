"""Per-frame power adjustment on positive stereo support. Numerical work is Kaggle only."""
from pathlib import Path
import numpy as np

LIMIT_DB = 8.0
STEPS = 42
EPS = 1e-12


def require(ok, what):
    if not ok:
        raise ValueError(what)


def log_factor(power, request):
    """Inputs are frames by bins. Request is a natural log power gain, not an amplitude."""
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Kaggle only')
    p, g = (np.asarray(v, dtype=np.float64) for v in (power, request))
    require(p.ndim == 2 and p.shape == g.shape and min(p.shape) > 0, 'shape')
    require(np.isfinite(p).all() and np.isfinite(g).all() and (p >= 0).all(), 'domain')
    require(np.abs(g).max() <= 4.00001 * np.log(10.) / 10., 'request exceeds input range')
    keep = p > 0
    size = keep.sum(1, keepdims=True)
    count = np.maximum(size, 1)
    def center(v):
        avg = np.where(keep, v, 0.).sum(1, keepdims=True) / count
        return np.where(keep, v - avg, 0.)
    x = center(np.log(np.where(keep, p, 1.)))
    z = center(x + g)
    def value(v):
        peak = v.max(1, keepdims=True)
        return peak + np.log((np.exp(v - peak) * keep).sum(1, keepdims=True).clip(min=1.) / count)
    target = value(x)
    peak = z.max(1, keepdims=True)
    solve = (size >= 2) & (peak > EPS) & (target > EPS)
    direction = z / np.where(solve, peak, 1.)
    lo = np.zeros_like(target)
    hi = np.where(solve, target + np.log(count), 0.)
    for _ in range(STEPS):
        mid = (lo + hi) / 2
        below = value(direction * mid) < target
        lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
    raw = direction * ((lo + hi) / 2) - x
    outside = np.max(np.abs(raw), axis=1, keepdims=True) > LIMIT_DB * np.log(10.) / 10.
    accept = solve & ~outside
    result = np.where(accept & keep, raw, 0.)
    require(np.isfinite(result).all(), 'invalid log gain')
    return result, dict(solved=int(accept.sum()), degenerate=int((~solve).sum()),
                        out_of_range=int((solve & outside).sum()))
