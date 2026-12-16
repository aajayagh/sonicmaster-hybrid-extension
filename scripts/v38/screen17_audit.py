"""Verify coverage of both constructed panels without importing model code."""
from . import screen17_dispatch as run
from .audit import require
from .screen_offline import preserve


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='cohort_routing' and data['protocol']==run.PROOF,'identity')
    require(data['constructed_only'] is True and data['performance_scored'] is False and
            data['proposed'] is None and data['seed']==spec['seed']==42,'scope')
    expect=[(tag,n) for tag in ('r23','r29') for n in (12,80,114)]
    require([(v['run'],v['sources']) for v in data['cases']]==expect,'coverage')
    for row in data['cases']:
        tag=row['run']
        size=row['sources']*7
        counts=(50,139,189) if tag=='r23' else (52,141,193)
        require((row['direct'],row['routes'],row['policies'])==counts,'comparison count')
        require(row['plan']==spec['panels'][tag] and row['clips']==size and
                row['checked']==2*size*counts[2],'keyed coverage')
        require(row['split_disagreements']=={'R1_matched_k0':size,'R1_matched_k5':size},'rank trap')
        require(row['rejected']==spec['invalid_cases']==run.FAULTS and row['passed'] is True,'rejects')
    require(data['passed'] is True,'incomplete check')


if __name__=='__main__':
    preserve(run,verify_result)
