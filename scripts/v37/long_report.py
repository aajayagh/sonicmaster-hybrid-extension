"""Kaggle only. Summarize the recorded full tracks after the timed pass."""
import hashlib
from itertools import product
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .frozen_stats import SEED, B, draw_weights, interval

OUT = Path('/kaggle/working')
PROTOCOL = Path('protocol_long_report.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(rows, spec):
    ids = [row['id'] for row in rows]
    assert len(ids) == len(set(ids)) == spec['sources'] == 10
    assert (B, SEED) == (spec['draws'], spec['seed']) == (10000, 42)
    weights, n, groups = draw_weights(ids)
    count = weights.sum(axis=1)

    def mean_ci(values, denominator=None):
        values = np.asarray(values, dtype=float)
        if not np.isfinite(values).all():
            return None
        samples = (weights @ values) / (count if denominator is None else denominator)
        assert np.isfinite(samples).all()
        return interval(samples, n, groups, False)

    seconds = weights @ np.array([r['duration'] for r in rows])
    assert np.all(seconds > 0)
    measures = {
        'rtf': mean_ci([r['seconds'] for r in rows], seconds),
        'v5_rtf': mean_ci([r['v5_including_io'] for r in rows], seconds),
        'u_eff': mean_ci([r['u_eff'] for r in rows]),
        'u_p90_minus_p10': mean_ci([np.ptp(np.quantile(r['u_chunks'], [.1, .9])) for r in rows]),
    }
    assert all(measures.values())
    seams = {}
    for grid, metric, summary in product(spec['grids'], spec['metrics'], spec['summaries']):
        contrasts = {}
        for signal in spec['signals']:
            values = [row[signal + '_' + grid] for row in rows]
            join = np.asarray([v['at_join'][metric][summary] for v in values], dtype=float)
            control = np.asarray([v['nearby'][metric][summary] for v in values], dtype=float)
            contrasts[signal] = join - control
        contrasts['output_minus_teacher'] = contrasts['output'] - contrasts['teacher']
        seams[f'{grid}/{metric}/{summary}'] = {k: mean_ci(v) for k, v in contrasts.items()}
    return {'ids': ids, 'sources': n, 'draws': B, 'seed': SEED, 'measures': measures, 'seams': seams}


def main():
    from .long import main as timed_pass
    from .worker import read, save

    pins = read(Path('build.json'))['pinned_inputs']
    assert pins['long_report'] == sha(PROTOCOL)
    spec = read(PROTOCOL)
    assert spec['inputs']['candidate.json'] == sha(Path('candidate.json'))
    source = OUT/'result.json'
    assert not source.exists() and not (OUT/'paired.json').exists()
    timed_pass()
    rows = read(source)['rows']
    assert {r['id'] for r in rows} == set(read(Path('protocol_long.json'))['long_sha256'])
    with threadpool_limits(1):
        data = summarize(rows, spec)
    save(OUT/'paired.json', dict(**data, protocol=sha(PROTOCOL), result=sha(source)))


if __name__ == '__main__':
    main()
