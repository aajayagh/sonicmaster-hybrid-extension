"""Check screen18 receipts independently without importing the DSP modules."""
import math

from . import screen18_dispatch as job
from .audit import require
from .screen_offline import preserve


def number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0


def verify_result(data, spec):
    require(data['stage'] == spec['stage'] == 'shared_phase' and data['protocol'] == job.PROOF, 'binding')
    require(data['constructed_only'] is True and data['performance_scored'] is False
            and data['proposed'] is None, 'scope')
    require([[c['kind'], c['n']] for c in data['cases']] == spec['plans'] == job.PLANS, 'plans')
    require(list(data['probes']) == spec['modes'] == job.MODES and
            all(type(value) is bool for value in data['probes'].values()), 'probe coverage')
    for c in data['cases']:
        label = c['kind']
        require(list(c['modes']) == job.MODES, 'interventions')
        require(number(c['chord']) and number(c['replay']), 'common errors')
        for mode, row in c['modes'].items():
            require(type(row['clip_count']) is int and 0 <= row['clip_count'] <= 2*c['n'], 'clipping')
            require(all(number(row[k]) for k in ('power', 'cross', 'ordering', 'objective', 'residual',
                    'pcm', 'exchange', 'change', 'after_inverse', 'after_export')), 'finite metrics')
            require(max(row['after_inverse'], row['after_export']) <= 1+spec['wave'], 'covariance range')
            ok = max(row['objective'], row['power'], row['ordering']) <= spec['pre']
            ok = ok and row['pcm'] <= spec['pcm'] and row['exchange'] <= spec['wave']
            if mode != 'independent':
                ok = ok and row['cross'] <= spec['pre']
            if mode == 'fixed':
                ok = ok and row['change'] <= spec['wave']
            if label in ('identity', 'silent'):
                require(number(row['identity']), 'missing identity')
                ok = ok and row['identity'] <= spec['wave']
            else:
                require(row['identity'] is None, 'stray identity')
            if label == 'overload':
                ok = ok and row['clip_count'] > 0
            if label == 'silent':
                ok = ok and row['after_export'] == row['change'] == 0.
            require(row['passed'] is ok, 'mode disposition')
        good = c['replay'] <= spec['wave'] and c['chord'] <= spec['pre']
        require(c['passed'] is (good and all(row['passed'] for row in c['modes'].values())), 'case disposition')
    passed = all(data['probes'].values()) and all(c['passed'] for c in data['cases'])
    require(data['passed'] is passed, 'screen disposition')
    return passed


if __name__ == '__main__':
    preserve(job, verify_result)
