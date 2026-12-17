"""Check the bounded shape experiment from the registered scalar record, without audio."""
import math


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def valid(x):
    return type(x) in (int,float) and math.isfinite(x) and x>=0


def counts(row,key,total):
    x=row[key]
    require(type(x) is int and 0<=x<=total,'count '+key)
    return x


def assess(data,cfg,proof):
    require(data['protocol']==proof and data['stage']==cfg['stage']=='shape_command'
            and data['constructed_only'] is True and data['performance_scored'] is False
            and data['proposed'] is None and cfg['split']=='constructed','scope')
    require(cfg['modes']==['diagonal','coupled'] and cfg['bands']==128 and cfg['limit']==4.
            and (cfg['seed'],cfg['tol'],cfg['pcm'])==(42,1.e-10,2.**-22),'settings')
    probes=data['probes']
    require(set(probes)=={'plateau','silent','unique','drift','brent'} and
            all(type(v) is bool for v in probes.values()),'probes')
    require([[c['kind'],c['n']] for c in data['cases']]==cfg['plans'] and len(cfg['plans'])==12,
            'roster')
    tests=list(probes.values())
    tol=cfg['tol']
    for c in data['cases']:
        n=c['n']
        frames=n//512+1
        require(c['frames']==frames and set(c['rows'])==set(cfg['modes']),'coverage')
        e=c['errors']
        require(set(e)=={'equivalent','brent','zero_sum','offset','idempotent','normal','pairs'}
                and all(valid(v) for v in e.values()) and all(valid(c[k]) for k in
                ('peak','before','delta_gain','delta_pcm','delta_shape')),'error record')
        sat=counts(c,'saturated',frames*128)
        moved=counts(c,'changed',2*n)
        require((moved==0)==(c['delta_pcm']==0.) and (c['peak']==4.)==(sat>0),'inconsistent count')
        tests.extend((max(e.values())<=tol,c['peak']<=4.))
        if c['kind']=='identity':
            tests.extend((c['before']==0.,c['peak']==0.))
        if c['kind'] in ('noise','wide'):
            tests.extend((sat>0,c['delta_gain']>tol,c['delta_pcm']>cfg['pcm'],moved>0,c['delta_shape']>tol))
        for row in c['rows'].values():
            require(set(row)=={'residual','peak','pcm','changed','over','target_error','execution_error'}
                    and all(valid(v) for v in row.values()),'mode record')
            counts(row,'changed',2*n)
            clipped=counts(row,'over',2*n)
            tests.extend((row['peak']<=4.+tol,row['residual']<=tol,row['pcm']<=cfg['pcm']))
            if c['kind'] in ('silent','antiphase','identity'):
                tests.extend((row['peak']<=tol,moved==0))
            if c['kind']=='overload':
                tests.append(clipped>0)
    return all(tests)


def verify_result(data,cfg,proof):
    passed=assess(data,cfg,proof)
    require(data['passed'] is passed,'technical decision')
    return passed
