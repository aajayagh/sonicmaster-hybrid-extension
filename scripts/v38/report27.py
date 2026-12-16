"""Validate the fixed R27 scope and export all projected sensitivities, without fitting or scoring."""
import argparse
import csv
import io
import math
from .audit import hold,require
from .audit27 import verify_result
from .round27 import RUN,PROOF
from .common import ROOT,git,digest,read,check


def checked():
    check()
    cfg,data,receipt=(read(RUN/(k+'.json')) for k in ('protocol','result','receipt'))
    require(receipt['proof']['payload']==digest(RUN/'result.json') and
            data['protocol']==receipt['proof']['protocol']==PROOF==digest(RUN/'protocol.json'),'R27 binding')
    reg=receipt['protocol_commit']
    require(receipt['proof']['revision']==reg and
            reg==git('log','-1','--format=%H','--',str((RUN/'protocol.json').relative_to(ROOT))),'registration')
    prior=RUN.parent/'r25'
    for k,h in cfg['parent']['r25'].items():
        require(digest(prior/(k+'.json'))==h,'R25 parent')
    require(receipt['stage']==read(prior/'receipt.json')['stage'] and
            receipt['stage']['manifest']==cfg['clean_manifest']==receipt['proof']['meta'],'data')
    verify_result(data,cfg)
    entries={(v['study'],v['arm']):v for v in read(prior/'result.json')['cases']}
    require(sorted(v['arm'] for v in entries.values() if v['cleared_after'])==cfg['original_positive'],'reference')
    for study,files in cfg['studies_parent'].items():
        for k,h in files.items():
            require(digest(RUN.parent/study/(k+'.json'))==h,'historical panel')
        historical=read(RUN.parent/study/'result.json')
        for name in cfg['studies'][study]['candidates']:
            row=entries[study,name]
            match=historical['matched'][name]['simple']
            require(math.isclose(match['pq'],row['base']['pq'],abs_tol=1e-12),'target')
            require(row['joint_after'] is False,'no counterfactual promotion')
    return data,entries


def export(data,entries):
    stream=io.StringIO()
    writer=None
    for c in data['cases']:
        old=entries[c['study'],c['arm']]
        row=dict(study=c['study'],candidate=c['arm'],expanded_controls=c['controls'],
                 engineering=old['engineering'],previous_positive=old['cleared_after'])
        for key in ('base','expanded'):
            q=c[key]
            v=q['region']
            row.update({key+'_'+name:value for name,value in dict(point=q['point'],
                screening_lower=old[key]['conservative_lower'],possible=v['possible'],guaranteed=v['guaranteed'],
                projected_lower=v['lower'],projected_upper=v['upper'],positive=q['positive'],
                positive_omissions_fixed_width=len(q['omit_positive_fixed_width']),lp_error=q['lp_error']).items()})
        if writer is None:
            writer=csv.DictWriter(stream,fieldnames=list(row),lineterminator='\n')
            writer.writeheader()
        writer.writerow(row)
    return stream.getvalue().encode()


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    data,entries=checked()
    raw=export(data,entries)
    dest=RUN/'projection.csv'
    if args.check:
        require(dest.read_bytes()==raw,'CSV mismatch')
    else:
        hold(dest,raw)
    print('Verified',len(data['cases']),'rows',digest(dest))
