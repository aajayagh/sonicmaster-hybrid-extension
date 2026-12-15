"""Verify the locked panel routing check and preserve aggregate evidence only."""

import math

from .audit import hold,require
from .screen07_dispatch import (ACK,D,OUT,OWNER,PROOF,REF,RUN,TICKET,audit,
                               check,digest,encode,protocol,read)


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='panel_parity' and data['seed']==spec['seed']==42,'role')
    require(data['protocol']==PROOF and data['proposed'] is None and not data['performance_scored'],'scope')
    require(data['constructed_only'] and len(data['cases'])==8,'constructed cases')
    dims={v:spec['dimensions'][k] for k,v in spec['panel_digests'].items()}
    require([(v['panel'],v['sources']) for v in data['cases']]==
            [(key,n) for key in dims for n in spec['sizes']],'panel coverage')
    for case in data['cases']:
        n=case['sources']
        groups=20 if n%20==0 else n
        require([case[k] for k in ('systems','direct','routed')]==dims[case['panel']],'system roster')
        require((case['clips'],case['draws'],case['omissions'],case['groups'],case['weights'])==
                (7*n,10000,n,groups,10001+n+groups),'source resampling')
        require(case['rejected']==spec['invalid_cases'] and len(case['rejected'])==14,'malformed cases')
        x=case['worst_drift']
        require(math.isfinite(x) and x>=0 and case['passed'] is (x<=spec['tolerance']),'numerical parity')
    require(data['passed'] is all(x['passed'] for x in data['cases']),'inconsistent result')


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
    receipt=dict(prior_error=spec['repair']['failure'],protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
        lease=ticket['time'],metadata=pin['metadata'],gpu_seconds=0,gpu_free=ticket['quota']['available_hours'],
        cpu_worker_wall_seconds=proof['elapsed'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    print('Audited panel routing',data['passed'],len(data['cases']),proof['payload'])


if __name__=='__main__':
    main()
