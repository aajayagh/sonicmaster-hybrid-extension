"""Kaggle runner: atomic local checkpoint, optional attached resume, stages and progress."""
import sys,os,subprocess,time,shutil,zipfile,hashlib,json,signal,fcntl
from pathlib import Path
from common import sha,readj,digest,js,valid,mark,checkpoint_read,atomic
ROOT=Path('/kaggle/input');WORK=Path('/kaggle/working');HERE=Path(__file__).resolve().parent
def locate(name,override=None):
    if override:
        p=Path(override)
        if p.is_dir():p=p/name
        assert p.is_file(),f'Missing override {p}'
        return p
    paths=[]
    for base,dirs,files in os.walk(ROOT,followlinks=False):
        d=Path(base);depth=len(d.relative_to(ROOT).parts)
        if name in files:paths.append(d/name)
        if depth>=6 or ({'RESEARCHBANK_COMPLETE.json','restoration64_manifest.json'}&set(files)):
            dirs[:]=[]
        else:
            dirs[:]=[v for v in dirs if v not in {'cache','ground_truth','models','weights','listening','fit','eval','__pycache__'}]
    assert paths,f'Attach dataset containing {name}'
    by={sha(v):v for v in sorted(paths)}
    assert len(by)==1,f'Ambiguous {name}: {paths}'
    return next(iter(by.values()))
def preflight(bank,variant):
    import importlib.util
    deps={'numpy':'numpy','scipy':'scipy','pandas':'pandas','soundfile':'soundfile','torch':'torch','torchaudio':'torchaudio','librosa':'librosa','pyloudnorm':'pyloudnorm','skimage':'scikit-image'}
    if variant=='PREP':
        deps.update({"diffusers":"diffusers==0.42.0","transformers":"transformers==5.20.2","accelerate":"accelerate","huggingface_hub":"huggingface_hub","safetensors":"safetensors","yaml":"pyyaml","datasets":"datasets","sentencepiece":"sentencepiece","google.protobuf":"protobuf","threadpoolctl":"threadpoolctl","sklearn":"scikit-learn","joblib":"joblib","tqdm":"tqdm"})
    def probe(mod):
        p=subprocess.run([sys.executable,'-c',f'import {mod}; print(getattr({mod},"__version__","ok"))'],capture_output=True,text=True,timeout=120)
        return p
    for mod,pkg in deps.items():
        p=probe(mod)
        pinned=pkg.split("==",1)[1] if "==" in pkg else None
        if p.returncode or (pinned and p.stdout.strip().splitlines()[-1:]!=[pinned]):
            if mod in ('torch','torchaudio','numpy','scipy','pandas'):
                raise RuntimeError(f'Core dependency {mod} failed; avoid reinstalling CUDA/NumPy stack: {p.stderr[-3000:]}')
            wheels=bank/'runtime/wheels'
            cmds=[]
            if wheels.is_dir():cmds.append([sys.executable,'-m','pip','install','--no-index','--find-links',str(wheels),'--no-deps',pkg])
            cmds.append([sys.executable,'-m','pip','install','--no-deps',pkg])
            for cmd in cmds:
                subprocess.run(cmd,timeout=180,check=False)
                p=probe(mod)
                if p.returncode==0 and (not pinned or p.stdout.strip().splitlines()[-1:]==[pinned]):break
        assert p.returncode==0 and (not pinned or p.stdout.strip().splitlines()[-1:]==[pinned]),f'Dependency {mod} failed: {p.stderr[-3000:]}'
        print('[IMPORT OK]',mod,p.stdout.strip()[-150:],flush=True)
    p=subprocess.run([sys.executable,'-c','import torch; assert torch.cuda.is_available() and torch.cuda.device_count()==2; print(torch.cuda.get_device_name(0), torch.cuda.get_device_name(1))'],capture_output=True,text=True,timeout=90)
    assert p.returncode==0,'Select GPU T4 x2: '+p.stderr[-3000:]
    print('[GPU PREFLIGHT]',p.stdout.strip(),flush=True)
from plan32 import build,STEPS,WARM_SHA
def status(cfg,stage,error=None):
    out=Path(cfg['out'])
    n=lambda d:len(list((out/d).glob('*.done.json')))
    tr=readj(out/'train_status.json')['step'] if (out/'train_status.json').exists() else 0
    j=dict(schema='D032_V1',token=cfg['token'],variant=cfg['variant'],stage=stage,fit=f'{n("fit")}/1260',
           teacher=f'{n("teacher")}/300' if cfg['variant']=='PREP' else 'not required',train=f'{tr}/{cfg["steps"]}',eval=f'{n("eval")}/712',disk_free_GiB=round(shutil.disk_usage(WORK).free/2**30,2),error=error)
    js(out/'STATUS.json',j);print('[STATUS]',j,flush=True)
def archive(path,folder,files,manifest):
    path=Path(path);tmp=path.with_name(path.name+'.part')
    # File names/hashes frozen before archive. Use local disk only, never HF.
    dig={}
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for f in files:
            if not f.is_file():continue
            rel=f.relative_to(folder).as_posix();h=sha(f);z.write(f,rel);dig[rel]=h
        z.writestr(manifest['filename'],json.dumps({**manifest['data'],'files':dig}))
    # Verify contents against the digest, not just existence.
    with zipfile.ZipFile(tmp) as z:
        assert len(z.namelist())==len(dig)+1
        for rel,h in dig.items():
            with z.open(rel) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,('Snapshot race/corruption',rel)
    os.replace(tmp,path);print('[CHECKPOINT LOCAL VERIFIED]',path.name,len(dig),'files',round(path.stat().st_size/2**20,2),'MiB',flush=True)
def completed(out,folder,token):
    files=[]
    for markp in sorted((out/folder).glob('*.done.json')):
        p=markp.with_name(markp.name[:-10])
        try:
            j=readj(markp)
            if j['token']==token and valid(p,token):files += [p,markp]
        except (OSError,ValueError,KeyError):continue
    return files
def snapshot(cfg,teacher=False):
    out=Path(cfg['out']);tok=cfg['token'];var=cfg['variant']
    if teacher:
        files=completed(out,'teacher',tok)
        if not files:return
        path=WORK/f'D032_{var}_TEACHER_CACHE.zip';name='TEACHER_RESUME.json'
    else:
        # TRAIN.bin changes atomically every 100 steps. Copy to a small stable stage for snapshots.
        files=[out/n for n in ('TRAIN.bin','train_status.json','gradient_diagnostics.jsonl','schedule_audit.json','teacher_summary.json','STATUS.json') if (out/n).exists()]
        if (out/'TRAIN.bin').exists():
            etok=tok+':'+sha(out/'TRAIN.bin')
            files+=completed(out,'eval',etok)+completed(out,'listening',etok)
        path=WORK/f'D032_{var}_CHECKPOINT.zip';name='RESUME.json'
    # Running trainer may replace model while archiving. If race detected defer to next snapshot.
    try:archive(path,out,files,dict(filename=name,data=dict(token=tok,variant=var,schema='D032_V1')))
    except (AssertionError,OSError) as e:
        print('[SNAPSHOT DEFERRED]',repr(e),flush=True);path.with_name(path.name+'.part').unlink(missing_ok=True)
def restore(cfg,override,teacher=False):
    out=Path(cfg['out']);tok=cfg['token'];var=cfg['variant']
    name='TEACHER_RESUME.json' if teacher else 'RESUME.json'
    basename=f'D032_{var}_'+('TEACHER_CACHE.zip' if teacher else 'CHECKPOINT.zip')
    paths=[Path(override)] if override else []
    if not override:
        for base,dirs,files in os.walk(ROOT,followlinks=False):
            d=Path(base)
            if name in files:paths.append(d)
            if basename in files:paths.append(d/basename)
            if len(d.relative_to(ROOT).parts)>=5 or {'RESEARCHBANK_COMPLETE.json','restoration64_manifest.json'}&set(files):dirs[:]=[]
            else:dirs[:]=[n for n in dirs if n not in ('cache','ground_truth','models','weights','fit','eval','teacher','listening')]
    matches=[]
    for p in paths:
        try:
            if p.is_dir():j=readj(p/name)
            else:
                with zipfile.ZipFile(p) as z:j=json.loads(z.read(name))
            if j.get('token')==tok and j.get('variant')==var and j.get('schema')=='D032_V1':matches.append((p,j))
            elif override:raise RuntimeError('Resume identity mismatch')
        except Exception:
            if override:raise
    if not matches:
        print('[RESUME] No matching attached',name,'— reuse verified working output',flush=True);return
    # Multiple identical manifests accepted; conflicting snapshots must be chosen explicitly.
    assert len({digest(j) for p,j in matches})==1,'Multiple different snapshots; set override'
    source,j=matches[0]
    if not teacher and (out/'TRAIN.bin').exists():
        print('[RESUME] Local TRAIN.bin takes priority',flush=True);return
    z=None if source.is_dir() else zipfile.ZipFile(source)
    try:
        for rel,h in j['files'].items():
            p=Path(rel);assert not p.is_absolute() and '..' not in p.parts
            if teacher:assert len(p.parts)==2 and p.parts[0]=='teacher'
            else:assert (len(p.parts)==1 and p.name in ('TRAIN.bin','train_status.json','gradient_diagnostics.jsonl','schedule_audit.json','teacher_summary.json','STATUS.json')) or (len(p.parts)==2 and p.parts[0] in ('eval','listening'))
            dest=out/p
            if dest.is_file():
                # Keep newer verified local case; reject inconsistent attached file.
                if sha(dest)==h:continue
                if dest.name=='STATUS.json':continue
                raise RuntimeError('Conflicting local resume file: '+rel)
            b=(source/p).read_bytes() if z is None else z.read(rel);assert hashlib.sha256(b).hexdigest()==h,('Corrupt resume file',rel)
            atomic(dest,b)
    finally:
        if z:z.close()
    print('[RESUME VERIFIED]',source,flush=True)

def tail(log,size=5000):
    with log.open('rb') as f:
        f.seek(max(0,log.stat().st_size-size));return f.read().decode(errors='replace')
def paired(cfg,cpath,stage):
    out=Path(cfg['out']);logs=out/'logs';logs.mkdir(exist_ok=True)
    if stage in ('train','pilot'):
        cmd=[sys.executable,'-m','torch.distributed.run','--standalone','--nproc_per_node=2',str(HERE/'train32.py'),str(cpath)]
        if stage=='pilot':cmd+=['pilot']
        cmds=[(cmd,'0,1')]
    else:cmds=[([sys.executable,str(HERE/'worker32.py'),str(cpath),stage,str(i)],str(i)) for i in (0,1)]
    jobs=[];last=time.monotonic();start=last
    try:
        for i,(cmd,gpu) in enumerate(cmds):
            env={**os.environ,'CUDA_VISIBLE_DEVICES':gpu,'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','PYTHONUNBUFFERED':'1','TORCH_NCCL_ASYNC_ERROR_HANDLING':'1','HF_HUB_DISABLE_XET':'1'}
            log=logs/f'{stage}_{i}.log';f=log.open('w')
            process=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,env=env,start_new_session=True)
            jobs.append((process,f,log));print('[START]',stage,gpu,process.pid,flush=True)
            if i==0 and len(cmds)==2 and stage=='teacher':
                timeout=time.monotonic()+40*60
                while '[WORKER READY]' not in tail(log,120000) and process.poll() is None:
                    print('[STAGGER]',tail(log).splitlines()[-2:],flush=True)
                    if time.monotonic()>timeout:raise TimeoutError('Teacher startup exceeded 40 min')
                    time.sleep(15)
                if process.poll() not in (None,0):raise RuntimeError(tail(log,10000))
        while any(p.poll() is None for p,_,_ in jobs):
            for p,f,log in jobs:
                print('[WORKER]',log.name,p.poll(),' | '.join(tail(log).splitlines()[-2:]),flush=True)
                if p.poll() not in (None,0):raise RuntimeError(log.name+'\n'+tail(log,10000))
            status(cfg,stage)
            try:
                cg=Path('/sys/fs/cgroup');print('[RESOURCE]',{n:(cg/n).read_text().strip() for n in ('memory.current','memory.max','memory.events') if (cg/n).is_file()},flush=True)
            except OSError:pass
            every=1200 if stage=='teacher' else 600
            if time.monotonic()-last>every:
                if stage=='teacher':pass
                elif stage in ('train','eval'):snapshot(cfg)
                last=time.monotonic()
            time.sleep(15)
        for p,_,log in jobs:
            if p.returncode!=0:raise RuntimeError(log.name+'\n'+tail(log,12000))
        print('[STAGE COMPLETE]',stage,round(time.monotonic()-start,1),'seconds',flush=True)
    finally:
        for p,f,l in jobs:
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
        for p,f,l in jobs:
            try:p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.wait()
            f.close()
def finalize(cfg):
    import pandas as pd
    from plan31 import PAPER19
    out=Path(cfg['out']);tok=cfg['token'];ht=sha(out/'TRAIN.bin');etok=tok+':'+ht
    _,ev,_=build(HERE);expected=readj(HERE/'expected_waveforms.json');rows=[];comparators=[]
    for row in ev:
        p=out/'eval'/(row['cache_id']+'.json');assert valid(p,etok),('Missing evaluation unit',row['cache_id'])
        u=readj(p);m=u['candidate'];assert m['cache_id']==row['cache_id'] and m['checkpoint_sha256']==ht and m['partition']==row['partition']
        if row['origin']=='historical':assert [m['input_sha256'],m['reference_sha256']]==expected[row['cache_id']]
        assert all(__import__('math').isfinite(m['p19_'+k]) and m['p19_'+k]>=0 for k in PAPER19)
        rows.append(m);comparators+=u['comparators']
    assert len(rows)==712 and len(comparators)==500
    pd.DataFrame(rows).to_csv(out/'candidate_metrics.csv',index=False)
    pd.DataFrame(comparators).to_csv(out/'calibration_comparators.csv',index=False)
    demo={min(q['cache_id'] for q in ev if q['partition']=='validation' and q['kind']==k) for k in PAPER19+['clean','mixed3','mono']}
    for cid in demo:
        q=list((out/'listening').glob('*_'+cid+'.wav'));assert len(q)==1 and valid(q[0],etok)
    assert (out/'gradient_diagnostics.jsonl').is_file() and (out/'schedule_audit.json').is_file()
    files=[out/n for n in ('TRAIN.bin','candidate_metrics.csv','calibration_comparators.csv','train_status.json','gradient_diagnostics.jsonl','schedule_audit.json','teacher_summary.json') if (out/n).is_file()]+sorted((out/'listening').glob('*.wav'))
    final=dict(schema='D032_FULL_V1',status='COMPLETE',variant=cfg['variant'],token=tok,rows=712,calibration=150,stress_calibration=100,validation=462,fit=1260,steps=cfg['steps'],teacher_pack_sha=cfg.get('teacher_pack_sha'),warm_sha=WARM_SHA,teacher_cases=300 if cfg['variant'] in 'BDE' else 0,no_prompt=True,anchor=True,independent_test=False,official_paper_parity=False,runtime_manifest_sha=cfg['runtime_manifest_sha'],train_sha=ht,files={p.relative_to(out).as_posix():sha(p) for p in files})
    js(out/'FINAL_STATUS.json',final);files.append(out/'FINAL_STATUS.json')
    path=WORK/f'D032_{cfg["variant"]}_FULL_Reports.zip';tmp=path.with_suffix('.part')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for p in files:z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
    os.replace(tmp,path);print('[COMPLETE]',path.name,flush=True)
def shared_manifest(cfg,ids):
    import numpy as np
    out=Path(cfg['out']);files={};counts={};weights=[0.]*4
    for cid in ids:
        p=out/'teacher'/(cid+'.npz');assert valid(p,cfg['token']),p;files[p.name]=sha(p)
        with np.load(p,allow_pickle=False) as z:
            j=json.loads(z['meta'].item());assert j['cache_id']==cid and z['sm'].shape==(2,8*44100) and np.isfinite(z['sm']).all()
            for k,v in j['counts'].items():counts[k]=counts.get(k,0)+v
            for i in range(4):weights[i]+=float(z[f'w{i}'].sum())
    assert sum(weights)>0,'No beneficial feature target; E cannot be tested'
    man=dict(schema='D032_TEACHER_V1',runtime_manifest_sha=cfg['runtime_manifest_sha'],bank_sha=cfg['bank_sha'],data_sha=cfg['data_sha'],warm_sha=WARM_SHA,files=files,counts=counts,weights=weights)
    js(out/'teacher'/'D032_TEACHER_MANIFEST.json',man)
    # Include the exact runtime alongside the teacher directory. One dataset after PREP.
    path=WORK/'D032_SHARED_RUNTIME_TEACHER.zip';tmp=path.with_suffix('.part')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for rel,h in readj(HERE/'D032_RUNTIME_MANIFEST.json')['files'].items():
            assert sha(HERE/rel)==h
            z.write(HERE/rel,'D032_RUNTIME/'+rel)
        z.write(HERE/'D032_RUNTIME_MANIFEST.json','D032_RUNTIME/D032_RUNTIME_MANIFEST.json')
        z.write(out/'teacher'/'D032_TEACHER_MANIFEST.json','teacher/D032_TEACHER_MANIFEST.json')
        for rel,h in files.items():z.write(out/'teacher'/rel,'teacher/'+rel)
    with zipfile.ZipFile(tmp) as z:
        for rel,h in files.items():
            with z.open('teacher/'+rel) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
        assert z.testzip() is None
    os.replace(tmp,path);print('[SHARED PACK COMPLETE]',path,round(path.stat().st_size/2**30,2),'GiB',counts,weights,flush=True)
def shared_locate(cfg,ids,override=None):
    name='D032_TEACHER_MANIFEST.json';paths=[]
    if override:paths=[Path(override)]
    else:
        for base,dirs,files in os.walk(ROOT,followlinks=False):
            p=Path(base)
            if name in files:paths.append(p)
            if 'D032_SHARED_RUNTIME_TEACHER.zip' in files:paths.append(p/'D032_SHARED_RUNTIME_TEACHER.zip')
            if len(p.relative_to(ROOT).parts)>=6 or {'RESEARCHBANK_COMPLETE.json','restoration64_manifest.json'}&set(files):dirs[:]=[]
            else:dirs[:]=[d for d in dirs if d not in ('cache','models','weights','ground_truth','fit','eval','listening')]
    matched=[];wanted={'schema':'D032_TEACHER_V1','runtime_manifest_sha':cfg['runtime_manifest_sha'],'bank_sha':cfg['bank_sha'],'data_sha':cfg['data_sha'],'warm_sha':WARM_SHA}
    for p in paths:
        if p.is_dir():
            if not (p/name).exists() and (p/'teacher'/name).exists():p=p/'teacher'
            if not (p/name).is_file():continue
            j=readj(p/name)
        elif p.is_file() and p.name==name:
            p=p.parent;j=readj(p/name)
        elif p.is_file() and zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                matches=[n for n in z.namelist() if Path(n).name==name]
                if len(matches)!=1:continue
                j=json.loads(z.read(matches[0]))
        else:continue
        if all(j.get(k)==v for k,v in wanted.items()) and set(j['files'])=={cid+'.npz' for cid in ids}:matched.append((p,j))
    assert matched,'B/D/E require completed D032_SHARED_RUNTIME_TEACHER dataset from PREP'
    assert len({digest(j) for _,j in matched})==1,'Multiple differing teacher packs; use TEACHER_OVERRIDE'
    p,j=sorted(matched,key=lambda a:not a[0].is_dir())[0]
    if p.is_file():
        dest=WORK/('D032_teacher_'+digest(j)[:12]);dest.mkdir(exist_ok=True)
        with zipfile.ZipFile(p) as z:
            member=next(n for n in z.namelist() if Path(n).name==name)
            prefix=member[:-len(name)]
            for rel,h in j['files'].items():
                q=dest/rel
                if q.is_file() and sha(q)==h:continue
                tmp=q.with_suffix('.part')
                with z.open(prefix+rel) as f,tmp.open('wb') as o:shutil.copyfileobj(f,o,1024*1024)
                assert sha(tmp)==h;os.replace(tmp,q)
        js(dest/name,j);p=dest
    for rel,h in j['files'].items():assert sha(p/rel)==h,('Teacher file hash',rel)
    assert sum(j['weights'])>0
    print('[SHARED TEACHER VERIFIED]',p,digest(j),len(ids),j['weights'],flush=True)
    return str(p),digest(j)
def main():
    variant=sys.argv[1];opts=readj(sys.argv[2]);assert variant in ('A','B','C','D','E','PREP')
    lock=(WORK/f'D032_{variant}.lock').open('a')
    try:fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('Existing launcher active; stop before resuming')
    def stop(*args):raise KeyboardInterrupt('Termination requested')
    signal.signal(signal.SIGTERM,stop)
    mp=HERE/'D032_RUNTIME_MANIFEST.json';man=readj(mp)
    # Probe dependencies before heavy data or weights; locate bank sentinel only.
    bank=locate('RESEARCHBANK_COMPLETE.json',opts.get('BANK_OVERRIDE')).parent
    preflight(bank,variant)
    for rel,h in man['files'].items():assert sha(HERE/rel)==h,('Runtime hash mismatch',rel)
    data=locate('restoration64_manifest.json',opts.get('DATA_OVERRIDE')).parent
    cfg=dict(root=str(HERE),variant=variant,bank=str(bank),data=str(data),steps=STEPS,runtime_manifest_sha=sha(mp),bank_sha=sha(bank/'RESEARCHBANK_COMPLETE.json'),data_sha=sha(data/'restoration64_manifest.json'))
    fit,ev,ids=build(HERE)
    if variant in 'BDE':cfg['teacher_dir'],cfg['teacher_pack_sha']=shared_locate(cfg,ids,opts.get('TEACHER_OVERRIDE'))
    token=digest(dict(schema='D032_V1',variant=variant,manifest=cfg['runtime_manifest_sha'],bank=cfg['bank_sha'],data=cfg['data_sha'],steps=STEPS,warm=WARM_SHA,teacher=cfg.get('teacher_pack_sha')))
    out=WORK/f'D032_{variant}_RESUME_{token[:16]}';out.mkdir(parents=True,exist_ok=True);cfg.update(out=str(out),token=token)
    cpath=out/'config.json';js(cpath,cfg)
    if variant=='PREP':restore(cfg,opts.get('RESUME_OVERRIDE'),teacher=True)
    else:restore(cfg,opts.get('RESUME_OVERRIDE'))
    train_complete=False
    if (out/'TRAIN.bin').exists():
        st=checkpoint_read(out/'TRAIN.bin',token);train_complete=st['step']==STEPS;del st
    try:
        if variant=='PREP':
            # Real EQ autograd canary under the exact problematic inference-mode context.
            command="import sys;sys.path.insert(0,sys.argv[1]);import numpy as np,torch;from scripts.extension.biquad_eq import fit_biquad_eq;x=np.random.default_rng(32).normal(0,.03,(8192,2)).astype('float32');\nwith torch.inference_mode():\n y,_=fit_biquad_eq(x,x*.8,steps=2)\nassert np.isfinite(y).all();print('[EQ AUTOGRAD CANARY PASS]')"
            subprocess.run([sys.executable,'-c',command,str(HERE)],check=True,timeout=180)
        elif not train_complete and not (out/'GPU_CANARY.json').exists():
            paired(cfg,cpath,'pilot');js(out/'GPU_CANARY.json',dict(token=token,pass_=True))
        if variant=='PREP':need=2.2
        elif not train_complete:
            remaining=sum(not (out/'fit'/(row['cache_id']+'.npz.done.json')).exists() for row in fit)
            need=remaining*.0085+3.0
        else:need=1.5
        free=shutil.disk_usage(WORK).free/2**30
        assert free>=need,f'Need {need:.2f} GiB free; have {free:.2f}. Do not delete resume files.'
        gl=dict(work=WORK,root=ROOT,sha_bytes=lambda b:hashlib.sha256(b).hexdigest(),AIR_ARCHIVE_OVERRIDE=opts.get('AIR_ARCHIVE_OVERRIDE'),Path=Path,os=os,json=json,zipfile=zipfile,shutil=shutil)
        exec(compile((HERE/'air.py').read_text(),'air.py','exec'),gl);cfg['rir']=gl['RIR_MANIFEST'];js(cpath,cfg)
        if variant=='PREP':
            paired(cfg,cpath,'teacher');shared_manifest(cfg,ids);status(cfg,'COMPLETE');return
        if not train_complete:paired(cfg,cpath,'prep');paired(cfg,cpath,'train')
        else:print('[TRAIN COMPLETE] skip fit and train',flush=True)
        snapshot(cfg);paired(cfg,cpath,'eval');snapshot(cfg);finalize(cfg);status(cfg,'COMPLETE')
    except BaseException as e:
        status(cfg,'FAILED_OR_INTERRUPTED',repr(e))
        try:
            if variant=='PREP':snapshot(cfg,teacher=True)
            else:snapshot(cfg)
        except Exception as e2:print('[CHECKPOINT EXPORT ERROR]',repr(e2),flush=True)
        raise
if __name__=='__main__':main()
