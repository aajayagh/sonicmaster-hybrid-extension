"""Receipt-bound dispatcher for stereo covariance allocation on a fixed historical roster."""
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
from . import round17 as old, round25 as control, round23 as shape, round26 as direct
from .history29 import prior, roster, BASE, levels
from .audit import hold
from .common import D,PANEL,R,ROOT,digest,git,read,save
from .dispatch import encode,inventory,sha
from .round07 import verify_remote
from .round21 import verify_unassigned
from .screen_offline import unpack

PROOF='76388879212bf80bd242dd4bf8286c9232d04f16a24be3bb31540e2a6e125377'
RUN=R.parent/'r29'
LOCAL=old.LOCAL.parent/'r29'
REDUCER=control.OWNER
TRANSFER=REDUCER+'/sc203-v38-r29-values-v1'
ROLES=('render','summary')
OWNERS={'render':PRIMARY,'summary':REDUCER}
ARMS=('free29','flat29','project29')
MODULES={'render':('covariance_gain','spatial_gain','method16','method29','render29'),
         'summary':('method28','summary26','summary29')}


def assignment(role):
    assert role in ROLES
    owner=OWNERS[role]
    slug='sc203-v38-r29-'+role+'-r1'
    if role=='render':
        source=old.job(BASE)
        datasets,kernels=source['datasets'],source['kernels']
    else:
        datasets,kernels=[control.DATASET,TRANSFER],[]
    return dict(role=role,owner=owner,slug=slug,ref=owner+'/'+slug,gpu=False,
                datasets=datasets,kernels=kernels,entry='scripts.v38.'+role+'29')


def anchor_package():
    previous=read(old.RUN/'protocol.json')
    assert digest(old.RUN/'protocol.json')==old.PROOF
    pkg,meta=old.paths_for(BASE,previous)
    assert meta['model_sha']==previous['inputs']['residual']
    assert meta['views_sha']==old.views.check_views()['payload']
    pkg['anchor.json']=(old.collected(BASE)/'exports.json').read_bytes()
    pkg['network.npz']=(levels.collected('fitboth')/'network.npz').read_bytes()
    assert sha(pkg['anchor.json'])==old.check_wave(BASE)['exports']
    assert sha(pkg['network.npz'])==shape.predictors()['fitboth']
    return pkg,meta


def identity():
    check()
    base=read(old.RUN/'protocol.json')
    previous=read(control.RUN/'protocol.json')
    assert previous['data']==base['data'] and previous['model']==base['model']
    assert digest(control.RUN/'protocol.json')==control.PROOF
    assert previous['clean_manifest']==read(control.VERIFIED)['manifest']
    parent={}
    for name in ('r15','r16','r17','r21','r25','r26','r28','screen15','screen16'):
        folder=RUN.parent/name
        kind='receipt' if name in ('r25','screen15','screen16') else 'receipts'
        parent[name]={k:digest(folder/(k+'.json')) for k in ('protocol','result',kind)}
        rec=read(folder/(kind+'.json'))
        proof=rec['proof'] if kind=='receipt' else rec['jobs'][-1]['proof']
        assert proof['payload']==parent[name]['result'] and proof['protocol']==parent[name]['protocol']
        if name.startswith('screen'):
            assert read(folder/'result.json')['passed']
    for name in ('r13','r16'):
        parent.setdefault(name,{})['training']=digest(RUN.parent/name/'training.json')
    parent['r23']={'protocol':digest(shape.RUN/'protocol.json')}
    assert parent['r23']['protocol']==shape.PROOF
    controls=roster()+list(ARMS[:-1])
    assert len(set(controls))==len(controls)==192 and ARMS[-1] not in controls
    anchor,meta=anchor_package()
    _,_,evidence=prior()
    files={'scripts/v38/'+k+'.py':digest(ROOT/'scripts/v38'/(k+'.py')) for seq in MODULES.values() for k in seq}
    validated=read(RUN.parent/'screen16/protocol.json')
    assert all(files[k]==v if k in files else sha(anchor[k])==v
               for k,v in validated['payload'].items() if k not in ('plans.json','scripts/v38/screen16_worker.py'))
    assert files['scripts/v38/method16.py']==read(shape.RUN/'protocol.json')['inputs']['modules']['method16.py']
    return dict(run_id='r29',data=base['data'],model=base['model'],parent=parent,
          software=base['software'],guard_order=previous['guard_order'],guard_support=previous['guard_support'],
          weights=previous['weights'],tolerances=previous['tolerances'],metrics=base['metrics'],
          stats=base['stats'],alternatives=['project29'],control_names=controls,renders=list(ARMS),
          inputs=dict(r25_manifest=previous['clean_manifest'],files=files,r25_modules=previous['payload'],
                      views=meta['views_sha'],residual=meta['model_sha'],history=evidence,
                      fitboth=sha(anchor['network.npz']),anchor=sha(anchor['anchor.json']),
                      original_files={k:sha(v) for k,v in anchor.items()}),
          compute=dict(owners=list(OWNERS.values()),jobs=[assignment(role) for role in ROLES],
                       gpu_hours_max=0,cpu_hours_max=12,private=True,internet=False))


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
    paths=[rel,*spec['inputs']['files'],*('scripts/v38/'+k+'.py' for k in
           ('history29','round29','stage29','audit29','report29','test_r29_contract'))]
    for name,items in spec['parent'].items():
        paths.extend(str((RUN.parent/name/(field+'.json')).relative_to(ROOT)) for field in items)
    # The release retains the original worker and input hashes, including the raw history.
    from .x_reference29 import verify_release
    updated=verify_release(rev,spec,tip if remote else None)
    assert updated<=set(paths)
    for key in paths:
        if key not in updated:
            assert git('rev-parse',rev+':'+key)==git('hash-object',key)
            if remote:
                assert git('rev-parse',tip+':'+key)==git('hash-object',key)
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(owner!='aajayagh' and pool[owner]['status']=='READY' and
               pool[owner]['bootstrap_pass'] is True for owner in OWNERS.values())
    direct.closed()
    return rev,spec


def paths(role):
    slug=assignment(role)['slug']
    return (LOCAL/'packages'/slug,LOCAL/'pins'/role,LOCAL/'jobs'/slug,
            LOCAL/'submitted'/slug,LOCAL/'collected'/role)


def files_for(role,spec):
    files={'spec29.json':(RUN/'protocol.json').read_bytes()}
    if role=='render':
        archive,data=anchor_package()
        assert spec['inputs']['original_files']=={k:sha(v) for k,v in archive.items()}
        files.update(archive)
        data['network']=spec['inputs']['fitboth']
    else:
        proof=validate('render')
        from .stage29 import checked
        exported=checked()
        files.update(stats())
        files['plans.json']=(control.FOLDER/'r25-index.json').read_bytes()
        for k,h in spec['inputs']['r25_modules'].items():
            if k not in files:
                files[k]=(ROOT/k).read_bytes()
            assert sha(files[k])==h
        files['exports29.json']=exported
        data=dict(manifest=sha(exported),network=proof['network_sha'],render=proof['payload'])
    for key in MODULES[role]:
        k='scripts/v38/'+key+'.py'
        assert k not in files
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
    files['lock29.json']=encode(lock)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r29')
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
    return files,meta,code,dict(job=plan,source=lock,build=sha(files['lock29.json']),sha=sha(code))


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
    assert 0<proof['elapsed']<3600*12
    cfg=read(RUN/'protocol.json')
    if role=='render':
        assert set(proof['payload'])=={'pq.json','spectral.json','embeddings.npz','spatial.json'}
        assert proof['anchor']==cfg['inputs']['anchor'] and proof['views_sha']==cfg['inputs']['views']
        assert proof['model_sha']==cfg['inputs']['residual']
        assert all(digest(out/k)==value for k,value in proof['payload'].items())
        assert proof['versions']==cfg['software'] and proof['network_sha']==card['source']['network']
        assert proof['arms']==list(ARMS) and proof['exports']==digest(out/'exports.json')
        assert proof['sources']==80 and proof['clips']==560 and proof['timed_clips']==552
        assert set(proof['smoke'])==set(read(R/'protocol_envA0.json')['smoke_ids'])
        assert all(0<=gap<=1.e-5 for gap in proof['smoke'].values())
        assert 0<proof['filter_seconds']<proof['render_elapsed']<proof['elapsed']
        ids=read(R/'c3b/pq.json')['ids']
        hashes=read(out/'exports.json')
        assert sorted(hashes)==ids and all(set(row)==set(ARMS) for row in hashes.values())
        assert all(re.fullmatch('[0-9a-f]{64}',h) for row in hashes.values() for h in row.values())
        pq,spectral=read(out/'pq.json'),read(out/'spectral.json')
        assert pq['ids']==ids==sorted(spectral)==sorted(read(out/'spatial.json'))
        assert set(pq['scores'])==set(ARMS) and all(len(row)==560 for row in pq['scores'].values())
        assert all(set(row)==set(ARMS) for row in spectral.values())
        assert 0<proof['score_seconds']<proof['elapsed']-proof['render_elapsed']
        assert all(set(r)==set(ARMS)|{BASE} for r in read(out/'spatial.json').values())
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
        if role=='summary':
            assert validate('render')['elapsed']<spec['compute']['cpu_hours_max']*3600
            from .stage29 import verified
            verified(api)
            control.check_record(control.inspect_store(api))
        current,live,snap=inventory(api,owner,folder=LOCAL)
        assert plan['ref'] not in current
        verify_unassigned(api,plan)
        if role=='render':
            # The source owner gives the earlier study priority over every R29 request.
            for key in shape.RENDERS:
                job=shape.job(key)
                prior_ack=read(shape.LOCAL/'submitted'/job['slug'])
                assert job['ref'] in current and prior_ack['ref']==job['ref']
                assert prior_ack['job_sha']==shape.audit(key)['sha']
                assert state(api,job['ref']) in ('RUNNING','COMPLETE')
                assert verify_remote(api,job['ref'],prior_ack['job_sha'],cpu=True)['private']
        cpu=gpu=0
        from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
        for ref,status in live.items():
            assert ref.startswith(owner+'/sc203-')
            assert status in ('QUEUED','RUNNING','PENDING','STARTING','SUBMITTED')
            if ref.startswith(owner+'/sc203-v38-'):
                assert role=='render' and ref in {shape.job(k)['ref'] for k in shape.RENDERS}
            req=ApiGetKernelRequest()
            req.user_name,req.kernel_slug=ref.split('/')
            with api.build_kaggle_client() as client:
                m=client.kernels.kernels_api_client.get_kernel(req).metadata
            assert m.current_version_number>=1 and not m.enable_tpu
            if m.enable_gpu:
                gpu+=1
            else:
                cpu+=1
        assert len(live)==snap['active']==cpu+gpu and cpu<5 and gpu<=2 and not plan['gpu']
        data=dict(**snap,ref=plan['ref'],job_sha=record['sha'],cpu_active=cpu,gpu_active=gpu,gpu=False)
        save(ticket,data)
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {data['time']} {plan['ref']} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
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
                if re.search(r'File ".+py", line|^\w+Error:|^AssertionError|^ANCHOR_(?:HASH|ENV|ARRAY) ',line) and not re.search(
                        r'(?i)key|secret|token|cred|https?:|password|KGAT',line):
                    print(line[:132])
    if status!='COMPLETE':
        return
    remote=verify_remote(api,plan['ref'],card['sha'],cpu=not plan['gpu'])
    assert remote['gpu']==plan['gpu'] and not remote['internet']
    wanted={'proof.json':'proof.json'}
    if role=='render':
        wanted.update({'wave29/'+v:v for v in ('pq.json','spectral.json','embeddings.npz')})
        wanted.update({'exports.json':'exports.json','spatial.json':'spatial.json'})
    else:
        name='result.json'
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
