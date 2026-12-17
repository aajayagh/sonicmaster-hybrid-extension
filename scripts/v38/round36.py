"""R36 owner-only CPU renders and matched reduction with a temporal control."""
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
from . import primary_store as store, primary_summary, service21, round32
from .eligibility import trace
from .audit import hold
from .common import D,PANEL,R,ROOT,digest,git,read,save
from .dispatch import encode,inventory,sha
from .round07 import verify_remote
from .round21 import verify_unassigned
from .screen_offline import unpack

from . import round30, round34, round35

PROOF='af2d34f7f4e950a94cb2a48faae26b6660b6c6dddef39fa367c73d7aee584fa2'
RUN=R.parent/'r36'
LOCAL=spatial.LOCAL.parent/'r36'
GROUPS={k:(k+'36',) for k in ('uniform','agree')}
ROLES=(*GROUPS,'summary')
ARMS=tuple(v[0] for v in GROUPS.values())
FIXED='free29'
MODULES={'render':(*round32.MODULES['render'][:-1],'method36','render36'),
         'summary':('method28','summary26','summary32','summary36')}
SUPPORT=('round36','r36_lock','test_r36_contract','primary_store','primary_summary',
         'round29','round31','round30','round32','round34','round35','service21')


def assignment(role):
    assert role in ROLES
    slug='sc203-v38-r36-'+role+'-r1'
    kind='render' if role in GROUPS else role
    if role in GROUPS:
        job=spatial.assignment('render')
        datasets,kernels=job['datasets'],job['kernels']
    else:
        datasets=store.plan('r32')['datasets']
        kernels=([m.assignment(k)['ref'] for m in (round34,round35) for k in m.GROUPS]+
                 [assignment(k)['ref'] for k in GROUPS])
    assert len(kernels)==len(set(kernels)) and all(s.startswith(PRIMARY+'/') for s in datasets+kernels)
    return dict(role=role,owner=PRIMARY,slug=slug,ref=PRIMARY+'/'+slug,gpu=False,
                datasets=datasets,kernels=kernels,entry='scripts.v38.'+MODULES[kind][-1])


def identity():
    check()
    base=read(round35.RUN/'protocol.json')
    assert digest(round35.RUN/'protocol.json')==round35.PROOF
    prior={k:dict(v) for k,v in base['parent'].items()}
    prior['r35']=dict(protocol=round35.PROOF,training=digest(round35.RUN/'training.json'))
    assert read(round35.RUN/'training.json')['protocol']==round35.PROOF
    for tag,row in prior.items():
        assert all(digest(RUN.parent/tag/(k+'.json'))==v for k,v in row.items())
    controls=base['control_names']+base['alternatives']+list(ARMS[:-1])
    assert len(controls)==len(set(controls))==212 and ARMS[-1] not in controls
    assert {'A0','M0','X',FIXED,*round35.ARMS,*round34.ARMS,*round32.ARMS,*spatial.ARMS,*edges.ARMS}<=set(controls)
    files={'scripts/v38/'+k+'.py':digest(ROOT/'scripts/v38'/(k+'.py')) for seq in MODULES.values() for k in seq}
    assert all(h==base['inputs']['files'][k] for k,h in files.items() if k in base['inputs']['files'])
    assert base['inputs']['previous']=={k:digest(round34.paths(k)[-1]/'proof.json') for k in round34.GROUPS}
    assert digest(store.RECORD)==base['inputs']['transport']
    fields=('data','model','software','guard_order','guard_support','weights','tolerances','metrics','stats')
    return dict(run_id='r36',parent=prior,**{k:base[k] for k in fields},alternatives=[ARMS[-1]],
        control_names=controls,renders=list(ARMS),groups={k:list(v) for k,v in GROUPS.items()},
        inputs=dict(base['inputs'],files=files),
        compute=dict(owners=[PRIMARY],jobs=[assignment(role) for role in ROLES],
                     gpu_hours_max=0,cpu_hours_max=16,private=True,internet=False))


def protocol(remote=False):
    check()
    p=RUN/'protocol.json'
    assert digest(p)==PROOF
    spec=read(p)
    from .r36_lock import definition
    assert spec==dict(definition(),registered_vn=spec['registered_vn'])
    rel=str(p.relative_to(ROOT))
    rev=git('log','-1','--format=%H','--',rel)
    assert re.fullmatch('[0-9a-f]{40}',rev)
    if remote:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    paths=[rel,*spec['inputs']['files'],*('scripts/v38/'+k+'.py' for k in SUPPORT),
           'docs/v38/SELF_REVIEW_R36_DESIGN.md','learn/v38_58_view_agreement.md',
           'docs/v38/SELF_REVIEW_R34.md','docs/v38/SELF_REVIEW_R35_FIT.md']
    for name,items in spec['parent'].items():
        paths.extend(str((RUN.parent/name/(field+'.json')).relative_to(ROOT)) for field in items)
    for key in paths:
        assert git('rev-parse',rev+':'+key)==git('hash-object',key)
        if remote:
            assert git('rev-parse',tip+':'+key)==git('hash-object',key)
    edges.closed()
    assert __debug__ and git('rev-parse','--abbrev-ref','HEAD')=='codex/v5-plan'
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(owner!='aajayagh' and pool[owner]['status']=='READY' and
               pool[owner]['bootstrap_pass'] is True for owner in (PRIMARY,))
    return rev,spec


def paths(role):
    slug=assignment(role)['slug']
    return (LOCAL/'packages'/slug,LOCAL/'pins'/role,LOCAL/'jobs'/slug,
            LOCAL/'submitted'/slug,LOCAL/'collected'/role)


def history(spec):
    # R35 may run concurrently. Do not bind the reducer until its full decision is on origin.
    tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
    root=round35.RUN
    hashes={k:round30.committed(root/(k+'.json'),tip) for k in ('protocol','training','result','receipts')}
    hashes['review']=round30.committed(D/'SELF_REVIEW_R35.md',tip)
    cfg,rec,data=[read(root/(k+'.json')) for k in ('protocol','receipts','result')]
    trace('r35')
    assert hashes['protocol']==round35.PROOF==spec['parent']['r35']['protocol']
    assert hashes['training']==rec['training']==spec['parent']['r35']['training']
    assert hashes['result']==rec['jobs'][-1]['proof']['payload']
    assert cfg['inputs']['transport']==spec['inputs']['transport']==digest(store.RECORD)
    source=rec['jobs'][-1]['source']
    assert source['previous']==spec['inputs']['previous']
    assert source['render']=={k:digest(round35.paths(k)[-1]/'proof.json') for k in round35.GROUPS}
    earlier=source['r32']
    assert earlier['fixed_exports']==spec['inputs']['fixed_exports']==data['technical']['fixed_exports']
    assert earlier['manifest']==rec['stage']['manifest']==data['technical']['manifest']
    assert cfg['control_names']+cfg['alternatives']==spec['control_names'][:-1]
    assert set(data['systems'])==set(spec['control_names'][:-1]) and cfg['weights']==spec['weights']
    names=('A0','M0','b100k5','h100k5',FIXED)
    guards={a:{tag:item['guard'] for tag,item in data['guards'][a].items()} for a in names}
    index=store.paths('r32')[0]/'r32-index.json'
    assert digest(index)==earlier['manifest']
    return earlier,hashes,source['render'],index.read_bytes(),encode(dict(points=data['systems'],guards=guards))


def files_for(role,spec):
    files={'spec36.json':(RUN/'protocol.json').read_bytes()}
    if role in GROUPS:
        archive,data=spatial.anchor_package()
        assert spec['inputs']['original_files']=={k:sha(v) for k,v in archive.items()}
        files.update(archive)
        data['network']=spec['inputs']['fitboth']
    else:
        source,earlier,previous,exported,points=history(spec)
        for key in GROUPS:
            validate(key)
        files.update(stats())
        files['plans.json']=(control.FOLDER/'r25-index.json').read_bytes()
        for k,h in spec['inputs']['r25_modules'].items():
            if k not in files:
                files[k]=(ROOT/k).read_bytes()
            assert sha(files[k])==h
        files['exports32.json']=exported
        files['history36.json']=points
        data=dict(r32=source,r34=spec['inputs']['previous'],r35=previous,
                  render={k:digest(paths(k)[-1]/'proof.json') for k in GROUPS},prior=earlier)
    for key in MODULES['render' if role in GROUPS else role]:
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
    files['lock36.json']=encode(lock)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r36')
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
    return files,meta,code,dict(job=plan,source=lock,build=sha(files['lock36.json']),sha=sha(code))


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
    assert receipt['owner']==PRIMARY and receipt['active']==receipt['cpu_active']+receipt['gpu_active']
    assert 0<=receipt['cpu_active']<5 and 0<=receipt['gpu_active']<=2
    assert sum(receipt['ref']+' · CPU' in line and receipt['time'] in line and card['sha'] in line
               for line in (D/'LEASE.md').read_text().splitlines())==1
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
        assert sha(encode({i:v[FIXED] for i,v in hashes.items()}))==cfg['inputs']['fixed_exports']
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


def submit(role):
    rev,spec=protocol(True)
    folder,pin,ticket,ack,out=paths(role)
    plan=assignment(role)
    owner=plan['owner']
    record=audit(role)
    assert owner==PRIMARY and not any(p.exists() for p in (ticket,ack,out)) and plan['ref'] not in (D/'LEASE.md').read_text()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if role=='summary':
            assert sum(validate(k)['elapsed'] for k in GROUPS)<spec['compute']['cpu_hours_max']*3600
            for tag in ('r25','r32'):
                proof=store.verified(tag,api)
                assert proof['target'] in plan['datasets']
                assert proof['manifest']==(spec['inputs']['r25_manifest'] if tag=='r25' else
                                            record['source']['r32']['manifest'])
            for k in GROUPS:
                service21.remote(api,assignment(k),read(paths(k)[1])['sha'])
                assert state(api,assignment(k)['ref'])=='COMPLETE'
        current,live,snap=inventory(api,owner,folder=LOCAL)
        assert plan['ref'] not in current
        verify_unassigned(api,plan)
        for m in ((round34,round35) if role=='summary' else (round35,)):
            for k in m.GROUPS:
                job=m.assignment(k)
                _,key,old_ticket,old_ack,_=m.paths(k)
                checksum=read(key)['sha']
                assert checksum==read(old_ticket)['job_sha']==read(old_ack)['job_sha']
                allowed=('COMPLETE',) if role=='summary' else ('RUNNING','COMPLETE')
                assert current[job['ref']][1] in allowed
                service21.remote(api,job,checksum)
        cpu,gpu=primary_summary.capacity(api,live,snap)
        assert (folder,pin,ticket,ack,out)==paths(role)
        assert not any(p.exists() for p in (ticket,ack,out))
        assert digest(folder/'kernel.py')==record['sha'] and plan['ref']==read(folder/'kernel-metadata.json')['id']
        assert digest(folder/'kernel-metadata.json')==record['metadata']==read(pin)['metadata']
        assert read(pin)==record and record['source']['revision']==rev
        assert plan['ref'] not in (D/'LEASE.md').read_text() and snap['quota']['available_hours']>=0
        data=dict(**snap,ref=plan['ref'],job_sha=record['sha'],cpu_active=cpu,gpu_active=gpu,gpu=False)
        check()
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
    assert plan['owner']==PRIMARY and not out.exists()
    api=authenticate(PRIMARY)
    service21.remote(api,plan,card['sha'])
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
        wanted.update({'wave36/'+v:v for v in ('pq.json','spectral.json','embeddings.npz')})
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
        if action=='submit':
            submit(role)
        else:
            with store.control():
                if action=='status':
                    j=assignment(role)
                    card=read(paths(role)[1])
                    assert read(paths(role)[3])['job_sha']==card['sha']==digest(paths(role)[0]/'kernel.py')
                    api=authenticate(PRIMARY)
                    service21.remote(api,j,card['sha'])
                    print(now(),j['ref'],state(api,j['ref']))
                else:
                    {'build':build,'collect':collect,'audit':audit,'validate':validate}[action](role)
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)][-6:],
              getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)
