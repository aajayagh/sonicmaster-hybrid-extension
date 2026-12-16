"""R31 evidence review. Verify GPU isolation, order, four frozen exports and paired decisions."""
import json
import sys
import math
import re
from datetime import datetime
from . import round31 as trial
from .audit import require,hold
from .audit26 import gate,interval_bounds,validate_omissions
from .audit29 import check_interval,comparison,M1,IDS
from .common import D,read,digest,check,git
from .dispatch import encode
from .eligibility import evaluate
from .history29 import BASE,INTERVAL
from .x_reference29 import verified_prior

ARMS=trial.ARMS
P=ARMS[-1]
FOCUS=('A0','M0',BASE,INTERVAL,*ARMS)


def training_access(logs,card):
    rows=[e for e in logs if e.get('run_id')=='r31' and e.get('scope')=='crops']
    require([r['action'] for r in rows]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
            'reader lifecycle')
    require(all(r['protocol']==trial.PROOF and r['resource']==trial.CROPS and r['role']=='READER'
                and r['private'] and r['reader']==trial.TRAINER for r in rows),'reader boundary')
    require(all(r==read(trial.marker(r['action'])) for r in rows),'reader history')
    require([r['time'] for r in rows]==sorted(r['time'] for r in rows) and
            rows[2]['time']<=card['time']<=card['ack']<=rows[3]['time'],'access window')
    require(rows[0]['before']==rows[4]['readers']==0 and rows[1]['readers']==1 and
            rows[1]['verified'] and rows[2]['can_read'] and rows[4]['verified'] and
            not rows[5]['can_read'] and rows[5]['http']==403 and
            rows[1]['signature']==rows[4]['signature'],'ACL not fully restored')
    return rows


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


def training():
    rev,cfg=trial.protocol(True)
    trial.closed()
    registered=datetime.fromisoformat(git('log','-1','--format=%cI',rev))
    job=bound('fit',registered)
    logs=[json.loads(s) for s in (D/'ACCESS.jsonl').read_text().splitlines()]
    access=training_access(logs,job)
    proof=job['proof']
    files=job['source']['files']
    require(set(files)=={'scripts/extension/v4_models.py','scripts/v38/method16.py','scripts/v38/train16.py',
                         'scripts/v38/method31.py','scripts/v38/train31.py','spec31.json','split.json'},
            'training scope')
    require(files['split.json']==cfg['train']['ids_sha256'] and files['spec31.json']==trial.PROOF,'split')
    require(all(e['manifest']==cfg['train']['crop_manifest_sha256'] for e in access),'crop manifest')
    record=dict(protocol_commit=rev,protocol=trial.PROOF,jobs=[job],permissions=access,
                gpu_seconds=proof['elapsed'],network=proof['payload'],seed=proof['seed'])
    hold(trial.RUN/'training.json',encode(record))
    return record


def diagnostics(rows):
    require(set(rows)==set(ARMS),'missing command')
    for name,v in rows.items():
        require(0<=v['mean_cycle_rms']<=32 and 0<=v['max_normal_error']<=1e-9 and 0<=v['mean_request_rms']<=v['max_raw']+1e-10 and
                math.isfinite(v['max_raw']) and type(v['limited']) is int and
                0<=v['limited']<=v['cells']==560*64*2581,'solver evidence')
        if name=='local31':
            require(v['max_normal_error']==0 and v['max_raw']<=4 and v['limited']==0,'direct command')


def verify_result(data,cfg):
    tech=data['technical']
    require(data['version']==cfg['run_id']=='r31' and data['protocol']==trial.PROOF
            and tech['passed'] is tech['constructed'] is True and tech['weights']==cfg['weights']
            and all(re.fullmatch('[0-9a-f]{64}',tech[k]) for k in ('network','prior','manifest'))
            and set(tech['render'])==set(trial.GROUPS),'registration')
    require(data['coverage']=={k:560 for k in ARMS} and cfg['alternatives']==[P]
            and cfg['renders']==list(ARMS) and cfg['control_names'][-3:]==list(ARMS[:-1]),'registered systems')
    require(set(tech['old_point_error'])=={'pq','ssim'} and
            all(0<=v<=cfg['tolerances'][k] for k,v in tech['old_point_error'].items()),'prior estimates')
    scores=data['systems']
    require(len(scores)==202 and set(scores)==set(cfg['control_names'])|{P}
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
    for panel,controls in [('historical_comparison',cfg['control_names'][:-3]),('m1_comparison',M1)]:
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
    cycles=[data['diagnostics'][k]['mean_cycle_rms'] for k in ARMS]
    require(cycles[0]==cycles[1] and cycles[2]==cycles[3] and 0<=tech['cycle_difference']<=1e-5
            and abs(cycles[0]-cycles[3])<=tech['cycle_difference']+1e-10,'inconsistent edge requests')
    return evaluate('r31',cfg,data)


def final():
    from .stage31 import verified
    rev,cfg=trial.protocol(True)
    registered=datetime.fromisoformat(git('log','-1','--format=%cI',rev))
    early=training()
    jobs=early['jobs']+[bound(r,registered) for r in trial.ROLES[1:]]
    fit,left,right,back=jobs
    api=trial.authenticate(trial.REDUCER)
    stage=verified(api)
    trial.control.check_record(trial.control.inspect_store(api))
    require(stage['private'] and stage['collaborators']==0 and stage['files']==9,'reader-free summary')
    require(stage['time']<=back['time'] and all(early['permissions'][-1]['time']<=j['time']<=j['ack']
             <=stage['time'] for j in (left,right)),'access and stage order')
    elapsed=sum(j['proof']['elapsed'] for j in jobs[1:])
    require(0<elapsed<cfg['compute']['cpu_hours_max']*3600,'combined CPU time')
    out=trial.paths('summary')[-1]/'result.json'
    data=read(out)
    checks=verify_result(data,cfg)
    tech=data['technical']
    require(early['network']==fit['proof']['payload']==tech['network']==back['source']['network']
            and stage['manifest']==tech['manifest']==back['source']['manifest']
            and digest(trial.panel.BIND)==tech['prior']==back['source']['prior'],'payload handoff')
    for job,(role,arms) in zip((left,right),trial.GROUPS.items(),strict=True):
        proof=job['proof']
        require(proof['network_sha']==early['network'] and proof['role']==role and proof['arms']==list(arms)
                and proof['payload']==tech['render'][role]==back['source']['render'][role],'render roster')
    covered=read(trial.panel.BIND)
    require(covered['protocol']==trial.panel.PROOF and covered['order']==cfg['inputs']['order']
            and covered['weights']==cfg['weights'],'complete history')
    old,_,_=verified_prior(cfg)
    for arm,row in old['points'].items():
        fields=('pq','ssim','kl1000','fad_clap') if arm in (*FOCUS[:4],'X') else ('pq','ssim')
        require(all(abs(row[k]-data['systems'][arm][k])<=cfg['tolerances'][k] for k in fields),'point drift')
    for arm,row in old['guards'].items():
        require(all(abs(v-data['guards'][arm][t]['guard'])<=cfg['tolerances']['guard']
                    for t,v in row.items()),'guard drift')
    rec=dict(protocol_commit=rev,protocol=trial.PROOF,jobs=jobs,stage=stage,network=early['network'],
             training=digest(trial.RUN/'training.json'),permissions=early['permissions'],
             gpu_seconds=early['gpu_seconds'],cpu_worker_wall_seconds=elapsed)
    hold(trial.RUN/'receipts.json',encode(rec))
    hold(trial.RUN/'result.json',out.read_bytes())
    print('Verified',digest(out),checks)


if __name__=='__main__':
    check()
    action,=sys.argv[1:]
    {'training':training,'final':final}[action]()
