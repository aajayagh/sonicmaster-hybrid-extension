"""Coordinate the registered R20 temporal energy allocation, synthesis and paired comparison."""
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

from scripts.v37.build_recovery import stats
from scripts.v37.remote import PRIMARY, authenticate, check, now, output_pages, state
from .common import CACHE, D, PANEL, R, ROOT, checked_index, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote
from .round09 import unpack
from . import round13 as previous, round18 as prior_round


PROOF='7cecdaa60465e7456a7b9f9dd33fc1c6d7404c4caea4366c485b6f86b205220b'
RUN=previous.RUN.parent/'r20'
PREV=previous.LOCAL
LOCAL=PREV.parent/'r20'
BASE=previous.BASE
TRANSFER=PRIMARY+'/sc203-v38-r20-fad-v1'
WAVES=PRIMARY+'/sc203-v38-r20-emb-v1'
LIMIT=40*3600
GPU_LIMIT=12*3600
READERS=previous.PROFILES[1:]
FITS=('fitpair','fitinput','fitteacher')
TRAINERS=('vyonle','gianghuongtruong')
PROFILES=(PRIMARY,*READERS,*TRAINERS)
CROPS=previous.CROPS
RENDERS=('time20','free20','input20','teacher20','mean20')
KEYS=[*FITS,*RENDERS,*[f'part{i}' for i in range(8)],'summary']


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
    assert spec['run_id']=='r20' and tuple(spec['compute']['owners'])==PROFILES
    assert list(RENDERS)==spec['renders']
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(pool[n]['status']=='READY' and pool[n]['bootstrap_pass'] is True for n in PROFILES)
    assert spec['compute']['cpu_hours_max']*3600==LIMIT and spec['compute']['gpu_hours_max']*3600==GPU_LIMIT
    h=spec['inputs']
    assert h['r13_registration']==previous.protocol()[0]
    assert h['r13_stage']==read(PREV/'stage-verified.json')['manifest']
    assert h['residual']==digest(previous.collected('fit')/'residual.json')==read(previous.RUN/'training.json')['fit_sha256']
    assert all(digest(previous.RUN/(k+'.json'))==h['r13_'+k] for k in ('protocol','result','receipts','training'))
    assert digest(RUN.parent/'r14/result.json')==h['r14_result']
    assert h['r13_reducer']==previous.audit('summary')['sha']
    assert h['radar_sha256'] in (R.parents[1]/'clean_retrain/public_release.json').read_text()
    assert spec['compute']['jobs']==KEYS
    assert digest(ROOT/'scripts/extension/v4_stage_pilot_kaggle.py')==h['crop_staging']
    assert spec['alternatives']==[RENDERS[0]] and spec['ablation']==list(RENDERS[1:])
    assert set(spec['predictors'])==set(RENDERS) and set(spec['predictors'].values())==set(FITS)|{None}
    assert spec['compute']['parts']==list(READERS)*2
    assert tuple(spec['train']['owners'])==FITS and set(spec['train']['owners'].values())==set(TRAINERS)
    assert spec['train']['dataset']==CROPS
    assert h['paired_exports']==digest(previous.collected('paired')/'exports.json')
    assert digest(prior_round.RUN/'training.json')==h['r18_training']
    assert digest(R.parent/'r16/result.json')==h['r16_result']
    assert spec['train']['parameters']==26257
    assert digest(R.parent/'r19/result.json')==h['diagnostic_r19']
    assert digest(R.parent/'r16/receipts.json')==h['r16_receipts']
    prior,cfg=prior_round.protocol()
    assert prior==h['r18_registration'] and prior_round.PROOF==h['r18_protocol']
    assert cfg['data']==spec['data'] and cfg['model']==spec['model'] and cfg['metrics']==spec['metrics']
    assert spec['frozen_controls']==cfg['control_names']+cfg['alternatives']
    assert all(digest(ROOT/'scripts/v38'/n)==v for n,v in h['modules'].items())
    assert digest(R.parents[1]/'clean_retrain/clean_splits.json')==spec['data']['split_sha']
    assert digest(CACHE/'registry.json')==spec['data']['metadata_registry']
    assert digest(BASE/'kernel.py')==h['v37_export_source']
    assert digest(BASE/'kernel-metadata.json')==h['v37_export_meta']
    assert checked_index('inputs')==h['original_embeddings']
    assert len(spec['control_names'])==178 and len(set(spec['control_names']+spec['alternatives']))==179
    assert spec['control_names']==spec['frozen_controls']+spec['ablation']
    return rev,spec


def job(key):
    assert key in KEYS
    slug='sc203-v38-r20-'+key+'-r1'
    owner=PRIMARY
    idx=None
    if key in FITS:
        owner=read(RUN/'protocol.json')['train']['owners'][key]
        assert owner in TRAINERS
        datasets,kernels=[CROPS],[]
        entry='train20'
    elif key in RENDERS:
        meta=read(BASE/'kernel-metadata.json')
        datasets,kernels=meta['dataset_sources'],meta['kernel_sources']
        assert all(s.startswith(PRIMARY+'/sc203-') for s in kernels+datasets)
        entry='render20'
    elif key.startswith('part'):
        idx=int(key[-1])
        owner=read(RUN/'protocol.json')['compute']['parts'][idx]
        assert owner in READERS
        datasets,kernels=[WAVES],[]
        entry='worker20'
    else:
        prior=prior_round.job('summary')
        kernels=prior['kernels']
        datasets=[*prior['datasets'],TRANSFER]
        entry='summary20'
    return dict(key=key,slug=slug,owner=owner,ref=owner+'/'+slug,index=idx,kernels=kernels,
                datasets=datasets,entry='scripts.v38.'+entry,gpu=key in FITS)


def collected(key):
    assert key in KEYS
    return LOCAL/'collected'/key


def receipt(key):
    return LOCAL/'jobs'/job(key)['slug']


def pin_file(key):
    return LOCAL/'pins'/(key+'.json')


def original_files(spec):
    files=previous.original_files(spec)
    assert all(sha(files[k])==v for k,v in spec['inputs']['frozen_files'].items())
    return files


def check_fit(key):
    assert key in FITS
    p=read(collected(key)/'proof.json')
    t=read(RUN/'protocol.json')['train']
    pin=read(pin_file(key))
    assert p['role']==key and p['protocol']==PROOF and p['revision']==pin['source']['revision']
    assert p['build']==pin['build'] and p['gpu'] and 0<p['elapsed']<GPU_LIMIT
    assert 0<=p['identity']<=1e-5
    assert p['parameters']==t['parameters'] and p['steps']==2100 and p['peak_vram']>0
    assert p['clips']==2940 and p['sources']==420 and p['seed']==42
    assert p['epochs']==len(p['history'])==10 and all(0<=v<1e5 for v in p['history'])
    assert p['train_sha']==t['train_sha'] and p['samples_sha']==t['samples_sha']
    assert re.fullmatch('[0-9a-f]{64}',p['permutation_sha']) and p['torch'] and p['numpy']
    assert p['payload']==digest(collected(key)/'network.npz')
    return p


def predictors():
    records={k:check_fit(k) for k in FITS}
    for field in ('torch','numpy','permutation_sha','train_sha','samples_sha'):
        assert len({v[field] for v in records.values()})==1
    assert len({r['payload'] for r in records.values()})==len(FITS)
    assert sum(r['elapsed'] for r in records.values())<GPU_LIMIT
    for owner in TRAINERS:
        d=read(LOCAL/'crops'/(owner+'-denied.json'))
        assert d['resource']==CROPS and d['protocol']==PROOF and not d['can_read'] and d['http'] in (403,404)
    return {k:v['payload'] for k,v in records.items()}


def check_wave(key):
    assert key in RENDERS
    folder=collected(key)
    proof=read(folder/'proof.json')
    assert proof['build']==read(pin_file(key))['build'] and proof['protocol']==PROOF and proof['role']==key
    spec=read(RUN/'protocol.json')
    assert proof['versions']==spec['software']
    assert 0<proof['render_elapsed']<proof['elapsed']<LIMIT
    assert proof['sources']==80 and proof['clips']==560
    assert set(proof['identity'])==set(read(R/'protocol_envA0.json')['smoke_ids'])
    assert all(0<=v<=1e-5 for v in proof['identity'].values())
    assert proof['model_sha']==spec['inputs']['residual']==digest(previous.collected('fit')/'residual.json')
    assert proof['prior_sha']==spec['inputs']['paired_exports']
    assert set(proof['prior_identity'])==set(proof['identity'])
    if key=='free20':
        assert proof['conservation_n']==0 and proof['conservation_max'] is None
    else:
        assert proof['conservation_n']==560 and 0<=proof['conservation_max']<=1e-5
    assert proof['timed_clips']==552 and 0<proof['filter_seconds']<proof['render_elapsed']
    assert 0<proof['score_seconds']<proof['elapsed']
    assert all(0<=v<=1e-5 for v in proof['prior_identity'].values())
    assert proof['predictor']==spec['predictors'][key]
    assert proof['network_sha']==predictors().get(proof['predictor'])
    assert proof['exports']==digest(folder/'exports.json')
    manifest=read(folder/'exports.json')
    ids=read(R/'c3b/pq.json')['ids']
    assert sorted(manifest)==ids and all(re.fullmatch('[0-9a-f]{64}',h) for h in manifest.values())
    assert set(proof['payload'])=={'spectral.json','pq.json','embeddings.npz'}
    assert all(digest(folder/name)==h for name,h in proof['payload'].items())
    pq=read(folder/'pq.json')
    specrows=read(folder/'spectral.json')
    assert ids==pq['ids']==sorted(specrows) and len(ids)==560
    assert list(pq['scores'])==[key] and len(pq['scores'][key])==560
    assert all(list(v)==[key] for v in specrows.values())
    return proof


def paths_for(key,spec):
    files={'spec20.json':(RUN/'protocol.json').read_bytes()}
    def include(*args):
        for k in args:
            files[k]=Path(k).read_bytes()
    if key in FITS:
        include('scripts/v38/train20.py','scripts/v38/method20.py','scripts/v38/method16.py')
        name='scripts/extension/v4_models.py'
        files[name]=original_files(spec)[name]
        assert sha(files[name])==spec['inputs']['v4_models']
        split=read(R.parents[1]/'clean_retrain/clean_splits.json')
        files['split.json']=encode({k:split[k] for k in ('train_sources','val_sources')})
        assert sha(files['split.json'])==spec['train']['ids_sha256']
        return files,{}
    weights=predictors()
    fit=spec['inputs']['residual']
    if key in RENDERS:
        files.update(original_files(spec))
        include('scripts/v38/render20.py','scripts/v38/method13.py','scripts/v38/method20.py','scripts/v38/method16.py')
        files['residual.json']=(previous.collected('fit')/'residual.json').read_bytes()
        files['paired.json']=(previous.collected('paired')/'exports.json').read_bytes()
        model=spec['predictors'][key]
        assert sha(files['residual.json'])==fit
        if model is not None:
            files['network.npz']=(collected(model)/'network.npz').read_bytes()
            assert sha(files['network.npz'])==weights[model]
        else:
            assert key=='mean20'
        return files,dict(model_sha=fit,predictor=model,network_sha=weights.get(model))
    waves={a:check_wave(a) for a in RENDERS}
    assert len({w['exports'] for w in waves.values()})==5
    ids=read(R/'c3b/pq.json')['ids']
    files['ids20.json']=encode(ids)
    include('scripts/v38/worker20.py')
    link=read(LOCAL/'waves-verified.json')
    assert link['target']==WAVES and link['private'] and link['protocol']==PROOF
    extra=dict(manifest=link['manifest'],exports={a:r['exports'] for a,r in waves.items()},
               arms=spec['control_names']+spec['alternatives'],old=spec['frozen_controls'])
    if key!='summary':
        files.update(stats())
        include('scripts/v36/summarize_scores.py','scripts/v38/worker.py','scripts/v38/worker07.py',
                'scripts/v38/method07.py')
    else:
        from .make_tables import committed
        for section in ('protocol','result','receipts'):
            committed('r18',section)
        prior=prior_round.audit('summary')
        archived=read(prior_round.RUN/'receipts.json')
        original=read(prior_round.RUN/'result.json')
        assert archived['protocol']==prior_round.PROOF==original['protocol'] and original['technical']['passed']
        assert archived['jobs'][-1]['proof']['payload']==digest(prior_round.RUN/'result.json')
        assert digest(prior_round.collected('summary')/'result.json')==digest(prior_round.RUN/'result.json')
        assert archived['jobs'][-1]['remote']['sha256']==prior['sha']
        assert prior['source']['arms']==spec['frozen_controls']
        historic=unpack((prior_round.LOCAL/'packages'/prior_round.job('summary')['slug']/'kernel.py').read_bytes())
        assert not set(files)&set(historic)
        files.update(historic)
        include('scripts/v38/summary20.py')
        files['r18_reference.json']=encode(dict(systems=original['systems'],guards={
            a:{tag:v['guard'] for tag,v in table.items()} for a,table in original['guards'].items()}))
        stage=read(LOCAL/'stage-verified.json')
        assert stage['target']==TRANSFER and stage['private'] and stage['protocol']==PROOF
        parts=[read(collected(f'part{i}')/'proof.json') for i in range(8)]
        old=read(PREV/'collected/part0/proof.json')
        assert all(p['weights']==old['weights'] and p['numpy']==old['numpy'] and p['index']==i
                   and p['protocol']==PROOF and p['payload']==digest(collected(f'part{i}')/'draws.bin')
                   for i,p in enumerate(parts))
        extra.update(reduction=stage['manifest'],parts=[p['payload'] for p in parts],
                     scores={a:r['payload'] for a,r in waves.items()},
                     model_sha=fit,networks=weights,r18_pack=prior['build'],r18_kernel=prior['sha'],
                     r18_result=digest(prior_round.RUN/'result.json'),r18_receipts=digest(prior_round.RUN/'receipts.json'))
    return files,extra


def build(key):
    rev,spec = protocol(True)
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    assert not folder.exists() and not receipt(key).exists()
    files,custom=paths_for(key,spec)
    for name,data in files.items():
        assert (name.endswith(('.py','.json')) or name=='network.npz') and not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(data,name,'exec')
    buildinfo=dict(revision=rev,protocol=PROOF,index=j['index'],role=key,
                   files={k:sha(v) for k,v in files.items()},**custom)
    files['lock20.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r20')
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
        language='python',kernel_type='script',is_private=True,enable_gpu=j['gpu'],enable_internet=False,
        enable_tpu=False,dataset_sources=j['datasets'],kernel_sources=j['kernels'],competition_sources=[]))
    save(pin_file(key),dict(job=j,source=buildinfo,build=sha(files['lock20.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(pin_file(key))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    packed=unpack((folder/'kernel.py').read_bytes())
    b=packed.pop('lock20.json')
    assert sha(b)==pin['build'] and json.loads(b)==pin['source'] and pin['source']['protocol']==PROOF
    assert {k:sha(v) for k,v in packed.items()}==pin['source']['files']
    frozen,extra=paths_for(key,read(RUN/'protocol.json'))
    assert frozen==packed
    assert all(pin['source'][k]==v for k,v in extra.items())
    for name,content in packed.items():
        if name.startswith('scripts/v38/') and name.endswith('.py'):
            archived=subprocess.check_output(['git','show',pin['source']['revision']+':'+name])
            assert archived==content,name
    m=read(folder/'kernel-metadata.json')
    assert m['is_private'] and m['id']==j['ref'] and m['dataset_sources']==j['datasets'] and m['kernel_sources']==j['kernels']
    assert m['enable_gpu']==j['gpu']
    if key in RENDERS:
        assert sha(packed['residual.json'])==pin['source']['model_sha']==digest(previous.collected('fit')/'residual.json')
    assert not any(m.get(k) for k in ('enable_tpu','enable_internet','competition_sources','model_sources'))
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
        scope='crops' if key in FITS else 'access'
        assert read(LOCAL/scope/(owner+'-readback.json'))['can_read']
        assert not (LOCAL/scope/(owner+'-revoke-intent.json')).exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if key in RENDERS:
            predictors()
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
                prev=read(r)
                assert prev['ref']==ref
                if prev['gpu']:
                    gpu+=1
                else:
                    cpu+=1
            else:
                other=re.fullmatch(re.escape(PRIMARY)+r'/sc203-v38-(r17|r18|r21|screen06)-.+',ref)
                if other:
                    from .shared_capacity import concurrent_cpu
                    concurrent_cpu(api,ref,other[1])
                    cpu+=1
                    continue
                from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
                assert ref.startswith(owner+'/sc203-')
                assert not ref.startswith(owner+'/sc203-v38-')
                req=ApiGetKernelRequest()
                req.user_name,req.kernel_slug=ref.split('/')
                with api.build_kaggle_client() as client:
                    m=client.kernels.kernels_api_client.get_kernel(req).metadata
                assert not m.enable_tpu and m.current_version_number>=1
                if m.enable_gpu:
                    gpu+=1
                else:
                    cpu+=1
        assert gpu+int(j['gpu'])<=2 and cpu+int(not j['gpu'])<=5
        if key in RENDERS and not (prior_round.collected('summary')/'proof.json').exists():
            assert sum(ref.startswith((owner+'/sc203-v38-r20-',owner+'/sc203-v38-screen06-')) for ref in live)<4
        if j['gpu']:
            assert snap['quota']['available_hours']>=4*(gpu+1)
            assert snap['owner']==owner
        proofs=[read(f) for f in (LOCAL/'collected').glob('*/proof.json')]
        assert sum(p['elapsed'] for p in proofs if p.get('gpu',False))<GPU_LIMIT
        assert sum(p['elapsed'] for p in proofs if not p.get('gpu',False))<LIMIT
        ticket=dict(**snap, ref=j['ref'],job_sha=pin['sha'],cpu_active=cpu,gpu_active=gpu,gpu=j['gpu'])
        save(recovered(key) if retry else receipt(key),ticket)
        tag=' · đối soát sau HTTP 429 · ' if retry else ' · '
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {ticket['time']} {j['ref']}{tag}{'GPU' if j['gpu'] else 'CPU'} · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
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
                if re.search(r'File ".+py", line|^\w+(?:Error|Exception):|^AssertionError|^BASE_HASH ',line) and not re.search(
                        r'cred|access|[Tt]oken|secret|[Kk]ey=|https?:|KGAT|password',line):
                    print(line[:145])
    if not fetch or status!='COMPLETE':
        return
    binding=verify_remote(api,j['ref'],pin['sha'],cpu=not j['gpu'])
    assert binding['gpu']==j['gpu'] and not binding['internet']
    out=collected(key)
    out.mkdir(exist_ok=True,parents=True,mode=0o700)
    if not (out/'remote.json').exists():
        save(out/'remote.json',binding)
    assert read(out/'remote.json')==binding
    if key in FITS:
        filename='network.npz'
        wanted={filename:filename,'proof.json':'proof.json'}
    elif key in RENDERS:
        names=['spectral.json','pq.json','embeddings.npz']
        wanted={'wave20-'+key+'/'+name:name for name in names}
        wanted.update({'exports.json':'exports.json','proof.json':'proof.json'})
    else:
        filename='draws.bin' if key.startswith('part') else 'result.json'
        wanted={filename:filename,'proof.json':'proof.json'}
    seen=set()
    for page in output_pages(api,j['ref']):
        for item in page.files:
            if item.file_name not in wanted:
                continue
            p=out/wanted[item.file_name]
            if not p.exists():
                res=requests.get(item.url,timeout=120)
                assert res.ok
                if p.name.endswith('.json'):
                    json.loads(res.content)
                check()
                with p.open('xb') as f:
                    f.write(res.content)
            seen.add(item.file_name)
    assert seen==set(wanted)
    proof=read(out/'proof.json')
    assert proof['build']==pin['build'] and proof['protocol']==PROOF and proof['role']==key
    assert 0 < proof['elapsed'] < LIMIT
    if key in FITS:
        check_fit(key)
    elif key in RENDERS:
        check_wave(key)
    else:
        assert proof['index']==j['index'] and proof['payload']==digest(out/filename)
        assert proof['weights']==read(PREV/'collected/part0/proof.json')['weights']
        if key.startswith('part'):
            assert proof['count']==1250+int(j['index']==0)+100*int(j['index']==7)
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
