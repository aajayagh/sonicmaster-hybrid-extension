"""Check the denominator diagnostic against the full frozen panel and nine direct archives."""
import csv
import io
import math

from .audit import hold,require
from .round19 import (ACK,D,OUT,OWNER,PROOF,REF,RUN,TICKET,audit,check,digest,
                      encode,protocol,read)


def check_interval(row):
    require(row['valid_draws']==10000 and math.isfinite(row['estimate']),'paired draws')
    require(math.isfinite(row['omit_min']) and row['omit_min']<=row['omit_max']
            and math.isfinite(row['omit_max']),'sensitivity')
    if row['ci95'] is not None:
        lo,hi=row['ci95']
        require(math.isfinite(lo) and math.isfinite(hi) and lo<=hi,'interval')


def verify(data,spec):
    require(data['stage']=='denominator_diagnostic' and data['version']=='r19','role')
    require(data['protocol']==PROOF and data['decision']==dict(status='diagnostic_only',eligible=[],proposed=None),
            'no selection')
    require(data['technical']['passed'] and data['technical']['max_drift']<=spec['tolerance'],'parity')
    require((data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42),'design')
    previous=read(RUN.parent/'r16/result.json')
    require(data['frozen_comparison']==spec['r16_comparison'],'frozen comparison')
    for arm,row in data['frozen_comparison'].items():
        for key,value in row.items():
            if key=='comparisons':
                for ref,record in value.items():
                    require(record==previous['paired_contrasts'][arm+'_minus_'+ref],'paired context')
            else:
                require(value==previous['matched'][arm]['simple'][key],'matched context')
    require(data['attributes'].keys()==spec['cohorts'].keys() and len(data['attributes'])==15,'tags')
    for tag,item in data['attributes'].items():
        n,clips=spec['cohorts'][tag]
        require([item['sources'],item['n']]==[n,clips] and item['denominator']>0,'mass')
        require(0<item['max_share']<1 and 1-1e-9<=item['denominator_count']<=n+1e-9,'concentration')
        require(0<=item['max_drift']<=spec['tolerance'],'technical drift')
        arms=spec['systems'] if tag=='clip' else spec['direct']
        require(set(item['arms'])==set(arms),'system roster')
        require(item['dominant_flips']==sum(v['dominant_flips'] for v in item['arms'].values()),'flip count')
        for k,r in item['arms'].items():
            check_interval(r)
            baseline=previous['guards'][k][tag]
            require(abs(r['estimate']-baseline['guard'])<=spec['tolerance'],'guard changed')
            require(r['other_flips']+int(r['dominant_flips'])==baseline['flips'],'omission drift')
            groups=r['conditional']
            require([v['copies'] for v in groups]==['none','once','repeated'],'conditional bins')
            require(sum(v['n'] for v in groups)==10000 and all(0<=v['above']<=v['n'] for v in groups),
                    'conditional counts')
            require(all((v['median'] is None)==(v['n']==0) for v in groups),'conditional median')
        required={(k,ref) for k in spec['direct'] for ref in ('A0','M0') if k!=ref}
        required.update(tuple(pair) for pair in spec['extra'])
        require(set(item['contrasts'])=={a+'_minus_'+b for a,b in required},'paired differences')
        for a,b in required:
            row=item['contrasts'][a+'_minus_'+b]
            check_interval(row)
            require(abs(row['estimate']-item['arms'][a]['estimate']+item['arms'][b]['estimate'])
                    <=spec['tolerance'],'contrast')
    return True


def export(data):
    stream=io.StringIO()
    w=csv.writer(stream,lineterminator='\n')
    w.writerow(('tag','recordings','clips','input_error_sum','max_input_share','inverse_concentration',
                'zero_input_sources','dominant_clips','systems_checked','dominant_flips','max_drift'))
    for name,item in sorted(data['attributes'].items()):
        w.writerow((name,item['sources'],item['n'],item['denominator'],item['max_share'],
                    item['denominator_count'],item['zero_weights'],item['dominant_clips'],
                    len(item['arms']),item['dominant_flips'],item['max_drift']))
    hold(RUN/'concentration.csv',stream.getvalue().encode())


def main():
    check()
    rev,spec=protocol()
    pin=audit()
    remote=read(OUT/'remote.json')
    ticket,ack=read(TICKET),read(ACK)
    proof,data=read(OUT/'proof.json'),read(OUT/'result.json')
    require(ticket['owner']==OWNER and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'job')
    require(all(ack[k]==v for k,v in ticket.items()) and ticket['time']<=ack['acknowledged'],'ack')
    require(not ticket['gpu'] and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2,'capacity')
    require((D/'LEASE.md').read_text().count(REF+' · CPU')==1,'lease')
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==PROOF and proof['revision']==rev and not proof['gpu'],'registration')
    require(proof['payload']==digest(OUT/'result.json') and proof['build']==pin['build'],'payload')
    require(proof['table']==spec['data']['anonymous_table'] and 0<proof['elapsed']<=3600,'budget or input')
    require(proof['role']=='diagnostic' and verify(data,spec),'diagnostic results')
    receipt=dict(prior_error=spec['repair']['failure'],protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
                 lease=ticket['time'],metadata=pin['metadata'],gpu_seconds=0,source=pin['binding'],
                 cpu_worker_wall_seconds=proof['elapsed'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipts.json',encode(receipt))
    export(data)
    print('Audited R19',proof['payload'],proof['elapsed'])


if __name__=='__main__':
    main()
