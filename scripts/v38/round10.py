"""Source-disjoint fit and private paired evaluation on the locked r10 assignment plan."""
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

from scripts.extension.v5_c3_release import unpack_notebook
from scripts.v37.build_recovery import stats
from scripts.v37.remote import PRIMARY, authenticate, check, now, output_pages, state
from . import round08 as previous
from .common import CACHE, D, PROFILES, R, ROOT, checked_index, digest, git, read, save, target
from .dispatch import encode, inventory, sha
from .round07 import verify_remote
from .round09 import unpack

PROOF='5b02ea537ad2d635d5ed0a981010c048375d368d13c1ca6239585fea38c55dbb'
RUN=previous.RUN.parent/'r10'
PREV=previous.LOCAL
LOCAL=PREV.parent/'r10'
TRANSFER=PRIMARY+'/sc203-v38-r10-fad-v1'
LIMIT=20*3600
KEYS=['fit']+[f'part{i}' for i in range(8)]+['summary']


def protocol(remote=False):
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
    assert spec['run_id']=='r10' and tuple(spec['compute']['owners'])==PROFILES
    assert all(digest(previous.RUN/(k+'.json'))==spec['inputs']['r08_'+k] for k in ('protocol','result','receipts'))
    assert all(digest(ROOT/'scripts/v38'/n)==v for n,v in spec['inputs']['modules'].items())
    assert all(digest(R/n)==v for n,v in spec['inputs']['m3'].items())
    assert digest(R.parents[1]/'clean_retrain/clean_splits.json')==spec['data']['split_sha']
    assert checked_index('inputs')==spec['inputs']['original_embeddings']
    assert spec['frozen_controls']==read(PREV/'pins/summary.json')['source']['arms']
    return rev,spec


def job(key):
    assert key in KEYS
    slug='sc203-v38-r10-'+key+'-r1'
    owner=PRIMARY
    kernels,datasets=[],[]
    idx=None
    if key=='fit':
        entry='fit10'
    elif key.startswith('part'):
        idx=int(key[-1])
        owner=read(RUN/'protocol.json')['compute']['parts'][idx]
        assert owner in PROFILES[1:]
        datasets=[target('inputs')]
        entry='worker10'
    else:
        prior=previous.job('summary')
        kernels=prior['kernels']
        datasets=[*prior['datasets'],TRANSFER]
        entry='summary10'
    return dict(key=key,slug=slug,owner=owner,ref=owner+'/'+slug,index=idx,kernels=kernels,
                datasets=datasets,entry='scripts.v38.'+entry)


def collected(key):
    assert key in KEYS
    return LOCAL/'collected'/key


def receipt(key):
    return LOCAL/'jobs'/job(key)['slug']


def pin_file(key):
    return LOCAL/'pins'/(key+'.json')


def fit_inputs(spec):
    fit=CACHE/'packages/sc203-v37-m3fit-r1/kernel.py'
    assert digest(fit)==spec['inputs']['training_kernel']==read(CACHE/'receipts/sc203-v37-m3fit-r1')['job_sha']
    content=unpack_notebook(fit.read_text())
    assert sha(content['data.bin'])==spec['fit']['data_sha'] and sha(content['ids.json'])==spec['fit']['ids_sha']
    rows=json.loads(content['ids.json'])
    clean=read(R.parents[1]/'clean_retrain/clean_splits.json')
    src=set(map(str,clean['train_sources']))
    val=set(map(str,clean['val_sources']))
    assert len(src)==420 and len(val)==80 and not src&val
    assert len(rows)==2940 and {sid for sid,k in rows}=={f'{x}_deg{i}' for x in src for i in range(1,8)}
    for i,h in enumerate(spec['inputs']['fold_receipts']):
        f=R/f'c3e/oof/fold_{i}/receipt.json'
        assert digest(f)==h and read(f)['split_sha256']==spec['data']['split_sha']
        assert set(map(str,read(f)['fold']['held_out_sources']))=={x.rsplit('_',1)[0] for x,k in rows if k==i}
    frozen=read(R/'m3route0/policy.json')
    assert frozen['fit_sha']==digest(R/'m3fit/linear.json') and frozen['protocol_sha']==digest(R/'protocol_M3.json')
    ids=frozen['ids']
    rendered=read(R/'parity0.json')['records']
    assert ids==sorted(rendered) and {x.rsplit('_',1)[0] for x in ids}==val
    assert frozen['u_parity']<=1e-5 and frozen['waveform_max_abs']<=2e-6
    x=dict(ids=ids,u=[rendered[s][spec['model']['arm']]['u'] for s in ids],
           p0=frozen['risk']['R0'],p1=frozen['risk']['R1'],
           legacy={k:frozen['keep'][k] for k in ['R0_train','R1_train','R1_matched']})
    return {'ids.json':content['ids.json'],'data.bin':content['data.bin'],'inference.json':encode(x)}


def check_fit():
    folder=collected('fit')
    proof=read(folder/'proof.json')
    assert proof['build']==read(pin_file('fit'))['build'] and proof['protocol']==PROOF
    assert proof['payload']==digest(folder/'routes.json') and proof['models']==digest(folder/'models.json')
    assert (proof['sources'],proof['clips'],proof['folds'],proof['held_sources'],
            proof['validation_clips'],proof['overlap'])==(420,2940,5,80,560,0)
    assert max(proof['drift'].values())<1e-10
    data=read(folder/'routes.json')
    spec=read(RUN/'protocol.json')
    assert data['ids']==read(R/'m3route0/policy.json')['ids']
    assert set(data['routes'])==set(spec['ablation']+spec['alternatives'])
    for mask,kind in data['routes'].values():
        assert len(mask)==560 and all(type(x) is bool for x in mask) and kind in ('M0','k05')
    for t in spec['coverages']:
        assert data['routes'][f'q{t}k0'][0]==data['routes'][f'q{t}k5'][0]
    return proof


def paths_for(key,spec):
    files={'spec10.json':(RUN/'protocol.json').read_bytes()}
    def include(*args):
        for k in args:
            files[k]=Path(k).read_bytes()
    if key=='fit':
        include('scripts/v38/fit10.py','scripts/v38/method10.py')
        files.update(fit_inputs(spec))
        return files,{}
    proof=check_fit()
    files['routes.json']=(collected('fit')/'routes.json').read_bytes()
    include('scripts/v38/worker10.py')
    extra=dict(routes=proof['payload'],models=proof['models'],manifest=checked_index('inputs'),
               arms=spec['control_names']+spec['alternatives'],old=spec['frozen_controls'])
    if key!='summary':
        files.update(stats())
        include('scripts/v36/summarize_scores.py','scripts/v38/worker.py','scripts/v38/worker07.py',
                'scripts/v38/method07.py')
    else:
        prior=previous.audit('summary')
        assert prior['sha']==spec['inputs']['r08_reducer'] and prior['build']==spec['inputs']['r08_pack']
        historic=unpack((PREV/'packages'/previous.job('summary')['slug']/'kernel.py').read_bytes())
        assert not set(files)&set(historic)
        files.update(historic)
        include('scripts/v38/summary10.py')
        original=read(previous.RUN/'result.json')
        files['r08_reference.json']=encode(dict(systems=original['systems'],guards={
            a:{tag:v['guard'] for tag,v in table.items()} for a,table in original['guards'].items()}))
        m3=read(R/'m31/result.json')['systems']
        files['m3_anchors.json']=encode({a+'_k0':{k:m3[a][k] for k in ('pq','ssim','kl1000','fad_clap')}
                                         for a in ('R0_train','R1_train','R1_matched')})
        stage=read(LOCAL/'stage-verified.json')
        assert stage['target']==TRANSFER and stage['private'] and stage['protocol']==PROOF
        parts=[read(collected(f'part{i}')/'proof.json') for i in range(8)]
        old=read(PREV/'collected/part0/proof.json')
        assert all(p['weights']==old['weights'] and p['numpy']==old['numpy'] and p['index']==i
                   and p['protocol']==PROOF and p['payload']==digest(collected(f'part{i}')/'draws.bin')
                   for i,p in enumerate(parts))
        extra.update(reduction=stage['manifest'],parts=[p['payload'] for p in parts])
    return files,extra


def build(key):
    rev,spec = protocol(True)
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    assert not folder.exists() and not receipt(key).exists()
    files,custom=paths_for(key,spec)
    for name,data in files.items():
        assert (name.endswith(('.py','.json')) or name=='data.bin') and not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(data,name,'exec')
    buildinfo=dict(revision=rev,protocol=PROOF,index=j['index'],role=key,
                   files={k:sha(v) for k,v in files.items()},**custom)
    files['lock10.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r10')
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
    save(pin_file(key),dict(job=j,source=buildinfo,build=sha(files['lock10.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(pin_file(key))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    blob,=[v.value for v in ast.walk(ast.parse((folder/'kernel.py').read_bytes()))
           if isinstance(v,ast.Constant) and isinstance(v.value,bytes)]
    packed={k:base64.b64decode(v) for k,v in json.loads(zlib.decompress(base64.b64decode(blob))).items()}
    b=packed.pop('lock10.json')
    assert sha(b)==pin['build'] and json.loads(b)==pin['source'] and pin['source']['protocol']==PROOF
    assert {k:sha(v) for k,v in packed.items()}==pin['source']['files']
    if key=='fit':
        assert set(packed)=={'spec10.json','ids.json','data.bin','inference.json','scripts/v38/fit10.py',
                             'scripts/v38/method10.py'}
        assert not j['datasets'] and not j['kernels']
    elif key.startswith('part'):
        assert pin['source']['manifest']==checked_index('inputs')
        assert all(not name.endswith('.json') or name in ('spec10.json','routes.json') for name in packed)
    else:
        assert 'data.bin' not in packed and 'inference.json' not in packed
    for name,value in packed.items():
        if name.endswith('.py') and name not in ('scripts/v38/mel_frozen.py','scripts/v37/frozen_stats.py'):
            archived=subprocess.check_output(['git','show',pin['source']['revision']+':'+name])
            assert archived==value, name
    m=read(folder/'kernel-metadata.json')
    assert m['is_private'] and m['id']==j['ref'] and m['dataset_sources']==j['datasets'] and m['kernel_sources']==j['kernels']
    assert not any(m.get(k) for k in ('enable_gpu','enable_tpu','enable_internet','competition_sources','model_sources'))
    return pin


def recovered(key):
    return LOCAL/'retry'/job(key)['slug']


def submit(key, *, retry=False):
    protocol(True)
    j=job(key)
    pin=audit(key)
    owner=j['owner']
    assert owner in PROFILES and owner!='aajayagh'
    if owner!=PRIMARY:
        scope='access'
        assert read(LOCAL/scope/(owner+'-readback.json'))['can_read']
        assert not (LOCAL/scope/(owner+'-revoke-intent.json')).exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        current, live, snap=inventory(api,owner,folder=LOCAL)
        assert j['ref'] not in current and not (LOCAL/'submitted'/j['slug']).exists()
        assert not recovered(key).exists()
        if retry:
            failed=read(LOCAL/'rate-limited'/j['slug'])
            assert failed['http']==429 and failed['ref']==j['ref']
            assert failed['job_sha']==pin['sha']==read(receipt(key))['job_sha']
            assert read(receipt(key))['owner']==owner and failed['attempt']==1
            assert not collected(key).exists()
            try:
                state(api,j['ref'])
            except requests.HTTPError as error:
                assert error.response.status_code in (403,404)
            else:
                raise RuntimeError('Remote job exists')
        else:
            assert not receipt(key).exists()
        for p in (LOCAL/'jobs').glob('*'):
            req=read(p)
            assert req['owner']!=owner or req['ref'] in current or (retry and p==receipt(key))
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
        save(recovered(key) if retry else receipt(key),ticket)
        tag=' · đối soát sau HTTP 429 · ' if retry else ' · '
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {ticket['time']} {j['ref']}{tag}CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {ticket['quota']['available_hours']:.5f} giờ GPU. SHA-256 {pin['sha']}.\n")
        check()
        try:
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                res=api.kernels_push(str(LOCAL/'packages'/j['slug']))
        except requests.HTTPError as exc:
            if exc.response.status_code==429:
                rec=LOCAL/('rate-limited-again' if retry else 'rate-limited')/j['slug']
                save(rec,dict(ref=j['ref'],job_sha=pin['sha'],http=429,attempt=2 if retry else 1,
                              retry_after=exc.response.headers.get('Retry-After'),time=now()))
            raise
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
    filename='routes.json' if key=='fit' else 'draws.bin' if key.startswith('part') else 'result.json'
    wanted={filename,'proof.json'}
    if key=='fit':
        wanted.add('models.json')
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
    if key=='fit':
        check_fit()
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
        elif cmd in ('submit','retry'):
            submit(key,retry=cmd=='retry')
        elif cmd in ('status','collect'):
            collect(key,cmd=='collect')
        else:
            raise ValueError('Unsupported command')
    except Exception as e:
        print(type(e).__name__, [(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(e.__traceback__)][-6:],
              getattr(getattr(e,'response',None),'status_code',None))
        sys.exit(1)
