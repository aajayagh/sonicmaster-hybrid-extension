"""One pinned private diagnostic on the account holding the historical measurements."""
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
from scripts.v37.remote import PRIMARY, authenticate, check, now, output_pages, state
from . import round08 as old
from .audit import hold, require
from .common import D, ROOT, checked_index, digest, git, read, save, target
from .dispatch import encode, inventory, sha
from .round07 import verify_remote

PROOF='75b4622e94f1ae6d048c4bc9736687b38606c5664adc97c1b9b1a77183a2f5bc'
RUN=old.RUN.parent/'r09'
LOCAL=old.LOCAL.parent/'r09'
SLUG='sc203-v38-r09-bounds-r1'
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
    assert spec['run_id']=='r09' and spec['compute']['owners']==[PRIMARY]
    assert all(digest(old.RUN/(k+'.json'))==spec['inputs']['r08_'+k] for k in ('protocol','result','receipts'))
    return rev,spec


def unpack(code):
    blob,=[v.value for v in ast.walk(ast.parse(code)) if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    return {k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}


def package(rev,spec):
    prior=old.audit('summary')
    assert prior['sha']==spec['inputs']['r08_reducer'] and prior['build']==spec['inputs']['r08_pack']
    files=unpack((old.LOCAL/'packages'/old.job('summary')['slug']/'kernel.py').read_bytes())
    assert sha(files['build.json'])==prior['build']
    assert checked_index('inputs')==spec['inputs']['original_embeddings']
    assert json.loads(files['build.json'])['arms']==spec['controls']
    assert json.loads(files['build.json'])['reduction']==spec['inputs']['r08_reduction']
    for name in ('geometry09.py','measure09.py'):
        key='scripts/v38/'+name
        files[key]=subprocess.check_output(['git','show',rev+':'+key])
        assert files[key]==Path(key).read_bytes()
    files['points08.json']=encode(read(old.RUN/'result.json')['systems'])
    files['r09.json']=(RUN/'protocol.json').read_bytes()
    for key,data in files.items():
        assert key.endswith(('.json','.py')) and not Path(key).is_absolute() and '..' not in Path(key).parts
        if key.endswith('.py'):
            compile(data,key,'exec')
    meta=dict(id=REF,title=SLUG,code_file='kernel.py',language='python',kernel_type='script',is_private=True,
              enable_gpu=False,enable_internet=False,enable_tpu=False,competition_sources=[],
              dataset_sources=prior['job']['datasets']+[target('inputs')],kernel_sources=prior['job']['kernels'])
    info=dict(protocol=PROOF,revision=rev,files={k:sha(v) for k,v in files.items()})
    files['r09-build.json']=encode(info)
    return files,meta,info


def audit():
    rev,spec=protocol(False)
    files,meta,info=package(rev,spec)
    p=read(PIN)
    assert p['binding']==info and p['build']==sha(files['r09-build.json'])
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
base=Path('/kaggle/temp/r09')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.measure09',run_name='__main__')
"""
    assert len(code.encode())<900000
    compile(code,'kernel.py','exec')
    check()
    PKG.mkdir(parents=True,mode=0o700)
    with (PKG/'kernel.py').open('x') as f:
        f.write(code)
    save(PKG/'kernel-metadata.json',meta)
    save(PIN,dict(binding=info,build=sha(files['r09-build.json']),kernel=digest(PKG/'kernel.py'),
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
            assert ref.startswith(PRIMARY+'/sc203-') and '/sc203-v38-' not in ref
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
    require(proof['weights']==read(old.collected('summary')/'proof.json')['weights'],'weights')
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
