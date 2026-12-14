"""Check linked T10.3 receipts without rerunning the signal analysis or the bootstrap."""
from itertools import product
from math import isclose, isfinite
from re import fullmatch

from .build_longqa import PROTOCOL, verify
from .confirm_contract import validate_lock
from .roster import require
from .verify_diagnostics import check_interval
from .verify_followup import verify_long
from .verify_panel import load, sha


def window_counts(frames, period, rate):
    hop = period * rate
    joins = set(range(hop, frames - 1024 + 1, hop))
    if period == 4:
        joins.add(frames - hop)
    controls = sum(1024 <= j + offset <= frames - 1024
                   for j in joins for offset in (-rate // 4, rate // 4))
    return {'at_join': len(joins), 'nearby': controls}


def verify_windows(row, spec):
    require(fullmatch('[0-9a-f]{64}', row['sha256']) and 0 <= row['u_eff'] <= 1 and
            all(0 <= v <= 1 for v in row['u_chunks']), 'Invalid trace or output hash')
    for grid in spec['grids']:
        counts = window_counts(row['frames'], int(grid[:-1]), 44100)
        for signal in spec['signals']:
            table = row[signal + '_' + grid]
            require(table['n'] == counts['at_join'], 'Unexpected join count')
            for location, expected in counts.items():
                for metric in spec['metrics']:
                    values = table[location][metric]
                    n, missing = values['n'], values['undefined']
                    require(n >= 0 and missing >= 0 and n + missing == expected, 'Missing join or control window')
                    require(not missing or metric == 'phase_distance', 'Missing energy measurement')
                    median, p95 = values['median'], values['p95']
                    if n:
                        require(isfinite(median) and isfinite(p95) and -1e-10 <= median <= p95,
                                'Invalid window quantiles')
                        require(metric != 'phase_distance' or p95 <= 2 + 1e-10, 'Invalid phase distance')
                    else:
                        require(median is None and p95 is None, 'Undefined phase reported as measured')


def verify_summary(rows, spec, report):
    require(report['ids'] == [r['id'] for r in rows] and len(set(report['ids'])) == 10,
            'Mismatched long-track order')
    require((report['sources'], report['draws'], report['seed']) == (10, 10000, 42), 'Invalid source resampling')

    def observed(item):
        require(item is not None and item['valid_draws'] == 10000 and item['method'] == 'paired source BCa',
                'Missing paired interval or invalid draw count')
        check_interval(item)
        return item['estimate']

    measures = report['measures']
    require(set(measures) == {'rtf', 'v5_rtf', 'u_eff', 'u_p90_minus_p10'}, 'Missing full-track measure')
    require(observed(measures['rtf']) >= observed(measures['v5_rtf']) > 0, 'Invalid RTF')
    for field in ('u_eff', 'u_p90_minus_p10'):
        require(0 <= observed(measures[field]) <= 1, 'Invalid chunk summary')
    expected = list(product(spec['grids'], spec['metrics'], spec['summaries']))
    require(set(report['seams']) == {'/'.join(t) for t in expected}, 'Incomplete seam summaries')
    for grid, metric, summary in expected:
        values = report['seams'][f'{grid}/{metric}/{summary}']
        require(set(values) == {*spec['signals'], 'output_minus_teacher'}, 'Wrong long-track contrasts')
        for signal in spec['signals']:
            missing = any(r[signal + '_' + grid][location][metric][summary] is None
                          for r in rows for location in ('at_join', 'nearby'))
            if missing:
                require(values[signal] is None, 'Dropped a recording with undefined phase')
            else:
                observed(values[signal])
        delta = values['output_minus_teacher']
        if values['teacher'] is None or values['output'] is None:
            require(delta is None, 'Unexpected contrast with missing signal')
        else:
            require(isclose(observed(delta), values['output']['estimate'] - values['teacher']['estimate'],
                            rel_tol=0, abs_tol=1e-10), 'Incorrect paired contrast direction')


def verify_pair(root, paths):
    files = {p.name: p for p in paths}
    require(len(paths) == 2 and set(files) == {'result.json', 'paired.json'}, 'Incomplete long-track results')
    original = load(files['result.json'])
    pair = load(files['paired.json'])
    spec = load(root/PROTOCOL)
    pins = original['build']['pinned_inputs']
    require(original['candidate'] == validate_lock(root) and
            original['build']['candidate'] == sha(root/'candidate.json'), 'Wrong long-track candidate')
    require(pair['result'] == sha(files['result.json']) and
            pins['long_report'] == pair['protocol'] == sha(root/PROTOCOL), 'Long-track evidence mismatch')
    require(pins['long_qa'] == sha(root/'longqa.json') and pins['long_protocol'] == sha(root/'protocol_long.json'),
            'Long-track protocol changed')
    verify(root, load(root/'longqa.json'))
    verify_long(root, original)
    for row in original['rows']:
        verify_windows(row, spec)
    verify_summary(original['rows'], spec, pair)
