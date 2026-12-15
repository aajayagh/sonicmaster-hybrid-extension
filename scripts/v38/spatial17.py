"""Private diagnostic measurements. No diagnostics enter the renderer or selection."""
import numpy as np
import torch

from scripts.extension.v4_models import BAND_WIDTHS, stft_ms
from .method13 import guard
from .method17 import components


def ratio(wave):
    m, s = components(wave)
    return float(np.sqrt(np.mean(s*s)) / (np.sqrt(np.mean(m*m)) + 1e-10))


def cancellation(p, q, full):
    guard()
    record = {}
    for name, a, b in zip(('mid', 'side'), components(p), components(q), strict=True):
        total = .5 * (np.mean(a*a) + np.mean(b*b))
        lost = .25 * np.mean((a-b)**2)
        kept = .25 * np.mean((a+b)**2)
        assert np.isclose(lost + kept, total, rtol=1e-10, atol=1e-20)
        record[name] = float(lost / total) if total > 0 else 0.
        assert 0 <= record[name] <= 1. + 1e-10
    return dict(mid_loss=record['mid'], side_loss=record['side'],
                excess_loss=record['side']-record['mid'], raw_p=ratio(p), raw_f=ratio(full))


@torch.inference_mode()
def spatial_matrix(wave):
    """Use the shared STFT directly on L,R. Its two inputs are transformed separately."""
    guard()
    z = stft_ms(torch.from_numpy(wave.T.copy())[None])[0]
    assert z.shape[:2] == (2, 1025)
    left, right = z
    cross = left * right.conj()
    parts = torch.stack((left.abs().square(), right.abs().square(), cross.real, cross.imag))
    sums = torch.stack([v.sum((1, 2), dtype=torch.float64) for v in parts.split(BAND_WIDTHS, 1)])
    trace = sums[:, :2].sum(1)
    assert sums.shape == (24, 4) and torch.isfinite(sums).all()
    unit = sums / torch.where(trace > 0, trace, torch.ones_like(trace))[:, None]
    return unit, trace


def distance(reference, wave):
    truth, weights = reference
    assert weights.sum() > 0
    # A silent estimated band uses the zero matrix. A silent reference band has zero weight.
    delta = spatial_matrix(wave)[0] - truth
    sq = delta.square()
    frob = ((sq[:, 0]+sq[:, 1])*.5 + sq[:, 2]+sq[:, 3]).sqrt()
    value = float((weights * frob).sum() / weights.sum())
    assert np.isfinite(value) and 0 <= value <= 1 + 1e-5
    return value


def measure(rows, ref, a0, paths, arm, spectral, raw):
    guard()
    from scripts.extension.a1_followup_score import audio
    from scripts.v37.worker import ENV, N
    assert bool(raw) == (arm == 'reverse17')
    for row in rows:
        sid = row['sample_id']
        clean = audio(ref/(row['source_id']+'_clean.flac'), N)
        y = audio(paths[sid][arm], N)
        truth, base = spatial_matrix(clean), ratio(clean)
        if arm == 'reverse17' and sid in ENV['smoke_ids']:
            # Independent orientation check on a channel permutation. It is
            # never routed, entered in the summary as an arm or listened to.
            permuted = clean[:, ::-1].copy()
            assert ratio(permuted) == base
            unit, weight = spatial_matrix(permuted)
            target = truth[0][:, [1, 0, 2, 3]].clone()
            target[:, 3] *= -1
            assert torch.allclose(unit, target, atol=1e-5, rtol=1e-5)
            assert torch.allclose(weight, truth[1], atol=1e-5, rtol=1e-5)
        signed = ratio(y) - base
        record = dict(signed=signed, absolute=abs(signed), covariance=distance(truth, y))
        if raw:
            teacher = audio(a0/row['a0_path'], N)
            rec = raw[sid].copy()
            rec['raw_p'] -= base
            rec['raw_f'] -= base
            record.update(rec, teacher_signed=ratio(teacher)-base, teacher_covariance=distance(truth, teacher))
        assert all(np.isfinite(v) for v in record.values())
        spectral[sid][arm]['spatial17'] = record
