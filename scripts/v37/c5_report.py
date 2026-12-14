"""Kaggle C5 entry point. Render once, then use stored measurements for paired summaries."""
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .confirm import main as measure
from .paired import draw_weights, interval, paired
from .roster import fingerprint, ordered, require
from .summary import panel
from .worker import OUT, read, save, sha, single


def summarize(rows, diagnostics, measurements, clean, spec):
    """Group labels become available only to the reporting step."""
    results = {}
    fields = [k for k in spec['metrics'] if k != 'fad_clap']
    for name, count in spec['groups'].items():
        idx = [i for i, row in enumerate(rows) if name == 'all' or row['degradations'] == [name]]
        sources = [rows[i]['source_id'] for i in idx]
        require(len(sources) == len(set(sources)) == count, 'C5 grouping changed')
        group = paired(sources, {arm: {k: v[k][idx] for k in fields} for arm, v in measurements.items()},
                       clean[idx], {arm: v['emb'][idx] for arm, v in measurements.items()}, spec['contrasts'])
        weights, n, blocks = draw_weights(sources)
        group['diagnostics'] = {}
        for key in spec['diagnostics']:
            values = np.array([diagnostics[i][key] for i in idx], dtype=float)
            require(np.all((0 <= values) & (values <= 1)), 'Invalid C5 diagnostic')
            means = weights @ values / weights.sum(axis=1)
            group['diagnostics'][key] = {
                'mean': interval(means, n, blocks, False),
                'p10_p50_p90': np.quantile(values, [.1, .5, .9]).tolist(),
            }
        results[name] = group
    return results


def main():
    out = OUT/'c5'
    config = Path('protocol_C5_report.json')
    spec = read(config)
    pins = spec['inputs']
    require(sha(config) == read(Path('build.json'))['pinned_inputs']['c5_report'], 'C5 protocol changed')
    require(sha(Path('candidate.json')) == pins['candidate.json'], 'C5 candidate changed')
    path = single('corruptions.json').with_name('c5.json')
    require(sha(path) == pins['external/c5.json'], 'C5 cohort changed')
    require(sha(single('teacher/receipt.json')) == pins['teacher/receipt.json'], 'C5 teacher changed')
    require(not out.exists(), 'C5 output already present')
    measure('c5')
    result = read(out/'result.json')
    rows = ordered('c5', read(path)['rows'])
    ids = [r['sample_id'] for r in rows]
    require(result['ordered_ids'] == fingerprint(rows), 'C5 score order changed')
    require([r['id'] for r in result['diagnostics']] == ids, 'C5 diagnostic order changed')
    values = panel(out, ids, spec['systems'], prior=True)
    with np.load(out/'embeddings.npz', allow_pickle=False) as z:
        clean = z['clean']
    groups = summarize(rows, result['diagnostics'], values, clean, spec)
    save(out/'paired.json', {
        'protocol': sha(config), 'result': sha(out/'result.json'), 'groups': groups,
        'measurements': {k: sha(out/k) for k in ('pq.json', 'spectral.json', 'embeddings.npz')},
    })


if __name__ == '__main__':
    with threadpool_limits(1):
        main()
