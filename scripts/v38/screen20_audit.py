"""Check recorded flags and evidence without importing any signal processing library."""
import math

from .audit import require
from . import screen20_dispatch as job


def finite(value):
    return type(value) in (int,float) and math.isfinite(value) and value>=0


def verify_result(data,spec):
    require(data['protocol']==job.PROOF and data['stage']==spec['stage']=='lapped_stereo','protocol')
    require(data['constructed_only'] is True and data['performance_scored'] is False
            and data['proposed'] is None,'scope')
    probes=data['probes']
    require(set(probes)=={'polar','silent','unavailable','mono','deficient'} and
            all(type(v) is bool for v in probes.values()),'probes')
    require([[v['kind'],v['n']] for v in data['cases']]==job.PLANS==spec['plans'],'fixtures')
    for case in data['cases']:
        tag,n=case['kind'],case['n']
        require(finite(case['replay']) and list(case['rows'])==spec['modes']==job.MODES,'coverage')
        ok=case['replay']<=spec['pre']
        for key,v in case['rows'].items():
            require(all(type(v[k]) is int and 0<=v[k]<=n//spec['block'] for k in
                        ('blocks','rank_one','fallback')) and v['blocks']==n//spec['block'],'blocks')
            require(type(v['clipped']) is int and 0<=v['clipped']<=2*n,'clip count')
            require(all(finite(v[k]) for k in ('block_energy','block_gram','global_gram','objective',
                    'exchange','movement','after_export','pcm')),'invalid measurement')
            tests=[v['block_energy']<=spec['pre'],v['objective']<=spec['pre'],
                   v['exchange']<=spec['wave'],v['pcm']<=spec['pcm']]
            if key!='energy':
                tests.extend([v['global_gram']<=spec['pre'],v['block_gram']<=spec['pre']])
            if tag in ('silent','identity'):
                require(finite(v['identity']),'identity')
                tests.append(v['identity']<=spec['wave'])
            else:
                require(v['identity'] is None,'wrong identity')
            if tag in ('noise','wide'):
                tests.append(v['movement']>spec['wave'] and not v['fallback'])
            if tag=='silent':
                tests.append(v['movement']==0==v['after_export'])
            if tag=='overload':
                tests.append(v['clipped']>0)
            require(v['passed'] is all(tests),'mode decision')
            ok=ok and v['passed']
        require(case['passed'] is ok,'case decision')
    complete=all(probes.values()) and all(v['passed'] for v in data['cases'])
    require(data['passed'] is complete,'technical decision')
    return complete
