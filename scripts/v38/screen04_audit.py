"""Verify the locked activation parity check and preserve aggregate evidence only."""
import math
import re

from .audit import hold,require
from .screen04_dispatch import (ACK,D,OUT,OWNER,PROOF,REF,RUN,TICKET,audit,
                               check,digest,encode,protocol,read)


def verify_result(data,spec):
    require(data['stage']=='activation_parity' and data['seed']==spec['seed']==42,'role')
    require(data['protocol']==PROOF and data['proposed'] is None and not data['performance_scored'],'scope')
    require(data['channels']==30 and 0<=data['clips']<=560 and 0<=data['checks']<=8,'shape')
    require(data['complete']==(data['clips']==560),'incomplete roster')
    if not data['complete']:
        require(data['sources'] is None and not data['passed'] and data['diagnostics'] is None
                and data['rules']==0,'budget hold')
        return
    require((data['sources'],data['rules'],data['checks'])==(80,139,8),'cohort')
    out=data['diagnostics']
    require(set(out)=={'max_abs','mismatches','activation_sha256'},'unexpected output')
    require(re.fullmatch('[0-9a-f]{64}',out['activation_sha256']),'feature digest')
    require(out['max_abs'].keys()==spec['tolerance'].keys(),'tolerance roster')
    require(all(math.isfinite(v) and v>=0 for v in out['max_abs'].values()),'drift')
    require(all(k in spec['routes'] and isinstance(v,int) and 0<v<=560 for k,v in out['mismatches'].items()),
            'mismatch roster')
    expected=not out['mismatches'] and all(x<=spec['tolerance'][k] for k,x in out['max_abs'].items())
    require(data['passed']==expected,'pass rule')


def main():
    check()
    rev,spec=protocol()
    pin=audit()
    remote=read(OUT/'remote.json')
    ticket,ack=read(TICKET),read(ACK)
    proof,data=read(OUT/'proof.json'),read(OUT/'result.json')
    require(ticket['owner']==OWNER and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'identity')
    require(all(ack[k]==v for k,v in ticket.items()) and ticket['time']<=ack['acknowledged'],'acknowledgement')
    require(ticket['gpu'] and 0<=ticket['cpu_active']<=5 and ticket['gpu_active']==0,'capacity')
    require(ticket['quota']['available_hours']>=spec['compute']['minimum_quota'],'quota')
    require((D/'LEASE.md').read_text().count(REF+' · GPU')==1,'lease')
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=True,internet=False),'remote')
    require(proof['protocol']==PROOF and proof['revision']==rev and proof['gpu'],'registration')
    require(proof['payload']==digest(OUT/'result.json') and proof['build']==pin['build'],'payload')
    require(proof['meta']==spec['clean_manifest'] and 0<proof['elapsed']<=3600*spec['compute']['gpu_hours_max'],
            'budget or input')
    require(proof['role']==data['stage'] and proof['torch']==spec['torch'] and proof['numpy']==spec['numpy'],
            'environment')
    verify_result(data,spec)
    receipt=dict(protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
        lease=ticket['time'],metadata=pin['metadata'],gpu_seconds=proof['elapsed'],gpu_free=ticket['quota']['available_hours'],
        cpu_worker_wall_seconds=0,prior=spec['screen03_result'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    print('Audited activation parity',data['passed'],data['complete'],proof['payload'])


if __name__=='__main__':
    main()
