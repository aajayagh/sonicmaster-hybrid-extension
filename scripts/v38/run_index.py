"""Build a compact Git-only index of completed V38 workers. No model or metric code."""
import argparse
import csv
from datetime import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[2]
BASE='artifacts/10_extension/v5/post_c3b'
OUT=ROOT/'docs/v38/run_index.csv'


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args])


def check(value,message):
    if not value:
        raise ValueError(message)


def record(path):
    rev=git('log','-1','--format=%H','--',path).decode().strip()
    check(re.fullmatch('[0-9a-f]{40}',rev),'Uncommitted file '+path)
    data=git('show',rev+':'+path)
    check(data==git('show','HEAD:'+path),'Source changed '+path)
    return json.loads(data),rev,hashlib.sha256(data).hexdigest()


def precheck_entry(root,lease):
    cfg,reg,registration=record(root+'/protocol.json')
    f,rev,digest=record(root+'/failure.json')
    remote=f['remote']
    ref=remote['ref']
    primary_revision = f['revision'] if root.endswith('/r33') else f['protocol_commit']
    check(primary_revision==reg and f['protocol']==registration and cfg['compute']['ref']==ref,
          'Precheck binding')
    run=root.rsplit('/',1)[1]
    check(f['status']=='ERROR' and f['worker_seconds'] is None and f['output_files']==0,
          'Expected a failed attempt without a result')
    if run=='r19':
        fix,_,_=record(root+'/repair.json')
        repair=fix['repair']
        check(repair['registration']==reg and repair['old_ref']==ref and repair['attempt']==1 and
              repair['old_table']==f['table']==cfg['data']['anonymous_table'],'R19 original input')
        check(repair['correction']==record(BASE+'/r16/influence_correction.json')[2] and
              repair['panel_receipt']==record(BASE+'/r05/export0/receipt.json')[2] and
              repair['panel_spectral']==record(BASE+'/r05/export0/receipt.json')[0]['scores']['spectral.json'],
              'R19 M0 PCM provenance')
        check(datetime.fromisoformat(f['acknowledged'])<=datetime.fromisoformat(f['checked'])<=
              datetime.fromisoformat(fix['registered_vn']),'R19 error chronology')
        label='denominator_parity_error'
        split,roster=cfg['data']['split_sha'],cfg['data']['metadata_registry']
        checkpoint,seed,bootstrap=cfg['model']['checkpoint_sha256'],cfg['model']['seed'],cfg['stats']['seed']
    elif run=='r33':
        fix,_,_=record(root+'/repair.json')
        repair=fix['repair']
        module=repair['module']
        check(repair['registration']==reg and repair['original']==registration and repair['failure']==digest
              and repair['old_ref']==ref and repair['old_kernel']==remote['sha256'] and repair['attempt']==1,
              'R33 failure binding')
        check(module=='scripts/v38/r33_worker.py' and cfg['payload'][module]==repair['original_worker']
              and set(cfg['payload'])==set(fix['payload']) and
              [k for k in cfg['payload'] if cfg['payload'][k]!=fix['payload'][k]]==[module] and
              all(fix[k]==v for k,v in cfg.items() if k not in ('payload','compute','registered_vn')),
              'R33 frozen comparison')
        check(datetime.fromisoformat(f['acknowledged'])<=datetime.fromisoformat(f['checked'])<=
              datetime.fromisoformat(fix['registered_vn']) and fix['compute']['owners']==cfg['compute']['owners']
              and fix['compute']['cpu_hours_max']*3600+repair['reserved_seconds']==3600,
              'R33 correction order and budget')
        label='matched_check_error'
        split,roster=cfg['data']['split_sha'],cfg['data']['metadata_registry']
        checkpoint,seed,bootstrap=cfg['model']['checkpoint_sha256'],cfg['model']['seed'],cfg['stats']['seed']
    elif run=='screen07':
        fix,_,_=record(root+'/repair.json')
        repair=fix['repair']
        check(repair['registration']==reg and repair['old_ref']==ref and repair['attempt']==1 and
              f['completed_cases']==f['scored']==0,'screen07 initial failure')
        check(repair['original_module']==cfg['payload']['scripts/v38/panel_join.py'] and
              all(fix['payload'][n]==h for n,h in cfg['payload'].items() if n!='scripts/v38/panel_join.py')
              and all(fix[k]==v for k,v in cfg.items() if k not in ('payload','compute','registered_vn')),
              'screen07 changed technical criterion')
        check(datetime.fromisoformat(f['acknowledged'])<=datetime.fromisoformat(f['checked'])<=
              datetime.fromisoformat(fix['registered_vn']),'screen07 error chronology')
        label='panel_parity_error'
        split,roster=cfg['split'],cfg['clean_manifest']
        checkpoint,seed,bootstrap='','',cfg['seed']
    else:
        check(run=='screen03' and f['scored']==0,'Precheck was not an unscored failure')
        label='routing_precheck_error'
        split,roster=cfg['split'],cfg['cue_sha256']
        checkpoint=seed=bootstrap=''
    check(remote['private'] and remote['version']==1 and not remote['gpu'] and not remote['internet'],
          'Precheck device')
    check(sum(ref+' · CPU' in line and f['lease'] in line and remote['sha256'] in line for line in lease)==1,
          'Precheck lease')
    registered=datetime.fromisoformat(git('log','-1','--format=%cI',reg).decode().strip())
    check(registered<=datetime.fromisoformat(f['lease'])<=datetime.fromisoformat(f['acknowledged']),
          'Precheck chronology')
    return dict(run_id=run,scope=label,owner=ref.split('/')[0],slug=ref.split('/')[1],
                lease_vn=f['lease'],ack_vn=f['acknowledged'],cpu_worker_seconds='',gpu_seconds=0,
                protocol_path=root+'/protocol.json',protocol_commit=reg,protocol_sha256=registration,
                kernel_sha256=remote['sha256'],package_build_sha256=f['build'],split_sha256=split,
                roster_sha256=roster,baseline_checkpoint_sha256=checkpoint,baseline_seed=seed,bootstrap_seed=bootstrap,
                weights_sha256='',receipt_path=root+'/failure.json',receipt_commit=rev,receipt_sha256=digest,
                result_commit='',result_sha256='')


def check_admission(card,lease,signal):
    """Reject incomplete refusal histories or attempts made before demonstrated recovery."""
    ref=card['remote']['ref']
    digest=card['remote']['sha256']
    admission=card['admission']
    check(admission==signal and ref.split('/')[0]==signal['ref'].split('/')[0],'R21 owner')
    old=card['prior_leases']
    check(len(old)==3 and signal['acknowledged']<card['time'],'R21 admission chronology')
    if card.get('rejected_fourth'):
        denied=card['rejected_fourth']
        check(card['ack'] is None and denied['http']==429 and denied['ref']==ref and
              denied['job_sha']==digest and denied['attempt']==4 and card['time']<=denied['time'],
              'R21 post-admission refusal')
    else:
        check(card['time']<=card['ack'],'R21 admission confirmation')
    end=old[1:]+[signal['acknowledged']]
    for i,key in enumerate(('rejected','rejected_again','rejected_third')):
        item=card[key]
        check(item['http']==429 and item['ref']==ref and item['attempt']==i+1 and
              item['job_sha']==digest and item['retry_after'] is None and old[i]<=item['time']<end[i],
              'R21 pre-admission refusal')
        check(sum(ref+' · ' in line and old[i] in line and digest in line for line in lease)==1,
              'R21 refusal lease')
    check(sum(ref+' · ' in line and card['time'] in line and digest in line for line in lease)==1,
          'R21 post-admission lease')
    check(sum(ref+' · ' in line and line.split()[1]<=card['time'] for line in lease
              if line.startswith('- 20'))==4,'R21 extra lease')


def verify_render_admission(card,root,hold_sha,lease,paused):
    evidence,rev,proof=record(root+'/service_evidence.json')
    proposal=card['proof']['role']
    check(proposal in ('mean21','inverse21') and evidence['hold']==card['denial_history']==hold_sha
          and card['service_evidence']==proof,'R21 service binding')
    original=paused[proposal]
    claimed=evidence['unchanged'][proposal]
    accepted=evidence['later']
    request_count=4 if proposal=='mean21' else 3
    check(claimed['ref']==original['remote']['ref']==card['remote']['ref'] and
          claimed['sha256']==original['remote']['sha256']==card['remote']['sha256'] and
          request_count==card['previous_requests']==claimed['denials'] and
          claimed['bytes']<accepted['bytes'],'R21 prior intent changed')
    check(paused['checked']<accepted['time']<=accepted['acknowledged']<=evidence['observed']<=card['time']
          and card['same_inputs']==accepted and accepted['private'] and not accepted['gpu'] and
          not accepted['internet'] and accepted['version']==1 and
          accepted['ref'].split('/')[0]==claimed['ref'].split('/')[0]==evidence['owner'],'R21 admission')
    check(datetime.fromisoformat(git('log','-1','--format=%cI',rev).decode().strip())<=
          datetime.fromisoformat(card['time']),'R21 dispatch chronology')
    new,_,h=record(BASE+'/r26/protocol.json')
    job,=[j for j in new['compute']['jobs'] if j['role']=='render']
    check(h==evidence['registration'] and job['ref']==accepted['ref'] and
          {k:sorted(job[k]) for k in ('datasets','kernels')}==evidence['scope'],'R26 input identity')
    for ref,when,code in ((claimed['ref'],card['time'],claimed['sha256']),
                          (accepted['ref'],accepted['time'],accepted['sha256'])):
        check(sum(ref+' · ' in line and when in line and code in line for line in lease)==1,'R21 lease link')
    check(sum(claimed['ref']+' · ' in line for line in lease if line.startswith('- 20'))==request_count+1,
          'R21 request count')


def reduction_refs(name,cfg,rec,registration,lease):
    """Keep the declared workers, permit only a published change of the last CPU owner."""
    plan,rev,h=record(BASE+'/primary_reduction/transport.json')
    check(rec['transport']==h and rec['transport_commit']==rev and plan['version']==1 and
          plan['private'] and not plan['internet'] and not plan['gpu'] and not plan['readers']
          and not plan['repeat'],'Private transport')
    owner=plan['primary']
    check(owner=='maitvng' and set(plan['plans'])=={'r29','r30','r31','r32'},'Transport roster')
    new=plan['plans'][name]
    comp=cfg['compute']
    if name=='r30':
        old=comp['ref']
        sources=comp['dataset_sources']
        earlier=[]
        last=rec
        prior=rec['stage']
    else:
        earlier=[j['ref'] for j in comp['jobs'][:-1]]
        original=comp['jobs'][-1]
        check(original['role']=='summary' and not original['gpu'] and not original['kernels'],
              'Expected a CPU summary')
        old=original['ref']
        sources=original['datasets']
        last=rec['jobs'][-1]
        prior=rec['prior_stage']
    def move(value):
        first,slug=value.split('/')
        check(first==plan['prior']['owner'] and first!=owner and slug.startswith('sc203-v38-'),'Owner identity')
        return owner+'/'+slug
    ref=move(old)
    stores=[move(k) for k in sources]
    check(new==dict(protocol=registration,old_ref=old,ref=ref,original_datasets=sources,datasets=stores),
          name+' transport targets')
    check(plan['prior']==record(BASE+'/r25/receipt.json')[0]['stage'] and
          prior['manifest']==plan['prior']['manifest'] and prior['files']==30 and
          prior['protocol']==plan['prior']['protocol'] and prior['target']==stores[0],'R25 copy')
    check(plan['original_x_reference']==record(BASE+'/r29/x_reference.json')[2],'X addendum')
    when=last.get('time',last.get('lease'))
    stamp=git('log','-1','--format=%cI',rev).decode().strip()
    for item,target in zip(([prior] if name=='r30' else [prior,rec['stage']]),stores,strict=True):
        check(item['transport']==h and item['target']==target and item['owner']==owner and
              item['private'] and item['collaborators']==0 and item['phase']=='verified' and
              item['dataset_id'] and plan['registered_vn']<=stamp<=item['time']<=when,
              name+' private dataset')
    check(last['remote']['ref']==ref and last['remote']['private'] and not last['remote']['gpu'] and
          not last['remote']['internet'] and sum(ref+' · CPU' in row and h in row and when in row
          for row in lease)==1 and all(old+' · CPU' not in row for row in lease),name+' transport lease')
    return earlier+[ref]


def validate_waveform_schedule(cfg, rec, reg, preflight):
    """A local path failure is not a fifth worker. Each submitted program matches one role."""
    roles=('energy','direct','lapped','summary')
    jobs,plans=rec['jobs'],cfg['compute']['jobs']
    check([plan['role'] for plan in plans]==list(roles) and len(jobs)==4 and
          cfg['compute']['owners']==['maitvng'] and cfg['compute']['cpu_hours_max']==18 and
          rec['gpu_seconds']==0 and not rec.get('repairs'),'R34 worker roster')
    check(preflight['registration']==rec['protocol'] and preflight['status']=='preflight_stopped'
          and preflight['role']=='lapped' and preflight['push_called'] is preflight['lease_written'] is False
          and set(preflight['worker_sha'])==set(roles[:-1]),'R34 preflight')
    for plan,job in zip(plans,jobs,strict=True):
        p,src,remote=job['proof'],job['source'],job['remote']
        role=plan['role']
        check(p['role']==src['role']==role and p['revision']==src['revision']==reg
              and src['protocol']==p['protocol']==rec['protocol']==src['files']['spec34.json']
              and remote['ref']==plan['ref'] and plan['owner']=='maitvng'
              and plan['gpu'] is p['gpu'] is remote['gpu'] is False and 0<p['elapsed']<12*3600
              and remote['private'] and remote['version']==1 and not remote['internet']
              and preflight['observed']<=job['time']<=job['ack'],'R34 worker identity')
        check(hashlib.sha256(json.dumps(src,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
                             ).hexdigest()==p['build'],'R34 signed package')
        if role!='summary':
            check(job['ack']<=jobs[-1]['time'] and remote['sha256']==preflight['worker_sha'][role],
                  'R34 render chronology or program')
    check(plans[-1]['kernels']==[p['ref'] for p in plans[:-1]] and
          plans[-1]['datasets']==[rec[k]['target'] for k in ('prior_stage','stage')],'R34 mounts')


def waveform_evidence(root,cfg,rec,result,reg,registration):
    preflight,_,_=record(root+'/render_preflight.json')
    check(registration==rec['protocol'] and
          preflight['host_before']==hashlib.sha256(git('show',reg+':scripts/v38/round34.py')).hexdigest()
          and preflight['host_after']==hashlib.sha256(git('show','HEAD:scripts/v38/dispatch34_render.py')).hexdigest(),
          'R34 host adapter')
    validate_waveform_schedule(cfg,rec,reg,preflight)
    for tag,bindings in cfg['parent'].items():
        for field,h in bindings.items():
            check(record(BASE+'/'+tag+'/'+field+'.json')[2]==h,'R34 parent '+tag)
    prior={k:record(BASE+'/r32/'+k+'.json') for k in ('protocol','result','receipts')}
    expected={k:v[2] for k,v in prior.items()}
    expected['review']=hashlib.sha256(git('show','HEAD:docs/v38/SELF_REVIEW_R32.md')).hexdigest()
    previous=prior['receipts'][0]
    predecessor=previous['jobs'][-1]['source']
    last=rec['jobs'][-1]
    src,tech=last['source'],result['technical']
    check(tech['passed'] is tech['constructed'] is True and
          tech['prior']==rec['prior']==src['prior']==expected and
          src['r32']=={k:predecessor[k] for k in ('protocol','render','network','prior','manifest','fixed_exports')}
          and tech['network']==rec['network']==cfg['inputs']['fitboth']==src['r32']['network']
          and tech['fixed_exports']==cfg['inputs']['fixed_exports']==src['r32']['fixed_exports']
          and tech['weights']==cfg['weights']==last['proof']['weights']
          and tech['manifest']==src['r32']['manifest']==rec['stage']['manifest']
          and rec['prior_stage']['manifest']==cfg['inputs']['r25_manifest']
          and cfg['inputs']['transport']==previous['transport'],'R34 input linkage')
    check(all(rec[k]==previous[k] and rec[k]['time']<=last['time'] and rec[k]['private']
              and rec[k]['collaborators']==0 for k in ('stage','prior_stage')),'R34 stage reuse')
    check(cfg['control_names']==prior['protocol'][0]['control_names']+['common32','energy34','direct34']
          and len(cfg['control_names'])==207 and cfg['alternatives']==['lapped34']
          and set(result['matched'])=={'lapped34'} and len(result['systems'])==208
          and set(result['systems'])==set(prior['result'][0]['systems'])|set(cfg['renders'])
          and result['coverage']=={k:560 for k in cfg['renders']},'R34 controls')
    check(tech['render']==src['render'] and set(tech['render'])==set(cfg['groups']) and
          len(set(tech['render'].values()))==3,'R34 proof roster')
    for job in rec['jobs'][:-1]:
        p=job['proof']
        check(p['arms']==cfg['groups'][p['role']] and p['probes'] and p['timed_clips']==552
              and len(p['smoke'])==8 and max(p['smoke'].values())<=cfg['technical']['wave']
              and (p['clips'],p['sources'])==(560,80) and p['anchor']==cfg['inputs']['anchor']
              and p['views_sha']==cfg['inputs']['views'] and p['network_sha']==tech['network']
              and p['model_sha']==cfg['inputs']['residual'] and p['versions']==cfg['software']
              and set(p['payload'])=={'pq.json','spectral.json','embeddings.npz','diagnostics.json'}
              and re.fullmatch('[a-f0-9]{64}',tech['render'][p['role']]),'R34 render evidence')
    diag=result['diagnostics']
    check(set(diag['arms'])=={'free29',*cfg['renders']} and
          set(diag['lapped_minus'])=={'free29','energy34','direct34'} and
          all(set(row)=={'clean','base','width','peak_change'} and
              all(x['valid_draws']==10000 and x['omissions']==80 for x in row.values())
              for row in diag['lapped_minus'].values()),'R34 paired diagnostics')


def validate_balance_schedule(cfg,rec,reg,previous):
    roles=['fit','mean','linear','share','summary']
    jobs,plans=rec['jobs'],cfg['compute']['jobs']
    check([p['role'] for p in plans]==roles and len(jobs)==5 and not rec.get('repairs')
          and rec['gpu_seconds']==cfg['compute']['gpu_hours_max']==0 and cfg['compute']['cpu_hours_max']==24
          and cfg['compute']['owners']==['maitvng'],'R35 role roster')
    check(plans[0]['datasets']==[cfg['train']['dataset']] and not plans[0]['kernels']
          and rec['crop_acl']==dict(owner='maitvng',dataset_id=14232926,private=True,collaborators=0),
          'R35 fit mount')
    for job,plan in zip(jobs,plans,strict=True):
        p,src,remote=job['proof'],job['source'],job['remote']
        role=plan['role']
        check(p['role']==src['role']==role and p['revision']==src['revision']==reg
              and p['protocol']==src['protocol']==src['files']['spec35.json']==rec['protocol']
              and remote['ref']==plan['ref'] and plan['owner']=='maitvng' and remote['private']
              and remote['version']==1 and remote['internet'] is False
              and remote['gpu'] is p['gpu'] is plan['gpu'] is False and 0<p['elapsed']<43200
              and job['time']<=job['ack'],'R35 worker identity')
        check(hashlib.sha256(json.dumps(src,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
                             ).hexdigest()==p['build'],'R35 signed package')
        if role!='fit':
            check(jobs[0]['ack']<=job['time'] and src['fit']==rec['fit'],'R35 fit order')
        if role in cfg['groups']:
            check(p['fit']==rec['fit']==src['files']['balance35.json'] and job['ack']<=jobs[-1]['time']
                  and p['arms']==cfg['groups'][role],'R35 renderer')
    check(plans[-1]['kernels']==[j['remote']['ref'] for j in previous['jobs'][:-1]+jobs[1:-1]] and
          plans[-1]['datasets']==[rec[k]['target'] for k in ('prior_stage','stage')],'R35 mounts')


def balance_evidence(root,cfg,rec,result,reg,registration):
    from .audit35 import fit_record,verify_result
    prev=record(BASE+'/r34/receipts.json')[0]
    validate_balance_schedule(cfg,rec,reg,prev)
    fit,*workers,last=rec['jobs']
    early,train_rev,train_sha=record(root+'/training.json')
    check(early==fit_record(reg,cfg,fit,rec['crop_acl']) and early['protocol']==rec['protocol']==registration
          and rec['training']==train_sha and early['fit']==rec['fit'],'R35 training receipt')
    for tag,hashes in cfg['parent'].items():
        for field,h in hashes.items():
            check(record(BASE+'/'+tag+'/'+field+'.json')[2]==h,'R35 parent '+tag)
    tech=result['technical']
    src=last['source']
    check(tech['weights']==last['proof']['weights']==cfg['weights'] and tech['fit']==rec['fit']
          and tech['network']==rec['network']==cfg['inputs']['fitboth']==src['r32']['network']
          and tech['fixed_exports']==cfg['inputs']['fixed_exports']==src['r32']['fixed_exports']
          and tech['render']==src['render'] and len(set(src['render'].values()))==3
          and tech['prior']==src['prior']==rec['prior']==dict(cfg['parent']['r34'],
              review=hashlib.sha256(git('show','HEAD:docs/v38/SELF_REVIEW_R34.md')).hexdigest()),
          'R35 numerical inputs')
    previous=prev['jobs'][-1]['source']
    check(src['r32']==previous['r32'] and src['previous']==previous['render']==cfg['inputs']['previous']
          and tech['manifest']==src['r32']['manifest']==rec['stage']['manifest']
          and cfg['inputs']['r25_manifest']==rec['prior_stage']['manifest']
          and all(rec[k]['private'] and rec[k]['collaborators']==0 and rec[k]['time']<=last['time']
                  for k in ('stage','prior_stage')),'R35 store reuse')
    for job in workers:
        proof=job['proof']
        check(proof['network_sha']==cfg['inputs']['fitboth'] and proof['views_sha']==cfg['inputs']['views']
              and proof['anchor']==cfg['inputs']['anchor'] and proof['model_sha']==cfg['inputs']['residual']
              and proof['probes'] and proof['timed_clips']==552 and (proof['clips'],proof['sources'])==(560,80)
              and len(proof['smoke'])==8 and max(proof['smoke'].values())<=1e-5
              and re.fullmatch('[0-9a-f]{64}',tech['render'][proof['role']]),'R35 render evidence')
    verify_result(result,cfg)
    return train_rev,train_sha


def validate_agreement_schedule(cfg,rec,reg,earlier,prior):
    roles=['uniform','agree','summary']
    jobs,plans=rec['jobs'],cfg['compute']['jobs']
    check([p['role'] for p in plans]==roles and len(jobs)==3 and not rec.get('repairs')
          and 'train' not in cfg and cfg['compute']['private'] and not cfg['compute']['internet']
          and rec['gpu_seconds']==cfg['compute']['gpu_hours_max']==0 and cfg['compute']['cpu_hours_max']==16
          and cfg['compute']['owners']==['maitvng'],'R36 role roster')
    expected=earlier['jobs'][:-1]+prior['jobs'][1:-1]+jobs[:-1]
    check(len(expected)==8 and plans[-1]['kernels']==[j['remote']['ref'] for j in expected] and
          plans[-1]['datasets']==[rec[k]['target'] for k in ('prior_stage','stage')],'R36 mounts')
    check(all(j['ack']<=jobs[-1]['time'] for j in [*expected,prior['jobs'][-1]]),'R36 reduction order')
    for job,plan in zip(jobs,plans,strict=True):
        p,src,remote=job['proof'],job['source'],job['remote']
        role=plan['role']
        check(p['role']==src['role']==role and p['revision']==src['revision']==reg
              and p['protocol']==src['protocol']==src['files']['spec36.json']==rec['protocol']
              and remote['ref']==plan['ref'] and plan['owner']=='maitvng' and remote['private']
              and remote['version']==1 and remote['internet'] is False
              and remote['gpu'] is p['gpu'] is plan['gpu'] is False and 0<p['elapsed']<43200
              and job['time']<=job['ack'],'R36 worker identity')
        check(hashlib.sha256(json.dumps(src,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
                             ).hexdigest()==p['build'],'R36 signed package')
        check('fit' not in src and 'fit' not in p and 'balance35.json' not in src['files']
              and 'scripts/v38/method35.py' not in src['files'],'R36 must not load R35 predictor')
        if role in cfg['groups']:
            check(p['arms']==cfg['groups'][role] and src['network']==cfg['inputs']['fitboth']
                  and 'history36.json' not in src['files'] and not set(plan['kernels'])&set(plans[-1]['kernels']),
                  'R36 renderer')
        else:
            check('history36.json' in src['files'] and 'scripts/v38/method36.py' not in src['files'],
                  'R36 reducer')


def agreement_evidence(root,cfg,rec,result,reg,registration):
    from .audit36 import verify_result
    older=record(BASE+'/r34/receipts.json')[0]
    previous=record(BASE+'/r35/receipts.json')[0]
    validate_agreement_schedule(cfg,rec,reg,older,previous)
    check(rec['protocol']==registration,'R36 registration')
    for tag,hashes in cfg['parent'].items():
        for field,h in hashes.items():
            check(record(BASE+'/'+tag+'/'+field+'.json')[2]==h,'R36 parent '+tag)
    parents=dict(cfg['parent']['r35'])
    last=rec['jobs'][-1]
    for label,path in [('result',BASE+'/r35/result.json'),('receipts',BASE+'/r35/receipts.json'),
                       ('review','docs/v38/SELF_REVIEW_R35.md')]:
        parents[label]=hashlib.sha256(git('show','HEAD:'+path)).hexdigest()
        date=git('log','-1','--format=%cI','--',path).decode().strip()
        check(datetime.fromisoformat(date)<=datetime.fromisoformat(last['time']),'R35 evidence after R36 reduction')
    tech=result['technical']
    src=last['source']
    original=previous['jobs'][-1]['source']
    check(tech['weights']==last['proof']['weights']==cfg['weights'] and
          tech['network']==rec['network']==cfg['inputs']['fitboth']==src['r32']['network'] and
          tech['fixed_exports']==cfg['inputs']['fixed_exports']==src['r32']['fixed_exports'] and
          tech['prior']==src['prior']==rec['prior']==parents and
          tech['render']==src['render'] and len(set(src['render'].values()))==2 and
          tech['previous']==dict(r34=src['r34'],r35=src['r35']) and
          src['r34']==original['previous']==older['jobs'][-1]['source']['render']==cfg['inputs']['previous']
          and src['r35']==original['render'] and src['r32']==original['r32'],'R36 prior bindings')
    check(tech['manifest']==src['r32']['manifest']==rec['stage']['manifest'] and
          cfg['inputs']['r25_manifest']==rec['prior_stage']['manifest'] and
          all(rec[k]['private'] and rec[k]['collaborators']==0 and rec[k]['time']<=last['time']
              for k in ('stage','prior_stage')),'R36 store reuse')
    for job in rec['jobs'][:-1]:
        p=job['proof']
        check(p['network_sha']==cfg['inputs']['fitboth'] and p['views_sha']==cfg['inputs']['views']
              and p['anchor']==cfg['inputs']['anchor'] and p['model_sha']==cfg['inputs']['residual']
              and p['versions']==cfg['software'] and p['probes'] and p['timed_clips']==552
              and (p['clips'],p['sources'])==(560,80) and len(p['smoke'])==8
              and max(p['smoke'].values())<=1e-5 and re.fullmatch('[0-9a-f]{64}',tech['render'][p['role']]),
              'R36 render evidence')
    verify_result(result,cfg)


def entries(through=None):
    lease=git('show','HEAD:docs/v38/LEASE.md').decode().splitlines()
    paths=git('ls-tree','-r','--name-only','HEAD','--',BASE).decode().splitlines()
    roots=sorted({p.rsplit('/',1)[0] for p in paths
                  if re.fullmatch(BASE+r'/(?:r0[6-9]|r[1-9]\d+|screen\d+)/result\.json',p)})
    holds={p.rsplit('/',1)[0] for p in paths if p==BASE+'/r12/parity.json' and
           record(p)[0]['status']=='technical_hold'}
    check(not holds.intersection(roots),'Technical hold also reported as a scored round')
    roots=sorted([*roots,*holds])
    if through:
        check(re.fullmatch(r'r[0-9]{2,}',through) and BASE+'/'+through in roots,'Missing completed round')
        roots=[r for r in roots if r.split('/')[-1].startswith('screen') or
               int(r.split('/')[-1][1:])<=int(through[1:])]
    seen=set()
    for root in roots:
        name=root.split('/')[-1]
        kind='detector' if name.startswith('screen') else ('diagnostic' if name in ('r09','r14','r19','r22','r24','r25','r27','r30','r33') else 'restoration')
        screen=kind=='detector'
        if name=='screen03':
            kind='routing_parity'
        if name=='screen04':
            kind='activation_parity'
        if name=='screen05':
            kind='linear_parity'
        if name=='screen06':
            kind='spectral_parity'
        if name=='screen07':
            kind='panel_parity'
        if name=='screen08':
            kind='marginal_parity'
        if name=='screen19':
            kind='output_binding'
        if name=='screen23':
            kind='shape_command'
        if name=='screen22':
            kind='fresh_guard_parity'
        if name=='screen21':
            kind='mel_response'
        if name=='screen20':
            kind='lapped_stereo'
        if name=='screen18':
            kind='shared_phase'
        if name=='screen17':
            kind='cohort_routing'
        if name=='screen16':
            kind='stereo_roundtrip'
        if name=='screen15':
            kind='covariance_parity'
        if name=='screen14':
            kind='two_endpoint_parity'
        if name=='screen13':
            kind='input_guard_parity'
        if name=='screen09':
            kind='sparse_guard_parity'
        if name=='screen12':
            kind='flatness_parity'
        if name=='screen11':
            kind='fraction_rank_audit'
        if name=='screen10':
            kind='aggregate_audit'
        hold = root in holds
        if hold:
            kind = 'technical_hold'
        recname='parity.json' if hold else ('receipt.json' if screen or name in ('r22','r24','r25','r27','r30','r33') else 'receipts.json')
        precheck=None
        filename='preflight.json' if name=='screen21' else 'protocol.json'
        if name in ('screen03','screen07','r19','r33'):
            precheck=precheck_entry(root,lease)
            seen.add(precheck['owner']+'/'+precheck['slug'])
            filename='repair.json'
            yield precheck
        cfg,reg,registration=record(root+'/'+filename)
        rec,proofrev,proofsha=record(root+'/'+recname)
        result,revision,sha=(rec,'','') if hold else record(root+'/result.json')
        check(rec['protocol_commit']==reg and result['protocol']==registration,name+' registration')
        check(cfg.get('id',cfg.get('run_id'))==name,name+' identifier')
        registered=datetime.fromisoformat(git('log','-1','--format=%cI',reg).decode().strip())
        check(datetime.fromisoformat(cfg['registered_vn'])<=registered,name+' registration date')
        systems=rec.get('jobs',[rec])
        repairs=rec.get('repairs',[])
        if repairs:
            fix,fix_rev,fix_hash=record(root+'/repair.json')
            check(fix['protocol']==registration, 'repair parent')
            for report in repairs:
                check(report['proof']['revision']==fix_rev and report['proof']['registration']==fix_hash,
                      'repair registration')
            if hold:
                check(len(repairs)==3 and all(not j['proof']['accepted'] and j['proof']['scored']==0
                      and not j['proof']['corrected'] for j in repairs),'Unresolved repair evidence')
                check(rec['accepted_attempt'] is None and rec['repair']==fix_hash and
                      rec['repair_commit']==fix_rev,'Hold binding')
                check([j['proof']['role'] for j in systems]==cfg['renders'],'Missing original waveform')
                systems=systems+repairs
            else:
                systems=systems[:-1]+repairs+systems[-1:]
        # Reconcile actual jobs and rejected intents without counting HTTP failures as runs.
        refs={row.get('remote',row)['ref'] for row in systems}
        corrected_refs={}
        roles={'r16':('onlyx16',),'r21':('mean21',),'r23':('sum23','log23')}.get(name,())
        if name=='r23':
            check(set(rec['amendments'])==set(roles),'R23 missing repair')
        for role in roles:
            failed,failed_rev,failed_hash=record(root+'/failure_'+role+'.json')
            fix,fix_rev,fix_hash=record(root+'/repair_'+role+'.json')
            first=failed['remote']
            old=first['ref']
            check(failed['protocol']==fix['parent']==registration and failed['revision']==fix['registration']==reg,
                  name+' repair parent')
            check(fix['old_ref']==old and fix['old_hash']==first['sha256'] and fix['build']==failed['build'],
                  name+' failed job')
            check(failed['scored']==failed['output_files']==0 and failed['worker_seconds'] is None and
                  failed['status']=='ERROR' and first['private'] and not first['gpu'] and not first['internet'] and
                  first['version']==1 and old not in refs|seen,name+' pre-scoring hold')
            check(registered<=datetime.fromisoformat(failed['lease'])<=datetime.fromisoformat(failed['acknowledged'])
                  <=datetime.fromisoformat(failed['checked'])<=datetime.fromisoformat(fix['registered_vn']),
                  name+' failure chronology')
            check(sum(old+' · ' in x and failed['lease'] in x and first['sha256'] in x for x in lease)==1,
                  name+' original execution lease')
            if name=='r21':
                spectral,_,_=record(BASE+'/screen06/receipt.json')
                signal=dict(ref=spectral['remote']['ref'],job_sha=spectral['remote']['sha256'],
                            acknowledged=spectral['acknowledged'])
                paused,_,hold_sha=record(root+'/dispatch_hold.json')
                check(paused['parent']==registration and paused['amendment']==fix_hash and
                      paused['checked']<next(c['time'] for c in systems if c['proof']['role']=='mean21')
                      and paused['mean21']['remote']==dict(ref=fix['ref'],sha256=fix['new_hash']),
                      'R21 denial history')
                check_admission(paused['mean21'],lease,signal)
                for card in systems:
                    if card.get('service_evidence'):
                        verify_render_admission(card,root,hold_sha,lease,paused)
                    if card.get('admission'):
                        check_admission(card,lease,signal)
                denial=failed['rejected']
                check(denial['http']==429 and denial['ref']==old and denial['job_sha']==first['sha256']
                      and failed['rejected_lease']<=denial['time']<=failed['lease']
                      and sum(old+' · CPU' in x and failed['rejected_lease'] in x and first['sha256'] in x
                              for x in lease)==1,'R21 original request denial')
                check(failed['first_index']==0 and failed['observed']!=failed['expected']
                      and failed['expected_manifest']==cfg['inputs']['paired_exports'],'R21 stop before scoring')
            if name=='r23':
                paused,_,hold_hash=record(root+'/dispatch_hold.json')
                check(fix['hold']==hold_hash and paused['protocol']==registration
                      and failed['first_index']==0 and failed['expected_manifest']==cfg['inputs']['paired_exports']
                      and failed['network']==fix['network']==cfg['inputs']['fitboth']
                      and failed['observed']!=failed['expected'],'R23 pre-score failure')
                original=record(BASE+'/r21/failure_mean21.json')[0]
                check(all(failed[k]==original[k] for k in ('observed','expected','first_index','expected_manifest')),
                      'R23 earlier failure comparison')
            if name=='r23' and role=='log23':
                check(fix['earlier_repair']==rec['amendments']['sum23']['amendment'],'R23 repair chain')
                logjob=failed
                event=failed['capacity']
                check(logjob['remote']['ref']==paused['ref'] and event['denials']==hold_hash and
                      event['prior_requests']==len(paused['requests'])==2 and
                      paused['job_sha']==logjob['remote']['sha256'] and paused['checked']<logjob['lease'],
                      'R23 rejection binding')
                for retry,request in enumerate(paused['requests'],1):
                    reject=request['refused']
                    check(reject['attempt']==retry and reject['http']==429 and reject['ref']==paused['ref']
                          and reject['job_sha']==paused['job_sha'] and request['lease']<=reject['time']<=paused['checked']
                          and sum(request['lease'] in line and paused['ref'] in line and paused['job_sha'] in line
                                  for line in lease)==1,'R23 rejected request')
                if event['basis']=='reduced_occupancy':
                    check(event['cpu_active']<min(c['cpu'] for c in paused['requests']),'R23 lower occupancy')
                else:
                    admitted,=[c for c in systems if c['remote']['ref']==event['admission']]
                    check(event['basis']=='admitted_identical_inputs'
                          and admitted['proof']['role'] in cfg['renders'] and admitted['proof']['role']=='sum23'
                          and paused['checked']<admitted['ack']==event['admitted_at']<=logjob['lease'],
                          'R23 fresh admission')
            binding=rec['amendments'][role] if name=='r23' else rec
            reserve=3600*len(roles)
            check(binding['failure']==fix['failure']==failed_hash and binding['amendment']==fix_hash and
                  fix['ref'] in refs and rec['unmetered_reserve_seconds']==reserve and
                  rec['cpu_worker_wall_seconds']+reserve<cfg['compute']['cpu_hours_max']*3600,name+' repair binding')
            if name=='r23':
                check(fix['reserve_seconds']==3600 and fix['attempt']==1 and fix['ref']==old[:-1]+'2'
                      and first['ref']==failed['owner']+'/sc203-v38-r23-'+role+'-r1','R23 recovery lineage')
            corrected_refs[fix['ref']]=('repair_'+role+'.json',fix_rev,fix_hash)
            replacement,=[j for j in systems if j['remote']['ref']==fix['ref']]
            check(replacement['proof']['role']==failed['role']==fix['role']==role and
                  replacement['proof']['network_sha']==(failed['network'] if name in ('r16','r23') else None) and
                  replacement['remote']['sha256']==fix['new_hash'] and
                  replacement['proof']['build']==failed['build'],name+' model or package changed')
            seen.add(old)
            refs.add(old)
            yield dict(run_id=name,scope='base_export_error',owner=failed['owner'],slug=old.split('/')[-1],
                       lease_vn=failed['lease'],ack_vn=failed['acknowledged'],cpu_worker_seconds='',gpu_seconds=0,
                       protocol_path=root+'/protocol.json',protocol_commit=reg,protocol_sha256=registration,
                       kernel_sha256=first['sha256'],package_build_sha256=failed['build'],
                       split_sha256=cfg['data']['split_sha'],roster_sha256=cfg['data']['metadata_registry'],
                       baseline_checkpoint_sha256=cfg['model']['checkpoint_sha256'],baseline_seed=cfg['model']['seed'],
                       bootstrap_seed='',weights_sha256='',receipt_path=root+'/failure_'+role+'.json',
                       receipt_commit=failed_rev,receipt_sha256=failed_hash,result_commit='',result_sha256='')
        if precheck:
            refs.add(precheck['owner']+'/'+precheck['slug'])
            check(cfg['repair']['failure']==rec['prior_error']==precheck['receipt_sha256']
                  and cfg['repair']['original' if name=='r33' else 'protocol']==precheck['protocol_sha256'],name+' repair provenance')
        denied=set()
        for allocation in rec.get('allocations',[]):
            for refused in allocation.get('rejections',[]):
                check(refused['http']==429 and refused['ref']==allocation['original_ref'],
                      'Unsupported reservation outcome')
                denied.add(refused['ref'])
        listed={m.group(1) for line in lease
                if (m:=re.match(r'^- [\dT:+-]+ ([\w-]+/sc203-v38-'+name+r'-[\w-]+) · ',line))}
        check(not refs&denied and listed==refs|denied,name+' lease coverage')
        if name=='screen03':
            check(result['stage']==kind and not result['performance_scored'] and result['proposed'] is None
                  and rec['proof']['meta']==cfg['cue_sha256'] and rec['remote']['ref']==cfg['compute']['ref'],
                  'screen03 is a decision-only check')
        if name=='screen22':
            from .screen22_audit import verify_result
            check(cfg['stage']==kind and cfg['compute']==dict(owners=['maitvng'],
                  ref='maitvng/sc203-v38-screen22-r1',jobs=1,cpu_hours_max=1,gpu_hours_max=0,
                  private=True,internet=False,kernel_sources=[],dataset_sources=[]),'screen22 scope')
            check(rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg
                  and rec['proof']['payload']==sha and rec['proof']['role']==kind
                  and rec['proof']['elapsed']==rec['cpu_worker_wall_seconds']<=3600,'screen22 execution')
            check(set(cfg['parents'])=={'screen13','screen19'},'screen22 parents')
            for parent in cfg['parents']:
                for key in ('protocol','receipt','result'):
                    check(cfg['parents'][parent][key]==record(BASE+'/'+parent+'/'+key+'.json')[2],
                          'screen22 provenance')
            path='docs/v38/SELF_REVIEW_SCREEN22_DESIGN.md'
            check(hashlib.sha256(git('show',reg+':'+path)).hexdigest()==cfg['review'],'screen22 design')
            check(cfg['payload']['scripts/v37/frozen_stats.py']==
                  record(BASE+'/screen13/protocol.json')[0]['payload']['scripts/v37/frozen_stats.py'],
                  'screen22 fixed statistics')
            check(set(cfg['generator'])=={'scripts/extension/v5_plan_dev_stats.py',
                  'scripts/v37/build_recovery.py'},'screen22 generator')
            for path,h in {**cfg['payload'],**cfg['generator']}.items():
                if path not in ('plans.json','scripts/v37/frozen_stats.py'):
                    check(hashlib.sha256(git('show',reg+':'+path)).hexdigest()==h,'screen22 code')
            check(verify_result(result,cfg,registration) is result['passed'],'screen22 technical result')
        if name=='screen23':
            from .screen23_audit import verify_result
            check(cfg['stage']==kind and cfg['compute']==dict(owners=['maitvng'],
                  ref='maitvng/sc203-v38-screen23-r1',jobs=1,cpu_hours_max=1,gpu_hours_max=0,
                  private=True,internet=False,kernel_sources=[],dataset_sources=[]),'screen23 scope')
            p=rec['proof']
            check(p['meta']==cfg['clean_manifest']==cfg['payload']['plans.json'] and
                  rec['remote']['ref']==cfg['compute']['ref'] and p['revision']==reg and
                  p['payload']==sha and p['protocol']==registration and p['role']==kind and
                  p['elapsed']==rec['cpu_worker_wall_seconds']<=3600,'screen23 receipt')
            check(set(cfg['parent'])=={'protocol','preflight','result','receipt'},'screen23 parents')
            for key,h in cfg['parent'].items():
                check(record(BASE+'/screen21/'+key+'.json')[2]==h,'screen23 prior check')
            earlier=record(BASE+'/screen21/preflight.json')[0]
            check(earlier['plans']==cfg['plans'] and all(cfg['payload'].get(k)==v for k,v in
                  earlier['payload'].items()),'screen23 synthetic inputs')
            for key,path in [('review','docs/v38/SELF_REVIEW_SCREEN23_DESIGN.md'),
                             ('derivation','learn/v38_63_bounded_shape.md')]:
                check(hashlib.sha256(git('show',reg+':'+path)).hexdigest()==cfg[key],'screen23 rationale')
            for path,h in cfg['payload'].items():
                if path!='plans.json':
                    check(hashlib.sha256(git('show',reg+':'+path)).hexdigest()==h,'screen23 code')
            check(verify_result(result,cfg,registration) is result['passed'],'screen23 technical decision')
        if name=='screen21':
            from .screen21_audit import verify_result,verify_preflight
            draft,initial_rev,initial_hash=record(root+'/protocol.json')
            check(initial_rev==reg,'screen21 drafts published together')
            verify_preflight(cfg,draft,initial_hash)
            check(cfg['stage']==kind and cfg['seed']==42 and cfg['compute']['jobs']==1
                  and cfg['compute']['owners']==['maitvng'] and cfg['compute']['private']
                  and not cfg['compute']['internet'] and cfg['compute']['gpu_hours_max']==0
                  and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref']=='maitvng/sc203-v38-screen21-r1'
                  and rec['proof']['revision']==reg and rec['proof']['payload']==sha
                  and rec['proof']['elapsed']==rec['cpu_worker_wall_seconds']<=3600,'screen21 scope')
            for key in ('protocol','result','receipt'):
                check(cfg['parent'][key]==record(BASE+'/screen16/'+key+'.json')[2],'screen21 parent')
            for key,p in [('review','docs/v38/SELF_REVIEW_SCREEN21_DESIGN.md'),
                          ('derivation','learn/v38_60_band_response.md')]:
                check(hashlib.sha256(git('show',reg+':'+p)).hexdigest()==cfg[key],'screen21 design')
            for path,h in cfg['payload'].items():
                if path!='plans.json':
                    check(hashlib.sha256(git('show',reg+':'+path)).hexdigest()==h,'screen21 code')
            check(verify_result(result,cfg,registration) is result['passed'],'screen21 technical result')
        if name=='screen20':
            check(result['stage']==cfg['stage']==kind and result['constructed_only'] is True
                  and result['performance_scored'] is False and result['proposed'] is None
                  and cfg['split']=='constructed' and cfg['compute']['jobs']==1
                  and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref']=='maitvng/sc203-v38-screen20-r1'
                  and rec['proof']['revision']==reg and cfg['seed']==42,'screen20 scope')
            for key in ('protocol','result','receipt'):
                check(cfg['parent'][key]==record(BASE+'/screen16/'+key+'.json')[2],'screen20 parent')
            check([[c['kind'],c['n']] for c in result['cases']]==cfg['plans']
                  and len(result['cases'])==12 and cfg['modes']==['energy','direct','lapped']
                  and len(result['probes'])==5 and cfg['block']==512,'screen20 coverage')
            for c in result['cases']:
                check(set(c['rows'])==set(cfg['modes']) and all(q['blocks']==c['n']//512 for q in
                      c['rows'].values()),'screen20 complete blocks')
            check(result['passed'] is (all(result['probes'].values()) and
                  all(row['passed'] for row in result['cases'])),'screen20 decision')
        if name=='screen19':
            check(result['stage']==cfg['stage']==kind and result['constructed_only'] is True
                  and result['performance_scored'] is False and result['proposed'] is None
                  and cfg['split']=='constructed' and cfg['compute']['jobs']==1
                  and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['plan']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg
                  and cfg['trial']==record(BASE+'/r31/protocol.json')[2], 'output binding scope')
            for key in ('protocol','result','receipt'):
                check(cfg['parent'][key]==record(BASE+'/screen17/'+key+'.json')[2],'routing checks')
            check([[c['sources'],c['fields']] for c in result['cases']]==cfg['fixtures']==[[11,2],[81,18],[19,512]]
                  and result['passed'] is True and len(set(cfg['invalid_cases']))==15,'output coverage')
            for c in result['cases']:
                size=c['sources']*7
                check((c['direct'],c['routes'],c['policies'])==(61,141,202) and c['clips']==size
                      and c['low']==size-size//3 and c['checked']==size*c['fields']*202
                      and c['rejected']==cfg['invalid_cases'] and c['passed'] is True,'column checks')
        if name=='screen18':
            check(result['stage']==cfg['stage']==kind and result['constructed_only'] is True
                  and result['performance_scored'] is False and result['proposed'] is None
                  and cfg['split']=='constructed' and cfg['compute']['jobs']==1
                  and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg,
                  'shared phase scope')
            for key in ('protocol','result','receipt'):
                check(cfg['parent'][key]==record(BASE+'/screen16/'+key+'.json')[2],'phase fixture binding')
            modes=['fixed','joint','mirror','independent']
            cases=result['cases']
            check([[c['kind'],c['n']] for c in cases]==cfg['plans'] and len(cases)==12
                  and list(result['probes'])==cfg['modes']==modes
                  and all(list(c['modes'])==modes for c in cases)
                  and all(c['passed'] is (c['chord']<=cfg['pre'] and c['replay']<=cfg['wave']
                          and all(v['passed'] for v in c['modes'].values())) for c in cases)
                  and result['passed'] is (all(result['probes'].values()) and all(c['passed'] for c in cases)),
                  'phase coverage')
        if name=='screen17':
            check(result['stage']==kind and result['constructed_only'] is True and
                  result['performance_scored'] is False and result['proposed'] is None and
                  cfg['split']=='constructed' and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg
                  and cfg['registration']=={t:record(BASE+'/'+t+'/protocol.json')[2] for t in ('r23','r29')},
                  'fresh routing scope')
            check([(c['run'],c['sources']) for c in result['cases']]==
                  [(t,n) for t in ('r23','r29') for n in (12,80,114)] and result['passed'] is True,
                  'fresh routing coverage')
            for c in result['cases']:
                size=c['sources']*7
                counts=(50,139,189) if c['run']=='r23' else (52,141,193)
                check((c['direct'],c['routes'],c['policies'])==counts and c['clips']==size
                      and c['plan']==cfg['panels'][c['run']] and c['checked']==2*size*counts[2]
                      and c['split_disagreements']=={'R1_matched_k0':size,'R1_matched_k5':size}
                      and c['rejected']==cfg['invalid_cases'] and c['passed'] is True,'key and shard checks')
        if name=='screen16':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and cfg['split']=='constructed'
                  and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg
                  and not rec['proof']['gpu'],'stereo roundtrip scope')
            for key in ('protocol','result','receipt'):
                check(cfg['parent'][key]==record(BASE+'/screen15/'+key+'.json')[2],'covariance inputs')
            cases=result['cases']
            check([[c['kind'],c['n']] for c in cases]==cfg['plans'] and len(cases)==12
                  and all(list(c['modes'])==cfg['modes']==['free','constant','projected'] for c in cases)
                  and all(c['passed'] is all(row['passed'] for row in c['modes'].values()) for c in cases)
                  and result['passed'] is all(c['passed'] for c in cases),'roundtrip coverage')
        if name=='screen15':
            check(result['stage']==kind and result['constructed_only'] is True
                  and result['performance_scored'] is False and result['proposed'] is None
                  and cfg['split']=='constructed' and cfg['compute']['jobs']==1
                  and cfg['compute']['dataset_sources']==cfg['compute']['kernel_sources']==[]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg
                  and rec['proof']['gpu'] is False,'covariance scope')
            cases=result['cases']
            check([[c['kind'],c['count']] for c in cases]==cfg['plans'] and len(cases)==15
                  and result['passed'] is (all(c['ok'] for c in cases) and result['rejected']==cfg['invalid']),
                  'covariance fixture ledger')
            check(all(max(c['errors'].values())<=cfg['tolerance'] and c['cast']<=cfg['cast_tolerance']
                      for c in cases if c['ok']),'covariance errors')
        if name=='screen12':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and rec['proof']['meta']==cfg['clean_manifest']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg,
                  'flatness check scope')
            check([v['kind'] for v in result['cases']]==cfg['plans'] and len(result['cases'])==12,
                  'flatness cases')
        if name=='screen11':
            check(result['stage']==kind and result['passed'] and not result['performance_scored'] and
                  result['proposed'] is None and len(result['cases'])==8 and
                  rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json'] and
                  rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['revision']==reg,'rank audit')
            for key in ('protocol','receipt','result'):
                check(result['parent'][key]==cfg['parent'][key]==record(BASE+'/r22/'+key+'.json')[2],
                      'rank audit parent')
        if name=='screen10':
            check(result['stage']==kind and not result['performance_scored'] and result['proposed'] is None and
                  result['constructed'] and not rec['remote']['gpu'] and not rec['proof']['gpu'] and
                  rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['meta']==cfg['clean_manifest'],
                  'aggregate scope')
            check(set(result['panels'])==set(cfg['panels']) and len(result['panels'])==9 and
                  all(v['points']==cfg['panels'][k]['points'] for k,v in result['panels'].items()),
                  'aggregate coverage')
            for k,v in cfg['panels'].items():
                path='docs/v38/paper/generated/'+k+'_policies.csv'
                check(hashlib.sha256(git('show',cfg['report_commit']+':'+path)).hexdigest()==v['csv_sha256'],
                      'aggregate source CSV')
        if name=='screen13':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and rec['proof']['revision']==reg
                  and cfg['registration']==record(BASE+'/r26/protocol.json')[2]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'],'input guard scope')
            check(len(result['cases'])==3 and [r['sources'] for r in result['cases']]==cfg['sizes']
                  and all(r['systems']==183 and r['input_columns']==1 and r['immutable'] and
                          r['rejected']==cfg['invalid_cases'] and r['ratios_checked']==105 and
                          r['fields_checked']==2745 and r['draws']==10000 for r in result['cases']),
                  'input guard coverage')
        if name=='screen14':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and cfg['registration']==record(BASE+'/r28/protocol.json')[2]
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['remote']['ref']==cfg['compute']['ref'],'two-endpoint scope')
            check(len(result['cases'])==3 and [v['sources'] for v in result['cases']]==cfg['sizes']
                  and all(v['systems']==182 and v['routes']==141 and v['direct']==41 and v['immutable']
                  and v['fields']==2730 and v['ratios']==30 and v['draws']==10000 and
                  v['rejected']==cfg['invalid_cases'] for v in result['cases']),'two-endpoint coverage')
        if name=='screen09':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and not rec['remote']['gpu'] and not rec['proof']['gpu']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['meta']==cfg['clean_manifest'],
                  'sparse guard scope')
            check(len(result['cases'])==6 and all(v['draws']==10000 and v['routes']==139 and
                  v['rejected']==cfg['invalid_cases'] and v['sizes']==[0,9,10,14,7] for v in result['cases']),
                  'sparse guard coverage')
            for run,sha256 in cfg['registrations'].items():
                check(sha256==record(BASE+'/'+run+'/protocol.json')[2],'sparse guard panel')
        if name=='screen08':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and not rec['remote']['gpu'] and not rec['proof']['gpu']
                  and rec['remote']['ref']==cfg['compute']['ref'] and rec['proof']['meta']==cfg['clean_manifest'],
                  'marginal arithmetic scope')
            check(cfg['prior_panel']==record(BASE+'/screen07/result.json')[2] and
                  cfg['r21_protocol']==record(BASE+'/r21/protocol.json')[2],'marginal reference')
            check(len(result['cases'])==2 and len(result['scaling'])==9 and
                  all(v['systems']==184 and v['direct']==45 and v['routed']==139 and
                      v['draws']==10000 and v['rejected']==cfg['invalid_cases'] for v in result['cases']),
                  'marginal coverage')
        if name=='screen07':
            check(result['stage']==kind and result['constructed_only'] and not result['performance_scored']
                  and result['proposed'] is None and len(result['cases'])==8 and not rec['remote']['gpu']
                  and rec['remote']['ref']==cfg['compute']['ref'] and not rec['proof']['gpu']
                  and rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json'],
                  'constructed panel scope')
            check({row['panel'] for row in result['cases']}==set(cfg['panel_digests'].values()) and
                  all(row['draws']==10000 and row['routed']==139 and row['rejected']==cfg['invalid_cases']
                      for row in result['cases']),'panel parity coverage')
        if name=='screen06':
            check(result['stage']==kind and not result['performance_scored'] and result['proposed'] is None
                  and (result['clips'],result['recordings'],result['local_rules'])==(560,80,133)
                  and rec['proof']['meta']==cfg['clean_manifest'] and rec['remote']['ref']==cfg['compute']['ref']
                  and not rec['remote']['gpu'] and not rec['proof']['gpu'],'spectral scope')
        if name=='screen05':
            check(result['stage']==kind and result['constructed_only'] and result['passed'] and
                  not result['performance_scored'] and result['proposed'] is None and
                  rec['proof']['meta']==cfg['clean_manifest'] and rec['remote']['ref']==cfg['compute']['ref']
                  and not rec['remote']['gpu'] and not rec['proof']['gpu'],'linear check scope')
        if name=='screen04':
            check(result['stage']==kind and not result['performance_scored'] and result['proposed'] is None
                  and rec['proof']['meta']==cfg['clean_manifest'] and rec['remote']['ref']==cfg['compute']['ref']
                  and rec['remote']['gpu'] and rec['proof']['gpu'],'activation replay scope')
            check(rec['gpu_seconds']==rec['proof']['elapsed']<=3600*cfg['compute']['gpu_hours_max']
                  and rec['gpu_free']>=cfg['compute']['minimum_quota'],'activation replay budget')
            check(rec['prior']==cfg['screen03_result']==record(BASE+'/screen03/result.json')[2],'prior check')
        if name=='r26':
            early,_,early_hash=record(root+'/training.json')
            check(len(systems)==3 and [x['proof']['role'] for x in systems]==['fit','render','summary'],
                  'R26 stage order')
            check([x['remote']['ref'] for x in systems]==[t['ref'] for t in cfg['compute']['jobs']] and
                  [x['remote']['gpu'] for x in systems]==[True,False,False],'R26 assignment')
            fit,render,summary=systems
            check(early['jobs']==[fit] and early['protocol_commit']==reg and rec['training']==early_hash
                  and early['protocol']==registration,'R26 training provenance')
            check(early['gpu_seconds']==rec['gpu_seconds']==fit['proof']['elapsed'] and
                  0<rec['gpu_seconds']<3600*cfg['compute']['gpu_hours_max'],'R26 GPU budget')
            check(fit['proof']['initial_identity'] and fit['proof']['exact_reload'] and
                  all(fit['proof'][k]==cfg['train'][k] for k in ('parameters','seed','samples_sha',
                      'train_sha','epochs','steps','clips')),'R26 training identity')
            check(early['network']==rec['network']==fit['proof']['payload']==render['proof']['network_sha']
                  ==result['technical']['network']==summary['source']['network'],'R26 weight binding')
            acl=rec['permissions']
            check(acl==early['permissions'] and acl[2]['time']<=fit['time']<=fit['ack']<=acl[3]['time']
                  and acl[-1]['time']<=render['time'] and acl[-1]['http']==403 and not acl[-1]['can_read']
                  and acl[-2]['readers']==0,'R26 temporary access')
            check(render['proof']['payload']==result['technical']['render']==summary['source']['render']
                  and rec['stage']['manifest']==summary['source']['manifest']==result['technical']['manifest']
                  and rec['stage']['private'] and rec['stage']['collaborators']==0
                  and render['ack']<=rec['stage']['time']<=summary['time'],'R26 arrays')
            check(result['technical']['weights']==cfg['weights']==summary['proof']['weights'] and
                  cfg['alternatives']==['blend26'] and len(cfg['control_names'])==182 and
                  set(result['matched'])=={'blend26'},'R26 panel')
            for parent,binding in cfg['parent'].items():
                for key,value in binding.items():
                    check(record(BASE+'/'+parent+'/'+key+'.json')[2]==value,'R26 parent binding')
        if name=='r36':
            agreement_evidence(root,cfg,rec,result,reg,registration)
        if name=='r35':
            train_rev,train_sha=balance_evidence(root,cfg,rec,result,reg,registration)
        if name=='r34':
            waveform_evidence(root,cfg,rec,result,reg,registration)
        if name=='r32':
            check([j['proof']['role'] for j in systems]==['shared','separate','summary'] and
                  [j['remote']['ref'] for j in systems]==reduction_refs(name,cfg,rec,registration,lease)
                  and all(j['proof']['revision']==reg and j['proof']['elapsed']<12*3600 for j in systems),
                  'R32 scheduling')
            shared,independent,summary=systems
            tech=result['technical']
            previous=record(BASE+'/r31/protocol.json')[0]
            check(cfg['control_names']==previous['control_names']+['joint31','mirror32','separate32']
                  and len(cfg['control_names'])==204 and cfg['alternatives']==['common32']
                  and set(result['matched'])=={'common32'} and len(result['systems'])==205
                  and set(result['systems'])==set(cfg['control_names'])|{'common32'}
                  and result['coverage']=={k:560 for k in cfg['renders']},'R32 controls')
            check(tech['passed'] and tech['weights']==cfg['weights']==summary['proof']['weights']
                  and tech['fixed_exports']==summary['source']['fixed_exports']
                  and re.fullmatch('[0-9a-f]{64}',tech['fixed_exports'])
                  and rec['network']==cfg['inputs']['fitboth']==tech['network']==summary['source']['network']
                  and rec['prior']==tech['prior']==summary['source']['prior']
                  and set(tech['prior'])=={'r29','r31'},'R32 linkage')
            for parent,binding in cfg['parent'].items():
                for key,value in binding.items():
                    check(record(BASE+'/'+parent+'/'+key+'.json')[2]==value,'R32 parent')
            for tag,item in tech['prior'].items():
                for key in ('protocol','result','receipts'):
                    check(item[key]==record(BASE+'/'+tag+'/'+key+'.json')[2],'R32 prerequisite '+key)
                check(item['manifest']==record(BASE+'/'+tag+'/receipts.json')[0]['stage']['manifest']
                      and item['review']==hashlib.sha256(git('show','HEAD:docs/v38/SELF_REVIEW_'+tag.upper()+'.md')).hexdigest(),
                      'R32 reviewed inputs')
            for job in (shared,independent):
                p=job['proof']
                role=p['role']
                check(p['arms']==cfg['groups'][role] and p['probes'] and len(p['smoke'])==8 and
                      max(p['smoke'].values())<=cfg['technical']['wave'] and p['clips']==560 and p['sources']==80
                      and p['model_sha']==cfg['inputs']['residual'] and p['anchor']==cfg['inputs']['anchor']
                      and p['views_sha']==cfg['inputs']['views'] and p['network_sha']==tech['network']
                      and p['payload']==tech['render'][role]==summary['source']['render'][role]
                      and job['ack']<=rec['stage']['time'],'R32 rendering')
            check(rec['stage']['manifest']==summary['source']['manifest']==tech['manifest']
                  and rec['stage']['private'] and rec['stage']['collaborators']==0 and rec['stage']['files']==9
                  and rec['stage']['time']<=summary['time'],'R32 private reduction')
            diag=result['diagnostics']
            check(set(diag['arms'])=={'free29',*cfg['renders']} and
                  set(diag['common_minus'])=={'free29','mirror32','separate32'} and
                  all(x['valid_draws']==10000 and x['omissions']==80
                      for row in diag['common_minus'].values() for x in row.values()),'R32 paired checks')
        if name=='r31':
            early,_,early_hash=record(root+'/training.json')
            check(len(systems)==4 and [x['proof']['role'] for x in systems]==['fit','local','joint','summary']
                  and [x['remote']['ref'] for x in systems]==reduction_refs(name,cfg,rec,registration,lease)
                  and [x['remote']['gpu'] for x in systems]==[True,False,False,False]
                  and all(j['proof']['revision']==reg for j in systems),'R31 assignment')
            fit,left,right,summary=systems
            check(early['jobs']==[fit] and early['protocol_commit']==reg and rec['training']==early_hash
                  and early['protocol']==registration and early['gpu_seconds']==rec['gpu_seconds']==fit['proof']['elapsed']
                  and 0<rec['gpu_seconds']<3600*cfg['compute']['gpu_hours_max'],'R31 training provenance')
            check(fit['proof']['exact_reload'] and fit['proof']['parameters']==26457 and
                  all(fit['proof'][k]==cfg['train'][k] for k in ('parameters','seed','samples_sha','train_sha',
                      'epochs','steps','clips','permutation_sha')),'R31 training identity')
            tech=result['technical']
            check(early['network']==rec['network']==fit['proof']['payload']==tech['network']==summary['source']['network']
                  and tech['passed'] and tech['weights']==cfg['weights']==summary['proof']['weights'],'R31 model and draws')
            acl=rec['permissions']
            check(acl==early['permissions'] and acl[2]['time']<=fit['time']<=fit['ack']<=acl[3]['time']
                  and acl[-1]['http']==403 and not acl[-1]['can_read'] and acl[-2]['readers']==0
                  and acl[1]['signature']==acl[-2]['signature'],'R31 access')
            for j in (left,right):
                role=j['proof']['role']
                check(j['proof']['network_sha']==rec['network'] and j['proof']['arms']==cfg['groups'][role]
                      and j['proof']['prior_sha']==cfg['inputs']['paired_exports']
                      and j['proof']['model_sha']==cfg['inputs']['residual'] and 0<=j['proof']['dense_error']<=1e-10
                      and j['proof']['payload']==tech['render'][role]==summary['source']['render'][role]
                      and acl[-1]['time']<=j['time']<=j['ack']<=rec['stage']['time'],'R31 rendering')
            lock,_,lock_sha=record(BASE+'/r30/bindings.json')
            check(lock['protocol']==cfg['parent']['r30']['protocol'] and lock['weights']==cfg['weights']
                  and lock['order']==cfg['inputs']['order'] and lock_sha==tech['prior']==summary['source']['prior']
                  and rec['stage']['manifest']==summary['source']['manifest']==tech['manifest']
                  and rec['stage']['private'] and rec['stage']['collaborators']==0 and rec['stage']['files']==9
                  and rec['stage']['time']<=summary['time'],'R31 transfer')
            check(cfg['alternatives']==['joint31'] and set(result['matched'])=={'joint31'} and
                  cfg['control_names']==record(BASE+'/r30/protocol.json')[0]['universe']+cfg['renders'][:-1]
                  and len(cfg['control_names'])==201 and set(result['systems'])==set(cfg['control_names'])|{'joint31'}
                  and result['coverage']=={k:560 for k in cfg['renders']},'R31 panel')
            for parent,binding in {**cfg['parent'],**lock['parent']}.items():
                for key,value in binding.items():
                    check(record(BASE+'/'+parent+'/'+key+'.json')[2]==value,'R31 parent binding')
        if name=='r29':
            check([j['proof']['role'] for j in systems]==['render','summary'] and
                  [j['remote']['ref'] for j in systems]==reduction_refs(name,cfg,rec,registration,lease),
                  'R29 private roles')
            front,back=systems
            check(rec['gpu_seconds']==0 and 0<rec['cpu_worker_wall_seconds']<cfg['compute']['cpu_hours_max']*3600
                  and rec['cpu_worker_wall_seconds']==sum(j['proof']['elapsed'] for j in systems),
                  'R29 CPU accounting')
            check(all(not j['remote']['gpu'] and j['remote']['private'] and not j['remote']['internet']
                      and j['proof']['revision']==reg for j in systems),'R29 private CPU boundary')
            check(front['proof']['anchor']==cfg['inputs']['anchor']
                  and front['proof']['network_sha']==cfg['inputs']['fitboth']
                  and front['proof']['views_sha']==cfg['inputs']['views']
                  and front['proof']['model_sha']==cfg['inputs']['residual'],'R29 frozen models')
            check(front['proof']['payload']==result['technical']['render']==back['source']['render']
                  and front['ack']<=rec['stage']['time']<=back['time']
                  and rec['stage']['manifest']==result['technical']['manifest']==back['source']['manifest']
                  and rec['stage']['private'] and rec['stage']['collaborators']==0,'R29 transfer')
            check(result['technical']['passed'] and result['technical']['weights']==cfg['weights']==back['proof']['weights']
                  and set(result['matched'])=={'project29'} and cfg['alternatives']==['project29']
                  and len(cfg['control_names'])==192 and len(result['systems'])==193,'R29 roster')
            for parent,fields in cfg['parent'].items():
                for field,h in fields.items():
                    check(record(BASE+'/'+parent+'/'+field+'.json')[2]==h,'R29 historical binding')
        if name=='r28':
            stage,prior=rec['stage'],rec['prior_stage']
            check(len(systems)==1 and result['version']==name and result['stage']==cfg['stage']=='modulation_switch'
                  and result['technical']['passed'] and result['new_variants']==2 and result['parent']==cfg['parent']
                  and result['draws']==10000 and result['seed']==42 and cfg['alternatives']==['rise28']
                  and set(result['routing'])=={'rise28','reverse28'} and len(set(cfg['control_names']))==181,
                  'R28 scope')
            job=systems[0]
            check(prior==record(BASE+'/r25/receipt.json')[0]['stage'] and stage['protocol']==registration
                  and stage['files']==28 and stage['private'] and not stage['collaborators']
                  and [prior['target'],stage['target']]==cfg['compute']['dataset_sources']
                  and stage['owner']==prior['owner']==cfg['compute']['owners'][0]
                  and prior['time']<stage['time']<=job['time'],'R28 private inputs')
            check(prior['manifest']==job['proof']['meta']==cfg['clean_manifest']
                  and stage['manifest']==job['proof']['extra']==cfg['extra_manifest']
                  and job['proof']['revision']==reg and job['remote']['ref']==cfg['compute']['ref']
                  and job['proof']['weights']==result['weights']==cfg['weights'],'R28 binding')
            for parent,links in cfg['parent'].items():
                for key,h in links.items():
                    check(record(BASE+'/'+parent+'/'+key+'.json')[2]==h,'R28 data parent')
        if name=='r30':
            binding,b_rev,b_sha=record(root+'/bindings.json')
            stage=rec['stage']
            proof=rec['proof']
            check(result['stage']==cfg['stage']=='joint_frontier' and result['passed'] is True
                  and result['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
                  and result['new_variants']==0 and (result['seed'],result['draws'])==(42,10000)
                  and result['constructed']==18 and len(result['cases'])==42,'R30 non-selecting scope')
            check(reduction_refs(name,cfg,rec,registration,lease)==[rec['remote']['ref']]
                  and stage['manifest']==proof['meta']==cfg['clean_manifest']==cfg['payload']['plans.json'],
                  'R30 owner-only copy')
            check(rec['bindings_commit']==b_rev and binding['design_revision']==reg==proof['revision']
                  and proof['plan']==b_sha==result['plan'] and binding['protocol']==registration
                  and binding['extra']==proof['extra'] and binding['order']==cfg['order']
                  and proof['weights']==binding['weights']==result['weights']==cfg['weights']
                  and rec['remote']['ref'].split('/')[1]==cfg['compute']['ref'].split('/')[1],'R30 two-stage registration')
            b_date=datetime.fromisoformat(git('log','-1','--format=%cI',b_rev).decode().strip())
            check(registered<=datetime.fromisoformat(binding['registered_vn'])<=b_date
                  <=datetime.fromisoformat(rec['lease']),'R30 attachment before lease')
            check(result['parent']==binding['parent'] and set(binding['parent'])==set(cfg['registrations'])
                  ==set(binding['reviews'])=={'r21','r23','r26','r28','r29'},'R30 missing evidence')
            for tag,items in {**cfg['history'],**cfg['studies_parent'],**binding['parent']}.items():
                for key,h in items.items():
                    check(record(BASE+'/'+tag+'/'+key+'.json')[2]==h,'R30 historical evidence')
            for tag,h in binding['reviews'].items():
                review_path='docs/v38/SELF_REVIEW_'+tag.upper()+'.md'
                check(hashlib.sha256(git('show',b_rev+':'+review_path)).hexdigest()==h,'R30 earlier review')
            check(len(cfg['universe'])==198 and len(cfg['studies'])==16 and
                  {(v['study'],v['arm']) for v in result['cases']}==
                  {(k,a) for k,t in cfg['studies'].items() for a in t['candidates']}
                  and sum(v['counts'][1] for v in result['cases'])==4622
                  and all(v['counts'][2]==197 for v in result['cases']),'R30 panels')
        if name=='r33':
            check(result['stage']==cfg['stage']=='matched_gap_decomposition' and result['passed']
                  and result['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
                  and result['new_variants']==0 and result['parent']==cfg['parent']
                  and result['draws']==10000 and result['seed']==42 and set(result['cases'])==set('DFEM')
                  and len(cfg['control_names'])==188 and cfg['target']=='shape23'
                  and cfg['control_names']==record(BASE+'/r23/protocol.json')[0]['control_names'],'R33 scope')
            check(rec['stage']==record(BASE+'/r25/receipt.json')[0]['stage'] and rec['stage']['private']
                  and not rec['stage']['collaborators'] and rec['stage']['time']<=rec['lease']
                  and [rec['stage']['target']]==cfg['compute']['dataset_sources']
                  and rec['stage']['manifest']==rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['proof']['revision']==reg and rec['remote']['ref']==cfg['compute']['ref']
                  and rec['proof']['extra']==cfg['attachment']['sha']
                  and rec['proof']['weights']==result['weights']==cfg['weights'],'R33 inputs')
            for tag,items in cfg['parent'].items():
                for key,h in items.items():
                    check(record(BASE+'/'+tag+'/'+key+'.json')[2]==h,'R33 source')
        if name=='r27':
            prior,_,_=record(BASE+'/r25/receipt.json')
            stage=rec['stage']
            check(result['stage']==cfg['stage']=='projected_matched_region' and result['passed']
                  and result['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
                  and result['new_variants']==0 and result['parent']==cfg['parent']
                  and result['draws']==10000 and result['seed']==42 and len(result['cases'])==37
                  and result['constructed']==18 and sum(c['controls'] for c in result['cases'])==3694,
                  'R27 fixed panels')
            check(stage==prior['stage'] and stage['private'] and not stage['collaborators'] and stage['files']==30
                  and [stage['target']]==cfg['compute']['dataset_sources'] and stage['owner']==cfg['compute']['owners'][0]
                  and stage['time']<=rec['lease'] and stage['protocol']==cfg['parent']['r25']['protocol'],
                  'R27 owner-only R25 store')
            check(stage['manifest']==rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['proof']['revision']==reg and rec['remote']['ref']==cfg['compute']['ref']
                  and rec['proof']['weights']==result['weights']==cfg['weights'],'R27 binding')
            for key,h in cfg['parent']['r25'].items():
                check(record(BASE+'/r25/'+key+'.json')[2]==h,'R27 data parent')
        if name=='r25':
            check(result['stage']==cfg['stage']=='input_reference_sensitivity' and result['passed']
                  and result['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
                  and result['new_variants']==0 and result['parent']==cfg['parent']
                  and result['draws']==10000 and result['seed']==42 and len(result['cases'])==37,'R25 scope')
            stage=rec['stage']
            check(stage['private'] and not stage['collaborators'] and stage['files']==30 and
                  [stage['target']]==cfg['compute']['dataset_sources'] and stage['owner']==cfg['compute']['owners'][0]
                  and stage['time']<=rec['lease'] and stage['protocol']==registration,'R25 private inputs')
            check(stage['manifest']==rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['proof']['revision']==reg and rec['remote']['ref']==cfg['compute']['ref']
                  and rec['proof']['weights']==result['weights']==cfg['weights'],'R25 binding')
            for study,parents in cfg['parent'].items():
                for key,digest in parents.items():
                    check(record(BASE+'/'+study+'/'+key+'.json')[2]==digest,'R25 study parent')
        if name=='r24':
            check(result['stage']==cfg['stage']=='within_recording_stereo' and result['passed']
                  and result['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
                  and result['new_variants']==0 and result['parent']==cfg['parent']
                  and result['pair']==cfg['pair']==['e100k5','power17']
                  and [row['margin'] for row in result['cases']]==cfg['margins']==[0.,1e-5]
                  and result['draws']==10000 and result['seed']==42,'R24 scope')
            check(rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['proof']['revision']==reg and rec['remote']['ref']==cfg['compute']['ref']
                  and rec['proof']['weights']==result['weights']==record(BASE+'/r22/result.json')[0]['weights']['all'],
                  'R24 binding')
            for key in ('protocol','receipt','result'):
                check(cfg['parent'][key]==record(BASE+'/r22/'+key+'.json')[2],'R24 parent')
        if name=='r22':
            check(result['stage']=='paired_stereo_diagnostic' and result['passed'] and
                  result['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
                  and result['new_variants']==0 and len(result['cases'])==8,'R22 scope')
            check(rec['proof']['meta']==cfg['clean_manifest']==cfg['payload']['plans.json']
                  and rec['proof']['revision']==reg and rec['remote']['ref']==cfg['compute']['ref']
                  and rec['proof']['weights']==result['weights']['stereo'],'R22 binding')
            for key in ('protocol','receipts','result'):
                check(cfg['parent_hashes'][key]==result['parent_hashes'][key]==
                      record(BASE+'/r17/'+key+'.json')[2],'R22 parent')
        if name=='r19':
            check(result['stage']=='denominator_diagnostic' and result['decision']['status']=='diagnostic_only'
                  and result['decision']['proposed'] is None and result['decision']['eligible']==[],
                  'R19 cannot promote a candidate')
            check(result['frozen_comparison']==cfg['r16_comparison'] and
                  rec['proof']['table']==cfg['data']['anonymous_table'] and rec['proof']['revision']==reg
                  and rec['remote']['ref']==cfg['compute']['ref'],'R19 parent and input binding')
            check(cfg['parent_hashes']['result']==record(BASE+'/r16/result.json')[2] and
                  cfg['parent_hashes']['receipts']==record(BASE+'/r16/receipts.json')[2],'R19 parent evidence')
        if name=='r14':
            check(rec['source']['build']==rec['proof']['build'] and rec['proof']['revision']==reg,
                  'Diagnostic binding')
            check(rec['proof']['role']=='diagnostic' and len(systems)==1 and
                  result['decision']['status']=='diagnostic_only' and result['decision']['proposed'] is None
                  and result['decision']['eligible']==[], 'R14 cannot select a candidate')
            check(set(result['systems'])==set(cfg['controls']) and
                  set(result['geometry']['anchors'])==set(cfg['operating_points']), 'Diagnostic scope')
        mixed=name in ('r13','r15','r16','r18','r20','r26','r31','screen04')
        check(systems and (mixed or rec.get('gpu_seconds',0)==0),name+' unexpected GPU use')
        if name in ('r15','r16','r18','r20'):
            stage='extraction' if name=='r15' else 'training'
            early,_,early_sha=record(root+'/'+stage+'.json')
            prefix=1 if name=='r15' else 3
            check(early_sha==rec[stage] and early['protocol_commit']==reg and
                  early['protocol']==registration and early['jobs']==systems[:prefix] and
                  early['gpu_seconds']==rec['gpu_seconds'],name+' preliminary receipt mismatch')
        if name in ('r21','r23'):
            parent = 'r20' if name == 'r21' else 'r21'
            check(len(systems)==14 and [s['proof']['role'] for s in systems]==cfg['compute']['jobs'],
                  name+' worker assignment')
            check(not any(s['remote']['gpu'] for s in systems) and rec['gpu_seconds']==0,name+' CPU only')
            check(rec['cpu_worker_wall_seconds']==sum(s['proof']['elapsed'] for s in systems)
                  and rec['cpu_worker_wall_seconds']<cfg['compute']['cpu_hours_max']*3600,name+' CPU budget')
            for field in ('result','receipts'):
                check(systems[-1]['source'][parent+'_'+field]==record(BASE+'/'+parent+'/'+field+'.json')[2],
                      name+' prior panel '+field)
            fit,_,training_hash=record(BASE+'/r16/training.json')
            check(rec['level_training']==training_hash==cfg['inputs']['r16_training'] and
                  rec['networks']==result['technical']['networks']=={'fitboth':fit['networks']['fitboth']} and
                  fit['networks']['fitboth']==cfg['inputs']['fitboth'],name+' predictor')
            check(result['technical']['model_sha']==cfg['inputs']['residual'],name+' correction')
            for card in systems[:5]:
                proof=card['proof']
                expected=cfg['predictors'][proof['role']]
                check(proof['predictor']==expected and proof['network_sha']==rec['networks'].get(expected) and
                      proof['constructed_checks'] and proof['conservation_n']==560,name+' predictor and coverage')
                if name=='r21':
                    check(0<=proof['conservation_max']<=cfg['scaling']['output_l1_max'] and
                          0<=proof['solver_error']<=cfg['scaling']['internal_l1_max'],'R21 scaling')
                else:
                    check(0<=proof['conservation_max']<=cfg['shape']['output_max'] and
                          0<=proof['solver_error']<=cfg['shape']['internal_max'] and
                          sum(proof['frame_counts'].values())==proof['frame_count']==560*cfg['shape']['frames_per_clip'],
                          'R23 frame coverage or drift')
            if name=='r23':
                for key in ('protocol','receipt','result'):
                    check(cfg['inputs']['screen12_'+key]==record(BASE+'/screen12/'+key+'.json')[2],
                          'R23 constructed validation')
        if name=='r17':
            check([s['proof']['role'] for s in systems]==cfg['compute']['jobs'] and len(systems)==14,
                  'R17 worker assignment')
            check(not any(s['remote']['gpu'] for s in systems) and rec['gpu_seconds']==0,'R17 CPU only')
            check(rec['cpu_worker_wall_seconds']==sum(s['proof']['elapsed'] for s in systems)
                  and rec['cpu_worker_wall_seconds']<cfg['compute']['cpu_hours_max']*3600,'R17 CPU budget')
            check(systems[-1]['source']['r16_result']==record(BASE+'/r16/result.json')[2] and
                  systems[-1]['source']['r16_receipts']==record(BASE+'/r16/receipts.json')[2],'R17 frozen panel')
            check(result['technical']['model_sha']==cfg['inputs']['residual'] and
                  result['technical']['views_sha']==cfg['inputs']['view_manifest'],'R17 frozen sources')
            check(cfg['inputs']['r15_extraction']==record(BASE+'/r15/extraction.json')[2] and
                  all(s['proof']['views_sha']==cfg['inputs']['view_manifest'] for s in systems[:5]),
                  'R17 reuses registered views')
        if name in ('r16','r18','r20'):
            prior={'r16':'r15','r18':'r17','r20':'r18'}[name]
            check([s['proof']['role'] for s in systems]==cfg['compute']['jobs'],name+' allocation roster')
            check([s['remote']['gpu'] for s in systems]==[True]*3+[False]*14,name+' devices')
            check(result['technical']['networks']==rec['networks']=={
                  j['proof']['role']:j['proof']['payload'] for j in systems[:3]},name+' predictor provenance')
            check(result['technical']['model_sha']==cfg['inputs']['residual'],name+' base correction')
            check(0<rec['gpu_seconds']<cfg['compute']['gpu_hours_max']*3600 and
                  rec['gpu_seconds']==sum(j['proof']['elapsed'] for j in systems[:3]),name+' GPU budget')
            check(systems[-1]['source'][prior+'_result']==record(BASE+'/'+prior+'/result.json')[2] and
                  systems[-1]['source'][prior+'_receipts']==record(BASE+'/'+prior+'/receipts.json')[2],name+' frozen panel')
            for entry in systems[3:8]:
                part=entry['proof']
                learner=cfg['predictors'][part['role']]
                check(part['predictor']==learner and part['network_sha']==rec['networks'].get(learner),
                      name+' render assignment')
                check(learner is not None or (name,part['role']) in {('r18','simple18'),('r20','mean20')},
                      'invalid parameter-free control')
                if name=='r20':
                    if part['role']=='free20':
                        check(part['conservation_n']==0 and part['conservation_max'] is None,'R20 free control')
                    else:
                        check(part['conservation_n']==560 and 0<=part['conservation_max']<=1e-5,'R20 energy check')
        if name=='r15':
            check([s['proof']['role'] for s in systems]==cfg['compute']['jobs'],'R15 allocation roster')
            check([s['remote']['gpu'] for s in systems]==[True]+[False]*14,'R15 device roster')
            check(result['technical']['model_sha']==cfg['inputs']['residual'] and
                  result['technical']['views_sha']==systems[0]['proof']['payload'] and
                  rec['prior_training']==cfg['inputs']['r13_training'],'R15 frozen inputs')
            check(0<rec['gpu_seconds']<cfg['compute']['gpu_hours_max']*3600 and
                  rec['gpu_seconds']==systems[0]['proof']['elapsed'],'R15 GPU budget')
        if name=='r13':
            training,train_rev,train_sha=record(root+'/training.json')
            check(rec['training']==train_sha and training['protocol_commit']==reg and
                  training['protocol']==registration and training['jobs']==systems[:6],'R13 fit binding')
            check([s['proof']['role'] for s in systems]==cfg['compute']['jobs'],'R13 allocation roster')
            check([s['remote']['gpu'] for s in systems]==[True]*5+[False]*14,'R13 device roster')
            check(result['technical']['model_sha']==training['fit_sha256']==systems[5]['proof']['payload'],
                  'R13 corrected-model digest')
            gpu_seconds=sum(s['proof']['elapsed'] for s in systems[:5])
            check(0<gpu_seconds<cfg['compute']['gpu_hours_max']*3600 and
                  gpu_seconds==training['gpu_seconds']==rec['gpu_seconds'],'R13 GPU budget')
        if hold:
            check(len(repairs)==3 and len(systems)==7,name+' hold coverage')
        else:
            final=systems[-1]['proof']
            check(final.get('payload',final.get('result_sha256'))==sha,name+' result digest')
        seconds=sum(j['proof']['elapsed'] for j in systems if not j.get('remote',j)['gpu'])
        check(math.isclose(seconds,rec.get('cpu_worker_wall_seconds',rec.get('worker_seconds',seconds)),
                           rel_tol=1e-10),name+' time mismatch')
        if name=='screen04':
            check(seconds==0 and cfg['compute']['cpu_hours_max']==0,'no CPU worker')
        else:
            check(0<seconds<3600*cfg['compute']['cpu_hours_max'],name+' time cap')
        for j in systems:
            p=j['proof']
            remote=j.get('remote',j)
            ref=remote['ref']
            owner,slug=ref.split('/')
            kernel=remote.get('sha256',remote.get('kernel'))
            check(ref not in seen and '/sc203-v38-'+name+'-' in ref,'Duplicate or wrong name '+ref)
            seen.add(ref)
            is_fold=name=='r13' and p['role'].startswith('fold')
            network_fit=name in ('r16','r18','r20') and p['role'] in cfg['train']['owners']
            if network_fit:
                check(owner==cfg['train']['owners'][p['role']] and p['samples_sha']==cfg['train']['samples_sha'],
                      name+' training assignment')
            if name in ('r26','r31') and p['role']=='fit':
                check(owner==cfg['train']['owner'] and p['samples_sha']==cfg['train']['samples_sha'],
                      name+' training identity')
                network_fit=True
            on_gpu=name=='screen04' or network_fit or is_fold or (name=='r15' and p['role']=='views')
            check(remote['gpu'] is on_gpu and owner!='aajayagh','Unexpected account or accelerator')
            if is_fold:
                row=cfg['train']['jobs'][p['index']]
                check(row['ref'].split('/')[0]==owner and row['checkpoint']==p['checkpoint']
                      and row['held_sha256']==p['source_hash'],'R13 fold mapping')
            if 'remote' in j:
                check(remote['private'] and remote['version']==1 and not remote['internet'],ref+' isolation')
            check(p['protocol']==registration and p['elapsed']>0,ref+' proof')
            when=j.get('time',j.get('lease'))
            ack=j.get('ack',j.get('acknowledged',''))
            check(registered<=datetime.fromisoformat(when),ref+' launch before registration')
            if ack:
                check(datetime.fromisoformat(when)<=datetime.fromisoformat(ack),ref+' inverted times')
            matches=[line for line in lease if ref+' · ' in line and when in line and kernel in line]
            check(len(matches)==1,ref+' lease mismatch')
            model=cfg.get('model',{})
            is_repair=j in repairs or ref in corrected_refs
            recovery_file='repair.json'
            if ref in corrected_refs:
                recovery_file,fix_rev,fix_hash=corrected_refs[ref]
            if is_repair:
                when_registered=datetime.fromisoformat(git('log','-1','--format=%cI',fix_rev).decode().strip())
                check(when_registered<=datetime.fromisoformat(when),'repair chronology')
            cpu_fit=name=='r35' and p['role']=='fit'
            new_fit=cpu_fit or (name=='r13' and (is_fold or p['role']=='fit'))
            scope='technical_repair' if is_repair else ('training' if new_fit or network_fit else kind)
            yield dict(run_id=name,scope=scope,owner=owner,slug=slug,lease_vn=when,ack_vn=ack,
                       cpu_worker_seconds=0 if on_gpu else p['elapsed'],gpu_seconds=p['elapsed'] if on_gpu else 0,
                       protocol_path=root+'/'+(recovery_file if is_repair else filename),
                       protocol_commit=fix_rev if is_repair else reg,protocol_sha256=fix_hash if is_repair else registration,
                       kernel_sha256=kernel,package_build_sha256=p['build'],
                       split_sha256=cfg['split'] if screen else cfg['data']['split_sha'],
                       roster_sha256=cfg['train']['crop_manifest_sha256'] if new_fit or network_fit else
                            (cfg['cue_sha256'] if name=='screen03' else
                             (cfg['clean_manifest'] if screen else cfg['data']['metadata_registry'])),
                       baseline_checkpoint_sha256=p['checkpoint'] if is_fold else ('' if network_fit or cpu_fit else model.get('checkpoint_sha256','')),
                       baseline_seed='' if cpu_fit else (cfg['train']['seed'] if network_fit else model.get('seed','')),
                       bootstrap_seed='' if cpu_fit or name=='screen03' else (cfg['seed'] if screen else cfg['stats']['seed']),
                       weights_sha256=p.get('weights',''),receipt_path=root+('/training.json' if new_fit else '/'+recname),
                       receipt_commit=train_rev if new_fit else proofrev,
                       receipt_sha256=train_sha if new_fit else proofsha,result_commit=revision,result_sha256=sha)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--through',help='Last committed restoration round to include, e.g. r11')
    args=parser.parse_args()
    # A long-running experiment can span unrelated audits already in the ledger.
    # Keep each round together, ordered by its last lease. Existing bytes must still be a prefix.
    rows=list(entries(args.through))
    end={}
    for item in rows:
        key=item['run_id']
        end[key]=max(end.get(key,''),item['lease_vn'])
    rows.sort(key=lambda x:(end[x['run_id']],x['lease_vn'],x['slug']))
    check(bool(rows),'No receipt found')
    stream=io.StringIO()
    out=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    expected=stream.getvalue().encode()
    if args.check:
        check(OUT.read_bytes()==expected,'Stale run index')
    else:
        from .paper_env import check as guard
        guard()
        check(not OUT.is_symlink(),'Symlink')
        if OUT.exists():
            prior=OUT.read_bytes()
            # Only append rows to an existing verified export. Never replace divergent data.
            old=list(csv.DictReader(io.StringIO(prior.decode())))
            check(bool(old) and expected.startswith(prior),'Existing index must be an exact prefix')
            if prior!=expected:
                with OUT.open('ab') as f:
                    f.write(expected[len(prior):])
        else:
            with OUT.open('xb') as f:
                f.write(expected)
    print(len(rows),'verified workers, grouped by',sorted({r['run_id'] for r in rows}))


if __name__=='__main__':
    main()
