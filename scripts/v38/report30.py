"""Emit unrounded matched gaps with explicit feasibility flags for all 126 rows."""
import argparse

from . import round30 as run
from .audit import hold,require
from .audit30 import verify_result
from .common_tables import export
from .common import D,check,digest,read
from .run_index import BASE,record,reduction_refs


def verify_anchor(cfg, receipt, lease):
    """The R30 binding pins R29, including the exact verified R25 copy it mounted."""
    parent, _, signature = record(BASE+'/r29/receipts.json')
    require(signature==read(run.BIND)['parent']['r29']['receipts'], 'R29 copy source')
    require(receipt['stage']==parent['prior_stage'], 'R25 copy identity')
    require(reduction_refs('r30',cfg,receipt,run.PROOF,lease)==[receipt['remote']['ref']],
            'R30 transport')
    require(receipt['stage']['manifest']==cfg['clean_manifest']==cfg['payload']['plans.json']
            ==receipt['proof']['meta'], 'private anchor')


def checked():
    check()
    cfg,result,receipt=[read(run.RUN/(k+'.json')) for k in ('protocol','result','receipt')]
    binding=read(run.BIND)
    proof=receipt['proof']
    require(digest(run.RUN/'protocol.json')==proof['protocol']==result['protocol']==run.PROOF,'design')
    require(run.revision(run.RUN/'protocol.json')==receipt['protocol_commit']==proof['revision']
            ==binding['design_revision'],'design revision')
    require(receipt['bindings_commit']==run.revision(run.BIND) and proof['plan']==digest(run.BIND)
            and proof['extra']==binding['extra'] and proof['payload']==digest(run.RUN/'result.json'),'result')
    verify_anchor(cfg,receipt,(D/'LEASE.md').read_text().splitlines())
    for tag,group in {**cfg['history'],**cfg['studies_parent'],**binding['parent']}.items():
        for field,h in group.items():
            require(digest(run.RUN.parent/tag/(field+'.json'))==h,'parent changed')
    verify_result(result,cfg)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    opt=parser.parse_args()
    result=checked()
    csv_data=export(result)
    require(len(csv_data.splitlines())==127,'expected 42 candidates times three panels')
    path=run.RUN/'projection.csv'
    if opt.check:
        require(path.read_bytes()==csv_data,'CSV mismatch')
    else:
        hold(path,csv_data)
    print('Verified all 126 panel entries',digest(path))
