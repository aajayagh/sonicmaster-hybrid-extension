"""Coordinate the registered R21 spectrogram scaling, synthesis and paired comparison."""
import base64
import contextlib
import fcntl
import io
import json
import os
import re
import subprocess
import sys
import traceback
import zlib
from pathlib import Path

import requests

from scripts.v37.build_recovery import stats
from scripts.v37.remote import PRIMARY, authenticate, check, now, output_pages, state
from .common import CACHE, D, PANEL, R, ROOT, checked_index, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote
from .round09 import unpack
from . import round13 as previous, round20 as prior_round, round16 as levels, round18


PROOF='a28fcb4c94857c8fd2aa0df22580746499d5c253828df5ef0def13730c1e242d'
RUN=previous.RUN.parent/'r21'
PREV=previous.LOCAL
LOCAL=PREV.parent/'r21'
BASE=previous.BASE
TRANSFER=PRIMARY+'/sc203-v38-r21-fad-v1'
WAVES=PRIMARY+'/sc203-v38-r21-emb-v1'
LIMIT=40*3600
READERS=previous.PROFILES[1:]
PROFILES=previous.PROFILES
RENDERS=('balance21','band21','frame21','mean21','inverse21')
KEYS=[*RENDERS,*[f'part{i}' for i in range(8)],'summary']


def protocol(remote=False):
    check()
    path=RUN/'protocol.json'
    assert digest(path)==PROOF
    rel=str(path.relative_to(ROOT))
    rev=git('log','-1','--format=%H','--',rel)
    assert re.fullmatch('[0-9a-f]{40}',rev) and git('rev-parse',rev+':'+rel)==git('hash-object',str(path))
    if remote:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    spec=read(path)
    assert spec['run_id']=='r21' and tuple(spec['compute']['owners'])==PROFILES
    assert list(RENDERS)==spec['renders']
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(pool[n]['status']=='READY' and pool[n]['bootstrap_pass'] is True for n in PROFILES)
    assert spec['compute']['cpu_hours_max']*3600==LIMIT and spec['compute']['gpu_hours_max']==0
    h=spec['inputs']
    assert h['r13_registration']==previous.protocol()[0]
    assert h['r13_stage']==read(PREV/'stage-verified.json')['manifest']
    assert h['residual']==digest(previous.collected('fit')/'residual.json')==read(previous.RUN/'training.json')['fit_sha256']
    assert all(digest(previous.RUN/(k+'.json'))==h['r13_'+k] for k in ('protocol','result','receipts','training'))
    assert digest(RUN.parent/'r14/result.json')==h['r14_result']
    assert h['r13_reducer']==previous.audit('summary')['sha']
    assert h['radar_sha256'] in (R.parents[1]/'clean_retrain/public_release.json').read_text()
    assert spec['compute']['jobs']==KEYS
    assert spec['alternatives']==[RENDERS[0]] and spec['ablation']==list(RENDERS[1:])
    assert spec['predictors']=={k:('fitboth' if k!='mean21' else None) for k in RENDERS}
    assert spec['compute']['parts']==list(READERS)*2 and 'train' not in spec
    assert h['paired_exports']==digest(previous.collected('paired')/'exports.json')
    for run in ('r16','r17'):
        for field in ('result','receipts'):
            assert digest(R.parent/run/(field+'.json'))==h[run+'_'+field]
    assert digest(R.parent/'r19/result.json')==h['diagnostic_r19']
    for run in ('r16','r18','r20'):
        assert digest(R.parent/run/'training.json')==h[run+'_training']
    prior,cfg=prior_round.protocol()
    assert prior==h['r20_registration'] and prior_round.PROOF==h['r20_protocol']
    assert predictors()['fitboth']==h['fitboth']
    assert cfg['data']==spec['data'] and cfg['model']==spec['model'] and cfg['metrics']==spec['metrics']
    assert spec['frozen_controls']==cfg['control_names']+cfg['alternatives']
    assert all(digest(ROOT/'scripts/v38'/n)==v for n,v in h['modules'].items())
    assert digest(R.parents[1]/'clean_retrain/clean_splits.json')==spec['data']['split_sha']
    assert digest(CACHE/'registry.json')==spec['data']['metadata_registry']
    assert digest(BASE/'kernel.py')==h['v37_export_source']
    assert digest(BASE/'kernel-metadata.json')==h['v37_export_meta']
    assert checked_index('inputs')==h['original_embeddings']
    assert len(spec['control_names'])==183 and len(set(spec['control_names']+spec['alternatives']))==184
    assert spec['control_names']==spec['frozen_controls']+spec['ablation']
    return rev,spec


RECOVERY_ROLE='mean21'
RECOVERY_HASH='ff1c6b735d4db2e957d099e7a8e6e4f4f883116c5d681974e770a4685cbbb976'
UNMETERED_RESERVE=3600


def correction(remote=False):
    from .diagnostic21 import wrap
    path=RUN/'repair_mean21.json'
    info=RUN/'failure_mean21.json'
    assert digest(path)==RECOVERY_HASH
    plan=read(path)
    failure=read(info)
    record=LOCAL/'failed'/RECOVERY_ROLE
    assert plan['failure']==digest(info) and plan['parent']==failure['protocol']==PROOF
    assert plan['role']==failure['role']==RECOVERY_ROLE and plan['attempt']==1
    assert failure==read(record/'proof.json') and failure['log']==digest(record/'log.json')
    assert failure['status']=='ERROR' and failure['scored']==failure['output_files']==failure['first_index']==0
    assert failure['expected_manifest']==digest(previous.collected('paired')/'exports.json')
    assert failure['observed']!=failure['expected'] and failure['expected'] in read(previous.collected('paired')/'exports.json').values()
    assert plan['old_ref']==failure['remote']['ref']==PRIMARY+'/sc203-v38-r21-mean21-r1'
    assert plan['ref']==plan['old_ref'][:-1]+'2' and plan['ref']==job(RECOVERY_ROLE)['ref']
    assert plan['diagnostic']==digest(ROOT/'scripts/v38/diagnostic21.py')
    prior=read(LOCAL/'pins'/'mean21.json')
    assert prior['sha']==plan['old_hash']==failure['remote']['sha256']
    assert prior['source']['revision']==plan['registration']==failure['revision']
    assert prior['build']==failure['build']==plan['build']
    slug=plan['old_ref'].split('/')[-1]
    folder=LOCAL/'packages'/slug
    assert digest(folder/'kernel-metadata.json')==prior['meta']==failure['metadata']
    original=(folder/'kernel.py').read_bytes()
    assert sha(original)==plan['old_hash'] and sha(wrap(original.decode()).encode())==plan['new_hash']
    initial,charge,ack=[read(LOCAL/name/slug) for name in ('jobs','retry','submitted')]
    assert initial['job_sha']==charge['job_sha']==prior['sha'] and all(ack[k]==v for k,v in charge.items())
    assert initial['time']==failure['rejected_lease'] and charge['time']==failure['lease']
    assert read(LOCAL/'rate-limited'/slug)==failure['rejected'] and failure['rejected']['http']==429
    assert initial['time']<=failure['rejected']['time']<=charge['time']<=failure['acknowledged']==ack['acknowledged']
    assert failure['acknowledged']<=failure['checked']<=plan['registered_vn']
    lease=(D/'LEASE.md').read_text().splitlines()
    for ticket in (initial,charge):
        assert sum(plan['old_ref'] in line and plan['old_hash'] in line and ticket['time'] in line for line in lease)==1
    if remote:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        for p in (path,info,ROOT/'scripts/v38/diagnostic21.py'):
            rel=str(p.relative_to(ROOT))
            revision=git('log','-1','--format=%H','--',rel)
            assert re.fullmatch('[0-9a-f]{40}',revision)
            assert git('rev-parse',revision+':'+rel)==git('hash-object',str(p))
            subprocess.run(['git','merge-base','--is-ancestor',revision,tip],check=True)
    return plan


def job(key):
    assert key in KEYS
    slug='sc203-v38-r21-'+key+('-r2' if key==RECOVERY_ROLE else '-r1')
    owner=PRIMARY
    idx=None
    if key in RENDERS:
        meta=read(BASE/'kernel-metadata.json')
        datasets,kernels=meta['dataset_sources'],meta['kernel_sources']
        assert all(s.startswith(PRIMARY+'/sc203-') for s in kernels+datasets)
        entry='render21'
    elif key.startswith('part'):
        idx=int(key[-1])
        owner=read(RUN/'protocol.json')['compute']['parts'][idx]
        assert owner in READERS
        datasets,kernels=[WAVES],[]
        entry='worker21'
    else:
        prior=prior_round.job('summary')
        kernels=prior['kernels']
        datasets=[*prior['datasets'],TRANSFER]
        entry='summary21'
    return dict(key=key,slug=slug,owner=owner,ref=owner+'/'+slug,index=idx,kernels=kernels,
                datasets=datasets,entry='scripts.v38.'+entry,gpu=False)


def collected(key):
    assert key in KEYS
    return LOCAL/'collected'/key


def receipt(key):
    return LOCAL/'jobs'/job(key)['slug']


def pin_file(key):
    return LOCAL/'pins'/(key+('-r2' if key==RECOVERY_ROLE else '')+'.json')


def original_files(spec):
    files=previous.original_files(spec)
    assert all(sha(files[k])==v for k,v in spec['inputs']['frozen_files'].items())
    return files


def predictors():
    training=read(levels.RUN/'training.json')
    assert training['protocol']==levels.PROOF and training['run_id']=='r16'
    frozen=training['networks']['fitboth']
    card,=[c for c in training['jobs'] if c['proof']['role']=='fitboth']
    assert frozen==card['proof']['payload']==digest(levels.collected('fitboth')/'network.npz')
    assert card['remote']['sha256']==levels.audit('fitboth')['sha']
    return {'fitboth':frozen}


def check_wave(key):
    assert key in RENDERS
    folder=collected(key)
    proof=read(folder/'proof.json')
    assert proof['build']==read(pin_file(key))['build'] and proof['protocol']==PROOF and proof['role']==key
    spec=read(RUN/'protocol.json')
    assert proof['versions']==spec['software']
    assert 0<proof['render_elapsed']<proof['elapsed']<LIMIT
    assert proof['sources']==80 and proof['clips']==560
    assert set(proof['identity'])==set(read(R/'protocol_envA0.json')['smoke_ids'])
    assert all(0<=v<=1e-5 for v in proof['identity'].values())
    assert proof['model_sha']==spec['inputs']['residual']==digest(previous.collected('fit')/'residual.json')
    assert proof['prior_sha']==spec['inputs']['paired_exports']
    assert set(proof['prior_identity'])==set(proof['identity'])
    assert proof['constructed_checks'] and proof['conservation_n']==560
    assert 0<=proof['solver_error']<=spec['scaling']['internal_l1_max']
    assert 0<proof['peak_iterations']<=spec['scaling']['max_iterations']
    assert 0<proof['min_gain']<=proof['max_gain']<float('inf')
    delta=(proof['frequency_l1'],proof['frame_l1'])
    assert all(0<=v<float('inf') for v in delta)
    peak=max(v for v,keep in zip(delta,spec['scaling']['axes'][key]) if keep)
    assert 0<=peak==proof['conservation_max']<=spec['scaling']['output_l1_max']
    assert proof['timed_clips']==552 and 0<proof['filter_seconds']<proof['render_elapsed']
    assert 0<proof['score_seconds']<proof['elapsed']
    assert all(0<=v<=1e-5 for v in proof['prior_identity'].values())
    assert proof['predictor']==spec['predictors'][key]
    assert proof['network_sha']==predictors().get(proof['predictor'])
    assert proof['exports']==digest(folder/'exports.json')
    manifest=read(folder/'exports.json')
    ids=read(R/'c3b/pq.json')['ids']
    assert sorted(manifest)==ids and all(re.fullmatch('[0-9a-f]{64}',h) for h in manifest.values())
    assert set(proof['payload'])=={'spectral.json','pq.json','embeddings.npz'}
    assert all(digest(folder/name)==h for name,h in proof['payload'].items())
    pq=read(folder/'pq.json')
    specrows=read(folder/'spectral.json')
    assert ids==pq['ids']==sorted(specrows) and len(ids)==560
    assert list(pq['scores'])==[key] and len(pq['scores'][key])==560
    assert all(list(v)==[key] for v in specrows.values())
    return proof


def paths_for(key,spec):
    files={'spec21.json':(RUN/'protocol.json').read_bytes()}
    def include(*args):
        for k in args:
            files[k]=Path(k).read_bytes()
    weights=predictors()
    fit=spec['inputs']['residual']
    if key in RENDERS:
        files.update(original_files(spec))
        include('scripts/v38/render21.py','scripts/v38/method13.py','scripts/v38/method21.py','scripts/v38/matrix21.py','scripts/v38/method16.py')
        files['residual.json']=(previous.collected('fit')/'residual.json').read_bytes()
        files['paired.json']=(previous.collected('paired')/'exports.json').read_bytes()
        model=spec['predictors'][key]
        assert sha(files['residual.json'])==fit
        if model is not None:
            files['network.npz']=(levels.collected(model)/'network.npz').read_bytes()
            assert sha(files['network.npz'])==weights[model]
        else:
            assert key=='mean21'
        return files,dict(model_sha=fit,predictor=model,network_sha=weights.get(model))
    waves={a:check_wave(a) for a in RENDERS}
    assert len({w['exports'] for w in waves.values()})==5
    ids=read(R/'c3b/pq.json')['ids']
    files['ids21.json']=encode(ids)
    include('scripts/v38/worker21.py')
    link=read(LOCAL/'waves-verified.json')
    assert link['target']==WAVES and link['private'] and link['protocol']==PROOF
    extra=dict(manifest=link['manifest'],exports={a:r['exports'] for a,r in waves.items()},
               arms=spec['control_names']+spec['alternatives'],old=spec['frozen_controls'])
    if key!='summary':
        files.update(stats())
        include('scripts/v36/summarize_scores.py','scripts/v38/worker.py','scripts/v38/worker07.py',
                'scripts/v38/method07.py')
    else:
        from .make_tables import committed
        for section in ('protocol','result','receipts'):
            committed('r20',section)
        prior=prior_round.audit('summary')
        archived=read(prior_round.RUN/'receipts.json')
        original=read(prior_round.RUN/'result.json')
        assert archived['protocol']==prior_round.PROOF==original['protocol'] and original['technical']['passed']
        assert archived['jobs'][-1]['proof']['payload']==digest(prior_round.RUN/'result.json')
        assert digest(prior_round.collected('summary')/'result.json')==digest(prior_round.RUN/'result.json')
        assert archived['jobs'][-1]['remote']['sha256']==prior['sha']
        assert prior['source']['arms']==spec['frozen_controls']
        historic=unpack((prior_round.LOCAL/'packages'/prior_round.job('summary')['slug']/'kernel.py').read_bytes())
        assert not set(files)&set(historic)
        files.update(historic)
        include('scripts/v38/summary21.py')
        files['r20_reference.json']=encode(dict(systems=original['systems'],guards={
            a:{tag:v['guard'] for tag,v in table.items()} for a,table in original['guards'].items()}))
        stage=read(LOCAL/'stage-verified.json')
        assert stage['target']==TRANSFER and stage['private'] and stage['protocol']==PROOF
        parts=[read(collected(f'part{i}')/'proof.json') for i in range(8)]
        old=read(PREV/'collected/part0/proof.json')
        assert all(p['weights']==old['weights'] and p['numpy']==old['numpy'] and p['index']==i
                   and p['protocol']==PROOF and p['payload']==digest(collected(f'part{i}')/'draws.bin')
                   for i,p in enumerate(parts))
        extra.update(reduction=stage['manifest'],parts=[p['payload'] for p in parts],
                     scores={a:r['payload'] for a,r in waves.items()},
                     model_sha=fit,networks=weights,r20_pack=prior['build'],r20_kernel=prior['sha'],
                     r20_result=digest(prior_round.RUN/'result.json'),r20_receipts=digest(prior_round.RUN/'receipts.json'))
    return files,extra


def build(key):
    rev,spec = protocol(True)
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    assert not folder.exists() and not receipt(key).exists()
    files,custom=paths_for(key,spec)
    for name,data in files.items():
        assert (name.endswith(('.py','.json')) or name=='network.npz') and not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(data,name,'exec')
    buildinfo=dict(revision=rev,protocol=PROOF,index=j['index'],role=key,
                   files={k:sha(v) for k,v in files.items()},**custom)
    files['lock21.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r21')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module({j['entry']!r},run_name='__main__')
"""
    if key==RECOVERY_ROLE:
        from .diagnostic21 import wrap
        plan=correction(True)
        assert not collected(key).exists() and j['ref']==plan['ref']
        assert sha(code.encode())==plan['old_hash'] and sha(files['lock21.json'])==plan['build']
        code=wrap(code)
        assert sha(code.encode())==plan['new_hash']
    assert len(code.encode()) < 900000
    compile(code,'kernel.py','exec')
    check()
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/'kernel.py').open('x') as f:
        f.write(code)
    save(folder/'kernel-metadata.json',dict(id=j['ref'],title=j['slug'],code_file='kernel.py',
        language='python',kernel_type='script',is_private=True,enable_gpu=j['gpu'],enable_internet=False,
        enable_tpu=False,dataset_sources=j['datasets'],kernel_sources=j['kernels'],competition_sources=[]))
    save(pin_file(key),dict(job=j,source=buildinfo,build=sha(files['lock21.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(pin_file(key))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    packed=unpack((folder/'kernel.py').read_bytes())
    if key==RECOVERY_ROLE:
        plan=correction()
        old=LOCAL/'packages'/plan['old_ref'].split('/')[-1]/'kernel.py'
        assert pin['sha']==plan['new_hash'] and pin['build']==plan['build']
        assert unpack(old.read_bytes())==packed
    b=packed.pop('lock21.json')
    assert sha(b)==pin['build'] and json.loads(b)==pin['source'] and pin['source']['protocol']==PROOF
    assert {k:sha(v) for k,v in packed.items()}==pin['source']['files']
    frozen,extra=paths_for(key,read(RUN/'protocol.json'))
    assert frozen==packed
    assert all(pin['source'][k]==v for k,v in extra.items())
    for name,content in packed.items():
        if name.startswith('scripts/v38/') and name.endswith('.py'):
            archived=subprocess.check_output(['git','show',pin['source']['revision']+':'+name])
            assert archived==content,name
    m=read(folder/'kernel-metadata.json')
    assert m['is_private'] and m['id']==j['ref'] and m['dataset_sources']==j['datasets'] and m['kernel_sources']==j['kernels']
    assert m['enable_gpu']==j['gpu']
    if key in RENDERS:
        assert sha(packed['residual.json'])==pin['source']['model_sha']==digest(previous.collected('fit')/'residual.json')
    assert not any(m.get(k) for k in ('enable_tpu','enable_internet','competition_sources','model_sources'))
    return pin


def renewed(key):
    return LOCAL/'renewed'/job(key)['slug']


def restored(key):
    return LOCAL/'same-inputs'/job(key)['slug']


def recovered(key):
    if restored(key).exists() and not (LOCAL/'service-denied'/job(key)['slug']).exists():
        return restored(key)
    if after_capacity(key).exists() and not (LOCAL/'capacity-denied'/job(key)['slug']).exists():
        return after_capacity(key)
    return renewed(key) if renewed(key).exists() else LOCAL/'retry'/job(key)['slug']


def two_denials(key):
    """An HTTP refusal is not a Kaggle execution. Preserve both leases and require the same package."""
    assert key in ('inverse21',RECOVERY_ROLE)
    j=job(key)
    if key==RECOVERY_ROLE:
        assert j['ref']==correction()['ref']
    slug=j['slug']
    pin=audit(key)
    a,b=[read(LOCAL/folder/slug) for folder in ('jobs','retry')]
    one,two=[read(LOCAL/folder/slug) for folder in ('rate-limited','rate-limited-again')]
    check_denials(j,pin,a,b,one,two,(D/'LEASE.md').read_text().splitlines())
    return two


def check_denials(j,pin,a,b,one,two,lease):
    assert j['key'] in ('inverse21',RECOVERY_ROLE) and j['owner']==PRIMARY and not j['gpu']
    assert j['ref']==job(j['key'])['ref'] and j['slug']==job(j['key'])['slug']
    assert one['attempt']==1 and two['attempt']==2
    assert a['time']<=one['time']<b['time']<=two['time']
    for ticket,err in ((a,one),(b,two)):
        assert ticket['ref']==err['ref']==j['ref'] and ticket['owner']==j['owner']
        assert ticket['job_sha']==err['job_sha']==pin['sha'] and not ticket['gpu']
        assert err['http']==429 and err['retry_after'] is None
        assert sum(j['ref'] in line and ticket['time'] in line and pin['sha'] in line for line in lease)==1


def verify_unassigned(api,j):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    try:
        state(api,j['ref'])
    except requests.HTTPError as err:
        assert err.response.status_code in (403,404)
    else:
        raise RuntimeError('Remote status exists')
    req=ApiGetKernelRequest()
    req.user_name,req.kernel_slug=j['owner'],j['slug']
    try:
        with api.build_kaggle_client() as client:
            client.kernels.kernels_api_client.get_kernel(req)
    except requests.HTTPError as err:
        assert err.response.status_code in (403,404)
    else:
        raise RuntimeError('Remote kernel exists')


def verify_denied_inverse(api, current):
    """A rejected reservation cannot occupy a slot or stand in for a scored control."""
    key='inverse21'
    j=job(key)
    assert j['ref'] not in current and not collected(key).exists()
    assert not (LOCAL/'submitted'/j['slug']).exists()
    prior=two_denials(key)
    last=read(LOCAL/'renewal-denied'/j['slug'])
    ticket=read(renewed(key))
    assert last['attempt']==3 and last['http']==429
    assert prior['time']<=ticket['time']<=last['time']
    assert last['ref']==ticket['ref']==prior['ref'] and not ticket['gpu']
    assert last['job_sha']==ticket['job_sha']==prior['job_sha']
    assert sum(ticket['ref'] in line and ticket['time'] in line and ticket['job_sha'] in line
               for line in (D/'LEASE.md').read_text().splitlines())==1
    verify_unassigned(api,j)


def after_capacity(key):
    return LOCAL/'after-capacity'/job(key)['slug']


def recovery_basis(key):
    """A new admission on this same owner must postdate all three denied requests."""
    from . import screen06_dispatch as s
    j=job(key)
    prev=two_denials(key)
    ticket=read(renewed(key))
    last=read(LOCAL/'renewal-denied'/j['slug'])
    signal=read(s.ACK)
    original=read(s.TICKET)
    assert all(signal[k]==v for k,v in original.items())
    assert signal['ref']==s.REF and signal['job_sha']==s.audit()['kernel']
    assert s.OWNER==signal['owner']==ticket['owner']==j['owner']==PRIMARY
    assert not signal['gpu'] and not ticket['gpu'] and not j['gpu']
    assert signal['active']==signal['cpu_active']==signal['gpu_active']==0
    assert ticket['ref']==last['ref']==prev['ref']==j['ref']
    assert ticket['job_sha']==last['job_sha']==prev['job_sha']
    assert last['http']==429 and last['retry_after'] is None and last['attempt']==3
    assert prev['time']<ticket['time']<=last['time']<signal['time']<=signal['acknowledged']
    lease=(D/'LEASE.md').read_text().splitlines()
    for event in (ticket,signal):
        assert sum(event['ref'] in line and event['time'] in line and event['job_sha'] in line
                   for line in lease)==1
    return dict(rejected_third=last,admission={k:signal[k] for k in ('ref','job_sha','acknowledged')},
                prior_leases=[read(LOCAL/f/j['slug'])['time'] for f in ('jobs','retry','renewed')])


def capacity_check(api,key,current):
    from . import screen06_dispatch as s
    from .shared_capacity import concurrent_cpu
    assert key in (RECOVERY_ROLE,'inverse21')
    order=(RECOVERY_ROLE,'inverse21')
    j=job(key)
    assert not after_capacity(key).exists() and not collected(key).exists()
    assert not (LOCAL/'submitted'/j['slug']).exists() and j['ref'] not in current
    assert not list((LOCAL/'capacity-denied').glob('*'))
    basis=recovery_basis(key)
    assert s.REF in current and current[s.REF][1] in ('RUNNING','COMPLETE')
    assert concurrent_cpu(api,s.REF,'screen06')=='screen06'
    for role in RENDERS[:3]:
        assert current[job(role)['ref']][1]=='COMPLETE'
        check_wave(role)
    if key==order[1]:
        prior=read(after_capacity(order[0]))
        ack=read(LOCAL/'submitted'/job(order[0])['slug'])
        assert all(ack[k]==v for k,v in prior.items())
        assert current[prior['ref']][1] in ('RUNNING','QUEUED','COMPLETE','PENDING','STARTING','SUBMITTED')
        assert prior['job_sha']==audit(order[0])['sha']
    else:
        assert not after_capacity(order[1]).exists()
    verify_unassigned(api,j)
    return basis


def submit(key, *, retry=False, renew=False, admitted=False, service=False):
    assert sum((retry,renew,admitted,service))<=1
    if service:
        assert key in ('mean21','inverse21') and not restored(key).exists()
        assert not list((LOCAL/'service-denied').glob('*'))
    elif key in ('mean21','inverse21') and (LOCAL/'renewal-denied'/job(key)['slug']).exists():
        raise ValueError('Original admission batch closed')
    protocol(True)
    j=job(key)
    pin=audit(key)
    owner=j['owner']
    assert owner in PROFILES and owner!='aajayagh'
    if owner!=PRIMARY:
        scope='access'
        assert read(LOCAL/scope/(owner+'-readback.json'))['can_read']
        assert not (LOCAL/scope/(owner+'-revoke-intent.json')).exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if key in RENDERS:
            predictors()
            assert (round18.collected('summary')/'proof.json').exists()
            assert all((prior_round.LOCAL/'submitted'/prior_round.job(k)['slug']).exists()
                       for k in prior_round.RENDERS)
        current, live, snap=inventory(api,owner,folder=LOCAL)
        if key==RECOVERY_ROLE:
            plan=correction(True)
            prior=plan['old_ref']
            assert not collected(key).exists() and current[prior][1]=='ERROR' and state(api,prior)=='ERROR'
            assert verify_remote(api,prior,plan['old_hash'],cpu=True)==read(RUN/'failure_mean21.json')['remote']
            assert not any(page.files for page in output_pages(api,prior))
        assert j['ref'] not in current and not (LOCAL/'submitted'/j['slug']).exists()
        if service:
            from . import service21
            basis=service21.next_lease(api,key,current)
        elif admitted:
            basis=capacity_check(api,key,current)
        elif renew:
            from datetime import datetime
            refusal=two_denials(key)
            assert not renewed(key).exists() and not collected(key).exists()
            assert (datetime.fromisoformat(now())-datetime.fromisoformat(refusal['time'])).total_seconds()>=300
            verify_unassigned(api,j)
        elif retry:
            assert not recovered(key).exists()
            failed=read(LOCAL/'rate-limited'/j['slug'])
            assert failed['http']==429 and failed['ref']==j['ref']
            assert failed['job_sha']==pin['sha']==read(receipt(key))['job_sha']
            assert read(receipt(key))['owner']==owner and failed['attempt']==1
            assert not collected(key).exists()
            try:
                state(api,j['ref'])
            except requests.HTTPError as error:
                assert error.response.status_code in (403,404)
            else:
                raise RuntimeError('Remote job exists')
        else:
            assert not receipt(key).exists() and not recovered(key).exists()
        for p in (LOCAL/'jobs').glob('*'):
            req=read(p)
            if key!='inverse21' and owner==PRIMARY and p==receipt('inverse21') and req['ref'] not in current:
                assert req['ref']==job('inverse21')['ref']
                verify_denied_inverse(api,current)
                continue
            assert req['owner']!=owner or req['ref'] in current or ((retry or renew or admitted or service) and p==receipt(key))
        cpu=gpu=0
        for ref,status in live.items():
            assert status in {'RUNNING','QUEUED','SUBMITTED','STARTING','PENDING'}
            r=LOCAL/'jobs'/ref.split('/')[-1]
            if r.exists():
                prev=read(r)
                assert prev['ref']==ref
                if prev['gpu']:
                    gpu+=1
                else:
                    cpu+=1
            else:
                other=re.fullmatch(re.escape(PRIMARY)+r'/sc203-v38-(r20|screen06|r26)-.+',ref)
                if other:
                    from .shared_capacity import concurrent_cpu
                    concurrent_cpu(api,ref,other[1])
                    cpu+=1
                    continue
                from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
                assert ref.startswith(owner+'/sc203-')
                assert not ref.startswith(owner+'/sc203-v38-')
                req=ApiGetKernelRequest()
                req.user_name,req.kernel_slug=ref.split('/')
                with api.build_kaggle_client() as client:
                    m=client.kernels.kernels_api_client.get_kernel(req).metadata
                assert not m.enable_tpu and m.current_version_number>=1
                if m.enable_gpu:
                    gpu+=1
                else:
                    cpu+=1
        assert gpu+int(j['gpu'])<=2 and cpu+int(not j['gpu'])<=5
        if key in RENDERS and not (prior_round.collected('summary')/'proof.json').exists():
            assert sum(ref.startswith((owner+'/sc203-v38-r21-',owner+'/sc203-v38-screen06-')) for ref in live)<4
        assert not j['gpu'] and snap['owner']==owner
        proofs=[read(f) for f in (LOCAL/'collected').glob('*/proof.json')]
        assert all(not p.get('gpu',False) for p in proofs) and sum(p['elapsed'] for p in proofs)+UNMETERED_RESERVE<LIMIT
        ticket=dict(**snap, ref=j['ref'],job_sha=pin['sha'],cpu_active=cpu,gpu_active=gpu,gpu=j['gpu'])
        if service:
            ticket.update(basis)
            assert basis['same_inputs']['acknowledged']<ticket['time']
            save(restored(key),ticket)
        elif admitted:
            ticket.update(basis)
            assert basis['admission']['acknowledged']<ticket['time']
            save(after_capacity(key),ticket)
        else:
            save(renewed(key) if renew else recovered(key) if retry else receipt(key),ticket)
        tag=' · kiểm lại sau hai HTTP 429 · ' if renew else ' · đối soát sau HTTP 429 · ' if retry else ' · '
        if service:
            tag=service21.LABEL.removesuffix('CPU')
        elif admitted:
            tag=' · cấp lại sau khi chủ nhận screen06 · '
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {ticket['time']} {j['ref']}{tag}{'GPU' if j['gpu'] else 'CPU'} · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {ticket['quota']['available_hours']:.5f} giờ GPU. SHA-256 {pin['sha']}.\n")
        check()
        try:
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                res=api.kernels_push(str(LOCAL/'packages'/j['slug']))
        except requests.HTTPError as exc:
            if exc.response.status_code==429:
                rec=LOCAL/('service-denied' if service else 'capacity-denied' if admitted else 'renewal-denied' if renew else 'rate-limited-again' if retry else 'rate-limited')/j['slug']
                save(rec,dict(ref=j['ref'],job_sha=pin['sha'],http=429,attempt=basis['previous_requests']+1 if service else 4 if admitted else 3 if renew else 2 if retry else 1,
                              retry_after=exc.response.headers.get('Retry-After'),time=now()))
            raise
        assert not getattr(res,'error','')
        save(LOCAL/'submitted'/j['slug'],dict(**ticket,acknowledged=now()))
        print('SUBMITTED',j['ref'],flush=True)


def collect(key, fetch):
    check()
    j=job(key)
    pin=audit(key)
    assert read(receipt(key))['job_sha']==pin['sha']
    api=authenticate(j['owner'])
    status=state(api,j['ref'])
    print(j['ref'],status,flush=True)
    if status=='ERROR':
        page=next(output_pages(api,j['ref']))
        for row in json.loads(page.log):
            for line in row.get('data','').splitlines():
                if re.search(r'File ".+py", line|^\w+(?:Error|Exception):|^AssertionError|^BASE_(?:HASH|ENV|ARRAY) ',line) and not re.search(
                        r'cred|access|[Tt]oken|secret|[Kk]ey=|https?:|KGAT|password',line):
                    print(line[:145])
    if not fetch or status!='COMPLETE':
        return
    binding=verify_remote(api,j['ref'],pin['sha'],cpu=not j['gpu'])
    assert binding['gpu']==j['gpu'] and not binding['internet']
    out=collected(key)
    out.mkdir(exist_ok=True,parents=True,mode=0o700)
    if not (out/'remote.json').exists():
        save(out/'remote.json',binding)
    assert read(out/'remote.json')==binding
    if key in RENDERS:
        names=['spectral.json','pq.json','embeddings.npz']
        wanted={'wave21-'+key+'/'+name:name for name in names}
        wanted.update({'exports.json':'exports.json','proof.json':'proof.json'})
    else:
        filename='draws.bin' if key.startswith('part') else 'result.json'
        wanted={filename:filename,'proof.json':'proof.json'}
    seen=set()
    for page in output_pages(api,j['ref']):
        for item in page.files:
            if item.file_name not in wanted:
                continue
            p=out/wanted[item.file_name]
            if not p.exists():
                res=requests.get(item.url,timeout=120)
                assert res.ok
                if p.name.endswith('.json'):
                    json.loads(res.content)
                check()
                with p.open('xb') as f:
                    f.write(res.content)
            seen.add(item.file_name)
    assert seen==set(wanted)
    proof=read(out/'proof.json')
    assert proof['build']==pin['build'] and proof['protocol']==PROOF and proof['role']==key
    assert 0 < proof['elapsed'] < LIMIT
    if key in RENDERS:
        check_wave(key)
    else:
        assert proof['index']==j['index'] and proof['payload']==digest(out/filename)
        assert proof['weights']==read(PREV/'collected/part0/proof.json')['weights']
        if key.startswith('part'):
            assert proof['count']==1250+int(j['index']==0)+100*int(j['index']==7)
    print('VERIFIED',key,proof['elapsed'],proof['payload'],flush=True)


if __name__=='__main__':
    os.umask(0o077)
    cmd,key = sys.argv[1:]
    assert key in KEYS
    try:
        if cmd=='build':
            build(key)
        elif cmd=='same-inputs':
            submit(key,service=True)
        elif cmd=='capacity':
            submit(key,admitted=True)
        elif cmd in ('submit','retry','renew'):
            submit(key,retry=cmd=='retry',renew=cmd=='renew')
        elif cmd in ('status','collect'):
            collect(key,cmd=='collect')
        else:
            raise ValueError('Unsupported command')
    except Exception as e:
        print(type(e).__name__, [(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(e.__traceback__)][-6:],
              getattr(getattr(e,'response',None),'status_code',None))
        sys.exit(1)
