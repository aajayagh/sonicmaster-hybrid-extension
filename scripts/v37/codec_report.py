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
    return {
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
