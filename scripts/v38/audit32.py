"""Verify the frozen phase panel and recorded evidence without running any signal code."""
import math
import re
from datetime import datetime
from . import round32 as trial
from .audit import require,hold
from .audit26 import gate,interval_bounds,validate_omissions
from .audit29 import check_interval,comparison,M1,IDS
from .common import D,read,digest,check,git
from .dispatch import encode
from .eligibility import evaluate
from .history29 import BASE,INTERVAL
from .round32 import ARMS,FIXED

P=ARMS[-1]
FOCUS=('A0','M0',BASE,INTERVAL,FIXED,*ARMS)


def bound(role,registered):
    plan=trial.assignment(role)
    _,pin,intent,ack,out=trial.paths(role)
    ticket=read(intent)
    proof=trial.validate(role)
    record=read(pin)
    gpu=plan['gpu']
    require(ticket['owner']==plan['owner'] and ticket['gpu'] is gpu and
            0<=ticket['cpu_active']<=5-int(not gpu) and 0<=ticket['gpu_active']<=2-int(gpu)
            and ticket['active']==ticket['cpu_active']+ticket['gpu_active'],'worker allowance')
    free=ticket['quota']['available_hours']
    require(not gpu or free>=2,'GPU quota')
    require(registered<=datetime.fromisoformat(ticket['time']) and
            sum(plan['ref']+' · ' in line and ticket['time'] in line and ticket['job_sha'] in line
                for line in (D/'LEASE.md').read_text().splitlines())==1,'lease')
    return dict(remote=read(out/'remote.json'),proof=proof,time=ticket['time'],ack=read(ack)['acknowledged'],
                source=record['source'],metadata=record['metadata'],gpu_free=free)


def diagnostics(rows):
    group=rows['arms']
    require(set(group)=={FIXED,*ARMS} and set(rows['common_minus'])=={FIXED,*ARMS[:-1]},'diagnostic coverage')
    metrics={'ipd','width','covariance','peak_change','residual'}
    for arm,item in group.items():
        means=item['means']
        caps=item['maxima']
        require(type(item['weightless']) is int and 0<=item['weightless']<=560 and
                item['weightless']==group[FIXED]['weightless'],'inconsistent reference coverage')
        require(type(item['clipped']) is int and 0<=item['clipped']<=2*1320960*560,'clip count')
        require(set(means)==metrics and all(math.isfinite(x) and x>=0 for x in means.values())
                and means['ipd']<=2 and means['covariance']<=1.00001,'physical range')
        require(all(math.isfinite(x) and x>=0 for x in caps.values()),'nonfinite maximum')
        require(max(caps[k] for k in ('objective','ordering','power'))<=1e-6 and
                (arm=='separate32' or caps['cross']<=1e-6) and
                (arm!='mirror32' or caps['chord']<=1e-6),'phase invariants')
        require(arm!=FIXED or means['peak_change']==caps['peak_change']==0.,'fixed comparator')
    for other,items in rows['common_minus'].items():
        require(set(items)==metrics,'missing diagnostic')
        for key,record in items.items():
            check_interval(record)
            expected=group[P]['means'][key]-group[other]['means'][key]
            require(math.isclose(record['estimate'],expected,rel_tol=1e-10,abs_tol=1e-10),'contrast sign')


def verify_result(data,cfg):
    tech=data['technical']
    require(data['version']==cfg['run_id']=='r32' and data['protocol']==trial.PROOF
            and tech['passed'] is tech['constructed'] is True and tech['weights']==cfg['weights']
            and all(re.fullmatch('[0-9a-f]{64}',tech[k]) for k in ('network','fixed_exports','manifest'))
            and set(tech['prior'])=={'r29','r31'} and set(tech['render'])==set(trial.GROUPS),'registration')
    require(data['coverage']=={k:560 for k in ARMS} and cfg['alternatives']==[P]
            and cfg['renders']==list(ARMS) and cfg['control_names'][-2:]==list(ARMS[:-1]),'registered systems')
    require(set(tech['old_point_error'])=={'pq','ssim'} and
            all(0<=v<=cfg['tolerances'][k] for k,v in tech['old_point_error'].items()),'prior estimates')
    scores=data['systems']
    require(len(scores)==205 and set(scores)==set(cfg['control_names'])|{P}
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
    diagnostics(data['diagnostics'])
    return evaluate('r32',cfg,data)


def final():
    from .stage32 import previous,verified
    rev,cfg=trial.protocol(True)
    registered=datetime.fromisoformat(git('log','-1','--format=%cI',rev))
    jobs=[bound(r,registered) for r in trial.ROLES]
    left,right,back=jobs
    api=trial.authenticate(trial.REDUCER)
    stage=verified(api)
    trial.control.check_record(trial.control.inspect_store(api))
    require(stage['private'] and stage['collaborators']==0 and stage['files']==9,'reader-free summary')
    require(stage['time']<=back['time'] and all(j['time']<=j['ack']<=stage['time']
             for j in (left,right)),'access and stage order')
    elapsed=sum(j['proof']['elapsed'] for j in jobs)
    require(0<elapsed<=cfg['compute']['cpu_hours_max']*3600,'combined CPU time')
    out=trial.paths('summary')[-1]/'result.json'
    data=read(out)
    checks=verify_result(data,cfg)
    tech=data['technical']
    old,_,baseline,provenance=previous(cfg)
    require(cfg['inputs']['fitboth']==tech['network']==back['source']['network']
            and stage['manifest']==tech['manifest']==back['source']['manifest']
            and tech['prior']==provenance==back['source']['prior']
            and trial.sha(encode(baseline))==tech['fixed_exports']==back['source']['fixed_exports'],'handoff')
    for job,(role,arms) in zip((left,right),trial.GROUPS.items(),strict=True):
        proof=job['proof']
        require(proof['network_sha']==tech['network'] and proof['role']==role and proof['arms']==list(arms)
                and proof['payload']==tech['render'][role]==back['source']['render'][role],'render roster')
    require(len(old['points'])==202,'historical roster')
    for arm,row in old['points'].items():
        fields=('pq','ssim','kl1000','fad_clap') if arm in (*FOCUS[:5],'X') else ('pq','ssim')
        require(all(abs(row[k]-data['systems'][arm][k])<=cfg['tolerances'][k] for k in fields),'point drift')
    for arm,row in old['guards'].items():
        require(all(abs(v-data['guards'][arm][t]['guard'])<=cfg['tolerances']['guard']
                    for t,v in row.items()),'guard drift')
    rec=dict(protocol_commit=rev,protocol=trial.PROOF,jobs=jobs,stage=stage,network=tech['network'],
             prior=provenance,gpu_seconds=0,cpu_worker_wall_seconds=elapsed)
    hold(trial.RUN/'receipts.json',encode(rec))
    hold(trial.RUN/'result.json',out.read_bytes())
    print('Verified',digest(out),checks)


if __name__=='__main__':
    check()
    final()
