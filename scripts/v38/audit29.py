"""Read-only checks for R29 outputs and receipts. No local reconstruction or estimation."""
from datetime import datetime
import math
from . import round29 as trial
from .audit import hold,require
from .audit26 import gate,interval_bounds,matched,validate_omissions
from .common import D,read,digest,git,check
from .dispatch import encode
from .eligibility import evaluate
from .history29 import BASE,INTERVAL
from .x_reference29 import verified_prior

ARMS=trial.ARMS
P=ARMS[-1]
FOCUS=('A0','M0',BASE,INTERVAL,*ARMS)
IDS={str(i) for i in range(80)}
M1=('M0','r0.25','r0.5','r0.75','r1')


def check_interval(item,fad=False,omitted=True):
    require(item['valid_draws']==10000 and math.isfinite(item['estimate']),'invalid draw coverage')
    interval_bounds(item['ci95'])
    if omitted:
        require(item['omissions']==80 and math.isfinite(item['omit_min']) and
                math.isfinite(item['omit_max']) and item['omit_min']<=item['omit_max'],'omission extrema')
    if fad:
        interval_bounds(item['paired_percentile_ci95'],False)
    if fad and item['method']=='paired delete-group jackknife t':
        require(item['groups']==20 and item['ci95'][0]<=item['jackknife_estimate']<=item['ci95'][1],
                'delete-group estimate')
    else:
        require(item['method']=='paired source BCa','paired interval method')


def check_spatial(analysis):
    desc=analysis['diagnostics']
    require(set(desc)==set(ARMS) and analysis['bands']==560*24 and
            0<=analysis['contracted']<=analysis['bands'],'spatial coverage')
    q=analysis['retention']
    require(len(q)==5 and q==sorted(q) and all(0<=x<=1 for x in q),'contraction quantiles')
    for role,row in desc.items():
        require(0<=row['max_power']<=1e-6 and 0<=row['peak_db']<=4.000001,'band energy or gain')
        require(0<=row['max_before']<=(1.00001 if role=='free29' else 1e-6)
                and 0<=row['distance']<=1.00001,'covariance drift')
        require(0<=row['affected']<=560 and row['affected']<=row['clipped_samples']
                <=row['affected']*1320960*2,'clipped samples')
    contrasts=analysis['contrasts']
    require(set(contrasts)=={BASE,*ARMS[:-1]},'spatial comparators')
    for role,fields in contrasts.items():
        require(set(fields)==({'covariance','width'} if role==BASE else {'covariance','width','drift'}),
                'spatial endpoints')
        for item in fields.values():
            check_interval(item)
        if role!=BASE:
            require(abs(fields['drift']['estimate']-(desc[P]['distance']-desc[role]['distance']))<=1e-10,
                    'drift direction')


def comparison(q,arm,controls,scores):
    passed=matched(q,controls)
    require(q['pq']==scores[arm]['pq'] and math.isfinite(q['conservative_lower']),'target or lower bound')
    require(all(x is None or math.isfinite(x) for x in q['leave_source_out'].values()),'omission gap')
    if q['estimate'] is not None:
        mix=q['mixture']
        a,b=(scores[mix[k]] for k in ('left','right'))
        p=mix['prob_right']
        require(abs((1-p)*a['pq']+p*b['pq']-q['pq'])<=1e-9 and
                abs(scores[arm]['ssim']-(1-p)*a['ssim']-p*b['ssim']-q['estimate'])<=1e-9,
                'mixture does not recover target or gap')
    return passed


def verify_result(data,cfg):
    tech=data['technical']
    require(data['version']==cfg['run_id']=='r29' and data['protocol']==trial.PROOF
            and tech['passed'] is tech['constructed'] is True and tech['weights']==cfg['weights']
            and tech['network']==cfg['inputs']['fitboth'],'registration')
    require(data['coverage']=={k:560 for k in ARMS} and cfg['alternatives']==[P]
            and cfg['renders']==list(ARMS) and cfg['control_names'][-2:]==list(ARMS[:-1]),'registered systems')
    require(set(tech['old_point_error'])=={'pq','ssim'} and
            all(0<=v<=cfg['tolerances'][k] for k,v in tech['old_point_error'].items()),'prior estimates')
    scores=data['systems']
    require(len(scores)==193 and set(scores)==set(cfg['control_names'])|{P}
            and set(data['gates'])==set(data['guards'])==set(data['leave_source_out'])==set(FOCUS),'panels')
    require(all(math.isfinite(row[k]) for row in scores.values() for k in ('pq','ssim')),'nonfinite arm')
    for name in FOCUS:
        table=data['guards'][name]
        require(list(table)==cfg['guard_order'] and all([r['n'],r['sources']]==cfg['guard_support'][k]
                for k,r in table.items()),'guard support')
        require(math.isfinite(scores[name]['fad_clap']) and scores[name]['fad_clap']>=0,'pooled FAD')
        gate(scores[name],scores['A0'],data['gates'][name],table)
        leave=data['leave_source_out'][name]
        require(set(leave)==IDS,'omission keys')
        validate_omissions(table,[leave[str(i)] for i in range(80)])
        for v in table.values():
            interval_bounds(v['ci95'])
            require(set(v['leave_source_out'])<=IDS and math.isfinite(v['guard'])
                    and v['violated'] is (v['eligible'] and v['guard']>.05),'guard flag or source')
    expected={a+'_minus_'+b for a in ARMS for b in FOCUS[:-1] if a!=b}
    require(set(data['paired_contrasts'])==expected,'contrast roster')
    for key,row in data['paired_contrasts'].items():
        a,b=key.split('_minus_')
        require(set(row)=={'pq','ssim','kl1000','fad_clap'},'paired metrics')
        for k,item in row.items():
            check_interval(item,k=='fad_clap')
            require(abs(item['estimate']-(scores[a][k]-scores[b][k]))<=1e-10,'contrast direction')
    for panel,controls in [('historical_comparison',cfg['control_names'][:-2]),('m1_comparison',M1)]:
        require(set(data[panel])==set(ARMS),'comparison roster')
        for arm,q in data[panel].items():
            comparison(q,arm,controls,scores)
    main=data['matched'][P]['simple']
    earlier=data['historical_comparison'][P]
    comparison(main,P,cfg['control_names'],scores)
    require(main['valid_draws']>=earlier['valid_draws'] and (earlier['estimate'] is None or
            (main['estimate'] is not None and main['estimate']<=earlier['estimate']+1e-9)),'nested panels')
    sub=data['reverb']
    require((sub['clips'],sub['sources'])==(214,79) and set(sub['paired_vs_A0'])==set(FOCUS[1:]),
            'descriptive subset')
    for row in sub['paired_vs_A0'].values():
        require(set(row)=={'ssim','pq'},'descriptive metrics')
        for item in row.values():
            check_interval(item,omitted=False)
    check_spatial(data['spatial'])
    return evaluate('r29',cfg,data)


def bound(role,registered):
    plan=trial.assignment(role)
    _,pin,intent,ack,out=trial.paths(role)
    ticket=read(intent)
    proof=trial.validate(role)
    record=read(pin)
    require(ticket['owner']==plan['owner'] and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2
            and ticket['active']==ticket['cpu_active']+ticket['gpu_active'] and ticket['gpu'] is False,
            'capacity')
    require(registered<=datetime.fromisoformat(ticket['time']) and
            sum(plan['ref']+' · CPU' in line and ticket['time'] in line and ticket['job_sha'] in line
                for line in (D/'LEASE.md').read_text().splitlines())==1,'registration before lease')
    return dict(remote=read(out/'remote.json'),proof=proof,time=ticket['time'],ack=read(ack)['acknowledged'],
                source=record['source'],metadata=record['metadata'],gpu_free=ticket['quota']['available_hours'])


def final():
    from .stage29 import verified
    rev,cfg=trial.protocol(True)
    registered=datetime.fromisoformat(git('log','-1','--format=%cI',rev))
    jobs=[bound(role,registered) for role in trial.ROLES]
    api=trial.authenticate(trial.REDUCER)
    stage=verified(api)
    trial.control.check_record(trial.control.inspect_store(api))
    front,back=jobs
    require(front['ack']<=stage['time']<=back['time'] and stage['collaborators']==0 and stage['private'],
            'stage boundary')
    elapsed=sum(job['proof']['elapsed'] for job in jobs)
    require(0<elapsed<cfg['compute']['cpu_hours_max']*3600,'combined CPU time')
    out=trial.paths('summary')[-1]/'result.json'
    data=read(out)
    checks=verify_result(data,cfg)
    tech=data['technical']
    require(front['proof']['network_sha']==tech['network'] and
            stage['manifest']==tech['manifest']==back['source']['manifest'] and
            front['proof']['payload']==tech['render']==back['source']['render'],'payload handoff')
    old,_,_=verified_prior(cfg)
    for arm,row in old['points'].items():
        fields=('pq','ssim','kl1000','fad_clap') if arm in (*FOCUS[:4],'X') else ('pq','ssim')
        require(all(abs(row[k]-data['systems'][arm][k])<=cfg['tolerances'][k] for k in fields),'point drift')
    for arm,row in old['guards'].items():
        require(all(abs(v-data['guards'][arm][t]['guard'])<=cfg['tolerances']['guard']
                    for t,v in row.items()),'guard drift')
    rec=dict(protocol_commit=rev,protocol=trial.PROOF,jobs=jobs,stage=stage,gpu_seconds=0,
             cpu_worker_wall_seconds=elapsed)
    hold(trial.RUN/'receipts.json',encode(rec))
    hold(trial.RUN/'result.json',out.read_bytes())
    print('Verified',digest(out),checks)


if __name__=='__main__':
    check()
    final()
