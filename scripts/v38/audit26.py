"""Verify source hashes, permission closure, and registered R26 pass criteria without scoring audio."""
import json
import math
import sys

from . import round26 as trial
from .audit import hold, require
from .common import D, read, digest, check
from .dispatch import encode


def training_access(logs,card):
    rows=[e for e in logs if e.get('run_id')=='r26' and e.get('scope')=='crops']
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


def bound(role):
    plan=trial.assignment(role)
    _,pin,intent,ack,out=trial.paths(role)
    ticket=read(intent)
    proof=trial.validate(role)
    record=read(pin)
    require(ticket['owner']==plan['owner'] and ticket['cpu_active']==ticket['gpu_active']==0 and
            ticket['active']==0 and ticket['gpu'] is plan['gpu'],'capacity')
    free=ticket['quota']['available_hours']
    require(not plan['gpu'] or free>=6,'GPU allowance')
    require(sum(plan['ref']+' · ' in line and ticket['time'] in line and ticket['job_sha'] in line
                for line in (D/'LEASE.md').read_text().splitlines())==1,'lease')
    return dict(remote=read(out/'remote.json'),proof=proof,time=ticket['time'],ack=read(ack)['acknowledged'],
                source=record['source'],metadata=record['metadata'],gpu_free=free)


def training():
    rev,cfg=trial.protocol(True)
    trial.closed()
    job=bound('fit')
    logs=[json.loads(s) for s in (D/'ACCESS.jsonl').read_text().splitlines()]
    access=training_access(logs,job)
    proof=job['proof']
    require(set(job['source']['files'])=={'scripts/v38/method26.py','scripts/v38/train26.py',
                                          'spec26.json','split.json'},'training scope')
    require(job['source']['files']['split.json']==cfg['train']['ids_sha256'] and
            job['source']['files']['spec26.json']==trial.PROOF,'split')
    require(all(event['manifest']==cfg['train']['crop_manifest_sha256'] for event in access),'training roster')
    record=dict(protocol_commit=rev,protocol=trial.PROOF,jobs=[job],permissions=access,
                gpu_seconds=proof['elapsed'],network=proof['payload'],seed=proof['seed'])
    hold(trial.RUN/'training.json',encode(record))
    return record


def gate(row,ref,flags,tags):
    violations=[]
    for name,g in tags.items():
        require(g['eligible'] is (g['n']>=10),'guard inclusion')
        require(len(g['leave_source_out'])==g['sources'] and 0<=g['undefined']<=10000,'guard resamples')
        if g['eligible'] and (g['guard'] is None or g['guard']>.05):
            violations.append(name)
    require(all(math.isfinite(row[k]) for k in ('pq','ssim','kl1000')),'score fields')
    bits=dict(pq=row['pq']>=ref['pq']-.05,ssim=row['ssim']>=ref['ssim']+.12,kl=row['kl1000']<=1.05*ref['kl1000'])
    require(flags==dict(**bits,violations=violations,passed=all(bits.values()) and not violations),
            'inconsistent absolute gate')


def matched(record,names):
    valid=record['valid_draws']
    require(0<=valid<=10000 and record['undefined']==10000-valid,'matched coverage')
    require(set(record['leave_source_out'])=={str(i) for i in range(80)},'omission roster')
    defined=record['estimate'] is not None
    require(record['supported'] is (defined and valid>=9500),'support')
    if defined:
        mix=record['mixture']
        require(math.isfinite(record['estimate']) and 0<=mix['prob_right']<=1 and
                mix['left']!=mix['right'] and {mix['left'],mix['right']}<=set(names),'matched mix')
    else:
        require(record['mixture'] is None,'unidentified mixture')
    ci=record['conditional_ci95']
    require((not valid and ci is None) or (valid and ci and ci[0]<=ci[1]),'interval')
    return record['supported'] and record['conservative_lower']>0


def interval_bounds(values,optional=True):
    if values is None:
        require(optional,'missing interval')
        return
    require(len(values)==2 and all(math.isfinite(x) for x in values) and values[0]<=values[1],
            'nonfinite or inverted bounds')


def validate_omissions(table,omissions):
    require(len(omissions)==80 and all(type(v) is dict for v in omissions),'gate omissions')
    for i,record in enumerate(omissions):
        failed=[]
        for tag,group in table.items():
            if not group['eligible']:
                continue
            q=group['leave_source_out'].get(str(i),group['guard'])
            if q is None or q>.05:
                failed.append(tag)
        require(failed==record['violations'],'wrong attribute omission')
        bits=[record[field] for field in ('pq','ssim','kl')]
        require(all(type(x) is bool for x in bits) and record['passed'] is (all(bits) and not failed),
                'omission decision')


def verify_result(data,cfg):
    require(data['version']=='r26' and data['protocol']==trial.PROOF and data['technical']['passed']
            and data['technical']['constructed'] and data['technical']['weights']==cfg['weights'],'registration')
    require((data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42),'coverage')
    require(cfg['alternatives']==['blend26'] and len(set(cfg['control_names']))==len(cfg['control_names'])==182
            and 'blend26' not in cfg['control_names'],'choice')
    scores=data['systems']
    require(set(scores)==set(data['gates'])==set(data['guards'])==set(data['leave_source_out'])
            =={'X','M0','A0',*trial.ARMS},'roster')
    for role,v in scores.items():
        table=data['guards'][role]
        require(list(table)==cfg['guard_order'] and len(data['leave_source_out'][role])==80,'guard order')
        require(all([t['n'],t['sources']]==cfg['guard_support'][k] for k,t in table.items()),'guard support')
        gate(v,scores['A0'],data['gates'][role],table)
        validate_omissions(table,data['leave_source_out'][role])
        for group in table.values():
            interval_bounds(group['ci95'])
            require(set(group['leave_source_out'])<={str(i) for i in range(80)},'guard keys')
            require(group['violated'] is (group['eligible'] and group['guard']>.05),'guard violation flag')
        if role!='X':
            require(math.isfinite(v['fad_clap']) and v['fad_clap']>=0,'FAD')
    expected={a+'_minus_'+b for a in trial.ARMS for b in ('A0','M0','direct26','linear26') if a!=b}
    require(set(data['paired_contrasts'])==expected,'contrasts')
    for key,items in data['paired_contrasts'].items():
        a,b=key.split('_minus_')
        require(set(items)=={'ssim','pq','kl1000','fad_clap'},'metrics')
        for k,item in items.items():
            require(abs(item['estimate']-(scores[a][k]-scores[b][k]))<=1e-10 and
                    item['valid_draws']==10000 and item['omissions']==80,'orientation or omissions')
            require(math.isfinite(item['omit_min']) and math.isfinite(item['omit_max']) and
                    item['omit_min']<=item['omit_max'],'omission range')
            interval_bounds(item['ci95'])
            if k=='fad_clap':
                interval_bounds(item['paired_percentile_ci95'],False)
                if item['method']=='paired delete-group jackknife t':
                    require(item['groups']==20 and item['ci95'][0]<=item['jackknife_estimate']<=item['ci95'][1],
                            'jackknife center')
                else:
                    require(item['method']=='paired source BCa','unexpected FAD interval')
            else:
                require(item['method']=='paired source BCa','unexpected paired interval')
    require(set(data['historical_comparison'])==set(data['m1_comparison'])==set(trial.ARMS),'secondary panels')
    for key in trial.ARMS:
        matched(data['historical_comparison'][key],cfg['control_names'][:-2])
        matched(data['m1_comparison'][key],['M0','r0.25','r0.5','r0.75','r1'])
    require(set(data['matched'])=={'blend26'},'unregistered selection')
    main=data['matched']['blend26']['simple']
    old=data['historical_comparison']['blend26']
    require(main['valid_draws']>=old['valid_draws'] and
            (old['estimate'] is None or (main['estimate'] is not None and main['estimate']<=old['estimate']+1e-9)),
            'nested panel')
    passed=matched(main,cfg['control_names']) and data['gates']['blend26']['passed']
    require(data['decision']==dict(status='review_required',eligible=['blend26'] if passed else [],
                                   proposed='blend26' if passed else None),'selection violation')


def final():
    from .stage26 import verified
    rev,cfg=trial.protocol(True)
    early=training()
    jobs=[early['jobs'][0],bound('render'),bound('summary')]
    remote=trial.authenticate(trial.REDUCER)
    stage=verified(remote)
    trial.control.check_record(trial.control.inspect_store(remote))
    fit,render,summary=jobs
    require(early['permissions'][-1]['time']<=render['time']<=render['ack']<=stage['time']<=summary['time'],
            'incorrect stage order')
    elapsed=render['proof']['elapsed']+summary['proof']['elapsed']
    require(0<elapsed<cfg['compute']['cpu_hours_max']*3600,'combined CPU time')
    out=trial.paths('summary')[-1]/'result.json'
    data=read(out)
    verify_result(data,cfg)
    tech=data['technical']
    require(early['network']==render['proof']['network_sha']==tech['network'] and
            stage['manifest']==tech['manifest'] and render['proof']['payload']==tech['render'],'payload handoff')
    receipt=dict(protocol_commit=rev,protocol=trial.PROOF,training=digest(trial.RUN/'training.json'),jobs=jobs,
                 network=early['network'],permissions=early['permissions'],stage=stage,
                 gpu_seconds=early['gpu_seconds'],cpu_worker_wall_seconds=elapsed)
    hold(trial.RUN/'receipts.json',encode(receipt))
    hold(trial.RUN/'result.json',out.read_bytes())
    print('Verified',digest(out),data['decision'])


if __name__=='__main__':
    check()
    {'training':training,'final':final}[sys.argv[1]]()
