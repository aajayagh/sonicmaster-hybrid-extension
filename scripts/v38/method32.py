"""One stereo phase update on a fixed spectral gain. Private CPU inference only."""
import numpy as np
import torch
from scripts.extension.v4_models import stft_ms, istft_ms, lr_to_ms
from .method16 import levels, commands, interpolate
from .phase_step import feedback, rotate, guard

FIXED = 'free29'
MODES = {FIXED:'fixed', 'mirror32':'mirror', 'separate32':'independent', 'common32':'joint'}


def spectrum(x):
    guard()
    assert x.shape == (1320960, 2) and x.dtype == np.float32 and np.isfinite(x).all()
    return stft_ms(torch.from_numpy(x.T.copy())[None])[0].contiguous().numpy()


def target(x, teacher, base, net):
    """Same h100k5 command, amplitude and precision as free29. No projected gains."""
    def features(w):
        assert w.shape == base.shape and w.dtype == np.float32 and np.isfinite(w).all()
        return levels(stft_ms(lr_to_ms(torch.from_numpy(w.T.copy())[None])))
    q = net(features(x), features(teacher), 'fitboth')
    assert torch.isfinite(q).all() and (q[:, 1:] >= q[:, :-1]).all()
    request = commands(q, features(base)[0], 'h100k5')
    db = interpolate(request)[0].contiguous().numpy()
    assert db.shape == (1025, 2581) and np.max(abs(db)) <= 4.000001
    power = 10. ** (np.clip(db.astype(np.float64), -4., 4.) / 10.)
    return spectrum(base) * np.sqrt(power).astype(np.float32)[None]


def synth(z, reference):
    assert z.shape == (2, 1025, 2581) and z.dtype == np.complex64
    assert not np.any(z[:, [0, -1]].imag)
    wave = istft_ms(torch.from_numpy(z)[None], length=1320960)
    scale = (wave.square().mean() + 1e-12).sqrt()
    if scale > 1e-6 and reference > 1e-6:
        wave = wave * (reference / scale)
    assert torch.isfinite(wave).all()
    return wave[0].T.contiguous().numpy()


def diagnostics(t, w, z, mode):
    # Use the independently checked real-coordinate formula in the technical screen.
    from .screen18_worker import objective
    row = objective(t, w, z, mode)
    assert all(np.isfinite(v) and v >= 0 for v in row.values())
    assert max(row[k] for k in ('power', 'ordering', 'objective')) <= 1e-6
    assert mode == 'independent' or row['cross'] <= 1e-6
    return row


@torch.inference_mode()
def render_phases(x, teacher, base, net, arms, smoke):
    guard()
    assert tuple(arms) in (('mirror32', 'common32'), ('separate32',))
    t = target(x, teacher, base, net)
    first, w = feedback(t, len(base))
    rms = (torch.from_numpy(teacher.T.copy()).square().mean() + 1e-12).sqrt()
    gap = None
    if smoke:
        from .phase_step import inverse
        gap = float(max(abs(first - inverse(w, len(base))).max(),
                        abs(base - inverse(spectrum(base), len(base))).max()))
        assert gap <= 1e-5
    result, rows = {}, {}
    for arm in (FIXED, *arms):
        mode = MODES[arm]
        z = rotate(t, w, mode)
        rec = diagnostics(t, w, z, mode)
        if mode == 'mirror':
            alt = rotate(t, w, 'joint')
            origin = t.astype(np.complex128)
            gap_chord = abs(abs(z - origin) - abs(alt - origin))
            rec['chord'] = float(np.max(gap_chord / np.maximum(abs(origin), 1e-15)))
            assert rec['chord'] <= 1e-6
            del alt, origin, gap_chord
        wave = synth(z, rms)
        rec['clipped'] = int(np.count_nonzero(abs(wave) > 1))
        rec['peak_change'] = float(np.max(abs(wave - result[FIXED]))) if arm != FIXED else 0.
        result[arm] = wave
        rows[arm] = rec
    return result, gap, rows


def cross(wave):
    left, right = spectrum(wave).astype(np.complex128)
    return left * right.conj()


def relative_error(truth, estimate):
    """Per-clip cross-magnitude weighted circular cost. Zero truth weight gives zero cost."""
    guard()
    assert truth.shape == estimate.shape and truth.size
    assert np.isfinite(truth).all() and np.isfinite(estimate).all()
    weight = np.abs(truth).sum(dtype=np.float64)
    if weight == 0.:
        return 0., True
    amplitude = abs(estimate)
    direction = np.divide(estimate, amplitude, out=np.zeros_like(estimate), where=amplitude > 0)
    gap = float(1. - (truth.conj() * direction).real.sum(dtype=np.float64) / weight)
    assert np.isfinite(gap) and -1e-12 <= gap <= 2. + 1e-12
    return min(2., max(0., gap)), False


def probes():
    from .screen18_worker import probes as phase_probes
    guard()
    assert all(phase_probes().values())
    # Exact positive, quadrature, opposite, zero estimate and zero total weight.
    a = np.array([1., 2.j], dtype=np.complex128)
    for scale, value in ((1., 0.), (1.j, 1.), (-1., 2.), (0., 1.)):
        assert relative_error(a, a * scale) == (value, False)
    assert relative_error(a * 0., a) == (0., True)
    assert relative_error(a, np.array([1., 0.j]))[0] == 1. - 1./3.
    return True
