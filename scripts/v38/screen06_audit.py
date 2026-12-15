"""Verify the locked spectral control check and preserve aggregate evidence only."""

import math
import re

from .audit import hold,require
from .screen06_dispatch import (ACK,D,OUT,OWNER,PROOF,REF,RUN,TICKET,audit,
                               check,digest,encode,protocol,read)


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='spectral_parity' and data['seed']==spec['seed']==42,'role')
    require(data['protocol']==PROOF and data['proposed'] is None and not data['performance_scored'],'scope')
    require((data['recordings'],data['clips'],data['local_rules'],data['mel_transforms'])==
            (80,560,133,3),'coverage')
    require(data['versions']==spec['versions'] and re.fullmatch('[0-9a-f]{64}',data['matrix_sha256']),'bindings')
    delta=data['max_abs']
    require(len(delta)==len(spec['columns'])==6 and all(math.isfinite(x) and x>=0 for x in delta),
            'column drift')
    mismatch=data['mismatches']
    require(all(isinstance(n,int) and 0<n<=560 for n in mismatch.values()),'disagreements')
    ok=not mismatch and all(a<=b for a,b in zip(delta,spec['tolerance'],strict=True))
    require(data['passed'] is ok,'incorrect parity outcome')


def main():
    check()
    rev,spec=protocol()
    pin=audit()
    remote=read(OUT/'remote.json')
    ticket,ack=read(TICKET),read(ACK)
    proof,data=read(OUT/'proof.json'),read(OUT/'result.json')
    require(ticket['owner']==OWNER and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'identity')
    require(all(ack[k]==v for k,v in ticket.items()) and ticket['time']<=ack['acknowledged'],'acknowledgement')
    require(not ticket['gpu'] and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2,'capacity')
    require((D/'LEASE.md').read_text().count(REF+' · CPU')==1,'lease')
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==PROOF and proof['revision']==rev and not proof['gpu'],'registration')
    require(proof['payload']==digest(OUT/'result.json') and proof['build']==pin['build'],'payload')
    require(proof['meta']==spec['clean_manifest'] and 0<proof['elapsed']<=3600*spec['compute']['cpu_hours_max'],
            'budget or input')
    require(proof['role']==data['stage'],'role')
    verify_result(data,spec)
    receipt=dict(protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
        lease=ticket['time'],metadata=pin['metadata'],gpu_seconds=0,gpu_free=ticket['quota']['available_hours'],
        cpu_worker_wall_seconds=proof['elapsed'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    print('Audited spectral control',data['passed'],data['local_rules'],proof['payload'])


if __name__=='__main__':
    main()
