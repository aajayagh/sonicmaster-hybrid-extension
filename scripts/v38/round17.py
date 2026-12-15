"""Coordinate the registered R17 stereo interventions and paired comparison."""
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
from .common import CACHE, D, PANEL, R, ROOT, checked_index, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote
from .round09 import unpack
from . import round13 as previous, round15 as views, round16 as levels


PROOF='25ed418166bd51bd2335a6beff0891dc36ae4a5315a1e3af00a2e1b4b96a8b34'
RUN=previous.RUN.parent/'r17'
PREV=previous.LOCAL
LOCAL=PREV.parent/'r17'
BASE=previous.BASE
TRANSFER=PRIMARY+'/sc203-v38-r17-fad-v1'
WAVES=PRIMARY+'/sc203-v38-r17-emb-v1'
LIMIT=40*3600
PROFILES=previous.PROFILES
RENDERS=('b100k5','e100k5','reverse17','power17','teacher17')
KEYS=[*RENDERS,*[f'part{i}' for i in range(8)],'summary']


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
    assert spec['run_id']=='r17' and tuple(spec['compute']['owners'])==PROFILES
    assert list(RENDERS)==spec['renders']
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(pool[n]['status']=='READY' and pool[n]['bootstrap_pass'] is True for n in PROFILES)
    assert spec['compute']['cpu_hours_max']*3600==LIMIT and spec['compute']['gpu_hours_max']==0
    h=spec['inputs']
    assert h['r13_registration']==previous.protocol()[0]
    assert h['r13_stage']==read(PREV/'stage-verified.json')['manifest']
    assert h['residual']==digest(previous.collected('fit')/'residual.json')==read(previous.RUN/'training.json')['fit_sha256']
    assert all(digest(previous.RUN/(k+'.json'))==h['r13_'+k] for k in ('protocol','result','receipts','training'))
    assert digest(RUN.parent/'r14/result.json')==h['r14_result']
    assert h['r13_reducer']==previous.audit('summary')['sha']
    assert h['radar_sha256'] in (R.parents[1]/'clean_retrain/public_release.json').read_text()
    assert spec['compute']['jobs']==KEYS and spec['compute']['parts']==list(PROFILES[1:])*2
    assert set(spec['components'])==set(RENDERS) and spec['views']==list(read(views.RUN/'protocol.json')['views'])
    assert all(digest(ROOT/'scripts/v38'/n)==v for n,v in h['modules'].items())
    assert digest(R.parents[1]/'clean_retrain/clean_splits.json')==spec['data']['split_sha']
    assert digest(CACHE/'registry.json')==spec['data']['metadata_registry']
    assert digest(BASE/'kernel.py')==h['v37_export_source']
    assert digest(BASE/'kernel-metadata.json')==h['v37_export_meta']
    assert checked_index('inputs')==h['original_embeddings']
    registered,prior=levels.protocol()
    assert registered==h['r16_registration'] and levels.PROOF==h['r16_protocol']
    assert digest(levels.RUN/'training.json')==h['r16_training']
    assert levels.RECOVERY_HASH==h['r16_recovery']==digest(levels.RUN/'repair_onlyx16.json')
    assert prior['data']==spec['data'] and prior['model']==spec['model'] and prior['metrics']==spec['metrics']
    assert views.PROOF==h['r15_protocol'] and views.check_views()['payload']==h['view_manifest']
    assert all(digest(views.RUN/(k+'.json'))==h['r15_'+k] for k in ('result','receipts','extraction'))
    assert spec['frozen_controls']==prior['control_names']+prior['alternatives']
    assert spec['alternatives']==list(RENDERS[:2]) and spec['ablation']==list(RENDERS[2:])
    assert spec['control_names']==spec['frozen_controls']+spec['ablation']
    assert len(spec['control_names'])==167 and len(set(spec['control_names']+spec['alternatives']))==169
    return rev,spec


def job(key):
    assert key in KEYS
    slug='sc203-v38-r17-'+key+'-r1'
    owner=PRIMARY
    idx=None
    if key in RENDERS:
        source=views.job('g100k5')
        datasets,kernels=source['datasets'],source['kernels']
        assert kernels[-1]==views.job('views')['ref']
        entry='render17'
    elif key.startswith('part'):
        idx=int(key[-1])
        owner=read(RUN/'protocol.json')['compute']['parts'][idx]
        assert owner in PROFILES[1:]
        datasets,kernels=[WAVES],[]
        entry='worker17'
    else:
        prior=levels.job('summary')
        kernels=prior['kernels']
        datasets=[*prior['datasets'],TRANSFER]
        entry='summary17'
    return dict(key=key,slug=slug,owner=owner,ref=owner+'/'+slug,index=idx,kernels=kernels,
                datasets=datasets,entry='scripts.v38.'+entry,gpu=False)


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
    assert proof['views_sha']==views.check_views()['payload']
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
    assert proof['timed_clips']==552 and set(proof['timing'])=={'cross','postprocess'}
    assert all(0<v<proof['render_elapsed'] for v in proof['timing'].values())
    assert min(proof['scoring_seconds'],proof['diagnostic_seconds'])>0
    assert proof['scoring_seconds']+proof['diagnostic_seconds']+proof['render_elapsed']<=proof['elapsed']
    expected={'signed','absolute','covariance'}
    if key=='reverse17':
        expected.update(('mid_loss','side_loss','excess_loss','raw_p','raw_f','teacher_signed','teacher_covariance'))
    for record in specrows.values():
        obs=record[key].pop('spatial17')
        assert obs.keys()==expected and all(math.isfinite(v) for v in obs.values())
    assert sha(json.dumps(specrows,indent=2,allow_nan=False).encode())==proof['scorer_sha']
    return proof


def paths_for(key,spec):
    files={'spec17.json':(RUN/'protocol.json').read_bytes()}
    def include(*args):
        for k in args:
            files[k]=Path(k).read_bytes()
    v=views.check_views()
    assert read(views.collected('views')/'remote.json')['sha256']==views.audit('views')['sha']==spec['inputs']['r15_kernel']
    fit=spec['inputs']['residual']
    if key in RENDERS:
        files.update(original_files(spec))
        include('scripts/v38/views15.py','scripts/v38/render17.py','scripts/v38/method13.py',
                'scripts/v38/method17.py','scripts/v38/spatial17.py')
        files['residual.json']=(previous.collected('fit')/'residual.json').read_bytes()
        assert sha(files['residual.json'])==fit
        return files,dict(model_sha=fit,views_sha=v['payload'])
    waves={a:check_wave(a) for a in RENDERS}
    assert len({w['exports'] for w in waves.values()})==5
    ids=read(R/'c3b/pq.json')['ids']
    files['ids17.json']=encode(ids)
    include('scripts/v38/worker17.py')
    link=read(LOCAL/'waves-verified.json')
    assert link['target']==WAVES and link['private'] and link['protocol']==PROOF
    extra=dict(manifest=link['manifest'],exports={a:r['exports'] for a,r in waves.items()},
               arms=spec['control_names']+spec['alternatives'],old=spec['frozen_controls'])
    if key!='summary':
        files.update(stats())
        include('scripts/v36/summarize_scores.py','scripts/v38/worker.py','scripts/v38/worker07.py',
                'scripts/v38/method07.py')
    else:
        # Block reduction until the full R16 evidence is committed and bound.
        from .make_tables import committed
        for section_name in ('protocol','result','receipts'):
            committed('r16',section_name)
        prior=levels.audit('summary')
        archived=read(levels.RUN/'receipts.json')
        original=read(levels.RUN/'result.json')
        assert archived['protocol']==levels.PROOF==original['protocol'] and original['technical']['passed']
        assert archived['jobs'][-1]['proof']['payload']==digest(levels.RUN/'result.json')
        assert digest(levels.collected('summary')/'result.json')==digest(levels.RUN/'result.json')
        assert archived['jobs'][-1]['remote']['sha256']==prior['sha']
        assert prior['source']['arms']==spec['frozen_controls']
        historic=unpack((levels.LOCAL/'packages'/levels.job('summary')['slug']/'kernel.py').read_bytes())
        assert not set(files)&set(historic)
        files.update(historic)
        include('scripts/v38/summary17.py')
        files['r16_reference.json']=encode(dict(systems=original['systems'],guards={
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
                     model_sha=fit,views_sha=v['payload'],r16_pack=prior['build'],r16_kernel=prior['sha'],
                     r16_result=digest(levels.RUN/'result.json'),r16_receipts=digest(levels.RUN/'receipts.json'))
    return files,extra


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
    files['lock17.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r17')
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
    save(pin_file(key),dict(job=j,source=buildinfo,build=sha(files['lock17.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(pin_file(key))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    packed=unpack((folder/'kernel.py').read_bytes())
    b=packed.pop('lock17.json')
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
        scope='access'
        assert read(LOCAL/scope/(owner+'-readback.json'))['can_read']
        assert not (LOCAL/scope/(owner+'-revoke-intent.json')).exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if key in RENDERS:
            verify_remote(api,views.job('views')['ref'],views.audit('views')['sha'],cpu=False)
            assert state(api,views.job('views')['ref'])=='COMPLETE'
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
                if ref==PRIMARY+'/sc203-v38-screen04-r1':
                    from .shared_capacity import activation_gpu
                    activation_gpu(api,ref)
                    gpu+=1
                    continue
                if key=='summary' and ref.startswith(owner+'/sc203-v38-r18-'):
                    from .shared_capacity import concurrent_cpu
                    concurrent_cpu(api,ref,'r18')
                    cpu+=1
                    continue
                if ref.startswith(owner+'/sc203-v38-r16-'):
                    from .shared_capacity import concurrent_cpu
                    concurrent_cpu(api,ref,'r16')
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
        assert not j['gpu'] and snap['owner']==owner
        if key in RENDERS and not (levels.collected('summary')/'proof.json').is_file():
            # Preserve the last free seat for R16 as soon as its renders are complete.
            active_here={ref for ref in live if ref.startswith(owner+'/sc203-v38-r17-')}
            assert len(active_here)<4
            # Additional unrelated CPUs count against the reserved slot too.
            other_round={ref for ref in live if ref.startswith(owner+'/sc203-v38-r16-')}
            assert cpu-len(other_round)<4
        proofs=[read(f) for f in (LOCAL/'collected').glob('*/proof.json')]
        assert all(not p.get('gpu',False) for p in proofs) and sum(p['elapsed'] for p in proofs)<LIMIT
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
                if re.search(r'File ".+py", line|^\w+(?:Error|Exception):|^AssertionError',line) and not re.search(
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
    if key in RENDERS:
        wanted={'wave17-'+key+'/'+name:name for name in ('pq.json','embeddings.npz')}
        wanted.update({'exports.json':'exports.json','proof.json':'proof.json','measured17.json':'spectral.json'})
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
    if key in RENDERS:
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
