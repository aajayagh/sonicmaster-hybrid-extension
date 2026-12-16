"""Verify the synthetic sign-routing and sparse error checks."""
import math
from .audit import require
from . import screen14_dispatch as run
from .screen_offline import preserve


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='two_endpoint_parity' and data['protocol']==run.PROOF,'protocol')
    require(data['constructed_only'] is True and data['performance_scored'] is False and data['proposed'] is None,
            'synthetic scope')
    require(data['seed']==spec['seed']==42 and len(data['cases'])==3,'seed or batch count')
    for case,n in zip(data['cases'],spec['sizes'],strict=True):
        require((case['panel'],case['sources'],case['clips'])==(spec['panel_digests']['rise28'],n,n*7),'identity')
        require((case['systems'],case['routes'],case['direct'],case['fields'],case['ratios'])==
                (182,141,41,2730,30) and case['immutable'] is True,'coverage')
        require(case['sparse']==[0,9,10,14] and case['draws']==10000 and
                case['rejected']==spec['invalid_cases']==run.FAULTS,'stress checks')
        err=case['worst']
        require(math.isfinite(err) and err>=0 and case['passed'] is (err<=spec['tolerance']),'tolerance')
    require(data['passed'] is all(c['passed'] for c in data['cases']),'technical disposition')


if __name__=='__main__':
    preserve(run,verify_result)
