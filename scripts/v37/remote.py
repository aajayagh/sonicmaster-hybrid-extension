"""SC203 workstation. Inventory and submit a single private job after a live lease."""
from pathlib import Path
import sys, os, re, json, hashlib, shutil, subprocess, contextlib, io, fcntl
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE = Path.home() / 'Documents/ChatGPT/sc203-hybrid-v36'
CACHE = BASE / '.git/v37'
PRIMARY='maitvng'
FOLD_READERS={'doanemily':(2,3),'hoangan269':(4,)}
CONFIRM_READER='nthkhanh'
OWNER=os.getenv('V37_ACCOUNT',PRIMARY)
if OWNER not in [PRIMARY,*FOLD_READERS,CONFIRM_READER]:raise ValueError('account outside the V37 lease plan')
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(BASE.parent / 'sc203/.worktrees/research-v5-panel/scripts/v24'))
from kaggle_access import authenticate,quota,output_pages

def check():
    if (BASE/'STOP').is_file() or shutil.disk_usage(BASE).free < 50_000_000_000:
        raise RuntimeError('STOP or disk')
    if Path.cwd()!=ROOT or subprocess.check_output(['git','branch','--show-current'], text=True).strip()!='codex/v5-plan':
        raise RuntimeError('worktree')

def now():
    return datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(timespec='seconds')

def state(api,ref):
    return str(api.kernels_status(ref).status).rsplit('.',1)[-1].upper()

def listing(api):
    rows={}
    for page in range(1,1001):
        ks=api.kernels_list(mine=True,page=page,page_size=100,sort_by='dateRun')
        before=len(rows)
        for k in ks:
            if k.ref:
                rows[k.ref]=[k.id,k.current_version_number,str(k.last_run_time)]
            elif str(k.last_run_time)!='2010-04-01 00:00:00':
                raise ValueError('unidentified session')
        if len(ks)<100: return rows
        if len(rows)==before: raise ValueError('pagination')
    raise ValueError('incomplete inventory')

def inventory(api):
    check()
    found=listing(api)
    prev=CACHE/('inventory.json' if OWNER==PRIMARY else 'inventory-'+OWNER+'.json')
    legacy=CACHE.parent/f'v36-terminal-{OWNER}.json'
    if prev.exists():
        old=json.loads(prev.read_text())
    elif legacy.exists():
        old={k:[v['version'],v['status']] for k,v in json.loads(legacy.read_text()).items()}
    else:
        old={}  # A newly assigned account needs fresh status for every listed notebook.
    final={'COMPLETE','ERROR','CANCELLED','CANCELED','CANCEL_ACKNOWLEDGED'}
    def fetch(ref):
        previous=old.get(ref,[])
        if previous and previous[0]==found[ref] and previous[1] in final and found[ref][2][:10] < str(datetime.now(timezone.utc).date()):
            return previous
        try:
            return [found[ref],state(api,ref)]
        except Exception as exc:
            return [found[ref],'UNKNOWN_'+type(exc).__name__]
    with ThreadPoolExecutor(max_workers=2) as pool:
        inv=dict(zip(found,pool.map(fetch,found),strict=True))
    check()
    tmp=prev.with_suffix('.tmp')
    tmp.write_text(json.dumps(inv))
    tmp.replace(prev)
    active={ref:val[1] for ref,val in inv.items() if val[1] not in final}
    print(now(),len(inv),'active',len(active),{k:v for k,v in active.items() if k.startswith(OWNER+'/sc203-')},quota(api),flush=True)
    return inv,active

def search(api,inv):
    def outputs(ref):
        status=inv[ref][1]
        files=[f.file_name for p in output_pages(api,ref) for f in p.files] if status=='COMPLETE' else []
        small=[f for f in files if re.search(r'(summary|spectral|pq|radar|protocol|parity|interaction_ci|receipt|results?|stats|decisions?|aggregate|scorers|metrics|comparisons?)[^/]*\.json$|\.csv$|cases.zip|contract.json|embeddings.npz|\.md$',f)]
        print(ref,status,len(files),small[:20],flush=True)
        return files
    refs=[k for k in inv if re.search(r'/sc203-(v5-(c3|b6)|v37|v36-scorer-assets)',k)]
    with ThreadPoolExecutor(max_workers=3) as pool: 
        catalog=dict(zip(refs,pool.map(outputs,refs),strict=True))
    (CACHE/'catalog.json').write_text(json.dumps(catalog,indent=1))

if __name__=='__main__':
    check()
    api=authenticate(OWNER)
    if sys.argv[1]=='inventory':inventory(api)
    elif sys.argv[1]=='status':
        assert OWNER==PRIMARY
        import runpy
        from scripts.extension import v5_c3_release
        v5_c3_release.authenticated_client=lambda:api
        sys.argv=['v5_c3d_status']
        runpy.run_module('scripts.extension.v5_c3d_status',run_name='__main__')
    elif sys.argv[1]=='search':
        assert OWNER==PRIMARY
        search(api,inventory(api)[0])
    elif sys.argv[1]=='submit':
        slug=sys.argv[2]
        assert re.fullmatch(r'sc203-v37-[a-z0-9-]+',slug)
        folder=CACHE/'packages'/slug
        meta=json.loads((folder/'kernel-metadata.json').read_text())
        ref=OWNER+'/'+slug
        from .pool_contract import ALL_JOBS,DATASET,check_assignment,prevent_duplicate
        external=OWNER==CONFIRM_READER
        if external:
            from .confirm_dispatch import prepare
            folder,meta=prepare(slug,OWNER,folder,meta)
        elif slug in ALL_JOBS:
            check_assignment(slug,meta,OWNER,CACHE)
        elif OWNER!=PRIMARY:
            synthetic={'sc203-v37-transferqa-r1':'e925a093efafaa2fdb2152a75ffa5ac3722ddbeed6fcbb94dfe79ed3639ed353',
                       'sc203-v37-confirmqa-r1':'8b4f3b1c31a77587eef83d07ef8eabd485455819b04c1223857708f3ad0d1557'}
            if slug.startswith('sc203-v37-seed2'):
                from .seed_contract import pooled_training
                meta=pooled_training(slug,OWNER,CACHE,meta,ROOT/'artifacts/10_extension/v5/post_c3b/r05')
            elif OWNER=='hoangan269' and slug in synthetic:
                # These synthetic CPU tests have no mounts or access to private data.
                assert hashlib.sha256((folder/'kernel.py').read_bytes()).hexdigest()==synthetic[slug]
                assert not any(meta.get(k) for k in ('dataset_sources','kernel_sources','model_sources',
                                                     'competition_sources','enable_gpu','enable_internet'))
            else:
                assert slug in {f'sc203-v37-fold{i}-r1' for i in FOLD_READERS[OWNER]}
                assert meta['dataset_sources']==['maitvng/sc203-v5-c3-clean-5s'] and not meta['enable_internet']
                assert not meta['kernel_sources'] and meta['enable_gpu'] is True
                assert (CACHE/('grant-'+OWNER+'.json')).exists()
            folder=CACHE/'packages'/OWNER/slug
            folder.mkdir(parents=True,exist_ok=True)
            meta['id']=ref
            (folder/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
            shutil.copyfile(CACHE/'packages'/slug/'kernel.py',folder/'kernel.py')
        assert meta['id']==ref and meta['is_private'] is True and meta['code_file']=='kernel.py'
        assert not meta['enable_tpu'] and not meta['competition_sources']
        if not external:
            assert all(re.fullmatch(OWNER+r'/sc203-[a-z0-9-]+',n) for n in meta['kernel_sources'])
        assert all(re.fullmatch(OWNER+r'/sc203-[a-z0-9-]+',n) or n in ('aajayagh/sc203-frozen-assets-20261104','maitvng/sc203-v5-c3-clean-5s',DATASET) for n in meta['dataset_sources'])
        gpu=meta['enable_gpu']
        assert type(gpu) is bool
        with (CACHE/'control.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            docs=ROOT/'docs/v37'
            for name in ['WAKE_READS','STATE','NEXT_ACTIONS','DECISIONS','BLOCKED_FOR_BAO','LEASE','RECONCILE','CONFIG_CANDIDATE','REPORT_V37','HANDOFF_FOR_THAO_ANH_V37']:
                (docs/(name+'.md')).read_text()
            inv,active=inventory(api)
            prevent_duplicate(slug,CACHE)
            if slug.startswith('sc203-v37-medley-'):
                from .independent_access import MEDLEY_JOB
                assert slug==MEDLEY_JOB and OWNER==CONFIRM_READER and gpu and not meta['enable_internet']
                assert not list((CACHE/'receipts').glob('sc203-v37-medley-*'))
            if slug.startswith('sc203-v37-seed'):
                from .seed_contract import allow_replication
                allow_replication(ROOT/'artifacts/10_extension/v5/post_c3b/r05',CACHE,slug)
            if slug.startswith('sc203-v37-independent-'):
                from .confirm_contract import check_stage
                phase=slug.removeprefix('sc203-v37-independent-').rsplit('-r',1)[0]
                check_stage(ROOT/'artifacts/10_extension/v5/post_c3b/r05',CACHE,phase,slug)
                assert gpu==(phase=='render') and not meta['enable_internet']
                if OWNER==PRIMARY:
                    scope=CACHE/'external-access'
                    assert not (scope/'reader.json').exists() or (scope/'closed.json').is_file()
                    for p in (CACHE/'receipts').glob('sc203-v37-independent-*'):
                        assert json.loads(p.read_bytes())['ref'].startswith(PRIMARY+'/')
                else:
                    assert OWNER==CONFIRM_READER
            rec=CACHE/'receipts'/slug
            rec.parent.mkdir(exist_ok=True)
            if rec.exists() or ref in inv:raise RuntimeError('Existing job, check receipts first')
            count={True:0,False:0}
            for other,s in active.items():
                r=rec.parent/other.split('/')[-1]
                if s not in {'RUNNING','QUEUED','SUBMITTED','STARTING','PENDING'} or not r.is_file():
                    raise RuntimeError('Unresolved active session')
                count[json.loads(r.read_text())['gpu']]+=1
            for path in rec.parent.iterdir():
                if not json.loads(path.read_text())['ref'].startswith(OWNER+'/'):continue
                if OWNER+'/'+path.name not in inv:
                    raise RuntimeError('Prior intent absent from listing, reconcile before submit')
            q=quota(api)
            if count[gpu]>=(2 if gpu else 5) or (gpu and q['available_hours']<=0):
                raise RuntimeError('No capacity')
            sha=hashlib.sha256((folder/'kernel.py').read_bytes()).hexdigest()
            intent=dict(ref=ref,gpu=gpu,ts=now(),job_sha=sha,active=active,quota=q,stage='intent')
            check()
            with (docs/'LEASE.md').open('a') as f:
                f.write(f"\n- {intent['ts']} {ref} · {'GPU' if gpu else 'CPU'} · API còn {q['available_hours']:.5f} giờ GPU, dùng {q['used_hours']:.5f}, giữ {q['reserved_hours']:.5f}. {len(active)} phiên ({count[True]} GPU, {count[False]} CPU). SHA-256 {sha}.\n")
            rec.write_text(json.dumps(intent))
            check()
            try:
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    result=api.kernels_push(str(folder))
            except Exception as e:
                raise SystemExit('Submit '+type(e).__name__+' HTTP '+str(getattr(getattr(e,'response',None),'status_code',None))) from None
            if getattr(result,'error',''):raise RuntimeError('Kaggle rejected package')
            rec.write_text(json.dumps(dict(intent,stage='submitted')))
            print('SUBMITTED',ref,flush=True)
