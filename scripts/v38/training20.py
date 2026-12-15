"""Validate and export the R20 training record without publishing any model parameters."""
import json
import math

from .audit import hold, require
from .audit20 import permissions
from .round20 import (CROPS, D, FITS, GPU_LIMIT, LOCAL, PROOF, RUN, TRAINERS,
                      audit, check_fit, collected, digest, job, predictors, protocol,
                      read, receipt)


def inspect(rev,spec):
    networks=predictors()
    train=spec['train']
    logs=[json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    lease=(D/'LEASE.md').read_text().splitlines()
    cards=[]
    for key in FITS:
        plan=job(key)
        proof=check_fit(key)
        pin=audit(key)
        remote=read(collected(key)/'remote.json')
        charge=read(receipt(key))
        ack=read(LOCAL/'submitted'/plan['slug'])
        require(remote==dict(ref=plan['ref'],version=1,sha256=pin['sha'],private=True,gpu=True,
                            internet=False),'training metadata')
        require(pin['source']['revision']==rev==proof['revision'] and proof['protocol']==PROOF,'revision')
        require(pin['job']==plan and plan['owner']==train['owners'][key] and plan['owner'] in TRAINERS,
                'training owner')
        require(plan['datasets']==[CROPS] and not plan['kernels'],'training resources')
        files=pin['source']['files']
        require(set(files)=={'scripts/extension/v4_models.py','scripts/v38/method20.py','scripts/v38/method16.py',
                             'scripts/v38/train20.py','spec20.json','split.json'},'file scope')
        require(files['split.json']==train['ids_sha256'] and files['spec20.json']==PROOF,'split or protocol')
        require(files['scripts/extension/v4_models.py']==spec['inputs']['v4_models'],'operator drift')
        require(all(files['scripts/v38/'+k]==spec['inputs']['modules'][k]
                    for k in ('method20.py','train20.py','method16.py')),'source drift')
        require(charge['owner']==plan['owner'] and charge['ref']==remote['ref'] and
                charge['job_sha']==pin['sha'] and charge['gpu'],'job receipt')
        require(0<=charge['gpu_active']<2 and 0<=charge['cpu_active']<=5 and
                charge['quota']['available_hours']>=4*(charge['gpu_active']+1),'capacity')
        require(all(ack[k]==v for k,v in charge.items()) and charge['time']<=ack['acknowledged'],'ack')
        lines=[s for s in lease if plan['ref']+' · GPU' in s]
        require(len(lines)==1 and charge['time'] in lines[0] and pin['sha'] in lines[0],'lease')
        require(all(math.isfinite(v) and v>=0 for v in proof['history']),'invalid training trace')
        require(proof['payload']==networks[key],'private model')
        cards.append(dict(remote=remote,rejected=None,time=charge['time'],ack=ack['acknowledged'],
                          metadata=pin['meta'],source=pin['source'],proof=proof))
    closure={}
    for owner in TRAINERS:
        events=permissions(logs,'crops',owner,CROPS,train['crop_manifest_sha256'],cards)
        closure[owner]=dict(opened=events[1]['time'],closed=events[-1]['time'],http=events[-1]['http'],
                            can_read=events[-1]['can_read'])
    require(len({i['proof']['permutation_sha'] for i in cards})==1,'training order')
    elapsed=sum(c['proof']['elapsed'] for c in cards)
    require(0<elapsed<GPU_LIMIT,'training budget')
    return dict(run_id='r20',stage='training_only',protocol_commit=rev,protocol=PROOF,
                sources=train['train_sources'],clips=train['clips'],split_sha256=train['split_sha256'],
                crop_manifest=train['crop_manifest_sha256'],jobs=cards,networks=networks,closure=closure,
                gpu_seconds=elapsed,cost_definition='Sum of three worker timers. Excludes queue and setup.',
                interpretation='Training loss only. No validation score or selection.')


def main():
    rev,spec=protocol(True)
    info=inspect(rev,spec)
    hold(RUN/'training.json',(json.dumps(info,indent=2,allow_nan=False)+'\n').encode())
    print('Verified training',len(info['jobs']),info['gpu_seconds'],digest(RUN/'training.json'))


if __name__=='__main__':
    main()
