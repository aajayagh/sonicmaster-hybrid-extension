"""Coordinator for the private, unscored control check."""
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
from . import round16 as old, round07
from .screen06_inputs import payload as dependency_files
from .audit import hold, require
from .common import D, ROOT, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote

OWNER=old.PRIMARY
RUN=old.RUN.parent/'screen06'
PROOF='bda5cdccc7ee7e058fabe3da2a7236274fd5fd4623903c6861618877613f6dad'
LOCAL=old.LOCAL.parent/'screen06'
SLUG='sc203-v38-screen06-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'


def protocol(remote=True):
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
    assert spec['id']=='screen06' and spec['compute']['owners']==[OWNER] and OWNER!='aajayagh'
    assert spec['compute']['ref']==REF
    account=read(old.PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts'][OWNER]
    assert account['status']=='READY' and account['bootstrap_pass'] is True
    assert spec['clean_manifest']==spec['payload']['roster06.json']
    assert spec['compute']['dataset_sources']==[round07.VAL]
    assert spec['compute']['kernel_sources']==[round07.RENDER]
    assert spec['compute']['gpu_hours_max']==0 and spec['compute']['cpu_hours_max']==1
    _,base=round07.protocol()
    assert spec['pool_manifest']==base['inputs']['val560'] and spec['model']==base['model']
    assert len(spec['payload'])==13 and spec['tolerance']==[1e-6]*6
    assert all(digest(RUN.parent/k/'result.json')==h for k,h in spec['prior'].items())
    return rev,spec


def unpack(code):
    blob,=[v.value for v in ast.walk(ast.parse(code)) if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    return {k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}


def package(rev,spec):
    files=dependency_files()
    assert {k:sha(v) for k,v in files.items()}==spec['payload']
    for k in files:
        if k.endswith('.py') and k!='scripts/v38/mel_frozen.py':
            assert files[k]==subprocess.check_output(['git','show',rev+':'+k])
    files['screen.json']=(RUN/'protocol.json').read_bytes()
    meta=dict(id=REF,title=SLUG,code_file='kernel.py',language='python',kernel_type='script',is_private=True,
              enable_gpu=False,enable_internet=False,enable_tpu=False,competition_sources=[],
              dataset_sources=spec['compute']['dataset_sources'],kernel_sources=spec['compute']['kernel_sources'])
    info=dict(protocol=PROOF,revision=rev,files={k:sha(v) for k,v in files.items()})
    files['binding.json']=encode(info)
    return files,meta,info


def audit():
    rev,spec=protocol(False)
    files,meta,info=package(rev,spec)
    p=read(PIN)
    assert p['binding']==info and p['build']==sha(files['binding.json'])
    assert p['kernel']==digest(PKG/'kernel.py') and unpack((PKG/'kernel.py').read_bytes())==files
    assert p['metadata']==digest(PKG/'kernel-metadata.json') and read(PKG/'kernel-metadata.json')==meta
    return p


def build():
    rev,spec=protocol()
    assert not PIN.exists() and not PKG.exists() and not TICKET.exists()
    files,meta,info=package(rev,spec)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/screen06')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.screen06_worker',run_name='__main__')
"""
    assert len(code.encode())<900000
    compile(code,'kernel.py','exec')
    check()
    PKG.mkdir(parents=True,mode=0o700)
    with (PKG/'kernel.py').open('x') as f:
        f.write(code)
    save(PKG/'kernel-metadata.json',meta)
    save(PIN,dict(binding=info,build=sha(files['binding.json']),kernel=digest(PKG/'kernel.py'),
                  metadata=digest(PKG/'kernel-metadata.json')))
    print('packed',audit()['kernel'])


def available(cpu, gpu, root=LOCAL.parent):
    """Count real owner slots and retain capacity for the pending summary."""
    if not 0 <= cpu < 5 or not 0 <= gpu <= 2:
        return False
    if cpu < 4:
        return True
    return all((root / r / 'collected/summary/proof.json').is_file()
               for r in ('r17', 'r18', 'r20', 'r21'))


def submit():
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    _,spec=protocol()
    p=audit()
    assert not TICKET.exists() and not ACK.exists() and not OUT.exists()
    assert REF not in (D/'LEASE.md').read_text()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(OWNER)
        current,live,snap=inventory(api,OWNER,folder=LOCAL)
        assert REF not in current
        cpu=gpu=0
        for ref,status in live.items():
            assert status in {'RUNNING','QUEUED','STARTING','SUBMITTED','PENDING'}
            assert ref.startswith(OWNER+'/sc203-')
            if '/sc203-v38-' in ref:
                from .shared_capacity import concurrent_cpu
                scope=ref.split('/sc203-v38-')[1].split('-')[0]
                assert scope in ('r17','r18','r20','r21')
                concurrent_cpu(api,ref,scope)
                cpu+=1
                continue
            req=ApiGetKernelRequest()
            req.user_name,req.kernel_slug=ref.split('/')
            with api.build_kaggle_client() as c:
                m=c.kernels.kernels_api_client.get_kernel(req).metadata
            assert not m.enable_tpu and m.current_version_number>=1
            if m.enable_gpu:
                gpu+=1
            else:
                cpu+=1
        assert available(cpu, gpu)
        ticket=dict(**snap,ref=REF,job_sha=p['kernel'],cpu_active=cpu,gpu_active=gpu,gpu=False)
        save(TICKET,ticket)
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {ticket['time']} {REF} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {ticket['quota']['available_hours']:.5f} giờ GPU. SHA-256 {p['kernel']}.\n")
        check()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            reply=api.kernels_push(str(PKG))
        assert not getattr(reply,'error','')
        save(ACK,dict(**ticket,acknowledged=now()))
        print('submitted',REF)


def collect():
    p=audit()
    assert read(TICKET)['job_sha']==p['kernel']
    api=authenticate(OWNER)
    status=state(api,REF)
    print(REF,status,flush=True)
    if status=='ERROR':
        for item in json.loads(next(output_pages(api,REF)).log):
            for line in item.get('data','').splitlines():
                if re.search(r'File ".+py", line|^\w+Error:|^AssertionError',line) and not re.search(
                        r'(?i)key|secret|token|cred|https?:|password|KGAT',line):
                    print(line[:132])
    if status!='COMPLETE':
        return
    remote=verify_remote(api,REF,p['kernel'],cpu=True)
    assert not remote['gpu'] and not remote['internet']
    check()
    OUT.mkdir(mode=0o700,exist_ok=True)
    for page in output_pages(api,REF):
        for f in page.files:
            if f.file_name not in ('proof.json','result.json'):
                continue
            path=OUT/f.file_name
            if not path.exists():
                res=requests.get(f.url,timeout=120)
                assert res.ok and json.loads(res.content)
                hold(path,res.content)
    proof=read(OUT/'proof.json')
    require(proof['payload']==digest(OUT/'result.json') and p['build']==proof['build'],'payload')
    require(proof['revision']==p['binding']['revision'] and proof['protocol']==PROOF,'protocol')
    require(proof['meta']==read(RUN/'protocol.json')['clean_manifest'],'input')
    require(0<proof['elapsed']<=3600,'budget')
    hold(OUT/'remote.json',encode(remote))
    print('verified',proof['payload'],proof['elapsed'])


if __name__=='__main__':
    os.umask(0o077)
    try:
        {'build':build,'submit':submit,'collect':collect}[sys.argv[1]]()
    except Exception as error:
        print(type(error).__name__,[(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(error.__traceback__)][-6:],
              getattr(getattr(error,'response',None),'status_code',None))
        sys.exit(1)
