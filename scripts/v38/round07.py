"""V38 r07. A committed protocol and disjoint private inputs precede every job."""
import ast
import base64
import contextlib
import fcntl
import io
import json
import math
import os
import re
import subprocess
import sys
import traceback
import zlib
from pathlib import Path

import requests

from scripts.v37.build_recovery import stats
from scripts.v37.remote import PRIMARY, authenticate, check, now, output_pages, state
from .common import (CACHE, D, LOCAL as PREV, PROFILES, R, ROOT, RUN as PRIOR,
                     SOURCE, checked_index, descriptor, digest, git, read, save, target)
from .dispatch import encode, inventory, sha
from .summary_input import add_summary

PROOF = '9d7a29999fd2a3cbb4cefc07f9ca15cb43a9eae77a5df65fdea54049825c2897'
RUN = PRIOR.parent/'r07'
LOCAL = PREV.parent/'r07'
VAL = PRIMARY+'/sc203-v37-val560-r1'
TRANSFER = PRIMARY+'/sc203-v38-r07-fad-v1'
RENDER = PRIMARY+'/sc203-v37-render0-r1'
LIMIT = 20*3600
KEYS = [f'capture{i}' for i in range(4)]+[f'part{i}' for i in range(8)]+['summary']


def protocol(remote=False):
    check()
    p = RUN/'protocol.json'
    assert digest(p) == PROOF
    rel = str(p.relative_to(ROOT))
    rev = git('log','-1','--format=%H','--',rel)
    assert re.fullmatch('[0-9a-f]{40}',rev) and git('rev-parse',rev+':'+rel)==git('hash-object',str(p))
    if remote:
        tip = git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    spec = read(p)
    assert spec['run_id']=='r07' and tuple(spec['compute']['owners'])==PROFILES
    for k,path in [('r06_protocol',PRIOR/'protocol.json'), ('r06_result',PRIOR/'result.json'),
                   ('r06_receipts',PRIOR/'receipts.json'), ('mel_spec_code',ROOT/'scripts/extension/eval_dev.py'),
                   ('matched_code',ROOT/'scripts/v38/summary.py'), ('stat_source',ROOT/'scripts/extension/v5_plan_dev_stats.py'),
                   ('v37_score',ROOT/'scripts/v37/paired.py')]:
        assert digest(path)==spec['inputs'][k]
    assert digest(CACHE/'registry.json')==spec['data']['metadata_registry']
    assert all(digest(R/k)==v for k,v in spec['data']['inputs'].items())
    assert read(CACHE/'val560-transfer/verified.json')['manifest_sha256']==spec['inputs']['val560']
    assert digest(CACHE/'packages'/RENDER.split('/')[1]/'kernel.py')==spec['inputs']['render_kernel']
    return rev,spec


def job(key):
    assert key in KEYS
    slug = 'sc203-v38-r07-'+key+'-r1'
    idx = None if key=='summary' else int(key[-1])
    if key.startswith('capture'):
        owner,kernels,datasets,entry = PRIMARY,[RENDER],[VAL],'capture07'
    elif key.startswith('part'):
        owner,kernels,datasets,entry = descriptor(idx)['owner'],[],[target('inputs')],'worker07'
    else:
        owner = PRIMARY
        kernels = [PRIMARY+'/sc203-v5-c3-score-r1']+[PRIMARY+f'/sc203-v37-export{i}-r1' for i in (0,2,3)]
        datasets = [TRANSFER,target('reduction'),PRIMARY+'/'+SOURCE]
        entry = 'summary07'
    return dict(key=key, slug=slug, owner=owner, ref=owner+'/'+slug, index=idx, kernels=kernels,
                datasets=datasets, entry='scripts.v38.'+entry)


def collected(key):
    job(key)
    return LOCAL/'collected'/key


def receipt(key):
    return LOCAL/'jobs'/job(key)['slug']


def check_capture(key):
    p = collected(key)
    d = read(p/'proof.json')
    meta = read(LOCAL/'pins'/(key+'.json'))
    assert d['protocol']==PROOF and d['build']==meta['build'] and d['index']==job(key)['index']
    assert d['payload']==digest(p/'features.json') and d['versions']==meta['source']['versions']
    idx = job(key)['index']
    rows = read(p/'features.json')
    ids = read(R/'c3b/pq.json')['ids']
    assert d['items']==len(rows)==140 and [r[0] for r in rows]==ids[idx::4]
    assert all(len(r)==4 and all(math.isfinite(v) for v in r[1:]) and 0 <= r[3] <= 2 for r in rows)
    return d


def paths_for(key, spec):
    j = job(key)
    ids = read(R/'c3b/pq.json')['ids']
    orig = read(R/'parity0.json')['records']
    model = spec['model']['arm']
    assert len(ids)==560 and ids==sorted(orig)
    paths=['scripts/v38/method07.py']
    extra={'protocol.json':(RUN/'protocol.json').read_bytes()}
    custom={}
    if key.startswith('capture'):
        versions = read(R/'export0/receipt.json')['versions']
        wheel_name = 'support/wheels/librosa-'+versions['librosa']+'-py3-none-any.whl'
        support = read(CACHE/'val560-transfer/support.json')
        assert support['archive_sha256']==read(CACHE/'val560-transfer/verified.json')['support_sha256']
        custom.update(wheel=[wheel_name,support['files'][wheel_name]],
            versions={k:versions['scikit-image' if k=='skimage' else k] for k in ('numpy','soundfile','librosa','skimage')})
        m = read(CACHE/'registry.json')['gt_a0_manifest.csv']['rows']
        src = {r['sample_id']:r for r in m}
        assert len(m)==560 and sorted(src)==ids
        records=[dict(id=sid, x='references/'+sid+'_input.flac', s=src[sid]['path'],
                      x_sha=src[sid]['input_sha256'], s_sha=src[sid]['sha256'], m0_sha=orig[sid][model]['sha256'])
                 for sid in ids[j['index']::4]]
        extra['records.json'] = encode(records)
        content = (ROOT/'scripts/extension/eval_dev.py').read_text()
        tree = ast.parse(content)
        code = [ast.get_source_segment(content,n) for n in tree.body
                if isinstance(n,ast.FunctionDef) and n.name in ('logmel','mel_ssim')]
        assert len(code)==2
        extra['scripts/v38/mel_frozen.py']=('import numpy as np\nimport librosa\n'
            'from skimage.metrics import structural_similarity as ssim\n'+'\n'.join(code)+'\n').encode()
        paths.append('scripts/v38/capture07.py')
    else:
        proofs = [check_capture(f'capture{i}') for i in range(4)]
        assert all(d['versions']==proofs[0]['versions'] for d in proofs)
        signals = {r[0]:r[3] for i in range(4) for r in read(collected(f'capture{i}')/'features.json')}
        assert sorted(signals)==ids
        extra['routing.json']=encode([ids,[orig[s][model]['u'] for s in ids],[signals[s] for s in ids]])
        paths.extend(['scripts/v38/worker07.py','scripts/v38/worker.py','scripts/v36/summarize_scores.py'])
        extra.update(stats())
        custom.update(arms=spec['control_names']+spec['alternatives'], old=spec['frozen_controls'],
                      captures=[p['payload'] for p in proofs], manifest=checked_index('inputs'))
        if key=='summary':
            extra_k, extra_d = [], []
            add_summary(paths,extra,extra_d,extra_k)
            assert extra_d==[PRIMARY+'/'+SOURCE] and extra_k==j['kernels']
            paths.append('scripts/v38/summary07.py')
            new = read(LOCAL/'stage-verified.json')
            assert new['target']==TRANSFER and new['private']
            custom.update(reduction=new['manifest'],old_fad=checked_index('reduction'))
            old = read(PRIOR/'result.json')
            extra['r06_reference.json']=encode(dict(systems=old['systems'], guards={
                name:{k:r['guard'] for k,r in table.items()} for name,table in old['guards'].items()}))
            proofs=[read(collected(f'part{i}')/'proof.json') for i in range(8)]
            prev=read(PREV/'collected/part0/proof.json')
            assert all(p['weights']==prev['weights'] and p['numpy']==prev['numpy'] and p['index']==i
                       and p['protocol']==PROOF and p['payload']==digest(collected(f'part{i}')/'draws.bin')
                       for i,p in enumerate(proofs))
            custom.update(parts=[p['payload'] for p in proofs])
    return {name:Path(name).read_bytes() for name in paths}|extra,custom


def build(key):
    rev,spec = protocol(True)
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    assert not folder.exists() and not receipt(key).exists()
    files,custom=paths_for(key,spec)
    for name,data in files.items():
        assert name.endswith(('.py','.json')) and not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(data,name,'exec')
    buildinfo=dict(revision=rev,protocol=PROOF,index=j['index'],role=key,
                   files={k:sha(v) for k,v in files.items()},**custom)
    files['build.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r07')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module({j['entry']!r},run_name='__main__')
"""
    assert len(code.encode()) < 900000
    compile(code,'kernel.py','exec')
    check()
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/'kernel.py').open('x') as f:
        f.write(code)
    save(folder/'kernel-metadata.json',dict(id=j['ref'],title=j['slug'],code_file='kernel.py',
        language='python',kernel_type='script',is_private=True,enable_gpu=False,enable_internet=False,
        enable_tpu=False,dataset_sources=j['datasets'],kernel_sources=j['kernels'],competition_sources=[]))
    save(LOCAL/'pins'/(key+'.json'),dict(job=j,source=buildinfo,build=sha(files['build.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(LOCAL/'pins'/(key+'.json'))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    blob,=[v.value for v in ast.walk(ast.parse((folder/'kernel.py').read_bytes()))
           if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    packed={k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}
    b=packed.pop('build.json')
    assert sha(b)==pin['build'] and json.loads(b)==pin['source'] and pin['source']['protocol']==PROOF
    assert {k:sha(v) for k,v in packed.items()}==pin['source']['files']
    if key.startswith('capture'):
        assert set(packed)=={'records.json','protocol.json','scripts/v38/method07.py','scripts/v38/capture07.py',
                             'scripts/v38/mel_frozen.py'}
        assert all(set(r)=={'id','x','s','x_sha','s_sha','m0_sha'} for r in json.loads(packed['records.json']))
    elif key.startswith('part'):
        assert not {'tags_for_scoring_only.json','anchors.json','r06_reference.json'} & set(packed)
        assert pin['source']['manifest']==checked_index('inputs')
    for name,value in packed.items():
        if name.endswith('.py') and name not in ('scripts/v38/mel_frozen.py','scripts/v37/frozen_stats.py'):
            archived=subprocess.check_output(['git','show',pin['source']['revision']+':'+name])
            assert archived==value, name
    m=read(folder/'kernel-metadata.json')
    assert m['is_private'] and m['id']==j['ref'] and m['dataset_sources']==j['datasets'] and m['kernel_sources']==j['kernels']
    assert not any(m.get(k) for k in ('enable_gpu','enable_tpu','enable_internet','competition_sources','model_sources'))
    return pin


def verify_remote(api, ref, expected, *, cpu):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    req=ApiGetKernelRequest()
    req.user_name,req.kernel_slug=ref.split('/')
    with api.build_kaggle_client() as client:
        answer=client.kernels.kernels_api_client.get_kernel(req)
    m=answer.metadata
    assert m.ref==ref and m.is_private and m.current_version_number==1
    assert sha(answer.blob.source.encode())==expected
    if cpu:
        assert not m.enable_internet and not m.enable_gpu and not m.enable_tpu
    return dict(ref=ref,version=m.current_version_number,sha256=expected,private=True,
                gpu=bool(m.enable_gpu),internet=bool(m.enable_internet))


def submit(key):
    protocol(True)
    j=job(key)
    pin=audit(key)
    owner=j['owner']
    assert owner in PROFILES and owner!='aajayagh'
    if owner!=PRIMARY:
        assert read(LOCAL/'access'/(owner+'-readback.json'))['can_read']
        assert not (LOCAL/'access'/(owner+'-revoke-intent.json')).exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if key.startswith('capture'):
            verify_remote(api, RENDER, read(RUN/'protocol.json')['inputs']['render_kernel'], cpu=False)
        current, live, snap=inventory(api,owner,folder=LOCAL)
        assert j['ref'] not in current and not receipt(key).exists()
        for p in (LOCAL/'jobs').glob('*'):
            req=read(p)
            assert req['owner']!=owner or req['ref'] in current
        cpu=gpu=0
        for ref,status in live.items():
            assert status in {'RUNNING','QUEUED','SUBMITTED','STARTING','PENDING'}
            r=LOCAL/'jobs'/ref.split('/')[-1]
            if r.exists():
                assert read(r)['ref']==ref
                cpu+=1
            else:
                from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
                assert ref.startswith(owner+'/sc203-') and not ref.startswith(owner+'/sc203-v38-')
                req=ApiGetKernelRequest()
                req.user_name,req.kernel_slug=ref.split('/')
                with api.build_kaggle_client() as client:
                    m=client.kernels.kernels_api_client.get_kernel(req).metadata
                assert not m.enable_tpu and m.current_version_number>=1
                if m.enable_gpu:
                    gpu+=1
                else:
                    cpu+=1
        assert gpu<=2 and cpu<5
        assert sum(read(f)['elapsed'] for f in (LOCAL/'collected').glob('*/proof.json'))<LIMIT
        ticket=dict(**snap, ref=j['ref'],job_sha=pin['sha'],cpu_active=cpu,gpu_active=gpu,gpu=False)
        save(receipt(key),ticket)
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {ticket['time']} {j['ref']} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {ticket['quota']['available_hours']:.5f} giờ GPU. SHA-256 {pin['sha']}.\n")
        check()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            res=api.kernels_push(str(LOCAL/'packages'/j['slug']))
        assert not getattr(res,'error','')
        save(LOCAL/'submitted'/j['slug'],dict(**ticket,acknowledged=now()))
        print('SUBMITTED',j['ref'],flush=True)


def collect(key, fetch):
    check()
    j=job(key)
    pin=audit(key)
    assert read(receipt(key))['job_sha']==pin['sha']
    api=authenticate(j['owner'])
    status=state(api,j['ref'])
    print(j['ref'],status,flush=True)
    if status=='ERROR':
        page=next(output_pages(api,j['ref']))
        for row in json.loads(page.log):
            for line in row.get('data','').splitlines():
                if re.search(r'File ".+py", line|^\w+(?:Error|Exception):|^AssertionError',line) and not re.search(
                        r'cred|access|[Tt]oken|secret|[Kk]ey=|https?:|KGAT|password',line):
                    print(line[:145])
    if not fetch or status!='COMPLETE':
        return
    binding=verify_remote(api,j['ref'],pin['sha'],cpu=True)
    out=collected(key)
    out.mkdir(exist_ok=True,parents=True,mode=0o700)
    if not (out/'remote.json').exists():
        save(out/'remote.json',binding)
    assert read(out/'remote.json')==binding
    filename='features.json' if key.startswith('capture') else 'draws.bin' if key.startswith('part') else 'result.json'
    wanted={filename,'proof.json'}
    seen=set()
    for page in output_pages(api,j['ref']):
        for item in page.files:
            if item.file_name not in wanted:
                continue
            p=out/item.file_name
            if not p.exists():
                res=requests.get(item.url,timeout=120)
                assert res.ok
                if p.name.endswith('.json'):
                    json.loads(res.content)
                check()
                with p.open('xb') as f:
                    f.write(res.content)
            seen.add(p.name)
    assert seen==wanted
    proof=read(out/'proof.json')
    assert proof['payload']==digest(out/filename) and proof['build']==pin['build'] and proof['protocol']==PROOF
    assert proof['index']==j['index'] and 0 < proof['elapsed'] < LIMIT
    if key.startswith('capture'):
        check_capture(key)
    elif key.startswith('part'):
        assert proof['count']==1250+int(j['index']==0)+100*int(j['index']==7)
        assert proof['weights']==read(PREV/'collected/part0/proof.json')['weights']
    print('VERIFIED',key,proof['elapsed'],proof['payload'],flush=True)


if __name__=='__main__':
    os.umask(0o077)
    cmd,key = sys.argv[1:]
    assert key in KEYS
    try:
        if cmd=='build':
            build(key)
        elif cmd=='submit':
            submit(key)
        elif cmd in ('status','collect'):
            collect(key,cmd=='collect')
        else:
            raise ValueError('Unsupported command')
    except Exception as e:
        print(type(e).__name__, [(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(e.__traceback__)][-6:],
              getattr(getattr(e,'response',None),'status_code',None))
        sys.exit(1)
