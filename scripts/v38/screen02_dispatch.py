"""Coordinator for the private development-only overlap check."""
import ast
import hashlib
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
from scripts.v37.remote import PRIMARY, authenticate, check, now, output_pages, state
from . import round12 as old
from .audit import hold, require
from .common import D, ROOT, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote

PROOF='04cc2883be64f7d3687ba35c3c3d7645cb7a7f3f1f53091ea474f389c8bdd2e6'
RUN=old.RUN.parent/'screen02'
LOCAL=old.LOCAL.parent/'screen02'
SLUG='sc203-v38-screen02-r1'
REF=PRIMARY+'/'+SLUG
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
    assert spec['id']=='screen02' and spec['compute']['owners']==[PRIMARY]
    assert spec['dataset']==PRIMARY+'/sc203-v5-c3-clean-5s'
    assert spec['worker']==digest(ROOT/'scripts/v38/screen02_worker.py')
    assert spec['reference']==digest(ROOT/'scripts/v37/overlap.py')
    assert spec['previous_worker']==digest(ROOT/'scripts/v38/screen_worker.py')
    assert spec['previous_protocol']==digest(RUN.parent/'screen01/protocol.json')
    assert spec['previous_result']==digest(RUN.parent/'screen01/result.json')
    assert spec['clean_manifest']==digest(RUN.parents[1]/'clean_retrain/clean_meta.json')
    assert spec['split']==digest(RUN.parents[1]/'clean_retrain/clean_splits.json')
    return rev,spec


def unpack(code):
    blob,=[v.value for v in ast.walk(ast.parse(code)) if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    return {k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}


def package(rev,spec):
    worker='scripts/v38/screen02_worker.py'
    source=subprocess.check_output(['git','show',rev+':'+worker])
    assert sha(source)==spec['worker']
    split=read(RUN.parents[1]/'clean_retrain/clean_splits.json')
    ids=sorted(map(str,split['train_sources']),key=lambda sid:hashlib.sha256(('screen02/'+sid).encode()).hexdigest())[:120]
    assert len(set(ids))==len(ids)==120 and set(ids).isdisjoint(map(str,split['val_sources']))
    prev='scripts/v38/screen_worker.py'
    historic=subprocess.check_output(['git','show',rev+':'+prev])
    assert sha(historic)==spec['previous_worker']
    files={worker:source,prev:historic,'screen.json':(RUN/'protocol.json').read_bytes(),
           'ids.json':encode(dict(queries=ids))}
    compile(source,worker,'exec')
    meta=dict(id=REF,title=SLUG,code_file='kernel.py',language='python',kernel_type='script',is_private=True,
              enable_gpu=False,enable_internet=False,enable_tpu=False,competition_sources=[],
              dataset_sources=[spec['dataset']],kernel_sources=[])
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
base=Path('/kaggle/temp/screen02')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.screen02_worker',run_name='__main__')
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


def submit():
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    protocol()
    p=audit()
    assert not TICKET.exists() and not ACK.exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(PRIMARY)
        current,live,snap=inventory(api,PRIMARY,folder=LOCAL)
        assert REF not in current
        cpu=gpu=0
        for ref,status in live.items():
            assert status in {'RUNNING','QUEUED','STARTING','SUBMITTED','PENDING'}
            assert ref.startswith(PRIMARY+'/sc203-')
            if '/sc203-v38-' in ref:
                k,=[key for key in old.RENDERS if old.job(key)['ref']==ref]
                assert read(old.LOCAL/'submitted'/old.job(k)['slug'])['job_sha']==old.audit(k)['sha']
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
    api=authenticate(PRIMARY)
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
    require(re.fullmatch('[0-9a-f]{64}',proof['weights']), 'weight digest')
    require(0<proof['elapsed']<4*3600,'budget')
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
