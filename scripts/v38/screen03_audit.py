"""Check the private evidence chain before exporting aggregate development-only metadata."""

from .audit import hold,require
from .screen03_dispatch import (ACK,D,OUT,OWNER,PROOF,REF,RUN,TICKET,audit,
                              check,digest,encode,protocol,read)


def main():
    check()
    rev, spec=protocol()
    pin=audit()
    remote=read(OUT/'remote.json')
    ticket=read(TICKET)
    ack=read(ACK)
    proof=read(OUT/'proof.json')
    data=read(OUT/'result.json')
    require(ticket['owner']==OWNER and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'identity')
    require(all(ack[k]==v for k,v in ticket.items()),'acknowledgement')
    require(ticket['gpu'] is False and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2,'capacity')
    require((D/'LEASE.md').read_text().count(REF+' · CPU')==1,'intent')
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==data['protocol']==PROOF and proof['revision']==rev,'registration')
    require(proof['payload']==digest(OUT/'result.json') and proof['build']==pin['build'],'result hash')
    require(proof['meta']==spec['cue_sha256'] and 0<proof['elapsed']<3600,'boundaries')
    require(proof['role']==data['stage']=='routing_parity' and data['seed']==spec['seed']==42,'role')
    require(not data['performance_scored'] and not data['historical_raw_activation_replay']
            and data['proposed'] is None,'scope violation')
    require((data['archived_local_rules'],data['constructed_rules'],data['sources'],data['clips'])
            ==(133,139,80,560),'roster')
    require([v['size'] for v in data['cases']]==spec['sizes'],'size roster')
    require(set(data['invalid'])=={'empty','utility','structure','nonfinite','shape','activations','keys'},
            'negative cases')
    clear=(data['archived_mismatches']==data['constructed_mismatches']==0 and
           all(item['pointwise']==item['ranked']==0 for item in data['cases'])
           and data['tie'] and all(data['invalid'].values()))
    require(data['passed'] is clear,'wrong conclusion')
    receipt=dict(protocol_commit=rev,prior_error=digest(RUN/'failure.json'),proof=proof,remote=remote,acknowledged=ack['acknowledged'],
                 lease=ticket['time'],metadata=pin['metadata'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    print('Audited technical parity',clear,proof['payload'])


if __name__=='__main__':
    main()
