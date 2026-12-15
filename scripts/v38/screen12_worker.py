"""Purely constructed checks of a spectral shape correction on a private Kaggle CPU."""
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy.optimize import brentq
from scipy.special import logsumexp
from threadpoolctl import threadpool_limits
from .frame_contrast import log_factor

OUT = Path('/kaggle/working')


def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def save(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def reference(p, g):
    # Independently solve for the unscaled exponent with a growing bracket.
    mask = p > 0
    a = p[mask]
    result = np.zeros_like(p)
    if len(a) < 2:
        return result
    v = np.log(a)
    proposed = v + g[mask]
    target = np.log(a.mean()) - v.mean()
    if target <= 1e-12 or proposed.max() - proposed.mean() <= 1e-12:
        return result
    def residual(beta):
        logs = proposed * beta
        return logsumexp(logs) - np.log(len(a)) - logs.mean() - target
    high = 1.0
    for _ in range(52):
        if residual(high) >= 0:
            break
        high *= 2
    beta = brentq(residual, 0., high, xtol=1e-13, rtol=1e-14)
    offset = (v - beta * proposed).mean()
    change = beta * proposed + offset - v
    if np.abs(change).max() <= 8 * np.log(10.) / 10:
        result[mask] = change
    return result


def inputs(kind, rng):
    frames, bins = (32, 1025) if kind == 'full_width' else (16, 73)
    p = np.exp(rng.normal(0, 2, size=(frames, bins)))
    g = rng.uniform(-.75, .75, size=p.shape)
    if kind == 'silence':
        p[:] = 0
    elif kind == 'singleton':
        p[:, 1:] = 0
    elif kind == 'uniform':
        p[:] = 1
    elif kind == 'collapsed':
        p = np.exp(-g)
    elif kind == 'unchanged':
        g[:] = .13
    elif kind == 'large_shift':
        # Replace one tall peak by a shallow notch in another bin.
        p[:] = 1
        p[:, 0] = np.exp(1.45)
        g[:] = .71
        g[:, 0] = -.74
        g[:, 1] = .63
    elif kind == 'two_bins':
        p[:, 2:] = 0
    elif kind == 'sparse':
        p[rng.random(p.shape) < .7] = 0
    elif kind == 'tonal':
        p[:, 0] *= 1e9
    elif kind == 'correlated':
        g = np.tanh(np.log(p)) * .65
    else:
        assert kind in ('mixed', 'full_width')
    return p, g


def case(kind, rng, tol):
    p, g = inputs(kind, rng)
    x, counts = log_factor(p, g)
    assert np.array_equal(x, log_factor(p, g)[0])
    assert x.shape == p.shape and np.isfinite(x).all() and sum(counts.values()) == len(p)
    oracle = np.stack([reference(row, cmd) for row, cmd in zip(p, g, strict=True)])
    changed = int((np.max(np.abs(x), axis=1) > 1e-8).sum())
    if kind in ('silence', 'singleton', 'uniform', 'collapsed'):
        assert counts['degenerate'] == len(p) and changed == 0
    if kind == 'unchanged':
        assert changed == 0
    if kind in ('mixed', 'full_width'):
        assert changed > 0
    after = p * np.exp(x)
    assert np.array_equal(after > 0, p > 0) and not np.any(x[p == 0])
    def totals(a):
        return a.sum(1)
    def mean_log(a):
        return np.log(np.where(a > 0, a, 1.)).sum(1) / np.maximum(1, (a > 0).sum(1))
    energy = np.max(np.abs(totals(after) - totals(p)) / np.maximum(totals(p), 1e-200))
    geometric = np.max(np.abs(mean_log(after) - mean_log(p)))
    perm = rng.permutation(p.shape[1])
    gain = np.max(np.abs(x)) * 10 / np.log(10.)
    errors = dict(brent=float(np.max(np.abs(x - oracle))), energy=float(energy), geometric=float(geometric),
                  permuted=float(np.max(np.abs(log_factor(p[:, perm], g[:, perm])[0] - x[:, perm]))),
                  scale=float(np.max(np.abs(log_factor(2. * p, g)[0] - x))))
    # Shared real gain should scale the two complex channels equally.
    angle = rng.uniform(-np.pi, np.pi, size=p.shape)
    a = np.sqrt(.35 * p) * np.exp(1j * angle)
    b = np.sqrt(.65 * p) * np.exp(-1j * angle)
    factor = np.exp(x/2)
    actual = np.abs(a * factor)**2 + np.abs(b * factor)**2
    errors['stereo'] = float(np.max(np.abs(actual - after) / np.maximum(after, 1e-200)))
    # The deployment path converts gains to single precision.
    q = p * factor.astype(np.float32).astype(np.float64)**2
    cast = max(float(np.max(np.abs(totals(q)-totals(p)) / np.maximum(totals(p), 1e-200))),
               float(np.max(np.abs(mean_log(q)-mean_log(p)))))
    return dict(kind=kind, frames=len(p), bins=p.shape[1], counts=counts, changed=changed, db=float(gain),
                errors=errors, cast=cast, ok=bool(max(errors.values()) <= tol and gain <= 8 + tol and cast <= 1e-6))


def run():
    start = time.monotonic()
    assert Path.cwd() == Path('/kaggle/temp/screen12') and OUT.is_dir()
    spec = json.loads(Path('screen.json').read_bytes())
    lock = json.loads(Path('binding.json').read_bytes())
    assert spec['id'] == 'screen12' and lock['protocol'] == sha('screen.json')
    assert all(sha(k) == v for k, v in lock['files'].items()) and spec['clean_manifest'] == sha('plans.json')
    assert spec['payload'] == {k: v for k, v in lock['files'].items() if k != 'screen.json'}
    rng = np.random.default_rng(spec['seed'])
    cases = [case(k, rng, spec['tolerance']) for k in json.loads(Path('plans.json').read_bytes())]
    rejected = []
    for k, a, b in [('shape', [[1]], [[1, 2]]), ('empty', [[]], [[]]), ('negative', [[-1]], [[0]]),
                    ('nan', [[float('nan')]], [[0]]), ('infinite', [[1]], [[np.inf]]), ('range', [[1]], [[1]])]:
        try:
            log_factor(a, b)
        except ValueError:
            rejected.append(k)
    stress, = [row for row in cases if row['kind'] == 'large_shift']
    seen = stress['counts']['out_of_range'] == stress['frames'] and stress['changed'] == 0
    result = dict(protocol=lock['protocol'], stage=spec['stage'], cases=cases, rejected=rejected,
                  out_of_range_exercised=seen, constructed_only=True, performance_scored=False, proposed=None,
                  passed=bool(all(r['ok'] for r in cases) and rejected == spec['invalid'] and seen))
    save('result.json', result)
    save('proof.json', dict(protocol=lock['protocol'], revision=lock['revision'], role=result['stage'],
         build=sha('binding.json'), meta=spec['clean_manifest'], gpu=False, numpy=np.__version__,
         payload=sha(OUT / 'result.json'), elapsed=time.monotonic() - start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
