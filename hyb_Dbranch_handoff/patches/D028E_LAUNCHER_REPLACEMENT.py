# Lightweight launcher preparation; no models loaded in the parent kernel.
print("[LAUNCH PREP START]",flush=True)
import time,ast,re,os,sys,json,zipfile,hashlib,shutil,subprocess,traceback
from pathlib import Path
STAGGER_START=globals().get('STAGGER_START',True)
STAGGER_MAX_MINUTES=globals().get('STAGGER_MAX_MINUTES',15)
REQUIRE_OUTPUT_RESUME=globals().get('REQUIRE_OUTPUT_RESUME',False)
assert MODE=='FULL' and NWORKERS==2 and SHARD_ID==1
assert re.fullmatch('[A-Za-z0-9_-]{1,30}',LOCAL_TAG)
assert CHECKPOINT_MINUTES>=1 and AUTO_RETRY>=0
visible=os.environ.get('CUDA_VISIBLE_DEVICES')
devices=[d.strip() for d in visible.split(',')] if visible else ['0','1']
assert len(devices)>=2 and len(set(devices[:2]))==2
worker_ids=[0,1]
prefix='D028E'
cfg={k:globals()[k] for k in ('BANK_OVERRIDE','DATA_OVERRIDE','CHECKPOINTS_OVERRIDE','RIR_MANIFEST','REQUIRE_REAL_RIR','WRP_CHECKPOINT_OVERRIDE','POLICY_FILE','POLICY_SHA','B20_FILE','B20_SHA')}
worker_file=work/'d028e_2gpu_worker.py'
code_sha=sha_bytes(WORKER_SOURCE.encode())
token=code_sha[:10]+'_'+sha_bytes((POLICY_SHA+B20_SHA).encode())[:10]+'_'+LOCAL_TAG
cfg['run_tag']=token
print('[LAUNCH PREP] writing verified worker',len(WORKER_SOURCE),'chars',flush=True)
worker_file.write_text(WORKER_SOURCE)
assert sha_bytes(worker_file.read_bytes())==code_sha
# Worker source already compiled and dependency probe checked during package QA.
# Python subprocess compiles the identical worker; avoid redundant parent AST/compile allocation.
print('[LAUNCH PREP] worker SHA verified',code_sha,flush=True)
folders={i:work/f'D028E_W{i}_FULL_LOCAL_RESUME_{token}' for i in worker_ids}
checkpoint=work/(prefix+'_CHECKPOINT.zip')
part=work/(prefix+'_FULL_Part.zip')
status_file=work/(prefix+'_STATUS.json')
ALLOWED={'units','score_audio','score_parts','listening'}
def atomic_json(path,obj):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w') as f:json.dump(obj,f,indent=2);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
def hash_file(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def safe_rel(rel):
    q=Path(rel)
    assert not q.is_absolute() and '..' not in q.parts and len(q.parts)>=2
    assert q.parts[0] in {f.name for f in folders.values()}
    if q.parts[1] in ('run_identity.json','final_candidatebank.zip'):assert len(q.parts)==2
    else:assert q.parts[1] in ALLOWED and len(q.parts)>=3 and q.suffix in ('.json','.wav','.flac')
    return q
def matching(meta):
    return (meta.get('schema')=='D028E_SHARD_CHECKPOINT_V1' and meta.get('tag')==token and meta.get('shard')==SHARD_ID and meta.get('workers')==worker_ids and meta.get('code_sha')==code_sha and meta.get('policy_sha')==POLICY_SHA and meta.get('b20_sha')==B20_SHA)
# Insert AFTER the launcher definitions, BEFORE the cell "restore_inputs(); COMPLETE=launch_pair()".
# Or use the updated full notebooks. Only the launcher-side restore function changes.
def restore_inputs():
    import os, json, zipfile, hashlib, shutil
    from pathlib import Path
    base=Path(RESTORE_FROM) if RESTORE_FROM else Path('/kaggle/input')
    if not base.exists():
        raise FileNotFoundError(f'Missing resume input: {base}. Attach saved Notebook Output Files.')
    names={p.name:i for i,p in folders.items()}
    raw=[];paths=[];scanned=0
    if base.is_file():
        paths=[base]
    else:
        print('[OUTPUT RESUME DISCOVERY]',base,flush=True)
        prune={'cache','cases','runtime','ground_truth','models','weights','score_audio','score_parts','units','listening','__pycache__','.git'}
        for rootdir,dirs,files in os.walk(base,followlinks=False):
            p=Path(rootdir);scanned+=1
            if p.name in names:
                if 'run_identity.json' in files:raw.append((names[p.name],p))
                dirs[:]=[];continue
            if 'resume_manifest.json' in files:paths.append(p/'resume_manifest.json')
            paths.extend(p/n for n in files if n.startswith(prefix+'_CHECKPOINT') and n.endswith('.zip'))
            if not RESTORE_FROM:
                if 'RESEARCHBANK_COMPLETE.json' in files or 'restoration64_manifest.json' in files or len(p.relative_to(base).parts)>=9:
                    dirs[:]=[]
                else:dirs[:]=[d for d in dirs if d.lower() not in prune]
    if not RESTORE_FROM and checkpoint.is_file():paths.append(checkpoint)
    print('[OUTPUT RESUME DISCOVERY DONE]',scanned,'directories;',len(raw),'worker folders;',len(set(paths)),'snapshots',flush=True)
    def digest_identity(x):
        return hashlib.sha256(json.dumps(x,sort_keys=True,default=str,separators=(',',':')).encode()).hexdigest()
    def validate_identity(ident,i):
        return (ident.get('experiment')==prefix and ident.get('worker')==i and ident.get('nworkers')==2 and ident.get('mode')=='FULL' and ident.get('code')==code_sha and ident.get('policy_sha')==POLICY_SHA and ident.get('b20_sha')==B20_SHA and ident.get('global_plan')==PINNED_PLAN_SHA and isinstance(ident.get('cases'),list) and len(set(ident['cases']))==len(ident['cases']))
    def safe_source(src,rel):
        q=Path(rel)
        assert not q.is_absolute() and '..' not in q.parts
        p=(src/q).resolve();assert p.is_relative_to(src.resolve()) and p.is_file(),rel
        return p
    def atomic_copy(src,dest,expected=None):
        if expected is not None and dest.is_file() and hash_file(dest)==expected:return False
        dest.parent.mkdir(parents=True,exist_ok=True)
        tmp=dest.with_suffix(dest.suffix+'.restore')
        try:
            with src.open('rb') as f,tmp.open('wb') as o:
                shutil.copyfileobj(f,o,1024*1024);o.flush();os.fsync(o.fileno())
            if expected is not None:assert hash_file(tmp)==expected,src
            os.replace(tmp,dest);return True
        finally:
            if tmp.exists():tmp.unlink()
    def verify_unit(src,p,ident,identity_hash):
        obj=json.loads(p.read_bytes());u=obj['unit'];assert obj['checksum']==digest_identity(u) and u['identity']==identity_hash
        cid=p.stem;assert cid in ident['cases']
        assert len(u['rows'])==len(ident['pool']) and {r['method'] for r in u['rows']}==set(ident['pool'])
        assert all(r['cache_id']==cid for r in u['rows'])
        hashes=u['audio_sha256'];assert isinstance(hashes,dict)
        for rel,h in hashes.items():
            q=Path(rel);assert q.parts[0] in ('score_audio','listening') and q.suffix in ('.wav','.flac')
            assert hash_file(safe_source(src,rel))==h,rel
        return u,hashes
    # First prefer individually validated raw files from the saved version, which can be newer than a rolling ZIP.
    restored=0;recovered_units=0;compatible=0
    # Stop if two sources advertise different identities under the same run tag.
    accepted=[]
    for i,src in raw:
        try:
            ident=json.loads((src/'run_identity.json').read_bytes());assert validate_identity(ident,i)
            accepted.append((i,src,ident,digest_identity(ident)))
        except (OSError,ValueError,KeyError,AssertionError,TypeError) as e:print('[OUTPUT RESUME REJECTED]',src,repr(e),flush=True)
    for i in folders:
        ids={d for j,s,ident,d in accepted if j==i}
        assert len(ids)<=1,f'Conflicting output versions for worker {i}; set RESTORE_FROM to exact saved output folder.'
    for i,src,ident,ih in accepted:
        dest=folders[i]
        try:
            dp=dest/'run_identity.json'
            if dp.is_file():assert digest_identity(json.loads(dp.read_bytes()))==ih,'Working identity differs; do not mix runs.'
            else:restored+=atomic_copy(src/'run_identity.json',dp,hash_file(src/'run_identity.json'))
            compatible+=1
            for p in sorted((src/'units').glob('*.json')):
                try:
                    u,hs=verify_unit(src,p,ident,ih);local=dest/'units'/p.name
                    if local.is_file():
                        try:
                            verify_unit(dest,local,ident,ih)
                            continue
                        except (OSError,ValueError,KeyError,AssertionError,TypeError):pass
                    for rel,h in hs.items():
                        restored+=atomic_copy(safe_source(src,rel),dest/rel,h)
                    restored+=atomic_copy(p,local,hash_file(p));recovered_units+=1
                except (OSError,ValueError,KeyError,AssertionError,TypeError) as e:print('[OUTPUT UNIT SKIPPED]',p.name,repr(e),flush=True)
            # Score-part results will also be revalidated by the original worker against each waveform.
            for p in sorted((src/'score_parts').rglob('*.json')):
                try:
                    rel=p.relative_to(src);safe_rel((Path(dest.name)/rel).as_posix())
                    s=json.loads(p.read_bytes());assert s['identity']==ih
                    wav=dest/'score_audio'/(p.stem+'.wav')
                    assert wav.is_file() and hash_file(wav)==s['audio_sha256']
                    lp=dest/rel
                    if not lp.is_file():restored+=atomic_copy(p,lp,hash_file(p))
                except (OSError,ValueError,KeyError,AssertionError,TypeError):pass
            f=src/'final_candidatebank.zip'
            if f.is_file() and verify_final(i) is None:
                restored+=atomic_copy(f,dest/f.name,hash_file(f))
                if verify_final(i) is None:print('[OUTPUT FINAL INVALID] using units instead',i,flush=True)
            print('[OUTPUT RAW RESTORED]',prefix,'worker',i,'source',src,'verified units copied',recovered_units,flush=True)
        except (OSError,ValueError,AssertionError,KeyError,TypeError) as e:print('[OUTPUT RESUME REJECTED]',src,repr(e),flush=True)
    # Fall back to existing verified ZIP or extracted manifest, filling missing files only.
    candidates=[]
    for p in sorted(set(paths)):
        try:
            if p.name=='resume_manifest.json':meta=json.loads(p.read_bytes())
            else:
                with zipfile.ZipFile(p) as z:meta=json.loads(z.read('resume_manifest.json'))
            if matching(meta):
                assert isinstance(meta['files'],dict) and meta['files']
                for rel in meta['files']:safe_rel(rel)
                candidates.append((len(meta['files']),str(p),p,meta));compatible+=1
            else:print('[IGNORED UNMATCHED CHECKPOINT]',p,flush=True)
        except (OSError,ValueError,KeyError,AssertionError,zipfile.BadZipFile) as e:print('[IGNORED INVALID CHECKPOINT]',p,repr(e),flush=True)
    for _,_,p,meta in sorted(candidates,reverse=True):
        try:
            def consume(read):
                nonlocal restored
                # Reject the entire snapshot if a worker's run identity conflicts with working files.
                for name in names:
                    rel=name+'/run_identity.json'
                    if rel not in meta['files']:continue
                    data=read(rel);assert sha_bytes(data)==meta['files'][rel]
                    ident=json.loads(data);assert validate_identity(ident,names[name])
                    dp=work/rel
                    if dp.is_file():assert digest_identity(json.loads(dp.read_bytes()))==digest_identity(ident)
                for rel,expected in meta['files'].items():
                    q=safe_rel(rel);dest=work/q
                    if dest.is_file():continue
                    data=read(rel);assert sha_bytes(data)==expected,rel
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    tmp=dest.with_suffix(dest.suffix+'.restore')
                    with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
                    os.replace(tmp,dest);restored+=1
            if p.name=='resume_manifest.json':consume(lambda rel:safe_source(p.parent,rel).read_bytes())
            else:
                with zipfile.ZipFile(p) as z:consume(z.read)
            print('[RESUME VERIFIED]',p,restored,'files restored',flush=True)
        except (OSError,ValueError,KeyError,AssertionError,zipfile.BadZipFile) as e:print('[CHECKPOINT PARTIALLY UNUSABLE]',p,repr(e),flush=True)
    if RESTORE_FROM and not compatible:raise RuntimeError('No compatible saved output at RESTORE_FROM. Check exact notebook, version and LOCAL_TAG.')
    # This resume-specific notebook must not silently start from zero.
    if globals().get('REQUIRE_OUTPUT_RESUME',True):
        have_progress=False
        for i,dest in folders.items():
            if verify_final(i) is not None:have_progress=True;break
            try:
                ident=json.loads((dest/'run_identity.json').read_bytes());assert validate_identity(ident,i)
                ih=digest_identity(ident)
                for p in (dest/'units').glob('*.json'):
                    try:verify_unit(dest,p,ident,ih);have_progress=True;break
                    except (OSError,ValueError,KeyError,AssertionError,TypeError):pass
            except (OSError,ValueError,KeyError,AssertionError,TypeError):pass
            if have_progress:break
        if not have_progress:
            raise RuntimeError('No verified saved progress found. Attach the correct Notebook Output Files and set RESTORE_FROM to its mounted directory. For an intentional fresh run only, set REQUIRE_OUTPUT_RESUME=False.')
    print('[RESUME] files copied:',restored,'raw verified units copied:',recovered_units,flush=True)
    print('[RESUME] Original GPU workers independently validate every unit, audio hash and full runtime/model identity.',flush=True)

def checkpoint_files():
    result=[]
    for p in folders.values():
        if not (p/'run_identity.json').is_file():continue
        result.append(p/'run_identity.json')
        for key in ALLOWED:
            result.extend(q for q in (p/key).rglob('*') if q.is_file() and q.suffix in ('.json','.wav','.flac'))
        if (p/'final_candidatebank.zip').is_file():result.append(p/'final_candidatebank.zip')
    return sorted(set(result))
last_signature=None
def export_resume(force=False):
    # Atomic rolling ZIP. Only local disk; no HF API, dataset commit, or network copy.
    global last_signature
    files=checkpoint_files()
    if not files:return None
    sig=tuple((str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in files)
    if not force and sig==last_signature and checkpoint.is_file():return checkpoint
    tmp=checkpoint.with_suffix('.part');hashes={}
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
            for p in files:
                rel=p.relative_to(work).as_posix();safe_rel(rel)
                h=hashlib.sha256()
                # Every worker artifact is replaced atomically, so an open descriptor sees one whole file.
                with p.open('rb') as f,z.open(rel,'w',force_zip64=True) as dst:
                    for b in iter(lambda:f.read(1024*1024),b''):h.update(b);dst.write(b)
                hashes[rel]=h.hexdigest()
            meta=dict(schema='D028E_SHARD_CHECKPOINT_V1',tag=token,shard=SHARD_ID,workers=worker_ids,code_sha=code_sha,policy_sha=POLICY_SHA,b20_sha=B20_SHA,files=hashes,created_unix=time.time())
            z.writestr('resume_manifest.json',json.dumps(meta,sort_keys=True))
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None and json.loads(z.read('resume_manifest.json'))==meta
        with tmp.open('rb') as f:os.fsync(f.fileno())
        os.replace(tmp,checkpoint);last_signature=sig
        print('[CHECKPOINT LOCAL VERIFIED]',checkpoint.name,len(hashes),'files',round(checkpoint.stat().st_size/2**20,1),'MiB',flush=True)
        return checkpoint
    finally:
        if tmp.exists():tmp.unlink()
def try_snapshot(force=False):
    try:return export_resume(force)
    except Exception as e:print('[CHECKPOINT WARNING] previous ZIP preserved:',repr(e),flush=True);return None
def verify_final(i):
    p=folders[i]/'final_candidatebank.zip'
    if not p.is_file():return None
    try:
        with zipfile.ZipFile(p) as z:
            d=json.loads(z.read('WORKER_COMPLETE.json'));ident=json.loads(z.read('run_identity.json'))
            assert ident['worker']==d['worker']==i and ident['nworkers']==2 and ident['mode']=='FULL'
            gp=json.loads(z.read('global_plan.json'))
            assert sha_bytes(json.dumps(gp,sort_keys=True,separators=(',',':'),allow_nan=False).encode())==ident['global_plan']==d['global_plan']==PINNED_PLAN_SHA
            assert ident['cases']==[r['cache_id'] for r in gp if r['worker']==i]
            assert json.loads(z.read('case_plan.json'))==[r for r in gp if r['worker']==i]
            assert ident['code']==code_sha and ident['experiment']=='D028E' and ident['policy_sha']==POLICY_SHA and ident['b20_sha']==B20_SHA
            assert d['identity']==sha_bytes(json.dumps(ident,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
            assert d['cases']==len(ident['cases'])== [24, 24][i]
            assert ident['pool']==['COPY', 'GT', 'E0_GENERIC', 'D028_EQ_M2', 'D028_EQ_M2_HALF', 'EQ_M2_FULLTRACK', 'EQ_M2_HALF_FULLTRACK', 'EQ_M2_OLA_GLOBAL_M2', 'EQ_M2_HALF_OLA_GLOBAL_M2'] and d['metrics']==9*d['cases']
            assert set(d['hashes'])>= {'candidate_metrics.csv','input_features.csv','case_plan.json','global_plan.json','split.json','run_identity.json','metric_protocol.json','coverage_audit.json','PQ.csv','CLAP_embeddings.npz','FAD_CLAP.csv','model_assets_audit.json','case_mapping_audit.json','routes.csv','listening_manifest.json','air_audit.json'}
            assert all(sha_bytes(z.read(n))==h for n,h in d['hashes'].items())
            for n in d['hashes']:assert not Path(n).is_absolute() and '..' not in Path(n).parts
        return p
    except Exception as e:print('[INVALID FINAL — worker will resume units]',i,repr(e),flush=True);return None
def publish_state(state,errors=None):
    obj=dict(schema='D028E_SHARD_STATUS_V1',status=state,shard=SHARD_ID,workers=worker_ids,token=token,code_sha=code_sha,policy_sha=POLICY_SHA,b20_sha=B20_SHA,checkpoint=str(checkpoint) if checkpoint.exists() else None,errors=errors or {},units={str(i):len(list((folders[i]/'units').glob('*.json'))) for i in worker_ids})
    atomic_json(status_file,obj);print('[STATUS]',obj,flush=True)
def pack_part():
    items={i:verify_final(i) for i in worker_ids}
    assert all(items.values())
    tmp=part.with_suffix('.part')
    manifest=dict(schema='D028E_SHARD_PART_V1',shard=SHARD_ID,workers=worker_ids,code_sha=code_sha,policy_sha=POLICY_SHA,b20_sha=B20_SHA,files={f'worker_{i:02d}.zip':hash_file(p) for i,p in items.items()})
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for i,p in items.items():z.write(p,f'worker_{i:02d}.zip')
        z.writestr('SHARD_MANIFEST.json',json.dumps(manifest,sort_keys=True))
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None and all(sha_bytes(z.read(n))==h for n,h in manifest['files'].items())
    os.replace(tmp,part)
    print('[SHARD COMPLETE VERIFIED]',part,flush=True)
    return part
def launch_diag(stage,**extra):
    # cgroup host memory counters, where exposed. Persist a small footprint log, no network.
    d=dict(stage=stage,monotonic=round(time.monotonic(),2),unix=time.time(),**extra)
    for name in ('memory.current','memory.max','memory.events','memory.peak'):
        p=Path('/sys/fs/cgroup')/name
        try:d[name]=p.read_text().strip()
        except OSError:pass
    try:
        mem=Path('/proc/meminfo').read_text().splitlines()
        d['mem_available']=next(x for x in mem if x.startswith('MemAvailable:'))
    except (OSError,StopIteration):pass
    try:
        d['disk_free_gib']=round(shutil.disk_usage(work).free/2**30,2)
        with (work/(prefix+'_LAUNCH_DIAG.jsonl')).open('a') as f:
            f.write(json.dumps(d)+'\n');f.flush();os.fsync(f.fileno())
    except OSError as e:print('[DIAG WRITE WARNING]',repr(e),flush=True)
    print('[LAUNCH DIAG]',d,flush=True)
def launch_pair():
    jobs={};attempts={i:0 for i in worker_ids};errors={};finished=set()
    def start(i):
        index=worker_ids.index(i);attempts[i]+=1
        env=os.environ.copy();env.update(CUDA_VISIBLE_DEVICES=devices[index],A19_WORKER=str(i),A19_NWORKERS='2',A19_CONFIG=json.dumps(cfg),A19_CODE_SHA=code_sha,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',NUMBA_NUM_THREADS='2',PYTHONUNBUFFERED='1')
        log=work/f'{prefix}_W{i:02d}_attempt{attempts[i]}.log'
        f=log.open('wb')
        try:p=subprocess.Popen([sys.executable,'-u',str(worker_file)],env=env,stdout=f,stderr=subprocess.STDOUT)
        except BaseException:f.close();raise
        jobs[i]=(p,f,log);print('[START]',i,'GPU',devices[index],'pid',p.pid,'attempt',attempts[i],flush=True)
    publish_state('RUNNING')
    next_snapshot=time.monotonic()+min(120,CHECKPOINT_MINUTES*60)
    try:
        pending=[]
        for i in worker_ids:
            if verify_final(i) is not None:finished.add(i);print('[REUSE COMPLETE WORKER]',i,flush=True)
            else:pending.append(i)
        launch_diag('before_process_start',pending=pending)
        if pending:
            first=pending.pop(0);start(first);launch_diag('first_worker_started',worker=first)
            if pending and STAGGER_START:
                deadline=time.monotonic()+STAGGER_MAX_MINUTES*60
                print('[STAGGER] waiting for first worker model/preflight to finish before loading second GPU',flush=True)
                p,f,log=jobs[first]
                last=0
                while p.poll() is None and time.monotonic()<deadline:
                    with log.open('rb') as reader:
                        reader.seek(max(0,log.stat().st_size-131072));tail=reader.read()
                    if b'[MATCHED WAVEFORM PREFLIGHT PASS]' in tail or b'[CASE]' in tail:break
                    if time.monotonic()-last>=20:
                        launch_diag('first_worker_warmup',worker=first,tail=tail.decode(errors='replace').splitlines()[-2:]);last=time.monotonic()
                    time.sleep(5)
                print('[STAGGER EXIT] first returncode',p.poll(),flush=True)
            for i in pending:start(i);launch_diag('second_worker_started',worker=i)
        while jobs:
            launch_diag('monitor',workers=list(jobs))
            for i,(p,f,log) in list(jobs.items()):
                with log.open('rb') as stream:
                    stream.seek(max(0,log.stat().st_size-3000))
                    tail=stream.read().decode(errors='replace').splitlines()
                rc=p.poll();print('[GPU]',i,rc,' | '.join(tail[-2:])[-520:],flush=True)
                if rc is None:continue
                f.close();del jobs[i]
                if rc==0 and verify_final(i) is not None:
                    finished.add(i);errors.pop(str(i),None);continue
                errors[str(i)]=dict(returncode=rc,log=log.name,attempt=attempts[i],tail=tail[-20:])
                print('[WORKER FAILURE]',i,'\n'+'\n'.join(tail[-20:]),flush=True)
                try_snapshot()
                if attempts[i]<=AUTO_RETRY:
                    print('[AUTO RETRY FROM VERIFIED LOCAL UNITS]',i,flush=True);start(i)
            if time.monotonic()>=next_snapshot:
                try_snapshot();publish_state('RUNNING',errors);next_snapshot=time.monotonic()+CHECKPOINT_MINUTES*60
            if jobs:time.sleep(20)
    except (Exception,KeyboardInterrupt) as e:
        errors['launcher']=repr(e);traceback.print_exc()
    finally:
        for i,(p,f,log) in list(jobs.items()):
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=20)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            f.close()
        try_snapshot(force=True)
    if all(verify_final(i) is not None for i in worker_ids):
        try:pack_part();publish_state('COMPLETE');return True
        except Exception as e:errors['pack']=repr(e);traceback.print_exc()
    # A soft worker failure is explicitly INCOMPLETE. End normally to allow Kaggle to retain outputs.
    # No aggregate result or fake success is produced.
    if part.exists():part.rename(part.with_suffix('.stale'))
    publish_state('INCOMPLETE',errors)
    print('Incomplete shard: preserve CHECKPOINT.zip and logs. Attach it and Save Version again.',flush=True)
    return False
launch_diag('launcher_definitions_ready')
print('[READY]',prefix,'global workers',worker_ids,token,'periodic local checkpoint (minutes):',CHECKPOINT_MINUTES,flush=True)
