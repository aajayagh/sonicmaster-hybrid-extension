"""Check the private evidence chain before exporting aggregate development-only metadata."""
import csv
import io
import math

from .audit import hold,require
from .screen02_dispatch import (ACK,D,OUT,PRIMARY,PROOF,REF,RUN,TICKET,audit,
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
    require(ticket['owner']==PRIMARY and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'identity')
    require(all(ack[k]==v for k,v in ticket.items()),'acknowledgement')
    require(ticket['gpu'] is False and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2,'capacity')
    require((D/'LEASE.md').read_text().count(REF+' · CPU')==1,'intent')
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==data['protocol']==PROOF and proof['revision']==rev,'registration')
    require(proof['payload']==digest(OUT/'result.json') and proof['build']==pin['build'],'result hash')
    require(proof['meta']==spec['clean_manifest'] and 0<proof['elapsed']<4*3600,'boundaries')
    require((data['reference_count'],data['query_count'],data['draws'],data['seed'])==(500,120,10000,42),'scope')
    table=io.StringIO()
    writer=csv.writer(table,lineterminator='\n')
    writer.writerow(['transform','detector','n','hits','lower95','any_other_ID','upper95','delta_hits_rate',
                     'paired_low','paired_high','minimum_own','maximum_other'])
    require(set(data['transforms'])==set(spec['transforms']) and data['primary']==spec['primary'],'grid')
    clear=True
    technical=True
    for case in spec['transforms']:
        values=data['transforms'][case]
        require(set(values)==set(spec['detectors']),'detectors')
        previous=(0,0)
        for key in spec['detectors']:
            v=values[key]
            hit,other=v['hit'],v['other_id']
            require(hit['count']>=previous[0] and other['count']>=previous[1],'nested detector flags')
            previous=(hit['count'],other['count'])
            for item in (hit,other):
                require(item['n']==120 and 0<=item['count']<=120 and item['rate']==item['count']/120,'rates')
                require(0<=item['lower95_one_sided']<=item['rate']<=item['upper95_one_sided']<=1,'binomial')
                for field in ('percentile95','leave_one_range'):
                    low,high=item[field]
                    require(0<=low<=high<=1,'uncertainty')
            require(math.isclose(v['delta_hit'],hit['rate']-values['grid78']['hit']['rate'],abs_tol=1e-12),
                    'paired direction')
            require(v['delta_hit']>=0 and 0<=v['paired95'][0]<=v['paired95'][1]<=1,'monotonicity')
            if case=='copy':
                clear=clear and hit['count']==120
            if case=='silence':
                clear=clear and hit['count']==0 and other['count']==0
            if case in spec['required'] and key==data['primary']:
                technical=technical and hit['lower95_one_sided']>=.95 and other['upper95_one_sided']<=.05
            writer.writerow([case,key,120,hit['count'],hit['lower95_one_sided'],other['count'],
                            other['upper95_one_sided'],v['delta_hit'],*v['paired95'],v['minimum_own'],v['maximum_other']])
    require(data['integrity']==clear and data['technical_target_met']==(clear and technical),'decision')
    receipt=dict(protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
                 lease=ticket['time'],metadata=pin['metadata'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    hold(RUN/'summary.csv',table.getvalue().encode())
    print('Audited development-only screen',clear,technical,proof['payload'])


if __name__=='__main__':
    main()
