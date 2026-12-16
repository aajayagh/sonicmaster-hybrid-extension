"""Receipt-bound dispatcher for a waveform baseline and an equal-weight restoration rule."""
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
from . import round20 as old, round25 as control
from .audit import hold
from .common import D,PANEL,R,ROOT,digest,git,read,save
from .dispatch import encode,inventory,sha
from .round07 import verify_remote
from .round21 import verify_unassigned
from .screen_offline import unpack

PROOF='f6bc89140304210d2327e2f9b0a8769e4110125362890dcdea47fca68f16b63a'
RUN=R.parent/'r26'
LOCAL=old.LOCAL.parent/'r26'
TRAINER='vyonle'
REDUCER=control.OWNER
CROPS=old.CROPS
TRANSFER=REDUCER+'/sc203-v38-r26-values-v1'
ROLES=('fit','render','summary')
OWNERS=dict(zip(ROLES,(TRAINER,PRIMARY,REDUCER),strict=True))
ARMS=('direct26','linear26','blend26')
MODULES=('method26','train26','render26','summary26')
ENTRIES=dict(zip(ROLES,MODULES[1:],strict=True))


def count_parameters():
    dims=(2,8,16,24,40)
    enc=sum((8*a+1)*b for a,b in zip(dims,dims[1:]))
    dec=sum((3*b+1)*4*a for a,b in zip(dims,dims[1:]))
    middle=8*(4*40+2*40*(40+1))
    return enc+dec+middle


def assignment(role):
    owner=OWNERS[role]
    slug='sc203-v38-r26-'+role+'-r1'
    if role=='fit':
        datasets,kernels=[CROPS],[]
    elif role=='render':
        prior=old.job('time20')
        datasets,kernels=prior['datasets'],prior['kernels']
    else:
        datasets,kernels=[control.DATASET,TRANSFER],[]
    return dict(role=role,owner=owner,slug=slug,ref=owner+'/'+slug,gpu=role=='fit',
                datasets=datasets,kernels=kernels,entry='scripts.v38.'+ENTRIES[role])


def payload_paths():
    return {'scripts/v38/'+key+'.py':digest(ROOT/'scripts/v38'/(key+'.py')) for key in MODULES}


def identity():
    base=read(old.RUN/'protocol.json')
    previous=read(control.RUN/'protocol.json')
    assert digest(old.RUN/'protocol.json')==old.PROOF and digest(control.RUN/'protocol.json')==control.PROOF
    assert base['data']==previous['data'] and base['model']==previous['model']
    parent={n:{k:digest(folder/(k+'.json')) for k in ('protocol','result',receipt)}
            for n,folder,receipt in [('r20',old.RUN,'receipts'),('r25',control.RUN,'receipt')]}
    assert read(control.RUN/'receipt.json')['proof']['payload']==parent['r25']['result']
    assert previous['clean_manifest']==read(control.VERIFIED)['manifest']
    assert not read(control.RUN/'result.json')['counterfactual_joint']
    train={k:base['train'][k] for k in ('revision','split_sha256','crop_manifest_sha256','train_sources',
            'val_sources','dataset','dataset_id','ids_sha256','train_sha','samples_sha','clips','crop_frames')}
    train.update(parameters=count_parameters(),epochs=16,batch=7,lr=.001,seed=42,steps=6720,
                 channels=[2,8,16,24,40],dilations=[1,2,4,8,16,32,64,128],owner=TRAINER)
    assert train['dataset']==CROPS and train['dataset_id']==14232926
    controls=base['control_names']+base['alternatives']+['X','direct26','linear26']
    assert len(set(controls))==len(controls)==182 and 'blend26' not in controls
    assert set(controls[:-2])==set(previous['direct']+previous['routed'])
    return dict(run_id='r26',data=base['data'],model=base['model'],parent=parent,
          train=train,software=base['software'],guard_order=previous['guard_order'],
          guard_support=previous['guard_support'],weights=previous['weights'],tolerances=previous['tolerances'],
          metrics=base['metrics'],alternatives=['blend26'],control_names=controls,renders=list(ARMS),
          inputs=dict(r25_manifest=previous['clean_manifest'],files=payload_paths(),
                      r25_modules=previous['payload'],crop_staging=base['inputs']['crop_staging'],
                      original_files={k:sha(v) for k,v in old.original_files(base).items()}),
          compute=dict(owners=list(OWNERS.values()),jobs=[assignment(role) for role in ROLES],
                       gpu_hours_max=6,cpu_hours_max=10,private=True,internet=False))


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
    paths=[rel,*spec['inputs']['files']]
    for name,items in spec['parent'].items():
        paths.extend(str((RUN.parent/name/(field+'.json')).relative_to(ROOT)) for field in items)
    for key in paths:
        assert git('rev-parse',rev+':'+key)==git('hash-object',key)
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
    files={'spec26.json':(RUN/'protocol.json').read_bytes()}
    keys=['scripts/v38/'+ENTRIES[role]+'.py']
    data={}
    if role in ('fit','render'):
        keys.append('scripts/v38/method26.py')
    if role=='fit':
        split=R.parents[1]/'clean_retrain/clean_splits.json'
        assert digest(split)==spec['train']['split_sha256']
        obj=read(split)
        files['split.json']=encode({k:obj[k] for k in ('train_sources','val_sources')})
        assert sha(files['split.json'])==spec['train']['ids_sha256']
    elif role=='render':
        closed()
        original=old.original_files(read(old.RUN/'protocol.json'))
        assert spec['inputs']['original_files']=={k:sha(v) for k,v in original.items()}
        files.update(original)
        receipt=validate('fit')
        files['network.npz']=(paths('fit')[-1]/'network.npz').read_bytes()
        data['network']=receipt['payload']
        assert sha(files['network.npz'])==data['network']
    else:
        closed()
        proof=validate('render')
        from .stage26 import checked
        exported=checked()
        files.update(stats())
        files['plans.json']=(control.FOLDER/'r25-index.json').read_bytes()
        for k,h in spec['inputs']['r25_modules'].items():
            if k not in files:
                files[k]=(ROOT/k).read_bytes()
            assert sha(files[k])==h
        files['exports26.json']=exported
        data.update(manifest=sha(exported),network=proof['network_sha'],render=proof['payload'])
    for k in keys:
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
    files['lock26.json']=encode(lock)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r26')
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
    return files,meta,code,dict(job=plan,source=lock,build=sha(files['lock26.json']),sha=sha(code))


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
    assert 0<proof['elapsed']<3600*(6 if plan['gpu'] else 10)
    cfg=read(RUN/'protocol.json')
    if role=='fit':
        t=cfg['train']
        assert proof['payload']==digest(out/'network.npz')
        assert all(proof[k]==t[k] for k in ['seed','epochs','parameters','steps','train_sha','samples_sha','clips'])
        assert proof['initial_identity'] and proof['exact_reload'] and proof['sources']==420
        assert proof['torch']==cfg['fit_software']['torch'] and proof['numpy']==cfg['fit_software']['numpy']
        assert len(proof['history'])==16 and all(0<=x<float('inf') for x in proof['history'])
        assert re.fullmatch('[a-f0-9]{64}',proof['permutation_sha']) and proof['peak_vram']>0
    elif role=='render':
        assert set(proof['payload'])=={'pq.json','spectral.json','embeddings.npz'}
        assert all(digest(out/k)==value for k,value in proof['payload'].items())
        assert proof['versions']==cfg['software'] and proof['network_sha']==card['source']['network']
        assert proof['arms']==list(ARMS) and proof['exports']==digest(out/'exports.json')
        assert proof['sources']==80 and proof['clips']==560 and proof['timed_clips']==552
        assert set(proof['smoke_swaps'])==set(read(R/'protocol_envA0.json')['smoke_ids'])
        assert all(0<=gap<=1.e-5 for gap in proof['smoke_swaps'].values())
        assert 0<proof['filter_seconds']<proof['render_elapsed']<proof['elapsed']
        ids=read(R/'c3b/pq.json')['ids']
        hashes=read(out/'exports.json')
        assert sorted(hashes)==ids and all(set(row)==set(ARMS) for row in hashes.values())
        assert all(re.fullmatch('[0-9a-f]{64}',h) for row in hashes.values() for h in row.values())
        assert read(out/'pq.json')['ids']==ids==sorted(read(out/'spectral.json'))
    else:
        assert proof['payload']==digest(out/'result.json') and proof['weights']==cfg['weights']
        assert read(out/'result.json')['protocol']==PROOF
    return proof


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
            from .stage26 import verified
            verified(api)
            control.check_record(control.inspect_store(api))
        current,live,snap=inventory(api,owner,folder=LOCAL)
        assert plan['ref'] not in current
        verify_unassigned(api,plan)
        # Refuse to assume unused capacity when a different active computation is present.
        assert not live and snap['active']==0
        if plan['gpu']:
            assert snap['quota']['available_hours']>=spec['compute']['gpu_hours_max']
        data=dict(**snap,ref=plan['ref'],job_sha=record['sha'],cpu_active=0,gpu_active=0,gpu=plan['gpu'])
        save(ticket,data)
        check()
        device='GPU' if plan['gpu'] else 'CPU'
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {data['time']} {plan['ref']} · {device} · 0 CPU và 0 GPU kể cả hàng đợi. "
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
        for item in json.loads(next(output_pages(api,plan['ref'])).log):
            for line in item.get('data','').splitlines():
                if re.search(r'File ".+py", line|^\w+Error:|^AssertionError',line) and not re.search(
                        r'(?i)key|secret|token|cred|https?:|password|KGAT',line):
                    print(line[:132])
    if status!='COMPLETE':
        return
    remote=verify_remote(api,plan['ref'],card['sha'],cpu=not plan['gpu'])
    assert remote['gpu']==plan['gpu'] and not remote['internet']
    wanted={'proof.json':'proof.json'}
    if role=='render':
        wanted.update({'wave26/'+v:v for v in ('pq.json','spectral.json','embeddings.npz')})
        wanted['exports.json']='exports.json'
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
