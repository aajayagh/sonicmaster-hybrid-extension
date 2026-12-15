"""Coordinator for R13 waveforms, their paired FAD draws, and the full comparison."""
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
from .common import CACHE, D, PANEL, R, ROOT, checked_index, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round07 import verify_remote
from .round09 import unpack
from . import round11 as previous
from .fold_inventory import inventory as fold_inventory, OWNERS

PROOF='6adc705985bfabc93bcbf941518465ea05b655c98fe68247c9389bbc6ba87ace'
CROPS=PRIMARY+'/sc203-v5-c3-clean-5s'
RUN=previous.RUN.parent/'r13'
PREV=previous.LOCAL
LOCAL=PREV.parent/'r13'
BASE=CACHE/'packages/sc203-v37-export2-r1'
TRANSFER=PRIMARY+'/sc203-v38-r13-fad-v1'
WAVES=PRIMARY+'/sc203-v38-r13-emb-v1'
LIMIT=36*3600
GPU_LIMIT=8*3600
PROFILES=('maitvng','hoangan269','doanemily','nthkhanh','hngnguynqucc')
RENDERS=('paired','intercept','single','stationary')
FOLDS=tuple('fold'+str(i) for i in range(5))
KEYS=[*FOLDS,'fit',*RENDERS,*[f'part{i}' for i in range(8)],'summary']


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
    assert spec['run_id']=='r13' and tuple(spec['compute']['owners'])==PROFILES
    assert list(RENDERS)==spec['renders']
    pool=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(pool[n]['status']=='READY' and pool[n]['bootstrap_pass'] is True for n in PROFILES)
    assert spec['compute']['cpu_hours_max']*3600==LIMIT and spec['compute']['gpu_hours_max']*3600==GPU_LIMIT
    h=spec['inputs']
    assert digest(RUN.parent/'r12/parity.json')==h['r12_parity']
    assert read(RUN.parent/'r12/parity.json')['status']=='technical_hold'
    assert all(spec['train'][k]==v for k,v in fold_inventory().items())
    assert [record['ref'].split('/')[0] for record in spec['train']['jobs']]==list(OWNERS)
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
    slug='sc203-v38-r13-'+key+'-r1'
    owner=PRIMARY
    idx=None
    if key in FOLDS:
        idx=int(key[-1])
        owner=OWNERS[idx]
        source=read(RUN/'protocol.json')['train']['jobs'][idx]
        assert source['ref'].split('/')[0]==owner
        datasets,kernels=[CROPS],[source['ref']]
        entry='learn13'
    elif key=='fit':
        datasets,kernels=[],[]
        entry='learn13'
    elif key in RENDERS:
        meta=read(BASE/'kernel-metadata.json')
        datasets=meta['dataset_sources']
        kernels=meta['kernel_sources']
        assert all(s.startswith(PRIMARY+'/sc203-') for s in kernels+datasets)
        entry='render13'
    elif key.startswith('part'):
        idx=int(key[-1])
        owner=read(RUN/'protocol.json')['compute']['parts'][idx]
        assert owner in PROFILES[1:]
        datasets,kernels=[WAVES],[]
        entry='worker13'
    else:
        prior=previous.job('summary')
        kernels=prior['kernels']+[job(a)['ref'] for a in RENDERS]
        datasets=[*prior['datasets'],TRANSFER]
        entry='summary13'
    return dict(key=key,slug=slug,owner=owner,ref=owner+'/'+slug,index=idx,kernels=kernels,
                datasets=datasets,entry='scripts.v38.'+entry,gpu=key in FOLDS)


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
    assert proof['model_sha']==read(collected('fit')/'proof.json')['payload']==digest(collected('fit')/'residual.json')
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


def static_module(parent):
    # Extract just the static correction and RMS functions. No evaluators or scoring registry.
    lines=['import numpy as np','import torch',
           'from scripts.extension.v4_models import BAND_WIDTHS,lr_to_ms,ms_to_lr,stft_ms,istft_ms',
           "ENV={'kappa':[.5]}"]
    for mod,name in [('worker','rms'),('export','envelope')]:
        text=parent['scripts/v37/'+mod+'.py'].decode()
        node,=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name]
        start=min(n.lineno for n in [node,*node.decorator_list])
        lines.extend(text.splitlines()[start-1:node.end_lineno])
    return ('\n'.join(lines)+'\n').encode()


def base_layers(spec,idx):
    j=spec['train']['jobs'][idx]
    path=CACHE/'packages'/j['ref'].split('/')[1]/'kernel.py'
    assert digest(path)==j['kernel']
    bundle=unpack_notebook(path.read_text())
    parent=original_files(spec)
    files={}
    for name in ('v4_models','v4_8_phase_utility','v5_core'):
        path='scripts/extension/'+name+'.py'
        files[path]=bundle[path]
        assert files[path]==parent[path]
    files['scripts/v38/static13.py']=static_module(parent)
    origin=R.parents[1]/'clean_retrain/clean_splits.json'
    assert digest(origin)==spec['train']['split_sha256']
    ids=read(origin)
    files['split.json']=encode({k:ids[k] for k in ('train_sources','val_sources')})
    assert sha(files['split.json'])==spec['train']['ids_sha256']
    assert sha(files['scripts/v38/static13.py'])==spec['inputs']['static_layer']
    return files


def training_receipt(key,spec):
    assert key in (*FOLDS,'fit')
    folder=collected(key)
    p=read(folder/'proof.json')
    j=job(key)
    assert p['role']==key and p['index']==j['index'] and p['protocol']==PROOF
    assert p['build']==read(pin_file(key))['build'] and p['gpu']==j['gpu']
    assert p['revision']==read(pin_file(key))['source']['revision']
    if key in FOLDS:
        row=spec['train']['jobs'][j['index']]
        assert p['sources']==84 and p['clips']==588 and p['frames']==588*431
        assert p['checkpoint']==row['checkpoint'] and p['radar']==row['radar']
        assert p['receipt']==row['receipt_sha256'] and p['epoch']==row['epoch']
        assert p['source_hash']==row['held_sha256']
        rec=read(ROOT/row['receipt_path'])
        ids=sorted(s+'_deg'+str(n) for s in rec['fold']['held_out_sources'] for n in range(1,8))
        assert p['ids']==sha(('\n'.join(ids)+'\n').encode())
        assert digest(folder/'gram.bin')==p['payload'] and (folder/'gram.bin').stat().st_size==24*15*15*8
    else:
        assert p['sources']==420 and p['clips']==2940 and 0<=p['max_solver_drift']<1e-5
        assert p['penalty']==spec['train']['penalty'] and p['folds']==read(pin_file(key))['source']['folds']
        assert digest(folder/'residual.json')==p['payload']
        model=read(folder/'residual.json')
        assert set(model)=={'paired','intercept','single'} and all(
            len(v)==24 and all(len(row)==14 for row in v) for v in model.values())
    return p


def paths_for(key,spec):
    files={'spec13.json':(RUN/'protocol.json').read_bytes()}
    def include(*args):
        for k in args:
            files[k]=Path(k).read_bytes()
    if key in FOLDS:
        files.update(base_layers(spec,int(key[-1])))
        include('scripts/v38/method13.py','scripts/v38/learn13.py')
        return files,{}
    if key=='fit':
        for owner in set(OWNERS)-{PRIMARY}:
            denied=read(LOCAL/'crops'/(owner+'-denied.json'))
            assert denied['http'] in (403,404) and not denied['can_read']
        include('scripts/v38/learn13.py')
        folds=[]
        for i,tag in enumerate(FOLDS):
            proof=training_receipt(tag,spec)
            assert read(collected(tag)/'remote.json')['sha256']==audit(tag)['sha']
            files[f'gram{i}.bin']=(collected(tag)/'gram.bin').read_bytes()
            folds.append({k:proof[k] for k in ('payload','source_hash','checkpoint','ids','receipt')})
        return files,dict(folds=folds)
    fit=training_receipt('fit',spec)
    if key in RENDERS:
        files.update(original_files(spec))
        include('scripts/v38/render13.py','scripts/v38/method13.py')
        files['residual.json']=(collected('fit')/'residual.json').read_bytes()
        assert sha(files['residual.json'])==fit['payload']
        return files,dict(model_sha=fit['payload'])
    waves={a:check_wave(a) for a in RENDERS}
    ids=read(R/'c3b/pq.json')['ids']
    assert digest(R/'parity0.json')==spec['data']['inputs']['parity0.json']
    rec=read(R/'parity0.json')['records']
    assert sorted(rec)==ids
    files['utility13.json']=encode([ids,[rec[k][spec['model']['arm']]['u'] for k in ids]])
    include('scripts/v38/worker13.py')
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
        include('scripts/v38/summary13.py')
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
                     model_sha=fit['payload'])
    return files,extra


def build(key):
    rev,spec = protocol(True)
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    assert not folder.exists() and not receipt(key).exists()
    files,custom=paths_for(key,spec)
    for name,data in files.items():
        assert (name.endswith(('.py','.json')) or (key=='fit' and re.fullmatch(r'gram[0-4]\.bin',name))) and not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(data,name,'exec')
    buildinfo=dict(revision=rev,protocol=PROOF,index=j['index'],role=key,
                   files={k:sha(v) for k,v in files.items()},**custom)
    files['lock13.json']=encode(buildinfo)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r13')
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
    save(pin_file(key),dict(job=j,source=buildinfo,build=sha(files['lock13.json']),
        sha=digest(folder/'kernel.py'),meta=digest(folder/'kernel-metadata.json')))
    print('PACKED',key,audit(key)['sha'],flush=True)


def audit(key):
    j=job(key)
    folder=LOCAL/'packages'/j['slug']
    pin=read(pin_file(key))
    assert pin['job']==j and pin['sha']==digest(folder/'kernel.py') and pin['meta']==digest(folder/'kernel-metadata.json')
    packed=unpack((folder/'kernel.py').read_bytes())
    b=packed.pop('lock13.json')
    assert sha(b)==pin['build'] and json.loads(b)==pin['source'] and pin['source']['protocol']==PROOF
    assert {k:sha(v) for k,v in packed.items()}==pin['source']['files']
    if key in FOLDS or key=='fit':
        frozen,_=paths_for(key,read(RUN/'protocol.json'))
        assert frozen==packed
    elif key in RENDERS:
        old=original_files(read(RUN/'protocol.json'))
        assert all(packed[n]==v for n,v in old.items())
        assert set(packed)-set(old)=={'spec13.json','scripts/v38/render13.py','scripts/v38/method13.py','residual.json'}
    elif key.startswith('part'):
        assert pin['source']['manifest']==read(LOCAL/'waves-verified.json')['manifest']
        assert all(not n.endswith('.json') or n in ('spec13.json','utility13.json') for n in packed)
    for name,content in packed.items():
        if name.startswith('scripts/v38/') and name.endswith('.py') and name!='scripts/v38/static13.py':
            archived=subprocess.check_output(['git','show',pin['source']['revision']+':'+name])
            assert archived==content,name
    m=read(folder/'kernel-metadata.json')
    assert m['is_private'] and m['id']==j['ref'] and m['dataset_sources']==j['datasets'] and m['kernel_sources']==j['kernels']
    assert m['enable_gpu']==j['gpu']
    if key in RENDERS:
        assert sha(packed['residual.json'])==pin['source']['model_sha']==digest(collected('fit')/'residual.json')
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
        scope='crops' if key in FOLDS else 'access'
        assert read(LOCAL/scope/(owner+'-readback.json'))['can_read']
        assert not (LOCAL/scope/(owner+'-revoke-intent.json')).exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if key in FOLDS:
            source=read(RUN/'protocol.json')['train']['jobs'][j['index']]
            origin=verify_remote(api,source['ref'],source['kernel'],cpu=False)
            assert origin['gpu'] and not origin['internet'] and state(api,source['ref'])=='COMPLETE'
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
                from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
                assert ref.startswith(owner+'/sc203-')
                if ref.startswith(owner+'/sc203-v38-'):
                    from . import round14 as diagnostic
                    assert owner==PRIMARY and ref==diagnostic.REF
                    assert read(diagnostic.ACK)['job_sha']==diagnostic.audit()['kernel']
                    assert read(diagnostic.ACK)['ref']==ref and not read(diagnostic.ACK)['gpu']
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
        if j['gpu']:
            assert snap['quota']['available_hours']>=.5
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
    if key in FOLDS or key=='fit':
        filename='residual.json' if key=='fit' else 'gram.bin'
        wanted={filename:filename,'proof.json':'proof.json'}
    elif key in RENDERS:
        names=['spectral.json','pq.json','embeddings.npz']
        wanted={'wave13-'+key+'/'+name:name for name in names}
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
    if key in FOLDS or key=='fit':
        training_receipt(key,read(RUN/'protocol.json'))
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
