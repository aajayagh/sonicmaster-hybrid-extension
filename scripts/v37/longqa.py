"""Kaggle CPU only. No recordings, datasets, model or evaluation code."""
import json
from copy import deepcopy
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .long_report import OUT, PROTOCOL, sha, summarize


def fixture(spec):
    rows = []
    for i in range(10):
        row = {'id': str(9 - i), 'duration': i + 1, 'seconds': 1., 'v5_including_io': .25,
                   'u_eff': .5, 'u_chunks': [.0, .25, .5, .75, 1.]}
        for grid in spec['grids']:
            for signal, delta in [('input', 0), ('teacher', i / 32), ('output', (i + 1) / 32)]:
                row[signal + '_' + grid] = {
                    key: {m: {'median': .25 + shift, 'p95': .5 + 2 * shift} for m in spec['metrics']}
                    for key, shift in [('at_join', delta), ('nearby', 0.)]
                }
        rows.append(row)
    return rows


def main():
    spec = json.loads(PROTOCOL.read_bytes())
    rows = fixture(spec)
    result = summarize(rows, spec)
    checks = []
    for key, expected in [('rtf', 10. / 55), ('v5_rtf', 2.5 / 55), ('u_p90_minus_p10', .8)]:
        assert np.isclose(result['measures'][key]['estimate'], expected)
        assert result['measures'][key]['valid_draws'] == 10000
        checks.append(key)

    assert len(result['seams']) == 8
    for key, values in result['seams'].items():
        value = (1 if key.endswith('/median') else 2) / 32
        contrast = values['output_minus_teacher']
        assert contrast['estimate'] == value and contrast['ci95'] == [value, value]
        assert values['input']['estimate'] == 0
    checks.append('paired_seams')
    reverse = summarize(rows[::-1], spec)
    assert result['seams'] == reverse['seams']
    for name, before in result['measures'].items():
        after = reverse['measures'][name]
        for field in ('estimate', 'ci95'):
            assert np.allclose(before[field], after[field], rtol=0, atol=1e-12)
    checks.append('order')

    absent = deepcopy(rows)
    absent[0]['teacher_4s']['nearby']['phase_distance'] = {'median': None, 'p95': None}
    incomplete = summarize(absent, spec)
    for key, values in incomplete['seams'].items():
        if key.startswith('4s/phase_distance/'):
            assert values['teacher'] is values['output_minus_teacher'] is None
            assert values['input'] and values['output']
        else:
            assert values == result['seams'][key]
    checks.append('undefined_phase')
    try:
        summarize(rows[:-1] + [rows[0]], spec)
    except AssertionError:
        checks.append('duplicate_rejected')
    else:
        raise AssertionError('Duplicate source accepted')

    files = json.loads(Path('qa_files.json').read_bytes())
    assert all(sha(Path(path)) == h for path, h in files.items())
    report = {'synthetic_only': True, 'tests': checks, 'files': files}
    with (OUT/'longqa.json').open('x') as f:
        json.dump(report, f, indent=2, allow_nan=False)


if __name__ == '__main__':
    with threadpool_limits(1):
        main()
