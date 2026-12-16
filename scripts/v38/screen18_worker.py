"""Synthetic-only stereo phase checks, with an independent real-coordinate objective."""
import json
from pathlib import Path
import time

import numpy as np
import soundfile as sf
import torch
from threadpoolctl import threadpool_limits

from .phase_step import MODES, feedback, inverse, rotate
from .screen16_worker import OUT, export, fixture, save, sha, spectrum
from .spatial_gain import audit_bands


def probes():
    # positive quarter turn, exact cancellation, real sign, zero target and zero replay
    t = np.array([[1, 1, 2, 0, 2j], [2, 1, -1, 0, -1j]], np.complex64)[:, None, :]
    r = np.array([[1j, 1j, -1, 2j, 0], [2j, -1j, 1, 0, 0]], np.complex64)[:, None, :]
    expected = dict(fixed=t, joint=t*[1j, 1, -1, 1, 1], mirror=t*[-1j, 1, -1, 1, 1],
                    independent=t*np.array([[1j, 1j, -1, 1, 1], [1j, -1j, -1, 1, 1]])[:, None, :])
    return {mode: bool(np.array_equal(rotate(t, r, mode), expected[mode])) for mode in MODES}


def maximum(a):
    return float(np.max(np.abs(a)))


def power(z):
    return z.real**2 + z.imag**2


def objective(t, w, z, mode):
    """Compare distances with closed-form minima, without constructing a reference angle."""
    u, v, out = (x.astype(np.complex128) for x in (t, w, z))
    pu, pw = power(u), power(v)
    den = np.maximum((pu + pw).sum(0), 1e-30)
    a = (u.real*v.real + u.imag*v.imag).sum(0)
    b = (u.real*v.imag - u.imag*v.real).sum(0)
    norm = np.hypot(a, b)
    independent = (np.sqrt(pu) - np.sqrt(pw))**2
    shared = (pu + pw).sum(0) - 2*norm
    fixed = power(u - v).sum(0)
    # cos(2 theta) times |t* w| gives the real projection of the reverse rotation.
    opposite = (pu + pw).sum(0) - 2*np.divide(a*a - b*b, norm, out=np.zeros_like(a), where=norm > 0)
    target = dict(fixed=fixed, joint=shared, mirror=opposite, independent=independent.sum(0))[mode]
    actual = power(out - v).sum(0)
    discrepancy = maximum((actual - target)/den)
    # Each rotation preserves channel magnitudes. Only a shared one preserves the cross term.
    energy = np.maximum(pu.sum(0), 1e-30)
    amplitude = maximum((power(out) - pu)/energy)
    cross = maximum((out[0]*out[1].conj() - u[0]*u[1].conj())/energy)
    excess = float(np.maximum(0., np.maximum(independent.sum(0) - shared, shared - fixed)/den).max())
    return dict(objective=discrepancy, power=amplitude, cross=cross, ordering=excess,
                residual=float(actual.sum()/den.sum()))


def match(wave, src):
    current, desired = [(torch.from_numpy(y.T.copy()).square().mean()+1e-12).sqrt() for y in (wave, src)]
    gain = float(desired/current) if min(float(current), float(desired)) > 1e-6 else 1.
    return wave*np.float32(gain)


def target_of(x, db):
    assert db.shape == (1025, len(x)//512 + 1) and maximum(db) <= 4.
    return spectrum(x)*np.power(10., db/20.).astype(np.float32)[None]


def cell(label, n, rng, spec):
    src, db = fixture(label, n, rng)
    t = target_of(src, db)
    first, w = feedback(t, n)
    swapped = target_of(src[:, ::-1], db)
    _, exchanged = feedback(swapped, n)
    linear_gap = maximum(first - inverse(w, n))
    anti = rotate(t, w, 'mirror')
    joint = rotate(t, w, 'joint')
    den = np.maximum(np.abs(t.astype(np.complex128)), 1e-15)
    chord = maximum((abs(joint.astype(np.complex128)-t) - abs(anti.astype(np.complex128)-t))/den)
    del anti, joint, den
    modes = {}
    for mode in MODES:
        coeff = rotate(t, w, mode)
        row = objective(t, w, coeff, mode)
        result = match(inverse(coeff, n), src)
        other = match(inverse(rotate(swapped, exchanged, mode), n), src[:, ::-1])
        decoded = export(result)
        row.update(exchange=maximum(result - other[:, ::-1]),
                   identity=maximum(src - result) if label in ('silent', 'identity') else None,
                   clip_count=int(np.count_nonzero(abs(result)>1)),
                   pcm=maximum(decoded - np.clip(result, -1., 1.)),
                   change=maximum(result - match(first, src)),
                   after_inverse=audit_bands(t, spectrum(result)),
                   after_export=audit_bands(t, spectrum(decoded)))
        checks = [row[k] <= spec['pre'] for k in ('objective', 'power', 'ordering')]
        if mode != 'independent':
            checks.append(row['cross'] <= spec['pre'])
        if label == 'overload':
            checks.append(row['clip_count'] > 0)
        if row['identity'] is not None:
            checks.append(row['identity'] <= spec['wave'])
        if label == 'silent':
            checks.append(row['after_export'] == row['change'] == 0.)
        if mode == 'fixed':
            checks.append(row['change'] <= spec['wave'])
        row['passed'] = all(checks) and row['exchange'] <= spec['wave'] and row['pcm'] <= spec['pcm']
        modes[mode] = row
    ok = all(item['passed'] for item in modes.values()) and linear_gap <= spec['wave'] and chord <= spec['pre']
    return dict(kind=label, n=n, replay=linear_gap, chord=chord, modes=modes, passed=ok)


def run():
    start = time.monotonic()
    assert Path.cwd() == Path('/kaggle/temp/screen18') and OUT.is_dir()
    spec = json.loads(Path('screen.json').read_bytes())
    lock = json.loads(Path('binding.json').read_bytes())
    assert spec['id'] == 'screen18' and lock['protocol'] == sha('screen.json')
    assert spec['payload'] == {k: v for k, v in lock['files'].items() if k != 'screen.json'}
    assert all(sha(k) == v for k, v in lock['files'].items())
    assert spec['clean_manifest'] == sha('plans.json')
    assert json.loads(Path('plans.json').read_bytes()) == spec['plans'] and spec['modes'] == list(MODES)
    torch.set_num_threads(1)
    test = probes()
    rng = np.random.default_rng(spec['seed'])
    cases = [cell(label, n, rng, spec) for label, n in spec['plans']]
    passed = all(test.values()) and all(c['passed'] for c in cases)
    result = dict(protocol=lock['protocol'], stage=spec['stage'], cases=cases, probes=test,
                  constructed_only=True, performance_scored=False, proposed=None, passed=passed)
    save('result.json', result)
    save('proof.json', dict(protocol=lock['protocol'], revision=lock['revision'], role=result['stage'],
         build=sha('binding.json'), meta=spec['clean_manifest'], gpu=False, numpy=np.__version__,
         torch=str(torch.__version__), soundfile=sf.__version__, payload=sha(OUT/'result.json'),
         elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
