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
