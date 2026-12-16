"""Emit unrounded matched gaps with explicit feasibility flags for all 126 rows."""
import argparse
import csv
import io

from . import round30 as run
from .audit import hold,require
from .audit30 import verify_result,PANELS
from .common import check,digest,read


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
    require(receipt['stage']==read(run.RUN.parent/'r25/receipt.json')['stage'] and
            receipt['stage']['manifest']==cfg['clean_manifest']==proof['meta'],'private anchor')
    for tag,group in {**cfg['history'],**cfg['studies_parent'],**binding['parent']}.items():
        for field,h in group.items():
            require(digest(run.RUN.parent/tag/(field+'.json'))==h,'parent changed')
    verify_result(result,cfg)
    return result


def export(result):
    stream=io.StringIO()
    writer=None
    for row in sorted(result['cases'],key=lambda c:(c['study'],c['arm'])):
        for panel,n in zip(PANELS,row['counts'],strict=True):
            v=row[panel]
            r=v['region']
            fields=dict(study=row['study'],candidate=row['arm'],panel=panel,controls=n,
                        point=v['point'],possible=r['possible'],guaranteed=r['guaranteed'],
                        lower=r['lower'],upper=r['upper'],positive=v['positive'],
                        undefined_omissions=v['omit'].count(None),
                        positive_omissions_fixed_width=len(v['omit_positive_fixed_width']),
                        lp_error=v['lp_error'],critical=result['calibration']['critical'],
                        loss_reason=result['reasons'].get(row['arm'],'') if panel=='common' else '')
            if writer is None:
                writer=csv.DictWriter(stream,fieldnames=list(fields),lineterminator='\n')
                writer.writeheader()
            writer.writerow(fields)
    return stream.getvalue().encode()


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
