"""Review immutable receipts for aggregate checks."""
import math
from .audit import require
from . import screen10_dispatch as run
from .screen_offline import preserve

PROOF=run.PROOF


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='aggregate_audit' and data['protocol']==PROOF,'protocol')
    require(not data['performance_scored'] and data['proposed'] is None and data['constructed'],'scope')
    require(data['panels'].keys()==spec['panels'].keys(),'panel coverage')
    for name,row in data['panels'].items():
        require(row['points']==spec['panels'][name]['points'] and
                row['candidates']==spec['panels'][name]['candidates'],'study size')
        require(0<=row['worst']<=float(spec['tolerance']) and math.isfinite(row['worst']),'point discrepancy')
        require(0<=row['matched']<=row['supported']<=row['candidates'] and
                0<=row['absolute']<=row['candidates'],'point counts')
    for field in ('points','absolute','matched','supported','candidates','joint'):
        cells=[len(v[field]) if field=='joint' else v[field] for v in data['panels'].values()]
        require(sum(cells)==data['counts'][field],'aggregate count')
    ok=all(data['counts'][k]==v for k,v in spec['reported'].items()) and data['rejected']==spec['invalid_cases']
    require(data['passed'] is ok,'reported status')
    return ok


if __name__=='__main__':
    preserve(run,verify_result)
