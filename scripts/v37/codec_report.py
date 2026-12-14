"""Kaggle only. Recover registered BCa intervals from the frozen codec measurements."""
import csv
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .frozen_stats import draw_weights, interval


def describe(rows, previous):
    sources = [r['source_id'] for r in rows]
    w, n, g = draw_weights(sources)
    assert (len(rows), n) == (previous['clips'], previous['sources'])
    totals = {k: w @ np.array([float(r[k + '_mrstft']) for r in rows]) for k in ('X', 'S', 'T')}
    sizes = w.sum(axis=1)
    assert n >= 3 and len(sizes) == 10001 + n + g and np.all(totals['S'] > 0)
    reduction = 1 - totals['T'] / totals['S']
    # The GPU worker wrote a percentile interval. Preserve it and check the exact same sample.
    assert np.isclose(previous['reduction'], reduction[0], atol=1e-12, rtol=0)
    assert np.allclose(previous['ci95'], np.quantile(reduction[1:10001], [.025, .975]), atol=1e-12, rtol=0)
    effect = interval(reduction, n, g, False)
    assert effect['valid_draws'] == 10000 and effect['method'] == 'paired source BCa'
    exposure = {}
    for arm in ('N', 'S', 'T'):
        peak, phase, lag = [np.array([float(r[arm + '_' + key]) for r in rows])
                            for key in ('peak', 'phase_cosine', 'lag')]
        assert np.isfinite([peak, phase, lag]).all() and np.all(np.abs(lag) <= 512) and np.all(peak >= 0)
        exposure[arm] = {
            'peak': interval((w @ peak) / sizes, n, g, False),
            'phase_cosine': interval((w @ phase) / sizes, n, g, False),
            'abs_lag_samples': interval((w @ np.abs(lag)) / sizes, n, g, False),
            'above_one': int(np.count_nonzero(peak > 1)),
            'at_lag_limit': int(np.count_nonzero(np.abs(lag) == 512)),
        }
    omitted = dict(zip(sorted(set(sources)), reduction[10001:10001+n].tolist(), strict=True))
    return {
        'pre_export': exposure, 'leave_source_out': omitted,
        'sources': n, 'clips': len(rows), 'draws': 10000, 'seed': 42,
        'relative_improvement': effect, 'original_percentile': previous['ci95'],
        'loss': {k: interval(v / sizes, n, g, False) for k, v in totals.items()},
        'T_minus_S': interval((totals['T'] - totals['S']) / sizes, n, g, False),
    }


def main():
    start = time.monotonic()
    inputs = json.loads(Path('codec_inputs.json').read_bytes())
    assert all(hashlib.sha256(Path(k).read_bytes()).hexdigest() == v for k, v in inputs.items())
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == inputs['scripts/v37/codec_report.py']
    with Path('codec.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    raw = json.loads(Path('result.json').read_bytes())
    spec = json.loads(Path('protocol_diagnostics.json').read_bytes())
    extra = json.loads(Path('protocol_codec_report.json').read_bytes())
    assert extra['parent'] == inputs['protocol_diagnostics.json']
    assert spec['stats']['seed'] == 42 and spec['stats']['draws'] == 10000
    assert len(rows) == len({row['sample_id'] for row in rows}) == 560
    assert len({row['source_id'] for row in rows}) == 80
    assert all(row['exact'] == 'True' and float(row['identity_max_abs']) <= spec['codec']['identity_tol']
               for row in rows)
    subsets = {'all': rows, 'a0_win': [r for r in rows if float(r['S_mrstft']) < float(r['X_mrstft'])]}
    report = {name: describe(subset, raw['groups'][name]) for name, subset in subsets.items()}
    with Path('/kaggle/working/codec_paired.json').open('x') as stream:
        json.dump({'inputs': inputs, 'groups': report, 'seconds': time.monotonic() - start},
                  stream, indent=2, allow_nan=False)


if __name__ == '__main__':
    with threadpool_limits(1):
        main()
