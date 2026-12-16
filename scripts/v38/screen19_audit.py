"""Verify R31 synthetic transport receipts without importing any numerical worker."""
from . import screen19_dispatch as job
from .audit import require
from .screen_offline import preserve


def verify_result(data, spec):
    require(data['stage']==spec['stage']=='output_binding' and data['protocol']==job.PROOF,'binding')
    require(data['constructed_only'] is True and data['performance_scored'] is False and
            data['proposed'] is None and data['seed']==spec['seed']==42,'scope')
    require([[c['sources'],c['fields']] for c in data['cases']]==spec['fixtures']==job.FIXTURES,'coverage')
    for c in data['cases']:
        count = c['sources']*7
        require((c['policies'],c['direct'],c['routes'])==(202,61,141),'roster')
        require(c['clips']==count and c['checked']==count*202*c['fields'] and
                c['low']==count-count//3,'row coverage')
        require(c['rejected']==spec['invalid_cases']==job.FAULTS and c['passed'] is True,'negative checks')
    require(data['passed'] is True,'not complete')


if __name__=='__main__':
    preserve(job,verify_result)
