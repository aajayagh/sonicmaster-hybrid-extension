"""Verify the scope and recorded bounds without executing signal processing locally."""
import math

from . import screen15_dispatch as job
from .audit import require
from .screen_offline import preserve


def verify_result(data, spec):
    require(data['stage']==spec['stage']=='covariance_parity' and data['protocol']==job.PROOF,'binding')
    require(data['constructed_only'] is True and data['performance_scored'] is False
            and data['proposed'] is None,'scope')
    require([[r['kind'],r['count']] for r in data['cases']]==spec['plans'],'fixture manifest')
    tol=spec['tolerance']
    for row in data['cases']:
        kind=row['kind']
        names={'energy','covariance','qr','exchange','gain','permuted','repeat','silent'}
        if kind in ('mono','antiphase','one_channel','quadrature','nearly_mono',
                    'unchanged','constant','singleton','silence','saturating'):
            names.add('expected')
        err=row['errors']
        require(set(err)==names and all(math.isfinite(v) and v>=0 for v in err.values()),'error audit')
        require(all(math.isfinite(row[k]) and row[k]>=0 for k in
                    ('cast','spread','correction','db','retained')),'finite')
        require(type(row['rank']) is int and 0<=row['rank']<=3,'rank')
        ok=(max(err.values())<=tol and row['cast']<=spec['cast_tolerance']
            and row['db']<=4+tol and row['retained']<=1)
        if kind in ('diffuse','wide','saturating'):
            ok=ok and row['spread']>1e-4 and row['correction']>1e-6
        if kind=='saturating':
            require(abs(abs(row['retained']-.75)-err['expected'])<=1e-14,'contraction')
        require(row['ok'] is ok,'declared disposition')
    passed=all(r['ok'] for r in data['cases']) and data['rejected']==spec['invalid']
    require(data['passed'] is passed,'pass')
    return passed


if __name__=='__main__':
    preserve(job,verify_result)
