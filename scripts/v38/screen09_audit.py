"""Review immutable receipts for synthetic checks."""
import math
from .audit import require
from . import screen09_dispatch as run
from .screen_offline import preserve

PROOF=run.PROOF


def verify_result(data,spec):
    require(data['protocol']==PROOF and data['stage']==spec['stage']=='sparse_guard_parity','protocol')
    require(data['constructed_only'] and data['proposed'] is None and not data['performance_scored'],'scope')
    require(data['seed']==spec['seed']==42,'seed')
    expected=[(spec['panel_digests'][k],n,spec['dimensions'][k][0])
              for k in spec['panel_digests'] for n in spec['sizes']]
    require(len(expected)==6 and [(v['panel'],v['sources'],v['systems']) for v in data['cases']]==expected,
            'case roster')
    for case in data['cases']:
        require(case['clips']==case['sources']*7 and case['routes']==139 and case['draws']==10000,'cohort')
        require(case['fields_checked']==case['systems']*15 and case['ratios_checked']==30,'domains')
        require(case['sizes']==[0,9,10,14,7] and case['rejected']==spec['invalid_cases'],'faults')
        x=case['worst']
        require(math.isfinite(x) and x>=0 and case['passed'] is (x<=spec['tolerance']),'numerical parity')
    require(data['passed'] is all(x['passed'] for x in data['cases']),'status')
    return data['passed']


if __name__=='__main__':
    preserve(run,verify_result)
