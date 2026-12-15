"""Coordinator for R12 waveforms, their paired FAD draws, and the full comparison."""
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
from .common import CACHE, D, PANEL, R, ROOT, checked_index, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote
from .round09 import unpack
from . import round11 as previous

PROOF='09d877fb08dab3e1379e7f1064d1c9a2868708b369a1faad2bd68565c00436e8'
RUN=previous.RUN.parent/'r12'
PREV=previous.LOCAL
LOCAL=PREV.parent/'r12'
BASE=CACHE/'packages/sc203-v37-export2-r1'
TRANSFER=PRIMARY+'/sc203-v38-r12-fad-v1'
WAVES=PRIMARY+'/sc203-v38-r12-emb-v1'
LIMIT=30*3600
PROFILES=('maitvng','hoangan269','doanemily','nthkhanh','hngnguynqucc')
RENDERS=('joint','uncertain','oriented','uniform')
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
    assert spec['run_id']=='r12' and tuple(spec['compute']['owners'])==PROFILES
    assert list(RENDERS)==spec['renders']
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(pool[n]['status']=='READY' and pool[n]['bootstrap_pass'] is True for n in PROFILES)
    assert spec['compute']['cpu_hours_max']*3600==LIMIT and spec['compute']['gpu_hours_max']==0
    h=spec['inputs']
    assert h['previous_protocol_commit']==previous.protocol()[0]
    assert h['r11_stage']==read(PREV/'stage-verified.json')['manifest']
    assert h['radar_sha256'] in (R.parents[1]/'clean_retrain/public_release.json').read_text()
    assert set(spec['modes'].values())==set(RENDERS)
    assert spec['compute']['parts']==list(PROFILES[1:])*2
    assert all(digest(previous.RUN/(k+'.json'))==h['r11_'+k] for k in ('protocol','result','receipts'))
    assert all(digest(ROOT/'scripts/v38'/n)==v for n,v in h['modules'].items())
    assert digest(R.parents[1]/'clean_retrain/clean_splits.json')==spec['data']['split_sha']
    assert digest(CACHE/'registry.json')==spec['data']['metadata_registry']
    assert digest(BASE/'kernel.py')==h['v37_export_source']
    assert digest(BASE/'kernel-metadata.json')==h['v37_export_meta']
    assert checked_index('inputs')==h['original_embeddings']
    assert spec['frozen_controls']==read(PREV/'pins/summary.json')['source']['arms']
    return rev,spec


def job(key):
    assert key in KEYS
    slug='sc203-v38-r12-'+key+'-r1'
    owner=PRIMARY
    idx=None
    if key in RENDERS:
        meta=read(BASE/'kernel-metadata.json')
        datasets=meta['dataset_sources']
        kernels=meta['kernel_sources']
        assert all(s.startswith(PRIMARY+'/sc203-') for s in kernels+datasets)
        entry='render12'
    elif key.startswith('part'):
        idx=int(key[-1])
        owner=read(RUN/'protocol.json')['compute']['parts'][idx]
        assert owner in PROFILES[1:]
        datasets,kernels=[WAVES],[]
        entry='worker12'
    else:
        prior=previous.job('summary')
        from .r12_inputs import selected
        _,attempts=selected()
        kernels=prior['kernels']+[job(a)['ref'] for a in ('joint','uncertain')]+[attempts[-1]['remote']['ref']]
        datasets=[*prior['datasets'],TRANSFER]
        entry='summary12'
    return dict(key=key,slug=slug,owner=owner,ref=owner+'/'+slug,index=idx,kernels=kernels,
                datasets=datasets,entry='scripts.v38.'+entry)


def collected(key):
    assert key in KEYS
    return LOCAL/'collected'/key


def receipt(key):
    return LOCAL/'jobs'/job(key)['slug']


def pin_file(key):
    return LOCAL/'pins'/(key+'.json')


def original_files(spec):
    files=unpack_notebook((BASE/'kernel.py').read_text())
    assert sha(files['scripts/v37/worker.py'])==sha(subprocess.check_output([
        'git','show',spec['inputs']['v37_export_commit']+':scripts/v37/worker.py']))
    assert json.loads(files['build.json'])==read(R/'export2/receipt.json')['build']
    m=files['artifacts/v36/val/c3b_registered.json']
    assert sha(m)==spec['inputs']['registry_render_sha'] and json.loads(m)==read(CACHE/'registry.json')
    assert sha(files['A1.json'])==spec['data']['inputs']['protocol_A1.json']
    assert sha(files['env.json'])==spec['data']['inputs']['protocol_envA0.json']
    assert sha(files['SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py'])==spec['inputs']['evaluator']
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
    assert set(proof['tests'])==set(RENDERS) and all(0<=v<=1e-6 for v in proof['tests'].values())
    assert proof['mass']==digest(folder/'mass.json')
    assert proof['exports']==digest(folder/'exports.json')
    manifest=read(folder/'exports.json')
    ids=read(R/'c3b/pq.json')['ids']
    mass=read(folder/'mass.json')
    assert sorted(mass)==ids and all(0<=v['relative_error']<=1e-6 and 0<=v['scale']<=1 and
                                     0<=v['target']<float('inf') for v in mass.values())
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
    files={'spec12.json':(RUN/'protocol.json').read_bytes()}
    def include(*args):
        for k in args:
            files[k]=Path(k).read_bytes()
    if key in RENDERS:
        files.update(original_files(spec))
        include('scripts/v38/render12.py','scripts/v38/structure_transfer.py')
        return files,{}
    from .r12_inputs import effective
    waves={a:effective(a)[0] for a in RENDERS}
    ids=read(R/'c3b/pq.json')['ids']
    assert digest(R/'parity0.json')==spec['data']['inputs']['parity0.json']
    rec=read(R/'parity0.json')['records']
    assert sorted(rec)==ids
    files['utility12.json']=encode([ids,[rec[k][spec['model']['arm']]['u'] for k in ids]])
    include('scripts/v38/worker12.py')
    link=read(LOCAL/'waves-verified.json')
    assert link['target']==WAVES and link['private'] and link['protocol']==PROOF
    extra=dict(manifest=link['manifest'],exports={a:r['exports'] for a,r in waves.items()},
               arms=spec['control_names']+spec['alternatives'],old=spec['frozen_controls'])
    if key!='summary':
        files.update(stats())
        include('scripts/v36/summarize_scores.py','scripts/v38/worker.py','scripts/v38/worker07.py',
                'scripts/v38/method07.py')
    else:
        prior=previous.audit('summary')
        assert prior['sha']==spec['inputs']['r11_reducer'] and prior['build']==spec['inputs']['r11_pack']
        historic=unpack((PREV/'packages'/previous.job('summary')['slug']/'kernel.py').read_bytes())
        assert not set(files)&set(historic)
        files.update(historic)
        include('scripts/v38/summary12.py')
        original=read(previous.RUN/'result.json')
        files['r11_reference.json']=encode(dict(systems=original['systems'],guards={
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
                     mass={a:r['mass'] for a,r in waves.items()})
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
    files['lock12.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r12')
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
    save(pin_file(key),dict(job=j,source=buildinfo,build=sha(files['lock12.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(pin_file(key))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    packed=unpack((folder/'kernel.py').read_bytes())
    b=packed.pop('lock12.json')
    assert sha(b)==pin['build'] and json.loads(b)==pin['source'] and pin['source']['protocol']==PROOF
    assert {k:sha(v) for k,v in packed.items()}==pin['source']['files']
    if key in RENDERS:
        old=original_files(read(RUN/'protocol.json'))
        assert all(packed[n]==v for n,v in old.items())
        assert set(packed)-set(old)=={'spec12.json','scripts/v38/render12.py','scripts/v38/structure_transfer.py'}
    elif key.startswith('part'):
        assert pin['source']['manifest']==read(LOCAL/'waves-verified.json')['manifest']
        assert all(not n.endswith('.json') or n in ('spec12.json','utility12.json') for n in packed)
    for name,content in packed.items():
        if name.startswith('scripts/v38/') and name.endswith('.py'):
            archived=subprocess.check_output(['git','show',pin['source']['revision']+':'+name])
            assert archived==content,name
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
    if key in RENDERS:
        names=['spectral.json','pq.json','embeddings.npz']
        wanted={'wave12-'+key+'/'+name:name for name in names}
        wanted.update({'exports.json':'exports.json','proof.json':'proof.json','mass.json':'mass.json'})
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
