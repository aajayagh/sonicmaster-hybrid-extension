"""R32 dispatcher. Frozen magnitude, one shared unit phase, no new training."""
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
from . import round25 as control, round29 as spatial, round31 as edges
from .x_reference29 import verified_prior
from .audit import hold
from .common import D,PANEL,R,ROOT,digest,git,read,save
from .dispatch import encode,inventory,sha
from .round07 import verify_remote
from .round21 import verify_unassigned
from .screen_offline import unpack

PROOF='9d7b4cbe2a26689f0dbf7bf457801eb662ca066eb77e8eab9df360d4ac8f3c1c'
RUN=R.parent/'r32'
LOCAL=spatial.LOCAL.parent/'r32'
REDUCER=control.OWNER
TRANSFER=REDUCER+'/sc203-v38-r32-values-v1'
GROUPS={'shared':('mirror32','common32'),'separate':('separate32',)}
ROLES=(*GROUPS,'summary')
OWNERS={'shared':PRIMARY,'separate':PRIMARY,'summary':REDUCER}
ARMS=('mirror32','separate32','common32')
FIXED='free29'
MODULES={'render':('covariance_gain','spatial_gain','method16','screen16_worker','phase_step',
                   'screen18_worker','method32','render32'),
         'summary':('method28','summary26','summary32')}
SUPPORT=('round32','stage32','audit32','report32','r32_lock','test_r32_contract','round29','stage29','round31',
         'stage31','history29','x_reference29','round30','r30_lock')


def assignment(role):
    assert role in ROLES
    owner=OWNERS[role]
    slug='sc203-v38-r32-'+role+'-r1'
    job=spatial.assignment('render')
    datasets,kernels=(job['datasets'],job['kernels']) if role in GROUPS else ([control.DATASET,TRANSFER],[])
    return dict(role=role,owner=owner,slug=slug,ref=owner+'/'+slug,gpu=False,
                datasets=datasets,kernels=kernels,
                entry='scripts.v38.'+('render32' if role in GROUPS else 'summary32'))


def identity():
    check()
    base=read(spatial.RUN/'protocol.json')
    prev=read(edges.RUN/'protocol.json')
    assert digest(spatial.RUN/'protocol.json')==spatial.PROOF
    assert digest(edges.RUN/'protocol.json')==edges.PROOF
    assert prev['parent']['r29']['protocol']==spatial.PROOF
    fields=('data','model','software','guard_order','guard_support','weights','tolerances','metrics','stats')
    assert all(base[k]==prev[k] for k in fields)
    assert base['inputs']['history']==prev['inputs']['history']
    parent={k:dict(v) for k,v in prev['parent'].items()}
    parent['r31']={k:digest(edges.RUN/(k+'.json')) for k in ('protocol','training')}
    for tag in ('screen16','screen18','screen19','r23'):
        root=RUN.parent/tag
        kind='receipt' if tag.startswith('screen') else 'receipts'
        parent[tag]={k:digest(root/(k+'.json')) for k in ('protocol','result',kind)}
        rec=read(root/(kind+'.json'))
        proof=rec['proof'] if kind=='receipt' else rec['jobs'][-1]['proof']
        assert proof['payload']==parent[tag]['result'] and proof['protocol']==parent[tag]['protocol']
        if tag.startswith('screen'):
            result=read(root/'result.json')
            assert result['passed'] and result['constructed_only'] and not result['performance_scored']
    for tag,row in parent.items():
        assert all(digest(RUN.parent/tag/(k+'.json'))==v for k,v in row.items())
    assert parent['r23']['protocol']==prev['parent']['r23']['protocol']
    controls=prev['control_names']+prev['alternatives']+list(ARMS[:-1])
    assert len(set(controls))==len(controls)==204 and ARMS[-1] not in controls
    assert {FIXED,'A0','M0','X',*edges.ARMS,*spatial.ARMS}<=set(controls)
    files={'scripts/v38/'+k+'.py':digest(ROOT/'scripts/v38'/(k+'.py')) for seq in MODULES.values() for k in seq}
    anchor,meta=spatial.anchor_package()
    assert base['inputs']['original_files']=={k:sha(v) for k,v in anchor.items()}
    assert meta['model_sha']==base['inputs']['residual'] and meta['views_sha']==base['inputs']['views']
    for k,h in read(RUN.parent/'screen18/protocol.json')['payload'].items():
        if k!='plans.json':
            assert (files[k] if k in files else sha(anchor[k]))==h
    assert all(files[k]==h for k,h in base['inputs']['files'].items() if k in files)
    data,_,history=verified_prior(base)
    assert sha(encode(data['points']))==read(spatial.RUN/'x_reference.json')['after']
    assert history['order']==prev['inputs']['order']
    return dict(run_id='r32',parent=parent,**{k:base[k] for k in fields},alternatives=[ARMS[-1]],
        control_names=controls,renders=list(ARMS),groups={k:list(v) for k,v in GROUPS.items()},
        inputs=dict(base['inputs'],files=files,order=history['order']),
        compute=dict(owners=[PRIMARY,REDUCER],jobs=[assignment(role) for role in ROLES],
                     gpu_hours_max=0,cpu_hours_max=18,private=True,internet=False))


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
           'docs/v38/SELF_REVIEW_R32_DESIGN.md','learn/v38_46_spatial_phase_controls.md']
    for name,items in spec['parent'].items():
        paths.extend(str((RUN.parent/name/(field+'.json')).relative_to(ROOT)) for field in items)
    for key in paths:
        assert git('rev-parse',rev+':'+key)==git('hash-object',key)
        if remote:
            assert git('rev-parse',tip+':'+key)==git('hash-object',key)
    edges.closed()
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(owner!='aajayagh' and pool[owner]['status']=='READY' and
               pool[owner]['bootstrap_pass'] is True for owner in OWNERS.values())
    return rev,spec


def paths(role):
    slug=assignment(role)['slug']
    return (LOCAL/'packages'/slug,LOCAL/'pins'/role,LOCAL/'jobs'/slug,
            LOCAL/'submitted'/slug,LOCAL/'collected'/role)


def files_for(role,spec):
    files={'spec32.json':(RUN/'protocol.json').read_bytes()}
    if role in GROUPS:
        archive,data=spatial.anchor_package()
        assert spec['inputs']['original_files']=={k:sha(v) for k,v in archive.items()}
        files.update(archive)
        data['network']=spec['inputs']['fitboth']
    else:
        proofs={key:validate(key) for key in GROUPS}
        from .stage32 import checked
        exported=checked()
        manifest=json.loads(exported)
        files.update(stats())
        files['plans.json']=(control.FOLDER/'r25-index.json').read_bytes()
        for k,h in spec['inputs']['r25_modules'].items():
            if k not in files:
                files[k]=(ROOT/k).read_bytes()
            assert sha(files[k])==h
        files['exports32.json']=exported
        data=dict(manifest=sha(exported),network=spec['inputs']['fitboth'],
                  render={key:v['payload'] for key,v in proofs.items()},prior=manifest['prior'],
                  fixed_exports=manifest['fixed_exports'])
        assert all(data[k]==manifest[k] for k in ('render','network'))
    for key in MODULES['render' if role in GROUPS else 'summary']:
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
    files['lock32.json']=encode(lock)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r32')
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
    return files,meta,code,dict(job=plan,source=lock,build=sha(files['lock32.json']),sha=sha(code))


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
    if role in GROUPS:
        assert set(proof['payload'])=={'pq.json','spectral.json','embeddings.npz','diagnostics.json'}
        assert proof['anchor']==cfg['inputs']['anchor'] and proof['views_sha']==cfg['inputs']['views']
        assert proof['model_sha']==cfg['inputs']['residual']
        assert all(digest(out/k)==value for k,value in proof['payload'].items())
        assert proof['versions']==cfg['software'] and proof['network_sha']==card['source']['network']
        arms=GROUPS[role]
        assert proof['probes'] and proof['arms']==list(arms) and proof['exports']==digest(out/'exports.json')
        assert proof['sources']==80 and proof['clips']==560 and proof['timed_clips']==552
        assert set(proof['smoke'])==set(read(R/'protocol_envA0.json')['smoke_ids'])
        assert all(0<=gap<=1.e-5 for gap in proof['smoke'].values())
        assert 0<proof['filter_seconds']<proof['render_elapsed']<proof['elapsed']
        ids=read(R/'c3b/pq.json')['ids']
        hashes=read(out/'exports.json')
        assert sorted(hashes)==ids and all(set(row)=={FIXED,*arms} for row in hashes.values())
        assert all(re.fullmatch('[0-9a-f]{64}',h) for row in hashes.values() for h in row.values())
        pq,spectral=read(out/'pq.json'),read(out/'spectral.json')
        assert pq['ids']==ids==sorted(spectral)==sorted(read(out/'diagnostics.json'))
        assert set(pq['scores'])==set(arms) and all(len(row)==560 for row in pq['scores'].values())
        assert all(set(row)==set(arms) for row in spectral.values())
        assert 0<proof['score_seconds']<proof['elapsed']-proof['render_elapsed']
        assert all(set(r)=={FIXED,*arms} for r in read(out/'diagnostics.json').values())
    else:
        assert proof['payload']==digest(out/'result.json') and proof['weights']==cfg['weights']
        assert read(out/'result.json')['protocol']==PROOF
        assert sum(validate(k)['elapsed'] for k in GROUPS)+proof['elapsed']<=cfg['compute']['cpu_hours_max']*3600
    return proof


def earlier_jobs(api,current):
    for study,tag in [(spatial,'render'),(edges,'local'),(edges,'joint')]:
        ref=study.assignment(tag)['ref']
        folder,pin,ticket,ack,_=study.paths(tag)
        assert read(ack)['ref']==ref and read(ack)['job_sha']==read(pin)['sha']==read(ticket)['job_sha']
        assert digest(folder/'kernel.py')==read(pin)['sha']
        assert current[ref][1] in ('RUNNING','COMPLETE')
        assert verify_remote(api,ref,read(pin)['sha'],cpu=True)['private']


def admitted(api, owner, role, live, snap):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    expected={spatial.assignment('render')['ref']:(spatial,'render')}
    expected.update({edges.assignment(k)['ref']:(edges,k) for k in edges.GROUPS})
    expected.update({assignment(k)['ref']:(sys.modules[__name__],k) for k in GROUPS if k!=role})
    cpu=gpu=0
    for ref,status in live.items():
        assert status in ('QUEUED','RUNNING','PENDING','STARTING','SUBMITTED')
        assert ref.startswith(owner+'/sc203-') and ref!=assignment(role)['ref']
        if ref.startswith(owner+'/sc203-v38-'):
            assert role in GROUPS and ref in expected
            study,tag=expected[ref]
            folder,pin,ticket,ack,_=study.paths(tag)
            h=read(pin)['sha']
            assert h==digest(folder/'kernel.py')==read(ack)['job_sha']==read(ticket)['job_sha']
            assert read(ack)['ref']==ref and not read(ack)['gpu']
            assert verify_remote(api,ref,h,cpu=True)['private']
            cpu+=1
            continue
        req=ApiGetKernelRequest()
        req.user_name,req.kernel_slug=ref.split('/')
        with api.build_kaggle_client() as client:
            m=client.kernels.kernels_api_client.get_kernel(req).metadata
        assert m.current_version_number>=1 and not m.enable_tpu
        if m.enable_gpu:
            gpu+=1
        else:
            cpu+=1
    assert len(live)==snap['active']==cpu+gpu and snap['owner']==owner and cpu<5 and gpu<=2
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
        if role=='summary':
            assert sum(validate(k)['elapsed'] for k in GROUPS)<spec['compute']['cpu_hours_max']*3600
            from .stage32 import verified
            verified(api)
            control.check_record(control.inspect_store(api))
        current,live,snap=inventory(api,owner,folder=LOCAL)
        assert plan['ref'] not in current
        verify_unassigned(api,plan)
        if role in GROUPS:
            earlier_jobs(api,current)
        cpu,gpu=admitted(api,owner,role,live,snap)
        assert (folder,pin,ticket,ack,out)==paths(role)
        assert not any(p.exists() for p in (ticket,ack,out))
        assert digest(folder/'kernel.py')==record['sha'] and plan['ref']==read(folder/'kernel-metadata.json')['id']
        assert plan['ref'] not in (D/'LEASE.md').read_text() and snap['quota']['available_hours']>=0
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
    if role in GROUPS:
        wanted.update({'wave32/'+v:v for v in ('pq.json','spectral.json','embeddings.npz')})
        wanted.update({'exports.json':'exports.json','diagnostics.json':'diagnostics.json'})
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
