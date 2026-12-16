"""Reject incomplete input-column checks before recording the synthetic outcome."""
import math
from .audit import require
from . import screen13_dispatch as run
from .screen_offline import preserve


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='input_guard_parity' and data['protocol']==run.PROOF,'protocol')
    require(data['constructed_only'] and not data['performance_scored'] and data['proposed'] is None,
            'not a synthetic-only check')
    require(data['seed']==spec['seed']==42 and len(data['cases'])==3,'seed or cases')
    for case,n in zip(data['cases'],spec['sizes'],strict=True):
        require((case['panel'],case['sources'],case['clips'])==(spec['panel_digests']['blend26'],n,n*7),'panel')
        require(case['systems']==183 and case['routes']==139 and case['fields_checked']==2745 and
                case['ratios_checked']==105 and case['input_columns']==1 and case['immutable'] is True,
                'role and field coverage')
        require(case['sizes']==[0,9,10,14,7] and case['draws']==10000 and
                case['rejected']==spec['invalid_cases']==run.FAULTS,'boundary tests')
        x=case['worst']
        require(math.isfinite(x) and x>=0 and case['passed'] is (x<=spec['tolerance']),'error tolerance')
    require(data['passed'] is all(c['passed'] for c in data['cases']),'status')


if __name__=='__main__':
    preserve(run,verify_result)
