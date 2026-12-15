"""Coordinate the registered R12 parity repair. Never repeat a valid measurement."""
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
from . import round12 as old
from .audit import hold, require
from .common import D, ROOT, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote

PROOF="25bafc07440bc16fbf6eff177376fa47b1aa2c703b791c27712133c26401c9a3"
RUN=old.RUN
BASE=old.LOCAL/'repair'
ATTEMPT=int(os.environ.get('SC203_REPAIR12_ATTEMPT','1'))
if ATTEMPT not in (1,2,3):
    raise RuntimeError('At most three repair attempts')
LOCAL=BASE/str(ATTEMPT)
SLUG='sc203-v38-r12-parity-r'+str(ATTEMPT)
REF=PRIMARY+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'


def ensure_pending():
    require(not (old.LOCAL/'waves-intent.json').exists(),'FAD already started')
    for n in range(1,ATTEMPT):
        folder=BASE/str(n)/'collected'
        p=read(folder/'repair-proof.json')
        require(p['registration']==PROOF and not p['accepted'] and p['scored']==0,'prior repair not rejected')
        require(p['technical']==digest(folder/'technical.json') and
                not read(folder/'technical.json')['accepted'],'prior report')
        require((folder/'remote.json').exists() and (folder.parent/'ack.json').exists(),'prior launch missing')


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
    spec=read(path)
    parent,orig=old.protocol(remote)
    require(spec['id']=='r12-technical-repair' and spec['protocol']==old.PROOF and
            spec['revision']==parent,'parent registration')
    require(digest(ROOT/'scripts/v38/repair12_worker.py')==spec['worker'],'repair source')
    require(spec['compute']['owners']==[PRIMARY] and spec['roles']==['oriented','uniform'],'scope')
    anchor=read(old.collected('joint')/'mass.json')
    for k in old.RENDERS:
        frozen=old.check_wave(k)
        folder=old.collected(k)
        info=spec['originals'][k]
        require(info['ref']==old.job(k)['ref'] and info['kernel']==old.audit(k)['sha'],'original job')
        require(digest(folder/'proof.json')==info['proof'] and
                all(frozen[v]==info[v] for v in ('exports','mass','payload')),'original proof')
        mass=read(folder/'mass.json')
        bad=[s for s,v in sorted(anchor.items()) if
             abs(mass[s]['target']-v['target'])>spec['tolerance']*max(v['target'],spec['floor'])]
        require(bad==(spec['failed_ids'] if k in spec['roles'] else []),'unregistered retry')
    return rev,spec


def unpack(code):
    blob,=[v.value for v in ast.walk(ast.parse(code)) if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    return {k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}


def package(rev,spec):
    worker='scripts/v38/repair12_worker.py'
    source=subprocess.check_output(['git','show',rev+':'+worker])
    require(sha(source)==spec['worker'],'implementation')
    files,_=old.paths_for('joint',read(RUN/'protocol.json'))
    original=unpack((old.LOCAL/'packages'/old.job('joint')['slug']/'kernel.py').read_bytes())
    original.pop('lock12.json')
    require(files==original,'worker drift')
    require('binding.json' not in files and worker not in files,'collision')
    files[worker]=source
    files['repair.json']=(RUN/'repair.json').read_bytes()
    compile(source,worker,'exec')
    parent=old.job('joint')
    inputs=parent['kernels']+[old.job(k)['ref'] for k in ('joint',*spec['roles'])]
    meta=dict(id=REF,title=SLUG,code_file='kernel.py',language='python',kernel_type='script',is_private=True,
              enable_gpu=False,enable_internet=False,enable_tpu=False,competition_sources=[],
              dataset_sources=parent['datasets'],kernel_sources=inputs)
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
    ensure_pending()
    rev,spec=protocol()
    assert not PIN.exists() and not PKG.exists() and not TICKET.exists()
    files,meta,info=package(rev,spec)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/repair12')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.repair12_worker',run_name='__main__')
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
    ensure_pending()
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    protocol()
    p=audit()
    assert not TICKET.exists() and not ACK.exists()
    with (old.LOCAL.parent/'control.lock').open('a') as lock:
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
    cfg=read(RUN/'repair.json')
    pairs={'repair-proof.json','technical.json'}
    for key in cfg['roles']:
        pairs.update('corrected/'+key+'/'+file for file in
                     ('mass.json','exports.json','wave12-'+key+'/pq.json',
                      'wave12-'+key+'/spectral.json','wave12-'+key+'/embeddings.npz'))
    for page in output_pages(api,REF):
        for f in page.files:
            if f.file_name not in pairs:
                continue
            path=OUT/f.file_name
            if not path.exists():
                res=requests.get(f.url,timeout=120)
                res.raise_for_status()
                if path.suffix=='.json':
                    json.loads(res.content)
                check()
                path.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
                hold(path,res.content)
    proof=read(OUT/'repair-proof.json')
    require(proof['technical']==digest(OUT/'technical.json') and p['build']==proof['build'],'technical binding')
    require(proof['revision']==p['binding']['revision'] and proof['registration']==PROOF,'registration')
    require(proof['protocol']==old.PROOF and proof['versions']==read(RUN/'protocol.json')['software'],'original')
    tech=read(OUT/'technical.json')
    require(set(tech['rerendered'])=={k+'/'+s for s in cfg['failed_ids'] for k in cfg['roles']},'failed rows')
    require(proof['accepted']==tech['accepted']==all(0<=v<=cfg['tolerance'] for v in tech['rerendered'].values()),'gate')
    require(proof['scored']==(14 if proof['accepted'] else 0),'score count')
    require(set(proof['corrected'])==(set(cfg['roles']) if proof['accepted'] else set()),'coverage')
    anchor=read(old.collected('joint')/'mass.json')
    for k,record in proof['corrected'].items():
        parent=OUT/'corrected'/k
        scores=parent/('wave12-'+k)
        before=old.collected(k)
        require(record['preserved']==553 and record['repaired']==7,'counts')
        require(all(record[key]==digest(parent/(key+'.json')) for key in ('exports','mass')),'corrected manifest')
        require(set(record['payload'])=={'embeddings.npz','pq.json','spectral.json'} and
                all(digest(scores/n)==h for n,h in record['payload'].items()),'corrected files')
        mass=read(parent/'mass.json')
        untouched=set(anchor)-set(cfg['failed_ids'])
        require(sorted(mass)==sorted(anchor) and all(abs(v['target']-anchor[s]['target'])<=
                cfg['tolerance']*max(anchor[s]['target'],cfg['floor']) and v['relative_error']<=cfg['tolerance']
                for s,v in mass.items()),'corrected parity')
        for head,tail in [('exports.json',parent),('mass.json',parent),('spectral.json',scores)]:
            a,b=read(before/head),read(tail/head)
            require(a.keys()==b.keys()==anchor.keys() and all(a[s]==b[s] for s in untouched),'unchanged rows')
        a,b=read(before/'pq.json'),read(scores/'pq.json')
        require(a['ids']==b['ids']==sorted(anchor) and
                all(a['scores'][k][i]==b['scores'][k][i] for i,s in enumerate(a['ids']) if s in untouched),
                'unchanged quality rows')
        require(all(read(parent/'exports.json')[s]==tech['files'][k][s] for s in cfg['failed_ids']),'sealed exports')
    require(0<proof['elapsed']<3*3600,'time')
    hold(OUT/'remote.json',encode(remote))
    print('Verified parity attempt',ATTEMPT,'accepted',proof['accepted'],'scored',proof['scored'],
          'max target discrepancy',max(tech['rerendered'].values()),'elapsed',proof['elapsed'])


if __name__=='__main__':
    os.umask(0o077)
    try:
        {'build':build,'submit':submit,'collect':collect}[sys.argv[1]]()
    except Exception as error:
        print(type(error).__name__,[(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(error.__traceback__)][-6:],
              getattr(getattr(error,'response',None),'status_code',None))
        sys.exit(1)
