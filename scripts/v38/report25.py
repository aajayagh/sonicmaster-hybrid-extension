"""Export the already computed R25 rows without evaluating policies or opening any signals."""
import argparse
import csv
import io
import math

from .audit import hold, require
from .audit25 import verify_result
from .common import check, digest, read
from .round25 import PROOF, RUN, ROUNDS


def export(data):
    stream=io.StringIO()
    writer=None
    for q in data['cases']:
        row=dict(study=q['study'],candidate=q['arm'],historical_controls=q['controls'],
                 engineering=q['engineering'],target_pq=q['base']['pq'])
        for mode in ('base','expanded'):
            item=q[mode]
            mixture=item['mixture'] or {}
            lo,hi=item['conditional_ci95'] or [None,None]
            row.update({mode+'_'+name:value for name,value in {
                'left':mixture.get('left'),'right':mixture.get('right'),'p_right':mixture.get('prob_right'),
                'gap':item['estimate'],'lo95':lo,'hi95':hi,'valid':item['valid_draws'],
                'lower':item['conservative_lower'],'supported':item['supported']}.items()})
        for key in ('cleared_before','cleared_after','joint_before','joint_after','common_draws',
                    'extra_support','extra_omissions','change','tightened','max_drift'):
            row[key]=q[key]
        row['change_lo95'],row['change_hi95']=q['change_ci95'] or [None,None]
        if writer is None:
            writer=csv.DictWriter(stream,fieldnames=list(row),lineterminator='\n')
            writer.writeheader()
        writer.writerow(row)
    return stream.getvalue().encode()


def check_source(data,cfg,receipt):
    require(receipt['proof']['payload']==digest(RUN/'result.json') and
            data['protocol']==receipt['proof']['protocol']==PROOF==digest(RUN/'protocol.json'),'result SHA')
    require(list(cfg['studies'])==list(ROUNDS),'ordering')
    require(receipt['stage']['manifest']==receipt['proof']['meta']==cfg['clean_manifest'] and
            not receipt['stage']['collaborators'] and receipt['stage']['private'],'stage')
    verify_result(data,cfg)
    for name in ROUNDS:
        folder=RUN.parent/name
        require(all(digest(folder/(k+'.json'))==h for k,h in cfg['parent'][name].items()),'old digest')
        frozen=read(folder/'result.json')
        for case in (v for v in data['cases'] if v['study']==name):
            previous=frozen['matched'][case['arm']]['simple']
            require(previous['pq']==case['base']['pq'],'target mismatch')
            for value,old in zip(case['base']['omit'],sorted(previous['leave_source_out'].items()),strict=True):
                require((value is None and old[1] is None) or
                        (value is not None and old[1] is not None and abs(value-old[1])<=cfg['tolerances']['matched']),
                        'old omission order')
    for anchor,items in data['contrasts'].items():
        for name,values in items.items():
            x=data['systems']['X'][name]
            other=data['systems'][anchor][name]
            require(math.isclose(values['estimate'],x-other,abs_tol=1e-12),'orientation')
        fad=items['fad_clap']
        if fad['method']=='paired delete-group jackknife t':
            require(fad['groups']==20 and fad['ci95'][0]<=fad['jackknife_estimate']<=fad['ci95'][1],
                    'wrong jackknife center')
        else:
            require(fad['method']=='paired source BCa','unexpected interval')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    check()
    data=read(RUN/'result.json')
    check_source(data,read(RUN/'protocol.json'),read(RUN/'receipt.json'))
    destination=RUN/'sensitivity.csv'
    raw=export(data)
    if args.check:
        require(destination.read_bytes()==raw,'sensitivity export differs')
    else:
        hold(destination,raw)
    print('Verified',len(data['cases']),'rows',digest(destination))
