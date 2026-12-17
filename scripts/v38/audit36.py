"""Verify the registered temporal agreement study and recorded evidence without running any signal code."""
import math
import re
from datetime import datetime
from . import round36 as trial
from .audit import require,hold
from .balance_tables import support
from .audit26 import gate,interval_bounds,validate_omissions
from .audit29 import check_interval,comparison,M1,IDS
from .common import D,read,digest,check,git
from .dispatch import encode
from .eligibility import evaluate
from .history29 import BASE,INTERVAL
from . import primary_store as store
from .round36 import ARMS,FIXED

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
    require(free>=0 and ticket['owner']==trial.PRIMARY and gpu is False,'owner or GPU')
    return dict(remote=read(out/'remote.json'),proof=proof,time=ticket['time'],ack=read(ack)['acknowledged'],
                source=record['source'],metadata=record['metadata'],gpu_free=free)


def diagnostics(rows,old,full):
    require(set(rows)=={'arms','agree_minus','support_audit','energy_pairs','maximum_energy_error'},
            'diagnostic keys')
    require(type(rows['energy_pairs']) is int and rows['energy_pairs']==560 and
            0<=rows['maximum_energy_error']<=1e-10,'update energy')
    support(rows['support_audit'],old,full)
    group=rows['arms']
    require(set(group)=={FIXED,*ARMS} and set(rows['agree_minus'])=={FIXED,*ARMS[:-1]},'coverage')
    metrics={'nrmse','width','peak_change'}
    for arm,item in group.items():
        means=item['means']
        require(type(item['clipped']) is int and 0<=item['clipped']<=2*1320960*560,'clip count')
        require(set(means)==metrics and all(math.isfinite(x) and x>=0 for x in means.values()),'distances')
        if arm==FIXED:
            require(means['peak_change']==0. and set(item)=={'means','clipped'},'fixed comparator')
            continue
        counts=item['counts']
        require(set(counts)=={'knots','zero','silent'} and all(type(v) is int for v in counts.values())
                and 0<=counts['silent']<=counts['zero']<=counts['knots']==560*2581,'gate counts')
        ctrl=item['controller']
        require(0<=item['worst_budget']<=1.e-10 and set(ctrl)=={'uniform','variation','mean_gate',
                'displacement','full_displacement'} and all(math.isfinite(v) and v>=0 for v in ctrl.values()),
                'gate fields')
        require(ctrl['variation']<=.50000001 and max(ctrl['uniform'],ctrl['mean_gate'])<=1.
                and ctrl['displacement']<=ctrl['full_displacement']+1.e-10, 'gate range')
    u,v=(group[a] for a in ARMS)
    require(u['counts']==v['counts'] and
            all(abs(x-v['controller'][k])<=1e-10 for k,x in u['controller'].items()),'controller mismatch')
    for other,items in rows['agree_minus'].items():
        require(set(items)==metrics,'missing descriptive measure')
        for key,record in items.items():
            check_interval(record)
            expected=group[P]['means'][key]-group[other]['means'][key]
            require(math.isclose(record['estimate'],expected,rel_tol=1e-10,abs_tol=1e-10),'contrast sign')


def verify_result(data,cfg):
    tech=data['technical']
    require(data['version']==cfg['run_id']=='r36' and data['protocol']==trial.PROOF
            and tech['passed'] is tech['constructed'] is True and tech['weights']==cfg['weights']
            and all(re.fullmatch('[0-9a-f]{64}',tech[k]) for k in ('network','fixed_exports','manifest'))
            and set(tech['prior'])=={'protocol','result','receipts','review','training'} and set(tech['render'])==set(trial.GROUPS),'registration')
    require(tech['previous']['r34']==cfg['inputs']['previous'] and
            set(tech['previous']['r35'])==set(trial.round35.GROUPS) and
            all(re.fullmatch('[0-9a-f]{64}',h) for h in tech['previous']['r35'].values()),'previous proofs')
    require(data['coverage']=={k:560 for k in ARMS} and cfg['alternatives']==[P]
            and cfg['renders']==list(ARMS) and cfg['control_names'][-1:]==list(ARMS[:-1]),'registered systems')
    require(set(tech['old_point_error'])=={'pq','ssim'} and
            all(0<=v<=cfg['tolerances'][k] for k,v in tech['old_point_error'].items()),'prior estimates')
    scores=data['systems']
    require(len(scores)==213 and set(scores)==set(cfg['control_names'])|{P}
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
    for panel,controls in [('historical_comparison',cfg['control_names'][:-1]),('m1_comparison',M1)]:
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
    diagnostics(data['diagnostics'],earlier,main)
    return evaluate('r36',cfg,data)


def final():
    from scripts.v37.remote import authenticate,state
    rev,cfg=trial.protocol(True)
    registered=datetime.fromisoformat(git('log','-1','--format=%cI',rev))
    jobs=[bound(r,registered) for r in trial.ROLES]
    last=jobs[-1]
    require(last['source']['r34']==cfg['inputs']['previous'],'R34 proof fingerprints')
    require(last['source']['r35']==read(trial.round35.RUN/'receipts.json')['jobs'][-1]['source']['render'],
            'R35 proof fingerprints')
    elapsed=sum(j['proof']['elapsed'] for j in jobs)
    require(0<elapsed<=cfg['compute']['cpu_hours_max']*3600 and
            all(j['ack']<=last['time'] for j in jobs[:-1]),'worker times')
    api=authenticate(trial.PRIMARY)
    for role,job in zip(trial.ROLES,jobs,strict=True):
        plan=trial.assignment(role)
        trial.service21.remote(api,plan,job['remote']['sha256'])
        require(state(api,plan['ref'])=='COMPLETE','terminal state')
    old,stage=[store.verified(t,api) for t in ('r25','r32')]
    require(old['manifest']==cfg['inputs']['r25_manifest'] and
            stage['manifest']==last['source']['r32']['manifest'] and
            max(old['time'],stage['time'])<=last['time'],'numerical stages')
    path=trial.paths('summary')[-1]/'result.json'
    data=read(path)
    verified=verify_result(data,cfg)
    tech=data['technical']
    source,earlier,previous,_,packet=trial.history(cfg)
    require(tech['previous']==dict(r34=cfg['inputs']['previous'],r35=previous),'previous panels')
    require(tech['prior']==earlier==last['source']['prior'] and
            tech['network']==source['network']==cfg['inputs']['fitboth'] and
            tech['fixed_exports']==source['fixed_exports']==cfg['inputs']['fixed_exports'] and
            tech['render']==last['source']['render'] and tech['manifest']==stage['manifest'],'inputs')
    for arm,point in trial.json.loads(packet)['points'].items():
        keys=('pq','ssim','kl1000','fad_clap') if arm in (*FOCUS[:5],'X') else ('pq','ssim')
        require(all(abs(point[k]-data['systems'][arm][k])<=cfg['tolerances'][k] for k in keys),'prior')
    for arm,table in trial.json.loads(packet)['guards'].items():
        require(all(abs(v-data['guards'][arm][t]['guard'])<=cfg['tolerances']['guard']
                    for t,v in table.items()),'guard drift')
    receipt=dict(protocol_commit=rev,protocol=trial.PROOF,jobs=jobs,prior_stage=old,stage=stage,
                 prior=earlier,gpu_seconds=0,cpu_worker_wall_seconds=elapsed,network=tech['network'])
    require(not any((trial.RUN/(k+'.json')).exists() for k in ('receipts','result')),'already filed')
    hold(trial.RUN/'receipts.json',encode(receipt))
    hold(trial.RUN/'result.json',path.read_bytes())
    print('Verified',digest(path),verified)


if __name__=='__main__':
    with store.control():
        final()
