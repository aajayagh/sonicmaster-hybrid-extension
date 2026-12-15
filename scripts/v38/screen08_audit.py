"""Review immutable receipts for synthetic checks."""
import math
from .audit import require
from . import screen08_dispatch as run
from .screen_offline import preserve

PROOF=run.PROOF


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='marginal_parity' and data['seed']==spec['seed']==42,'role')
    require(data['protocol']==PROOF and data['proposed'] is None and not data['performance_scored'],'scope')
    require(data['constructed_only'] and len(data['cases'])==2,'constructed cases')
    dims={v:spec['dimensions'][k] for k,v in spec['panel_digests'].items()}
    require([(v['panel'],v['sources']) for v in data['cases']]==
            [(key,n) for key in dims for n in spec['sizes']],'panel coverage')
    for case in data['cases']:
        n=case['sources']
        groups=20 if n%20==0 else n
        require([case[k] for k in ('systems','direct','routed')]==dims[case['panel']],'system roster')
        require((case['clips'],case['draws'],case['omissions'],case['groups'],case['weights'])==
                (7*n,10000,n,groups,10001+n+groups),'source resampling')
        require(case['rejected']==spec['invalid_cases'] and len(case['rejected'])==14,'malformed cases')
        x=case['worst_drift']
        require(math.isfinite(x) and x>=0 and case['passed'] is (x<=spec['tolerance']),'numerical parity')
    return check_matrix(data,spec)


def check_matrix(data,spec):
    cfg=spec['matrix']
    q=data['exact']
    require(math.isfinite(q['analytic_l1']) and q['analytic_l1']>=0 and 1<=q['iterations']<=cfg['steps']
            and 0<=q['residual']<=cfg['solver'],'analytical check')
    ok=all(x['passed'] for x in data['cases']) and q['near_disconnected_stopped'] is True
    ok=ok and q['analytic_l1']<=cfg['required']
    expected=[(name,size,arm) for name,size in cfg['shapes'].items() for arm in cfg['roles']]
    require([(t['fixture'],t['shape'],t['arm']) for t in data['scaling']]==expected,'matrix scope')
    for row in data['scaling']:
        f,t=row['frequency_l1'],row['frame_l1']
        need={'balance21':max(f,t),'band21':f,'frame21':t}[row['arm']]
        require(need==row['required_l1'] and all(math.isfinite(v) and v>=0 for v in
                (f,t,row['solver_l1'],row['stereo_cross'])),'axis record')
        ok=ok and (row['support'] is True and 1<=row['steps']<=cfg['steps'] and
                   row['solver_l1']<=cfg['solver'] and need<=cfg['required'] and
                   row['stereo_cross']<=cfg['stereo'])
    require(data['passed'] is bool(ok),'inconsistent result')
    return ok


if __name__=='__main__':
    preserve(run,verify_result)
