"""Coordinator for private jobs on prepared tables without inference or audio scoring."""
import ast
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
from scripts.v37.remote import authenticate, check, now, output_pages, state
from . import round20 as old
from .audit import hold, require
from .common import D, ROOT, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote

def protocol(j,remote=True):
    check()
    path=getattr(j,'REGISTRATION',j.RUN/'protocol.json')
    assert digest(path)==j.PROOF
    rel=str(path.relative_to(ROOT))
    rev=git('log','-1','--format=%H','--',rel)
    assert re.fullmatch('[0-9a-f]{40}',rev) and git('rev-parse',rev+':'+rel)==git('hash-object',str(path))
    if remote:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    spec=read(path)
    assert spec['id']==j.NAME and spec['compute']['owners']==[j.OWNER] and j.OWNER!='aajayagh'
    assert spec['compute']['ref']==j.REF
    account=read(old.PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts'][j.OWNER]
    assert account['status']=='READY' and account['bootstrap_pass'] is True
    assert spec['clean_manifest']==spec['payload']['plans.json']
    if j.NAME=='r28':
        assert spec['compute']['dataset_sources']==[j.OWNER+'/sc203-v38-r25-values-v1',
                                                   j.OWNER+'/sc203-v38-r28-values-v1']
        assert spec['compute']['kernel_sources']==[]
    elif j.NAME in ('r25','r27','r30','r33'):
        assert spec['compute']['dataset_sources']==[j.OWNER+'/sc203-v38-r25-values-v1']
        assert spec['compute']['kernel_sources']==[]
    else:
        assert spec['compute']['dataset_sources']==spec['compute']['kernel_sources']==[]
    expected=set(j.CODE)|{'plans.json'}
    if j.NAME in ('screen08','screen09','screen11','screen13','screen14','r22','r24','r25','r27','r28','r30','r33'):
        expected.add('scripts/v37/frozen_stats.py')
    assert set(spec['payload'])==expected
    if j.NAME=='screen20':
        # The primary owner was never an R20 temporary reader. No data may be mounted.
        from .common import PRIMARY
        assert j.OWNER==PRIMARY and spec['split']=='constructed' and not spec['compute']['dataset_sources']
        assert not spec['compute']['kernel_sources'] and j.REF==PRIMARY+'/sc203-v38-screen20-r1'
        j.verify_release(rev,tip if remote else 'HEAD')
    else:
        closed=read(old.LOCAL/'crops'/(j.OWNER+'-denied.json'))
        assert closed['protocol']==old.PROOF and not closed['can_read'] and closed['http'] in (403,404)
    j.verify_sources(spec)
    if j.NAME=='r33':
        j.verified_attachment(spec,remote)
    if j.NAME=='r30' and remote:
        j.bound_files(remote=True)
    return rev,spec


def unpack(code):
    blob,=[v.value for v in ast.walk(ast.parse(code)) if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    return {k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}


def package(j,rev,spec):
    files=j.dependency_files()
    assert {k:sha(v) for k,v in files.items()}==spec['payload']
    for k in j.CODE:
        registered=subprocess.check_output(['git','show',rev+':'+k])
        if j.NAME=='r33' and 'repair' in spec and k==j.WORKER:
            registered=j.corrected(registered)
        assert files[k]==registered
    files['screen.json']=(getattr(j,'REGISTRATION',j.RUN/'protocol.json')).read_bytes()
    if j.NAME=='r33':
        files['extra.json']=j.verified_attachment(spec,False)
        assert sha(files['extra.json'])==spec['attachment']['sha']
    if j.NAME=='r30':
        attached=j.bound_files()
        assert set(attached)=={'extra.json','bindings.json'} and not set(files).intersection(attached)
        files.update(attached)
    meta=dict(id=j.REF,title=j.SLUG,code_file='kernel.py',language='python',kernel_type='script',is_private=True,
              enable_gpu=False,enable_internet=False,enable_tpu=False,competition_sources=[],
              dataset_sources=spec['compute']['dataset_sources'],kernel_sources=spec['compute']['kernel_sources'])
    info=dict(protocol=j.PROOF,revision=rev,files={k:sha(v) for k,v in files.items()})
    files['binding.json']=encode(info)
    return files,meta,info


def audit(j):
    rev,spec=protocol(j,False)
    files,meta,info=package(j,rev,spec)
    p=read(j.PIN)
    assert p['binding']==info and p['build']==sha(files['binding.json'])
    assert p['kernel']==digest(j.PKG/'kernel.py') and unpack((j.PKG/'kernel.py').read_bytes())==files
    assert p['metadata']==digest(j.PKG/'kernel-metadata.json') and read(j.PKG/'kernel-metadata.json')==meta
    return p


def build(j):
    rev,spec=protocol(j)
    assert not j.PIN.exists() and not j.PKG.exists() and not j.TICKET.exists()
    files,meta,info=package(j,rev,spec)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/{j.NAME}')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.{j.NAME}_worker',run_name='__main__')
"""
    assert len(code.encode())<900000
    compile(code,'kernel.py','exec')
    check()
    j.PKG.mkdir(parents=True,mode=0o700)
    with (j.PKG/'kernel.py').open('x') as f:
        f.write(code)
    save(j.PKG/'kernel-metadata.json',meta)
    save(j.PIN,dict(binding=info,build=sha(files['binding.json']),kernel=digest(j.PKG/'kernel.py'),
                  metadata=digest(j.PKG/'kernel-metadata.json')))
    print('packed',audit(j)['kernel'])


def submit(j):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    if j.NAME=='screen20':
        raise ValueError('Use the locked screen20 dispatcher')
    _,spec=protocol(j)
    p=audit(j)
    assert not j.TICKET.exists() and not j.ACK.exists() and not j.OUT.exists()
    assert j.REF not in (D/'LEASE.md').read_text()
    with (j.LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(j.OWNER)
        current,live,snap=inventory(api,j.OWNER,folder=j.LOCAL)
        assert j.REF not in current
        if j.NAME in ('r25','r27','r28','r30','r33'):
            j.before_lease(api,current)
        cpu=gpu=0
        for ref,status in live.items():
            assert status in {'RUNNING','QUEUED','STARTING','SUBMITTED','PENDING'}
            assert ref.startswith(j.OWNER+'/sc203-')
            assert '/sc203-v38-' not in ref
            req=ApiGetKernelRequest()
            req.user_name,req.kernel_slug=ref.split('/')
            with api.build_kaggle_client() as c:
                m=c.kernels.kernels_api_client.get_kernel(req).metadata
            assert not m.enable_tpu and m.current_version_number>=1
            if m.enable_gpu:
                gpu+=1
            else:
                cpu+=1
        assert cpu<5 and gpu<=2
        ticket=dict(**snap,ref=j.REF,job_sha=p['kernel'],cpu_active=cpu,gpu_active=gpu,gpu=False)
        save(j.TICKET,ticket)
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {ticket['time']} {j.REF} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {ticket['quota']['available_hours']:.5f} giờ GPU. SHA-256 {p['kernel']}.\n")
        check()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            reply=api.kernels_push(str(j.PKG))
        assert not getattr(reply,'error','')
        save(j.ACK,dict(**ticket,acknowledged=now()))
        print('submitted',j.REF)


def collect(j):
    p=audit(j)
    assert read(j.TICKET)['job_sha']==read(j.ACK)['job_sha']==p['kernel']
    assert read(j.ACK)['ref']==j.REF and (D/'LEASE.md').read_text().count(j.REF+' · CPU')==1
    api=authenticate(j.OWNER)
    status=state(api,j.REF)
    print(j.REF,status,flush=True)
    if status=='ERROR':
        for item in json.loads(next(output_pages(api,j.REF)).log):
            for line in item.get('data','').splitlines():
                if re.search(r'File ".+py", line|^\w+Error:|^AssertionError',line) and not re.search(
                        r'(?i)key|secret|token|cred|https?:|password|KGAT',line):
                    print(line[:132])
    if status!='COMPLETE':
        return
    remote=verify_remote(api,j.REF,p['kernel'],cpu=True)
    assert not remote['gpu'] and not remote['internet']
    check()
    j.OUT.mkdir(mode=0o700,exist_ok=True)
    for page in output_pages(api,j.REF):
        for f in page.files:
            if f.file_name not in ('proof.json','result.json'):
                continue
            path=j.OUT/f.file_name
            if not path.exists():
                res=requests.get(f.url,timeout=120)
                assert res.ok and json.loads(res.content)
                hold(path,res.content)
    proof=read(j.OUT/'proof.json')
    require(proof['payload']==digest(j.OUT/'result.json') and p['build']==proof['build'],'payload')
    require(proof['revision']==p['binding']['revision'] and proof['protocol']==j.PROOF,'protocol')
    require(proof['meta']==read(getattr(j,'REGISTRATION',j.RUN/'protocol.json'))['clean_manifest'],'input')
    require(0<proof['elapsed']<=3600,'budget')
    hold(j.OUT/'remote.json',encode(remote))
    print('verified',proof['payload'],proof['elapsed'])


def main(j):
    os.umask(0o077)
    try:
        {'build':build,'submit':submit,'collect':collect}[sys.argv[1]](j)
    except Exception as error:
        print(type(error).__name__,[(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(error.__traceback__)][-6:],
              getattr(getattr(error,'response',None),'status_code',None))
        sys.exit(1)


def case_count(data):
    """Use the verified schema only to label the terminal summary."""
    return len(data['panels'] if data['stage']=='aggregate_audit' else data['cases'])


def preserve(j,verify_result):
    check()
    rev,spec=protocol(j)
    pin=audit(j)
    remote=read(j.OUT/'remote.json')
    ticket,ack=read(j.TICKET),read(j.ACK)
    proof,data=read(j.OUT/'proof.json'),read(j.OUT/'result.json')
    require(ticket['owner']==j.OWNER and ticket['ref']==j.REF and ticket['job_sha']==pin['kernel'],'identity')
    require(all(ack[k]==v for k,v in ticket.items()) and ticket['time']<=ack['acknowledged'],'acknowledgement')
    require(not ticket['gpu'] and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2,'capacity')
    require((D/'LEASE.md').read_text().count(j.REF+' · CPU')==1,'lease')
    require(remote==dict(ref=j.REF,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==j.PROOF and proof['revision']==rev and not proof['gpu'],'registration')
    require(proof['payload']==digest(j.OUT/'result.json') and proof['build']==pin['build'],'payload')
    require(proof['meta']==spec['clean_manifest'] and 0<proof['elapsed']<=3600*spec['compute']['cpu_hours_max'],
            'budget or input')
    require(proof['role']==data['stage'],'role')
    verify_result(data,spec)
    receipt=dict(protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
        lease=ticket['time'],metadata=pin['metadata'],gpu_seconds=0,gpu_free=ticket['quota']['available_hours'],
        cpu_worker_wall_seconds=proof['elapsed'])
    if j.NAME in ('r25','r27','r30','r33'):
        j.check_record(j.inspect_store(authenticate(j.OWNER)))
        receipt['stage']=read(j.VERIFIED)
        require(receipt['stage']['time']<=ticket['time'],'stage must precede lease')
    if j.NAME=='r33':
        if 'repair' in spec:
            receipt['prior_error']=spec['repair']['failure']
        require(proof['extra']==spec['attachment']['sha'] and proof['weights']==spec['weights'],
                'R33 input and pairing')
    if j.NAME=='r30':
        bind=read(j.BIND)
        receipt['bindings_commit']=j.revision(j.BIND)
        require(proof['plan']==data['plan']==digest(j.BIND) and proof['extra']==bind['extra']
                and proof['weights']==spec['weights'] and rev==bind['design_revision'],'R30 inputs')
        when=git('log','-1','--format=%cI',receipt['bindings_commit'])
        from datetime import datetime
        require(datetime.fromisoformat(bind['registered_vn'])<=datetime.fromisoformat(when)
                <=datetime.fromisoformat(ticket['time']),'R30 attachment chronology')
    if j.NAME=='r28':
        stage=j.stores(authenticate(j.OWNER))
        require(stage['time']<=ticket['time'] and proof['extra']==stage['manifest'],'second data store')
        event=dict(remote=remote,proof=proof,metadata=pin['metadata'],time=ticket['time'],
                   ack=ack['acknowledged'],gpu_free=ticket['quota']['available_hours'])
        grouped=dict(protocol=j.PROOF,protocol_commit=rev,jobs=[event],stage=stage,
                     prior_stage=read(j.anchor.VERIFIED),gpu_seconds=0,cpu_worker_wall_seconds=proof['elapsed'])
        hold(j.RUN/'result.json',(j.OUT/'result.json').read_bytes())
        hold(j.RUN/'receipts.json',encode(grouped))
        print('Audited',data['stage'],len(data['routing']),proof['payload'])
        return
    hold(j.RUN/'result.json',(j.OUT/'result.json').read_bytes())
    hold(j.RUN/'receipt.json',encode(receipt))
    print('Audited',data['stage'],data['passed'],case_count(data),proof['payload'])
