"""Validate R14 worker receipts and the internal consistency of its reported diagnostic."""
from collections import Counter
import json
import math

from .audit import hold, require
from .common import D, R, digest, read
from .round14 import ACK, OUT, PROOF, REF, RUN, TICKET, audit, old, previous, protocol

DOMAINS={'denominator','pq_floor','neither','both','global_only','clip_only'}
SUPPORT={'unrestricted':DOMAINS,'clip_cost':{'both','clip_only'},
         'global_cost':{'both','global_only'},'against_full':{'both','clip_only'},'joint':{'both'}}
ERRORS={'equality','inequality','box','sign','stationarity','objective','duality','bounded_dual'}


def screen(anchors):
    margins=[item['contrasts']['against_full'] for item in anchors.values()]
    if any(m['supported_draws']>=9500 and m['conservative_low']>.005 and
           all(x is not None and x>.005 for x in m['leave_source_out'].values()) for m in margins):
        return 'robust_headroom'
    if all(m['conservative_high']<.005 for m in margins):
        return 'limited_headroom'
    return 'indeterminate'


def close(x,y,tol=1e-10):
    return math.isclose(x,y,rel_tol=0.,abs_tol=tol)


def verify_domain(row,ids):
    counts=row['draw_status']
    omitted=row['omission_status']
    require(set(counts)<=DOMAINS and sum(counts.values())==10000 and
            all(type(n) is int and n>0 for n in counts.values()),'draw counts')
    require(set(omitted)==ids and set(omitted.values())<=DOMAINS,'omissions')
    effects=row['contrasts']
    require(set(effects)==set(SUPPORT),'estimands')
    for key,x in effects.items():
        usable=SUPPORT[key]
        expected=sum(n for status,n in counts.items() if status in usable)
        require(expected==x['supported_draws']==10000-x['missing'],'domain coverage')
        require(set(x['leave_source_out'])==ids and math.isfinite(x['point']),'source IDs')
        for sid,v in x['leave_source_out'].items():
            require((omitted[sid] in usable)==(v is not None),'omission coverage')
            if v is not None:
                require(math.isfinite(v) and (not key.endswith('_cost') or v>=-1e-7),'omission sign')
        lo,hi=x['conservative_low'],x['conservative_high']
        require(-2.000001<=lo<=hi<=2.000001,'screen range')
        require((x['conditional_ci95'] is None)==(expected==0),'empty conditional interval')
        if expected:
            a,b=x['conditional_ci95']
            require(lo<=a<=b<=hi,'interval order')
        if x['missing']>=64:
            require(lo==-2. and hi==2.,'unsupported tails')
    for sid in ids:
        def val(k):
            return effects[k]['leave_source_out'][sid]
        if val('against_full') is not None:
            require(close(val('against_full'),val('unrestricted')-val('clip_cost')),'omitted comparison')
        if val('joint') is not None:
            require(close(val('joint'),val('against_full')+val('global_cost')),'omitted identity')
    return Counter(counts)+Counter(omitted.values())+Counter(both=1)


def validate(data,spec):
    prev=read(old.RUN/'result.json')
    earlier=read(previous.RUN/'result.json')['geometry']['anchors']
    ids={sid.rsplit('_',1)[0] for sid in read(R/'c3b/pq.json')['ids']}
    require(data['version']=='r14' and data['protocol']==PROOF,'registration')
    require([data[k] for k in ('sources','clips','draws','seed')]==[80,560,10000,42],'sample')
    require(set(data['systems'])==set(prev['systems'])==set(spec['controls']),'R11 controls')
    technical=data['technical']
    require(technical['passed'] and technical['weights']==spec['inputs']['resamples'],'paired draws')
    for key,oldrow in prev['systems'].items():
        require(data['systems'][key].keys()==oldrow.keys(),'metrics')
        for field,v in oldrow.items():
            limit=spec['technical']['point_tolerance'][field]
            require(0<=technical['drift'][field]<=limit and close(data['systems'][key][field],v,limit),
                    'old scores changed')
    real=spec['real_references']+spec['operating_points']
    require(set(real)==set(data['gates'])==set(data['guards'])==set(data['leave_source_out']),'arm coverage')
    pairs=set()
    for key in real:
        require(data['gates'][key]==prev['gates'][key] and
                data['leave_source_out'][key]==prev['leave_source_out'][key],'prior gate')
        require(set(data['guards'][key])==set(prev['guards'][key]),'guard names')
        for name,g in data['guards'][key].items():
            oldguard=prev['guards'][key][name]
            require(all(g[k]==oldguard[k] for k in ('n','sources','eligible','violated','flips')) and
                    close(g['guard'],oldguard['guard'],1e-7),'prior guard')
        for base in spec['real_references']:
            if key==base:
                continue
            pair=key+'_minus_'+base
            pairs.add(pair)
            fields=data['paired_contrasts'][pair]
            require(set(fields)=={'ssim','pq','kl1000','fad_clap'},'fields')
            for field,metric in fields.items():
                require(metric['valid_draws']==10000 and close(metric['estimate'],
                    data['systems'][key][field]-data['systems'][base][field]),'paired direction')
                if metric['ci95'] is not None:
                    a,b=metric['ci95']
                    require(math.isfinite(a) and math.isfinite(b) and a<=b,'interval')
            fl,fh=fields['fad_clap']['paired_percentile_ci95']
            require(math.isfinite(fl) and math.isfinite(fh) and fl<=fh,'pooled FAD interval')
    require(set(data['paired_contrasts'])==pairs,'unexpected comparisons')
    geometry=data['geometry']
    anchors=geometry['anchors']
    require(set(anchors)==set(spec['operating_points'])==set(earlier),'four targets')
    for info in (geometry['technical'],technical['tests']):
        require(ERRORS|{'independent_algorithm'}<=set(info['maximum']) and
                all(0<=v<=1e-7 for v in info['maximum'].values()),'LP residual')
    require({'mixture','three_arm','box_test'}<=set(technical['tests']['maximum']) and
            technical['tests']['calls']['joint_infeasible']==1,'solver tests')
    counts=Counter()
    for key,row in anchors.items():
        require(row['point_status']=='both' and data['gates'][key]['passed'],'nominal feasibility')
        require(close(row['target'],data['systems'][key]['pq']) and
                close(row['upper'],earlier[key]['upper'],1e-7) and
                row['control']>=earlier[key]['control']-1e-7,'old upper bound')
        upper,control=row['upper'],row['control']
        ug,hg=[row['programs'][x+'_program']['optimum'] for x in ('clip','global')]
        require(ug<=upper+1e-7 and hg<=control+1e-7 and
                min(ug,hg)>=data['systems'][key]['ssim']-1e-7,'nested feasible sets')
        expected=dict(unrestricted=upper-control,against_full=ug-control,joint=ug-hg,
                      clip_cost=upper-ug,global_cost=control-hg)
        require(all(close(row['contrasts'][k]['point'],v) for k,v in expected.items()),'orientation')
        counts.update(verify_domain(row,ids))
    calls=geometry['technical']['calls']
    programs=2*(counts['both']+counts['neither']+counts['global_only']+counts['clip_only'])
    infeasible=2*counts['neither']+counts['global_only']+counts['clip_only']
    require(calls['highs-ds']==programs and calls['highs-ipm']==8+infeasible and
            calls.get('joint_infeasible',0)==infeasible and calls.get('reported_infeasible',0)==2*infeasible
            and calls['finite_optimum']==programs-infeasible+8,'solver ledger')
    label=screen(anchors)
    require(data['decision']==dict(eligible=[],proposed=None,status='diagnostic_only',screen=label),
            'no promotion')
    return label


def main():
    rev,spec=protocol()
    pin=audit()
    ticket,ack,remote,proof=map(read,(TICKET,ACK,OUT/'remote.json',OUT/'proof.json'))
    require(remote==dict(ref=REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(all(ack[k]==v for k,v in ticket.items()) and ticket['ref']==REF and ticket['job_sha']==pin['kernel'],'intent')
    lines=[s for s in (D/'LEASE.md').read_text().splitlines() if REF+' · CPU' in s]
    require(len(lines)==1 and pin['kernel'] in lines[0] and ticket['time'] in lines[0] and
            not ticket['gpu'] and ticket['cpu_active']<5 and ticket['gpu_active']<=2,'lease')
    require(proof['protocol']==PROOF and proof['revision']==rev and proof['build']==pin['build'],'binding')
    require(proof['payload']==digest(OUT/'result.json') and 0<proof['elapsed']<14400,'payload')
    data=read(OUT/'result.json')
    require(proof['weights']==data['technical']['weights'],'weights')
    validate(data,spec)
    record=dict(protocol_commit=rev,protocol=PROOF,source=pin,remote=remote,proof=proof,
                time=ticket['time'],acknowledged=ack['acknowledged'],worker_seconds=proof['elapsed'],gpu_seconds=0)
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipts.json',(json.dumps(record,indent=2,allow_nan=False)+'\n').encode())
    print('Technical and reporting checks complete',len(data['systems']),proof['payload'])


if __name__=='__main__':
    main()
