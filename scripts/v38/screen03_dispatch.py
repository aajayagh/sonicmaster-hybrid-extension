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
from . import round16 as old
from .screen03_inputs import dependency_files, rules
from .audit import hold, require
from .common import D, ROOT, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote

OWNER='gianghuongtruong'
PARENT='acf0b8affd7d38db4ba1b751aa42be3c85be3f8b3db0ab0e75a9ef1e504471a6'
RUN=old.RUN.parent/'screen03'
PROOF='63f7511e0bcfed08731c9401f1e8c271adfc3635452f6915a854f09bb0f365bc'
FIRST=old.LOCAL.parent/'screen03'
LOCAL=FIRST/'repair'
SLUG='sc203-v38-screen03-r2'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'


def verify_amendment():
    spec=read(RUN/'repair.json')
    parent=read(RUN/'protocol.json')
    failure=read(RUN/'failure.json')
    assert digest(RUN/'protocol.json')==PARENT==spec['repair']['protocol']==failure['protocol']
    assert spec['repair']['failure']==digest(RUN/'failure.json')
    assert failure['status']=='ERROR' and failure['output_files']==failure['scored']==0
    assert failure['remote']['ref']==parent['compute']['ref']==spec['repair']['prior_ref']
    assert failure['remote']['ref']!=REF and failure['remote']['sha256']==read(FIRST/'ack.json')['job_sha']
    assert failure['log_sha256']==digest(FIRST/'failure-log.json')
    assert spec['clean_manifest']==spec['cue_sha256']==spec['payload']['cues.json']
    expected=read(RUN/'repair.json')
    del expected['repair'],expected['clean_manifest']
    expected['compute']['ref']=parent['compute']['ref']
    expected['registered_vn']=parent['registered_vn']
    assert expected==parent
    # The entire worker and inputs must be byte-identical. Check the worker's
    # literal config lookups before resubmitting the failed precondition.
    files=dependency_files()
    assert {k:sha(v) for k,v in files.items()}==parent['payload']
    tree=ast.parse(files['scripts/v38/screen03_worker.py'])
    fields={n.slice.value for n in ast.walk(tree) if isinstance(n,ast.Subscript)
            and isinstance(n.value,ast.Name) and n.value.id=='cfg' and isinstance(n.slice,ast.Constant)}
    assert fields-set(parent)=={'clean_manifest'} and fields<=set(spec)
    return spec


def protocol(remote=True):
    check()
    path=RUN/'repair.json'
    assert digest(path)==PROOF
    rel=str(path.relative_to(ROOT))
    rev=git('log','-1','--format=%H','--',rel)
    assert re.fullmatch('[0-9a-f]{40}',rev) and git('rev-parse',rev+':'+rel)==git('hash-object',str(path))
    if remote:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    spec=verify_amendment()
    assert spec['id']=='screen03' and spec['compute']['owners']==[OWNER]
    assert spec['compute']['ref']==REF and OWNER in old.TRAINERS and OWNER!='aajayagh'
    account=read(old.PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts'][OWNER]
    assert account['status']=='READY' and account['bootstrap_pass'] is True
    closed=read(old.LOCAL/'crops'/(OWNER+'-denied.json'))
    assert closed['http'] in (403,404) and not closed['can_read']
    assert spec['split']==digest(RUN.parents[1]/'clean_retrain/clean_splits.json')
    assert spec['legacy_m3']==digest(ROOT/'scripts/v37/m3route.py')
    assert all(digest(RUN.parent/k/'protocol.json')==v for k,v in spec['protocols'].items())
    assert (spec['routes'],spec['threshold_rules'])==rules()
    return rev,spec


def unpack(code):
    blob,=[v.value for v in ast.walk(ast.parse(code)) if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    return {k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}


def package(rev,spec):
    files=dependency_files()
    assert {k:sha(v) for k,v in files.items()}==spec['payload']
    for k in ('scripts/v38/frozen_routes.py','scripts/v38/screen03_worker.py'):
        assert files[k]==subprocess.check_output(['git','show',rev+':'+k])
    files['screen.json']=(RUN/'repair.json').read_bytes()
    meta=dict(id=REF,title=SLUG,code_file='kernel.py',language='python',kernel_type='script',is_private=True,
              enable_gpu=False,enable_internet=False,enable_tpu=False,competition_sources=[],
              dataset_sources=[],kernel_sources=[])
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
base=Path('/kaggle/temp/screen03')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.screen03_worker',run_name='__main__')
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
    with (FIRST.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(OWNER)
        current,live,snap=inventory(api,OWNER,folder=LOCAL)
        assert REF not in current
        fail=read(RUN/'failure.json')
        previous=fail['remote']['ref']
        assert previous in current and current[previous][1]=='ERROR'
        assert verify_remote(api,previous,fail['remote']['sha256'],cpu=True)==fail['remote']
        cpu=gpu=0
        for ref,status in live.items():
            assert status in {'RUNNING','QUEUED','STARTING','SUBMITTED','PENDING'}
            assert ref.startswith(OWNER+'/sc203-')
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
    require(proof['meta']==read(RUN/'protocol.json')['cue_sha256'],'input')
    require(0<proof['elapsed']<3600,'budget')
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
