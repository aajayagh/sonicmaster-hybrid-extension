"""Blind structural leverage. No references, labels, corpus-level fit or PQ in this module."""


def measure(x, s, y):
    from scripts.v38.mel_frozen import logmel, mel_ssim

    assert x.shape == s.shape == y.shape and x.ndim == 2 and x.shape[1] == 2
    a, b, m = (logmel(v.mean(axis=1)) for v in (x, s, y))
    xm = mel_ssim(a, m)
    xs = mel_ssim(a, b)
    return xm, xs, max(0., xm-xs)


def route(u, d, spec):
    import numpy as np

    assert u.shape == d.shape and np.isfinite([u,d]).all()
    assert np.all((u >= 0) & (u <= 1)) and np.all(d >= 0)
    potential = (1-u)*d
    rules = {}
    for t in (35,50,65):
        for k, arm in [(0, 'M0'), (5, 'k05'), (10, 'k1')]:
            rules[f't{t}k{k}'] = (u < t/100, arm)
    for t in spec['new_utility_threshold_percent']:
        for k, arm in [(0,'M0'), (5,'k05')]:
            rules[f't{t}k{k}'] = (u < t/100, arm)
    for cutoff in spec['cutoffs_milli']:
        rules[f'd{cutoff}k5'] = (d >= cutoff/1000, 'k05')
        rules[f'p{cutoff}k0'] = (potential >= cutoff/1000, 'M0')
        rules[f'p{cutoff}k5'] = (potential >= cutoff/1000, 'k05')
    return rules
