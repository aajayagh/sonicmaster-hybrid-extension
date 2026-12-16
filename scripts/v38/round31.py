"""R31 release gates. The fit has no R23/R29 result dependency. The reducer requires both."""
import base64
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback
import zlib

import requests
from scripts.v37.remote import PRIMARY,authenticate,check,now,output_pages,state
from scripts.v37.build_recovery import stats
from . import round16 as levels, round25 as control, round26 as direct
from . import round23 as shape, round29 as spatial, round30 as panel
from .x_reference29 import verified_prior
from .audit import hold
from .common import D,PANEL,R,ROOT,digest,git,read,save
from .dispatch import encode,inventory,sha
from .round07 import verify_remote
from .round21 import verify_unassigned
from .screen_offline import unpack


PROOF='8109ae90d615a2514a8284a68e8b43224c281a05b4c8c481a61b54214f7314c5'
RUN=R.parent/'r31'
LOCAL=direct.LOCAL.parent/'r31'
TRAINER=direct.TRAINER
REDUCER=control.OWNER
CROPS=direct.CROPS
TRANSFER=REDUCER+'/sc203-v38-r31-values-v1'
GROUPS={'local':('local31','damp31'),'joint':('edge31','joint31')}
ROLES=('fit',*GROUPS,'summary')
OWNERS={'fit':TRAINER,'local':PRIMARY,'joint':PRIMARY,'summary':REDUCER}
ARMS=GROUPS['local']+GROUPS['joint']
FILES={'fit':('method16','train16','method31','train31'),
       'render':('method13','method16','gradient31','method31','render31'),
       'summary':('method28','summary26','summary31')}
SUPPORT=('round31','share31','stage31','audit31','report31','test_r31_contract','r31_lock',
         'history29','x_reference29','round30','r30_lock')


def count_parameters():
    return (7+1)*24+5*(24*3*3+1)*24+(24+1)*9


def assignment(role):
    owner=OWNERS[role]
    slug='sc203-v38-r31-'+role+'-r1'
    kind='render' if role in GROUPS else role
    if role=='fit':
        datasets,kernels=[CROPS],[]
    elif role in GROUPS:
        job=levels.job('h100k5')
        datasets,kernels=job['datasets'],job['kernels']
    else:
        datasets,kernels=[control.DATASET,TRANSFER],[]
    entry=FILES[kind][-1]
    return dict(role=role,owner=owner,slug=slug,ref=owner+'/'+slug,gpu=role=='fit',
                datasets=datasets,kernels=kernels,entry='scripts.v38.'+entry)


def anchors():
    base=read(levels.RUN/'protocol.json')
    assert digest(levels.RUN/'protocol.json')==levels.PROOF
    files=levels.original_files(base)
    first=levels.previous
    files['residual.json']=(first.collected('fit')/'residual.json').read_bytes()
    files['paired.json']=(first.collected('paired')/'exports.json').read_bytes()
    assert sha(files['residual.json'])==base['inputs']['residual']
    assert sha(files['paired.json'])==base['inputs']['paired_exports']
    assert sha(files['scripts/extension/v4_models.py'])==base['inputs']['v4_models']
    return files


def identity():
    check()
    base=read(levels.RUN/'protocol.json')
    prev=read(spatial.RUN/'protocol.json')
    design=read(panel.RUN/'protocol.json')
    assert digest(panel.RUN/'protocol.json')==panel.PROOF
    assert digest(spatial.RUN/'protocol.json')==spatial.PROOF
    assert digest(shape.RUN/'protocol.json')==shape.PROOF
    assert all(base[k]==prev[k]==design[k] for k in ('data','model'))
    assert all(base[k]==prev[k] for k in ('metrics','software','stats'))
    assert prev['weights']==design['weights'] and prev['inputs']['r25_manifest']==design['clean_manifest']
    assert design['registrations']['r29']==spatial.PROOF and design['registrations']['r23']==shape.PROOF
    parent={k:dict(v) for k,v in prev['parent'].items() if not k.startswith('screen')}
    for tag,h in (('r29',spatial.PROOF),('r30',panel.PROOF)):
        parent[tag]=dict(protocol=h)
    parent['r13'].update({k:digest(levels.previous.RUN/(k+'.json')) for k in ('protocol','result','receipts')})
    parent['r29']['x_reference']=digest(spatial.RUN/'x_reference.json')
    assert parent['r23']==dict(protocol=shape.PROOF)
    for tag,row in parent.items():
        assert all(digest(RUN.parent/tag/(k+'.json'))==v for k,v in row.items())
    old_train=base['train']
    proof=levels.check_fit('fitboth')
    recorded=read(levels.RUN/'training.json')
    assert recorded['protocol']==levels.PROOF and sum(j['proof']==proof for j in recorded['jobs'])==1
    train={k:v for k,v in old_train.items() if k not in ('network','fit','owners','parameters')}
    assert (train['dataset'],train['dataset_id'])==(CROPS,14232926)
    assert train['split_sha256']==base['data']['split_sha']
    assert train['train_sha']==proof['train_sha'] and train['samples_sha']==proof['samples_sha']
    assert count_parameters()==old_train['parameters']+6*25==26457
    train.update(steps=2100,parameters=count_parameters(),owner=TRAINER,permutation_sha=proof['permutation_sha'])
    controls=design['universe']+list(ARMS[:-1])
    assert len(set(controls))==len(controls)==201 and ARMS[-1] not in controls
    assets=anchors()
    data,_,history=verified_prior(prev)
    assert history['order']==design['order']
    assert sha(encode(data['points']))==read(spatial.RUN/'x_reference.json')['after']
    files={'scripts/v38/'+k+'.py':digest(ROOT/'scripts/v38'/(k+'.py')) for seq in FILES.values() for k in seq}
    for k in ('train16.py','method16.py','method13.py'):
        assert files['scripts/v38/'+k]==base['inputs']['modules'][k]
    for k in ('method28.py','summary26.py'):
        key='scripts/v38/'+k
        assert files[key]==prev['inputs']['files'][key]
    setup=read(direct.RUN/'protocol.json')
    assert parent['r26']['protocol']==direct.PROOF and setup['fit_software']=={k:proof[k] for k in ('torch','numpy')}
    return dict(run_id='r31',parent=parent,train=train,fit_software=setup['fit_software'],
       **{k:prev[k] for k in ('data','model','software','guard_order','guard_support','weights',
                             'tolerances','metrics','stats')},
       alternatives=[ARMS[-1]],control_names=controls,renders=list(ARMS),groups={k:list(v) for k,v in GROUPS.items()},
       inputs=dict(r25_manifest=design['clean_manifest'],files=files,r25_modules=prev['inputs']['r25_modules'],
                   crop_staging=setup['inputs']['crop_staging'],residual=sha(assets['residual.json']),
                   paired_exports=sha(assets['paired.json']),order=design['order'],history=history,
                   original_files={k:sha(v) for k,v in assets.items()}),
       compute=dict(owners=list(dict.fromkeys(OWNERS.values())),jobs=[assignment(r) for r in ROLES],
                    gpu_hours_max=2,cpu_hours_max=18,private=True,internet=False))


def protocol(remote=False):
    check()
    p=RUN/'protocol.json'
    assert digest(p)==PROOF
    spec=read(p)
    assert all(spec[k]==v for k,v in identity().items())
    rel=str(p.relative_to(ROOT))
    rev=git('log','-1','--format=%H','--',rel)
    assert re.fullmatch('[0-9a-f]{40}',rev)
    if remote:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    paths=[rel,*spec['inputs']['files'],*('scripts/v38/'+k+'.py' for k in SUPPORT),
           'docs/v38/SELF_REVIEW_R31_DESIGN.md','learn/v38_42_signed_contrasts.md']
    for name,items in spec['parent'].items():
        paths.extend(str((RUN.parent/name/(field+'.json')).relative_to(ROOT)) for field in items)
    for key in paths:
        assert git('rev-parse',rev+':'+key)==git('hash-object',key)
        if remote:
            assert git('rev-parse',tip+':'+key)==git('hash-object',key)
    direct.closed()
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(owner!='aajayagh' and pool[owner]['status']=='READY' and
               pool[owner]['bootstrap_pass'] is True for owner in OWNERS.values())
    assert digest(ROOT/'scripts/extension/v4_stage_pilot_kaggle.py')==spec['inputs']['crop_staging']
    return rev,spec


def paths(role):
    slug=assignment(role)['slug']
    return (LOCAL/'packages'/slug,LOCAL/'pins'/role,LOCAL/'jobs'/slug,
            LOCAL/'submitted'/slug,LOCAL/'collected'/role)


def marker(event):
    return LOCAL/'crops'/(TRAINER+'-'+event+'.json')


def closed():
    entry=read(marker('denied'))
    assert entry['resource']==CROPS and entry['reader']==TRAINER and entry['protocol']==PROOF
    assert not entry['can_read'] and entry['http']==403


def files_for(role,spec):
    assert role in ROLES
    files={'spec31.json':(RUN/'protocol.json').read_bytes()}
    kind='render' if role in GROUPS else role
    data={}
    if role=='fit':
        base=read(levels.RUN/'protocol.json')
        original,_=levels.paths_for('fitboth',base)
        name='scripts/extension/v4_models.py'
        files[name]=original[name]
        files['split.json']=original['split.json']
        assert sha(files[name])==spec['inputs']['original_files'][name]
        split=R.parents[1]/'clean_retrain/clean_splits.json'
        assert digest(split)==spec['train']['split_sha256']
        assert sha(files['split.json'])==spec['train']['ids_sha256']
    elif role in GROUPS:
        closed()
        original=anchors()
        assert spec['inputs']['original_files']=={k:sha(v) for k,v in original.items()}
        files.update(original)
        proof=validate('fit')
        files['network.npz']=(paths('fit')[-1]/'network.npz').read_bytes()
        data['network']=proof['payload']
        assert sha(files['network.npz'])==data['network']
    else:
        closed()
        from .stage31 import checked
        exported=checked()
        meta=json.loads(exported)
        assert meta['prior']==digest(panel.BIND) and meta['network']==validate('fit')['payload']
        assert meta['render']=={r:validate(r)['payload'] for r in GROUPS}
        files.update(stats())
        files['plans.json']=(control.FOLDER/'r25-index.json').read_bytes()
        for k,h in spec['inputs']['r25_modules'].items():
            if k not in files:
                files[k]=(ROOT/k).read_bytes()
            assert sha(files[k])==h
        files['exports31.json']=exported
        data.update(manifest=sha(exported),network=meta['network'],render=meta['render'],prior=meta['prior'])
    for key in FILES[kind]:
        k='scripts/v38/'+key+'.py'
        files[k]=(ROOT/k).read_bytes()
        assert sha(files[k])==spec['inputs']['files'][k]
    return files,data


def package(role,rev,spec):
    plan=assignment(role)
    files,extra=files_for(role,spec)
    for name,raw in files.items():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(raw,name,'exec')
    lock=dict(revision=rev,protocol=PROOF,role=role,files={k:sha(v) for k,v in files.items()},**extra)
    files['lock31.json']=encode(lock)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r31')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module({plan['entry']!r},run_name='__main__')
""".encode()
    compile(code,'kernel.py','exec')
    assert len(code)<900000,len(code)
    meta=dict(id=plan['ref'],title=plan['slug'],code_file='kernel.py',language='python',kernel_type='script',
              is_private=True,enable_gpu=plan['gpu'],enable_internet=False,enable_tpu=False,
              competition_sources=[],dataset_sources=plan['datasets'],kernel_sources=plan['kernels'])
    return files,meta,code,dict(job=plan,source=lock,build=sha(files['lock31.json']),sha=sha(code))


def build(role):
    rev,spec=protocol(True)
    folder,pin,ticket,ack,out=paths(role)
    assert not any(p.exists() for p in (folder,pin,ticket,ack,out))
    _,meta,code,card=package(role,rev,spec)
    check()
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    with (folder/'kernel.py').open('xb') as f:
        f.write(code)
    save(folder/'kernel-metadata.json',meta)
    save(pin,dict(**card,metadata=digest(folder/'kernel-metadata.json')))
    print('Packed',role,len(code),audit(role)['sha'])


def audit(role):
    rev,spec=protocol()
    folder,pin,_,_,_=paths(role)
    files,meta,code,card=package(role,rev,spec)
    assert code==(folder/'kernel.py').read_bytes() and unpack(code)==files
    assert read(folder/'kernel-metadata.json')==meta
    assert read(pin)==dict(**card,metadata=digest(folder/'kernel-metadata.json'))
    return read(pin)


def validate(role):
    folder,pin,ticket,ack,out=paths(role)
    plan=assignment(role)
    card=audit(role)
    receipt=read(ticket)
    bound=read(ack)
    assert all(bound[k]==v for k,v in receipt.items()) and receipt['time']<=bound['acknowledged']
    assert receipt['job_sha']==card['sha'] and receipt['ref']==plan['ref'] and receipt['gpu']==plan['gpu']
    assert read(out/'remote.json')==dict(ref=plan['ref'],version=1,sha256=card['sha'],private=True,
                                        gpu=plan['gpu'],internet=False)
    proof=read(out/'proof.json')
    assert proof['role']==role and proof['protocol']==PROOF and proof['revision']==card['source']['revision']
    assert proof['build']==card['build'] and proof['gpu']==plan['gpu']
    cfg=read(RUN/'protocol.json')
    limit=cfg['compute']['gpu_hours_max' if plan['gpu'] else 'cpu_hours_max']
    assert 0<proof['elapsed']<3600*limit
    if role=='fit':
        verify_fit(proof,cfg,digest(out/'network.npz'))
    elif role in GROUPS:
        arms=GROUPS[role]
        assert set(proof['payload'])=={'pq.json','spectral.json','embeddings.npz','diagnostics.json'}
        assert proof['prior_sha']==cfg['inputs']['paired_exports'] and proof['model_sha']==cfg['inputs']['residual']
        assert all(digest(out/k)==value for k,value in proof['payload'].items())
        assert proof['versions']==cfg['software'] and proof['network_sha']==card['source']['network']
        assert proof['arms']==list(arms) and proof['exports']==digest(out/'exports.json')
        assert proof['sources']==80 and proof['clips']==560 and proof['timed_clips']==552
        assert set(proof['identity'])==set(read(R/'protocol_envA0.json')['smoke_ids'])
        assert all(0<=gap<=1.e-5 for gap in proof['identity'].values())
        assert 0<=proof['dense_error']<=1e-10
        assert 0<proof['filter_seconds']<proof['render_elapsed']<proof['elapsed']
        assert 0<proof['score_seconds']<proof['elapsed']-proof['render_elapsed']
        ids=read(R/'c3b/pq.json')['ids']
        hashes=read(out/'exports.json')
        assert sorted(hashes)==ids and all(set(row)==set(arms) for row in hashes.values())
        assert all(re.fullmatch('[0-9a-f]{64}',h) for row in hashes.values() for h in row.values())
        pq,spectral=read(out/'pq.json'),read(out/'spectral.json')
        diag=read(out/'diagnostics.json')
        assert pq['ids']==ids==sorted(spectral)==sorted(diag)
        assert set(pq['scores'])==set(arms) and all(len(row)==560 for row in pq['scores'].values())
        assert all(set(row)==set(arms) for col in (spectral,diag) for row in col.values())
    else:
        assert proof['payload']==digest(out/'result.json') and proof['weights']==cfg['weights']
        report=read(out/'result.json')
        assert report['protocol']==PROOF and report['version']=='r31'
        for key in ('prior','network','manifest','render'):
            assert report['technical'][key]==card['source'][key]
    return proof


def verify_fit(proof,cfg,payload):
    t=cfg['train']
    assert proof['payload']==payload and re.fullmatch('[a-f0-9]{64}',payload)
    assert proof['gpu'] is True and proof['role']=='fit' and proof['exact_reload'] is True
    for key in ('seed','epochs','parameters','steps','train_sha','samples_sha','clips','permutation_sha'):
        assert proof[key]==t[key],key
    assert proof['sources']==t['train_sources']==420 and proof['peak_vram']>0
    assert all(proof[k]==cfg['fit_software'][k] for k in ('torch','numpy'))
    assert len(proof['history'])==10
    assert all(len(row)==3 and all(type(x) in (int,float) and 0<=x<float('inf') for x in row)
               for row in proof['history'])


def ready_to_render(api):
    # The older dispatcher cannot admit a source job unknown to its registered roster.
    # Keep the source owner's summary first, with its ACK and code verified.
    job=shape.job('summary')
    ack=read(shape.LOCAL/'submitted'/job['slug'])
    assert ack['ref']==job['ref'] and ack['job_sha']==shape.audit('summary')['sha']
    assert state(api,job['ref']) in ('QUEUED','RUNNING','SUBMITTED','PENDING','STARTING','COMPLETE')
    assert verify_remote(api,job['ref'],ack['job_sha'],cpu=True)['private']


def capacity(api,plan,live,snap):
    cpu=gpu=0
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    for ref,status in live.items():
        assert status in ('QUEUED','RUNNING','PENDING','STARTING','SUBMITTED')
        assert ref.startswith(plan['owner']+'/sc203-') and ref!=plan['ref']
        if ref.startswith(PRIMARY+'/sc203-v38-'):
            assert plan['role'] in GROUPS
            if ref==shape.job('summary')['ref']:
                pin=shape.audit('summary')
                ack=read(shape.LOCAL/'submitted'/shape.job('summary')['slug'])
            elif ref==spatial.assignment('render')['ref']:
                pin=spatial.audit('render')
                ack=read(spatial.paths('render')[3])
            else:
                role,=[k for k in GROUPS if assignment(k)['ref']==ref]
                pin=audit(role)
                ack=read(paths(role)[3])
            assert ack['ref']==ref and ack['job_sha']==pin['sha'] and not ack['gpu']
            assert verify_remote(api,ref,pin['sha'],cpu=True)['private']
            cpu+=1
            continue
        q=ApiGetKernelRequest()
        q.user_name,q.kernel_slug=ref.split('/')
        with api.build_kaggle_client() as client:
            m=client.kernels.kernels_api_client.get_kernel(q).metadata
        assert not m.enable_tpu and m.current_version_number>=1
        if m.enable_gpu:
            gpu+=1
        else:
            cpu+=1
    assert len(live)==snap['active']==cpu+gpu and snap['owner']==plan['owner']
    assert cpu+int(not plan['gpu'])<=5 and gpu+int(plan['gpu'])<=2
    return cpu,gpu


def submit(role):
    rev,spec=protocol(True)
    folder,pin,ticket,ack,out=paths(role)
    plan=assignment(role)
    owner=plan['owner']
    record=audit(role)
    assert not any(p.exists() for p in (ticket,ack,out)) and plan['ref'] not in (D/'LEASE.md').read_text()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if role=='fit':
            assert read(marker('readback'))['can_read'] and not marker('revoke-intent').exists()
            assert api.dataset_list_files(CROPS,page_size=20).files
        else:
            closed()
        if role=='summary':
            assert sum(validate(k)['elapsed'] for k in GROUPS)<spec['compute']['cpu_hours_max']*3600
            from .stage31 import verified
            verified(api)
            control.check_record(control.inspect_store(api))
        if role in GROUPS:
            ready_to_render(api)
        current,live,snap=inventory(api,owner,folder=LOCAL)
        assert plan['ref'] not in current
        verify_unassigned(api,plan)
        cpu,gpu=capacity(api,plan,live,snap)
        if plan['gpu']:
            assert snap['quota']['available_hours']>=spec['compute']['gpu_hours_max']
        data=dict(**snap,ref=plan['ref'],job_sha=record['sha'],cpu_active=cpu,gpu_active=gpu,gpu=plan['gpu'])
        save(ticket,data)
        check()
        device='GPU' if plan['gpu'] else 'CPU'
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {data['time']} {plan['ref']} · {device} · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {data['quota']['available_hours']:.5f} giờ GPU. SHA-256 {data['job_sha']}.\n")
        check()
        try:
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                reply=api.kernels_push(str(folder))
        except requests.HTTPError as exc:
            if exc.response.status_code==429:
                save(LOCAL/'denied'/role,dict(ref=plan['ref'],http=429,time=now(),job_sha=data['job_sha'],
                                             retry_after=exc.response.headers.get('Retry-After')))
            raise
        assert not getattr(reply,'error','')
        save(ack,dict(**data,acknowledged=now()))
        print('Submitted',plan['ref'])


def collect(role):
    check()
    plan=assignment(role)
    _,_,ticket,ack,out=paths(role)
    card=audit(role)
    assert read(ticket)['job_sha']==read(ack)['job_sha']==card['sha']
    api=authenticate(plan['owner'])
    status=state(api,plan['ref'])
    print(plan['ref'],status,flush=True)
    if status=='ERROR':
        log=next(output_pages(api,plan['ref'])).log
        (LOCAL/'failures').mkdir(mode=0o700,parents=True,exist_ok=True)
        hold(LOCAL/'failures'/(plan['slug']+'.json'),log.encode())
        for item in json.loads(log):
            for line in item.get('data','').splitlines():
                if re.search(r'File ".+py", line|^\w+Error:|^AssertionError',line) and not re.search(
                        r'(?i)key|secret|token|cred|https?:|password|KGAT',line):
                    print(line[:132])
    if status!='COMPLETE':
        return
    remote=verify_remote(api,plan['ref'],card['sha'],cpu=not plan['gpu'])
    assert remote['gpu']==plan['gpu'] and not remote['internet']
    wanted={'proof.json':'proof.json'}
    if role in GROUPS:
        wanted.update({'wave31/'+v:v for v in ('pq.json','spectral.json','embeddings.npz')})
        wanted['exports.json']='exports.json'
        wanted['diagnostics.json']='diagnostics.json'
    else:
        name='network.npz' if role=='fit' else 'result.json'
        wanted[name]=name
    check()
    out.mkdir(parents=True,mode=0o700,exist_ok=True)
    hold(out/'remote.json',encode(remote))
    seen=set()
    for page in output_pages(api,plan['ref']):
        for item in page.files:
            if item.file_name not in wanted:
                continue
            p=out/wanted[item.file_name]
            assert item.file_name not in seen
            if not p.exists():
                response=requests.get(item.url,timeout=120)
                assert response.ok
                if p.suffix=='.json':
                    json.loads(response.content)
                hold(p,response.content)
            seen.add(item.file_name)
    assert seen==set(wanted)
    print('Verified',role,validate(role)['elapsed'])


if __name__=='__main__':
    os.umask(0o077)
    action,role=sys.argv[1:]
    assert role in ROLES
    try:
        {'build':build,'submit':submit,'collect':collect,'audit':audit}[action](role)
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)][-6:],
              getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)
