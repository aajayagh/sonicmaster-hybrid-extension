"""Reconcile the numerical test receipts using scalar checks and no audio processing."""
import math


def require(value,reason):
    if not value:
        raise ValueError(reason)


def finite(x):
    return type(x) in (int,float) and math.isfinite(x) and x>=0


def verify_result(data,spec,proof):
    require(data['protocol']==proof and data['stage']==spec['stage']=='mel_response'
            and data['constructed_only'] is True and data['performance_scored'] is False
            and data['proposed'] is None and spec['split']=='constructed','protocol or scope')
    require(spec['modes']==['diagonal','coupled'] and spec['limit']==4 and spec['bands']==128
            and (spec['tol'],spec['wave'],spec['pcm'],spec['low'])==(1.e-10,1.e-5,2.**-22,1.e-5),
            'settings')
    probes=data['probes']
    require(set(probes)=={'geometry','endpoints','isolated','quiet','floor'}
            and all(type(v) is bool for v in probes.values()),'probe coverage')
    require([[c['kind'],c['n']] for c in data['cases']]==spec['plans'] and len(spec['plans'])==12,
            'synthetic roster')
    tol=spec['tol']
    for case in data['cases']:
        n,tag=case['n'],case['kind']
        require(set(case['rows'])==set(spec['modes']) and case['frames']==n//512+1
                and all(finite(case[k]) for k in ('excess','no_op','improvement')), 'frame coverage')
        ok=max(case['excess'],case['no_op'])<=tol
        if tag in ('noise','wide'):
            ok=ok and case['improvement']>tol
        for v in case['rows'].values():
            require(set(v)=={'peak','bound','residual','dense','exchange','pcm','movement','clipped',
                             'low_peak','low_bound','low_residual','passed'}
                    and all(finite(x) for k,x in v.items() if k!='passed')
                    and type(v['clipped']) is int and v['clipped']<=n*2,'measurement')
            tests=[max(v['residual'],v['dense'],v['low_residual'])<=tol,v['peak']<=v['bound']+tol,
                   v['bound']<=spec['limit']+tol,v['low_peak']<=v['low_bound']+tol,
                   v['low_bound']<=spec['low'],v['exchange']<=spec['wave'],v['pcm']<=spec['pcm']]
            if tag in ('silent','identity','antiphase'):
                tests.extend([v['peak']<=tol,v['movement']<=spec['wave']])
            if tag in ('noise','wide'):
                tests.append(v['movement']>spec['wave'])
            if tag=='overload':
                tests.append(v['clipped']>0)
            require(v['passed'] is all(tests),'mode decision')
            ok=ok and v['passed']
        require(case['passed'] is ok,'case decision')
    complete=all(probes.values()) and all(c['passed'] for c in data['cases'])
    require(data['passed'] is complete,'overall decision')
    return complete

def verify_preflight(spec,draft,initial_hash):
    target='scripts/v38/mel_step.py'
    note='Check the Gram row sum before adding the diagonal reference. No change to fixtures, objectives or thresholds.'
    require(spec.get('preflight')==dict(original=initial_hash,changed_file=target,change=note)
            and spec['registered_vn']>draft['registered_vn']
            and spec['payload'][target]!=draft['payload'][target],'screen definition provenance')
    expected=dict(draft,registered_vn=spec['registered_vn'],preflight=spec['preflight'],
                  payload={**draft['payload'],target:spec['payload'][target]})
    require(spec==expected,'screen definition drift')
