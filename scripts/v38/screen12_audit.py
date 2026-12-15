"""Read metadata and numerical error bounds. Never execute a solver on the coordinator."""
from . import screen12_dispatch as job
from .audit import require
from .screen_offline import preserve


def verify_result(data, spec):
    require(data['stage'] == spec['stage'] and data['protocol'] == job.PROOF, 'binding')
    require(data['constructed_only'] and not data['performance_scored'] and data['proposed'] is None, 'scope')
    require([row['kind'] for row in data['cases']] == spec['plans'], 'fixture coverage')
    tol = spec['tolerance']
    for row in data['cases']:
        kind = row['kind']
        shape = (32, 1025) if kind == 'full_width' else (16, 73)
        require((row['frames'], row['bins']) == shape, 'panel dimensions')
        counts = row['counts']
        require(set(counts) == {'degenerate', 'out_of_range', 'solved'} and
                all(type(v) is int and v >= 0 for v in counts.values()) and
                sum(counts.values()) == shape[0] and 0 <= row['changed'] <= counts['solved'], 'coverage')
        if kind in ('silence', 'singleton', 'collapsed', 'uniform'):
            require(counts['degenerate'] == shape[0], 'degenerate shape')
        if kind in ('mixed', 'full_width'):
            require(row['changed'] > 0, 'trivial identity')
        if kind == 'unchanged':
            require(row['changed'] == 0, 'gain invariance')
        if kind == 'large_shift':
            require(data['out_of_range_exercised'] == (counts['out_of_range'] == shape[0]
                    and row['changed'] == 0), 'fallback')
        errors = row['errors']
        require(set(errors) == {'brent', 'energy', 'geometric', 'permuted', 'scale', 'stereo'}, 'checks')
        ok = (all(0 <= v <= tol for v in errors.values()) and 0 <= row['db'] <= 8 + tol
              and 0 <= row['cast'] <= spec['cast_tolerance'])
        require(row['ok'] is ok, 'technical result')
    passed = (data['rejected'] == spec['invalid'] and data['out_of_range_exercised']
              and all(v['ok'] for v in data['cases']))
    require(passed is data['passed'], 'conclusion')
    return passed


if __name__ == '__main__':
    preserve(job, verify_result)
