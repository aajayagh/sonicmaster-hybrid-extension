"""Check already-computed r09 metadata, paired directions and diagnostic decision logic."""
import json
import math

from .audit import hold, require
from .common import D, R, digest, read
from .round09 import ACK, OUT, PROOF, REF, RUN, TICKET, audit, old, protocol


def validate(data,spec):
    prev=read(old.RUN/'result.json')
    keys=spec['operating_points']
    diag=spec['diagnostic_arms']
    ids={k.rsplit('_',1)[0] for k in read(R/'c3b/pq.json')['ids']}
    require(data['version']=='r09' and data['protocol']==PROOF,'registration')
    require([data[k] for k in ('sources','clips','draws','seed')]==[80,560,10000,42],'sample')
    require(data['decision']==dict(eligible=[],proposed=None,status='diagnostic_only'),'no promotion')
    require(data['technical']['passed'] and data['technical']['weights']==prev['technical']['resamples_sha256'],'draw identity')
    require(set(data['systems'])==set(prev['systems'])|set(diag),'arm roster')
    for arm,x in prev['systems'].items():
        require(all(abs(data['systems'][arm][k]-v)<=spec['technical'][k] for k,v in x.items()),'prior anchors')
    require(set(data['matched'])==set(diag)==set(data['coverage']),'oracle roster')
    for a in diag:
        require(0<=data['coverage'][a]<=1,'coverage')
        require(all(data['systems'][a]['ssim']>=data['systems'][t]['ssim']-1e-7 for t in diag[a]),'oracle SSIM')
        for which,v in data['matched'][a].items():
            require(which in ('simple','m1') and set(v['leave_source_out'])==ids,'support roster')
            require(v['valid_draws']+v['undefined']==10000 and v['supported']==(
                    v['estimate'] is not None and v['valid_draws']>=9500),'support rule')
    for a in ['A0','M0','k05']+list(diag)+keys:
        g=data['gates'][a]
        guards=data['guards'][a]
        require(len(guards)==15 and set(data['leave_source_out'][a])==ids,'attr/omission count')
        require(set(g['violations'])=={k for k,r in guards.items() if r['eligible'] and r['guard']>.05},'guards')
        require(g['passed']==(g['pq'] and g['ssim'] and g['kl'] and not g['violations']),'gates')
        if a in prev['gates']:
            require(g==prev['gates'][a],'old status')
        for b in ('A0','M0'):
            if a==b:
                continue
            rows=data['paired_contrasts'][a+'_minus_'+b]
            require(set(rows)=={'pq','ssim','kl1000','fad_clap'},'missing metric')
            for k,v in rows.items():
                require(v['valid_draws']==10000 and math.isclose(v['estimate'],
                    data['systems'][a][k]-data['systems'][b][k],rel_tol=0,abs_tol=1e-10),'paired sign')
    geom=data['geometry']
    require(set(geom['point_discrepancy'])=={'H','U'} and all(0<=v<=1e-7 for v in geom['point_discrepancy'].values()),'LP')
    require(set(geom['anchors'])==set(keys),'operating points')
    bounds=[]
    for k,r in geom['anchors'].items():
        require(r['pq']==data['systems'][k]['pq'] and r['ssim']==data['systems'][k]['ssim'],'target')
        for name,start in [('gap','control'),('to_anchor','ssim')]:
            item=r[name]
            require(item['valid_draws']==10000 and set(item['leave_source_out'])==ids,'paired IDs')
            require(abs(item['point']-(r['upper']-r[start]))<1e-10,'geometry orientation')
            lo,hi=item['interval95']
            a,b=item['simultaneous_screen']
            require(all(math.isfinite(x) for x in [lo,hi,a,b]) and a<=lo<=hi<=b,'quantiles')
        require(r['upper']>=r['ssim']-1e-7 and r['control']>=r['ssim']-1e-7,'containment')
        bounds.append(r['gap']['simultaneous_screen'])
    expected=('test_observable_model' if any(a>.005 for a,_ in bounds) else
              'change_action' if all(b<.005 for _,b in bounds) else 'indeterminate_change_action')
    require(geom['next_step']==expected,'decision')
    return expected


def main():
    rev,spec=protocol()
    pin=audit()
    ticket,ack,remote,proof=map(read,(TICKET,ACK,OUT/'remote.json',OUT/'proof.json'))
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(all(ack[k]==v for k,v in ticket.items()) and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'intent')
    require((D/'LEASE.md').read_text().count(REF+' · CPU')==1 and not ticket['gpu'] and
            ticket['cpu_active']<5 and ticket['gpu_active']<=2,'lease')
    require(proof['protocol']==PROOF and proof['revision']==rev and proof['build']==pin['build'],'binding')
    require(proof['payload']==digest(OUT/'result.json') and 0<proof['elapsed']<14400,'payload')
    data=read(OUT/'result.json')
    require(proof['weights']==data['technical']['weights'],'weights')
    decision=validate(data,spec)
    record=dict(protocol_commit=rev,protocol=PROOF,source=pin,remote=remote,proof=proof,
                time=ticket['time'],acknowledged=ack['acknowledged'],worker_seconds=proof['elapsed'],gpu_seconds=0)
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipts.json',(json.dumps(record,indent=2,allow_nan=False)+'\n').encode())
    print('checked',len(data['systems']),proof['payload'],decision)


if __name__=='__main__':
    main()
