"""Two isolated GPU workers; verified merged reports, cumulative local telemetry, no silent single-GPU fallback."""
import os,sys,json,time,uuid,subprocess,importlib,importlib.metadata as md,zipfile,hashlib,io
from pathlib import Path

def preflight(cfg):
    deps={'numpy':'numpy','scipy':'scipy','soundfile':'soundfile','pandas':'pandas','torch':'torch'}
    if cfg['MODE']!='SYNTHETIC':deps.update({'diffusers':'diffusers','huggingface-hub':'huggingface_hub','safetensors':'safetensors','transformers':'transformers'})
    if cfg.get('ENABLE_HF_BACKUP'):deps['huggingface-hub']='huggingface_hub'
    missing=[]
    for pkg in deps:
        try:md.version(pkg)
        except md.PackageNotFoundError:missing.append('diffusers==0.42.0' if pkg=='diffusers' else pkg)
    if 'torch' in missing:raise RuntimeError('Use Kaggle PyTorch image; never reinstall CUDA/Torch automatically')
    if missing:
        if not cfg['AUTO_INSTALL_MISSING']:raise RuntimeError('Missing dependencies: '+str(missing))
        subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--retries','2','--timeout','30',*missing],check=True,timeout=600);importlib.invalidate_caches()
    if cfg['MODE']!='SYNTHETIC' and md.version('diffusers')!='0.42.0':
        if not cfg['AUTO_INSTALL_MISSING']:raise RuntimeError('Require diffusers==0.42.0 (historical codec protocol)')
        subprocess.run([sys.executable,'-m','pip','install','--no-deps','--disable-pip-version-check','--retries','2','--timeout','30','diffusers==0.42.0'],check=True,timeout=600);importlib.invalidate_caches()
    for pkg,mod in deps.items():importlib.import_module(mod);print('[IMPORT PASS]',mod,md.version(pkg),flush=True)
    if cfg['MODE']!='SYNTHETIC':
        from diffusers import AutoencoderOobleck,AutoencoderKLKVAEAudio
    if cfg.get('ENABLE_HF_BACKUP'):
        token=os.getenv('HF_CHECKPOINT_TOKEN')
        if not token:
            from kaggle_secrets import UserSecretsClient
            token=UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN')
        if not token or not cfg['HF_REPO']:raise RuntimeError('Set HF_CHECKPOINT_TOKEN and a private HF dataset repo')
        from huggingface_hub import HfApi
        api=HfApi(token=token);api.create_repo(repo_id=cfg['HF_REPO'],repo_type='dataset',private=True,exist_ok=True)
        if not api.repo_info(repo_id=cfg['HF_REPO'],repo_type='dataset').private:raise RuntimeError('Private repo required')
    print('[PREFLIGHT PASS]',flush=True)

def checked_report(path,marker):
    from common import digest
    if Path(path).is_dir():
        get=lambda n:(Path(path)/n).read_bytes();z=None
    else:
        z=zipfile.ZipFile(path);get=z.read
    try:
        raw=get(marker);m=json.loads(raw)
        if m.get('status')!='COMPLETE' or not m.get('files'):raise RuntimeError('Incomplete report '+str(path))
        files={}
        for n,h in m['files'].items():
            if Path(n).name!=n:raise RuntimeError('Unsafe report member')
            v=get(n)
            if hashlib.sha256(v).hexdigest()!=h:raise RuntimeError('Report SHA mismatch '+n)
            files[n]=v
        return m,files,digest(m)
    finally:
        if z:z.close()

def gate(cfg,asset):
    from store import ensure
    if cfg['STAGE']!='K2' or cfg['MODE']=='SYNTHETIC' or not cfg['REQUIRE_K01']:return None
    explicit=cfg.get('K01_REPORT','');roots=[Path(cfg['INPUT_ROOT']),Path(cfg['WORK_ROOT'])]
    paths=[Path(explicit)] if explicit else sorted({p for r in roots for p in r.rglob('TRACE_K_K01_PILOT_MERGED_*_reports.zip')}|{p.parent for r in roots for p in r.rglob('K_COMPLETE.json')})
    valid={};errors=[]
    for path in paths:
        try:
            m,f,h=checked_report(path,'K_COMPLETE.json');a=json.loads(f['merge_audit.json']);
            if m['stage']!='K01' or m['mode']!='PILOT':continue
            ensure(m['schema']=='TRACE-K-v1' and m['cases']==324 and m['rows']==4992 and a['code_id']==cfg['CODE_ID'],'K01 protocol/coverage mismatch');ensure(a['assets']=={k:{j:v for j,v in t.items() if j not in ('path','sources')} for k,t in asset.items()},'K01 codec asset identity mismatch');valid[h]=(path,m)
        except Exception as e:errors.append((str(path),str(e)))
    ensure(len(valid)==1,'Attach one verified K01 merged report (ZIP or extracted folder). '+str(errors)[:600]);h,(path,m)=next(iter(valid.items()));print('[K01 GATE PASS]',path,flush=True);return h

def query_gpu():
    try:return subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],text=True,timeout=5).strip().splitlines()
    except Exception:return []

def merge(cfg,results,telemetry):
    import pandas as pd,numpy as np
    from common import digest,sha,write_json,read_json,atomic_csv,atomic_bytes
    from store import ensure
    import trace_b2 as b,study as s
    from collections import Counter
    files=[];dfs=[];ids=[];plans=[];audits=[];train=[]
    for q in results:
        m,f,h=checked_report(q['report'],'NEXT_COMPLETE.json');ident=json.loads(f['run_identity.json']);ensure(digest(ident)==m['identity']==q['identity'],'Worker identity mismatch');proto=ident['protocol'];ensure(proto['stage']==cfg['STAGE'] and proto['mode']==cfg['MODE'] and proto['codec']==q['codec'] and proto['code_id']==cfg['CODE_ID'],'Worker protocol mismatch');d=pd.read_csv(io.BytesIO(f['case_metrics.csv']));ensure(len(d)==m['rows'] and not d.duplicated(['cohort','case_id','method']).any() and d.codec.unique().tolist()==[q['codec']],'Worker row coverage');plans.append(json.loads(f['plan.json']));dfs.append(d);ids.append(ident);audits.append(json.loads(f['audit.json']));files.append((q,m,f))
        if cfg['STAGE']=='K2':
            a=json.loads(f['training_audit.json']);train.append(a);man=json.loads(f['model_manifest.json']);ensure(man['identity']==q['identity'],'Model run identity mismatch')
            with zipfile.ZipFile(q['models']) as z:
                ensure(hashlib.sha256(z.read('normalization.pt')).hexdigest()==man['normalization_sha256'],'Normalization hash')
                for arm in s.ARMS:ensure(hashlib.sha256(z.read(arm+'_weights.pth')).hexdigest()==man['weights'][arm]['sha256'],'Weight hash '+arm)
    ensure(len(dfs)==2 and plans[0]==plans[1] and ids[0]['protocol']['data_sha']==ids[1]['protocol']['data_sha'],'Paired data or plan mismatch');ensure([q['codec'] for q in results]==list(s.CODECS),'Codec coverage')
    methods01={'M19':{'COPY','RESAMPLE_ONLY','NATIVE_INPUT','NATIVE_CLEAN_ORACLE'},'C1R':{'COPY','RESAMPLE_ONLY','NATIVE_INPUT','NATIVE_CLEAN_ORACLE','KNOWN_MINNORM','COPY_PROJECTED','NATIVE_INPUT_PROJECTED','NATIVE_CLEAN_PROJECTED_ORACLE','NATIVE_INPUT_WRONG_GAIN'}}
    methods2={'COPY','NATIVE_INPUT','NATIVE_CLEAN_ORACLE','COPY_PROJECTED','KNOWN_MINNORM','NATIVE_INPUT_PROJECTED','NATIVE_CLEAN_PROJECTED_ORACLE'}|{n+su for n in ('DIRECT','FLOW1','FLOW8') for su in ('','_WRP','_PROJECTED','_WRP_PROJECTED','_WRONG_GAIN')}
    for d in dfs:
        expected={(r.get('cohort','C1R'),r['case_id'],method) for r in plans[0] for method in (methods01[r['cohort']] if cfg['STAGE']=='K01' else methods2)};ensure(set(map(tuple,d[['cohort','case_id','method']].itertuples(index=False,name=None)))==expected,'Missing/extra case-method')
    key=['cohort','case_id','method'];a=dfs[0].set_index(key).sort_index();c=dfs[1].set_index(key).sort_index();ensure(a.index.equals(c.index) and a.gt_sha.equals(c.gt_sha) and a.input_sha.equals(c.input_sha),'Cross-codec waveform parity failed');ensure(np.max(np.abs(a.loc[a.index.get_level_values('method')=='COPY','nmse']-c.loc[c.index.get_level_values('method')=='COPY','nmse']))<1e-7,'COPY parity failed')
    if train:ensure(train[0]['draw_sha']==train[1]['draw_sha'] and train[0]['arms']['DIRECT']['draw_hash']==train[1]['arms']['DIRECT']['draw_hash'],'Cross-codec training draw mismatch')
    d=pd.concat(dfs,ignore_index=True);
    if cfg['MODE']=='PILOT':ensure(len(plans[0])==(324 if cfg['STAGE']=='K01' else 240) and len(d)==(4992 if cfg['STAGE']=='K01' else 10560),'FULL pilot record count mismatch')
    degraded=d[~d.kind.isin(['identity','clean'])];amb=degraded[degraded.ambiguous_reference_energy.fillna(0)>1e-8];numeric=['nmse','nmse_to_input','hf_nmse','phase_cos_error','side_nmse','harm10','observed_nmse','ambiguous_nmse','measurement_nmse'];g=degraded.groupby(['cohort','codec','method'])[numeric].mean().reset_index();am=amb.groupby(['codec','method'])[numeric].mean().reset_index();clean=d[d.kind.isin(['identity','clean'])].groupby(['cohort','codec','method'])[numeric].mean().reset_index()
    root=Path(cfg['WORK_ROOT'])/(f'TRACE_K_{cfg["STAGE"]}_{cfg["MODE"]}_MERGED_'+digest(ids)[:12]);root.mkdir(parents=True,exist_ok=True)
    atomic_csv(d,root/'case_metrics.csv');atomic_csv(g,root/'degraded_summary.csv');atomic_csv(am,root/'ambiguous_summary.csv');atomic_csv(clean,root/'clean_summary.csv');atomic_csv(degraded.groupby(['cohort','kind','codec','method'])[numeric].mean().reset_index(),root/'by_kind.csv');write_json(root/'plan.json',plans[0]);comparisons=[]
    def paired(x,cohort,metric,ca,ma,cb,mb,ambig=False):
        u=x[(x.cohort==cohort)&(x.codec==ca)&(x.method==ma)];v=x[(x.cohort==cohort)&(x.codec==cb)&(x.method==mb)];j=u[['case_id','track',metric]].merge(v[['case_id',metric]],on='case_id',suffixes=('_new','_ref'),validate='one_to_one');
        if not len(j):return
        t=j.groupby('track')[[metric+'_new',metric+'_ref']].mean();arr=t.to_numpy();rng=np.random.default_rng(20261215);ind=rng.integers(0,len(arr),(10000,len(arr)));means=arr[ind].mean(1);ci=np.quantile(means[:,0]-means[:,1],[.025,.975]);comparisons.append(dict(cohort=cohort,subset='ambiguous' if ambig else 'degraded',metric=metric,new=ca+'_'+ma,ref=cb+'_'+mb,cases=len(j),tracks=len(t),mean_new=float(j[metric+'_new'].mean()),mean_ref=float(j[metric+'_ref'].mean()),delta=float(j[metric+'_new'].mean()-j[metric+'_ref'].mean()),track_mean_delta=float((arr[:,0]-arr[:,1]).mean()),ci95_low=float(ci[0]),ci95_high=float(ci[1])))
    if cfg['STAGE']=='K01':
        for co in ('M19','C1R'):
            for method in ('NATIVE_INPUT','NATIVE_CLEAN_ORACLE'):
                for metric in ('nmse','nmse_to_input','hf_nmse','phase_cos_error','side_nmse'):paired(degraded,co,metric,'KVAE',method,'OOBLECK',method)
        for method in ('NATIVE_INPUT_PROJECTED','NATIVE_CLEAN_PROJECTED_ORACLE'):paired(amb,'C1R','ambiguous_nmse','KVAE',method,'OOBLECK',method,True)
    else:
        for codec in s.CODECS:
            for m,r in [('FLOW8','DIRECT'),('FLOW8','FLOW1'),('FLOW8_WRP','DIRECT_WRP'),('FLOW8_PROJECTED','DIRECT_PROJECTED'),('FLOW8_WRP_PROJECTED','DIRECT_WRP_PROJECTED'),('FLOW8_PROJECTED','COPY_PROJECTED'),('FLOW8_WRP_PROJECTED','COPY_PROJECTED'),('DIRECT_PROJECTED','COPY_PROJECTED')]:
                paired(degraded,'C1R','nmse',codec,m,codec,r);paired(amb,'C1R','ambiguous_nmse',codec,m,codec,r,True)
            for m in ('FLOW8_PROJECTED','FLOW8_WRP_PROJECTED','DIRECT_PROJECTED'):paired(amb,'C1R','ambiguous_nmse',codec,m,codec,'KNOWN_MINNORM',True)
        for m in ('DIRECT','FLOW8','FLOW8_WRP','FLOW8_PROJECTED','FLOW8_WRP_PROJECTED'):paired(amb,'C1R','ambiguous_nmse','KVAE',m,'OOBLECK',m,True)
    comp=pd.DataFrame(comparisons);atomic_csv(comp,root/'paired_bootstrap.csv');history={}
    if cfg['MODE']!='SYNTHETIC':
        here=Path(__file__).parent;old=pd.read_csv(here/'c1r_reference.csv');new=d[(d.codec=='OOBLECK')&(d.cohort=='C1R')&(d.method=='COPY')];j=new.merge(old[old.method=='COPY'],on='case_id',suffixes=('_new','_old'),validate='one_to_one');ensure(len(j)==240 and j.gt_sha_new.equals(j.gt_sha_old),'C1R reference GT mismatch');history['C1R']=dict(cases=len(j),exact_input_matches=int((j.input_sha_new==j.input_sha_old).sum()),max_abs_copy_nmse_delta=float(np.max(np.abs(j.nmse_new-j.nmse_old))));ensure(history['C1R']['max_abs_copy_nmse_delta']<2e-5,'C1R baseline drift; inspect before comparing')
        atomic_csv(old,root/'historical_c1r.csv')
        if cfg['STAGE']=='K01':
            old=pd.read_csv(here/'c0_reference.csv');j=d[(d.codec=='OOBLECK')&(d.cohort=='M19')&(d.method=='COPY')].merge(old[old.method=='COPY44'],on='case_id',suffixes=('_new','_old'),validate='one_to_one');ensure(len(j)==84 and j.gt_sha_new.equals(j.gt_sha_old) and j.input_sha_new.equals(j.input_sha_old),'M19 historical input mismatch');history['C0']=dict(cases=len(j),exact_input_matches=len(j),note='Same scored audio, different codec windows; not exact C0 inference context');atomic_csv(old,root/'historical_c0.csv')
    # Predeclared exploratory screens, not automatic architecture selection. K2 single-seed.
    screen={}
    if cfg['STAGE']=='K01':
        q=comp[(comp.cohort=='M19')&(comp.metric=='nmse_to_input')&(comp.new=='KVAE_NATIVE_INPUT')];row=q.iloc[0];screen['KVAE_codec_input_roundtrip_rel_gain']=float(1-row.mean_new/max(row.mean_ref,1e-12));screen['KVAE_roundtrip_CI_favors']=bool(row.ci95_high<0)
    else:
        for codec in s.CODECS:
            z=comp[(comp.subset=='ambiguous')&(comp.metric=='ambiguous_nmse')&(comp.new==codec+'_FLOW8_WRP_PROJECTED')];ds={}
            for ref in (codec+'_DIRECT_WRP_PROJECTED',codec+'_COPY_PROJECTED',codec+'_KNOWN_MINNORM'):
                q=z[z.ref==ref];ensure(len(q)==1,'Screen comparison missing');r=q.iloc[0];ds[ref]=dict(relative_gain=float(1-r.mean_new/max(r.mean_ref,1e-12)),ci_favors=bool(r.ci95_high<0),pass_5pct=bool(r.mean_new<=.95*r.mean_ref and r.ci95_high<0))
            screen[codec]=ds
    write_json(root/'SCREEN.json',screen);write_json(root/'merge_audit.json',dict(schema='TRACE-K-v1',stage=cfg['STAGE'],mode=cfg['MODE'],code_id=cfg['CODE_ID'],assets={k:{j:v for j,v in t.items() if j not in ('path','sources')} for k,t in cfg['ASSETS'].items()},workers=audits,worker_identities=ids,history=history,telemetry=telemetry,k01_gate=cfg.get('K01_GATE'),test_used=False,projection_privileged=True));
    for q,m,f in files:
        if cfg['STAGE']=='K2':atomic_bytes(root/f'{q["codec"]}_training_audit.json',f['training_audit.json']);atomic_bytes(root/f'{q["codec"]}_model_manifest.json',f['model_manifest.json'])
    fs={f.name:f for f in root.iterdir() if f.is_file() and f.name!='K_COMPLETE.json'};write_json(root/'K_COMPLETE.json',dict(schema='TRACE-K-v1',status='COMPLETE',stage=cfg['STAGE'],mode=cfg['MODE'],cases=len(plans[0]),rows=len(d),files={k:sha(v) for k,v in fs.items()}));fs['K_COMPLETE.json']=root/'K_COMPLETE.json';dest=root.with_name(root.name+'_reports.zip');b.zip_atomic(dest,fs);b.zip_atomic(root.with_name(root.name+'_snapshots.zip'),{q['codec']+'_snapshot.zip':Path(q['snapshot']) for q in results});
    if cfg['STAGE']=='K2':b.zip_atomic(root.with_name(root.name+'_models.zip'),{q['codec']+'_models.zip':Path(q['models']) for q in results})
    print(g[['cohort','codec','method','nmse','harm10']].to_string(index=False),flush=True);print('[SCREEN]',screen,flush=True);print('[COMPLETE]',dest,flush=True)
    return dest

def main(cfg):
    preflight(cfg);import torch
    from common import write_json,read_json,digest
    from store import ensure
    from assets import prepare
    import study as s
    synth=cfg['MODE']=='SYNTHETIC';ensure(cfg['MODE'] in ('PILOT','SYNTHETIC') and cfg['STAGE'] in ('K01','K2'),'Mode/stage');work=Path(cfg['WORK_ROOT']);work.mkdir(parents=True,exist_ok=True)
    if synth:devices=['',''];parallel=True
    else:
        count=torch.cuda.device_count();ensure(count>=2 or (count==1 and cfg['ALLOW_SINGLE_GPU']),'Select T4 x2. No silent single-GPU fallback.');vis=os.getenv('CUDA_VISIBLE_DEVICES','');tokens=vis.split(',') if vis else [str(i) for i in range(count)];devices=[tokens[0],tokens[1] if count>=2 else tokens[0]];parallel=count>=2
    cfg['ASSETS']=prepare(cfg);cfg['K01_GATE']=gate(cfg,cfg['ASSETS']);identity=digest({k:v for k,v in cfg.items() if k not in ('WORK_ROOT','INPUT_ROOT','DATA_OVERRIDE','BANK_OVERRIDE','K01_REPORT','RESTORE_OOBLECK','RESTORE_KVAE')});control=work/'telemetry'/identity[:16]/uuid.uuid4().hex;control.mkdir(parents=True);cfg['CONTROL_DIR']=str(control);path=control/'config.json';write_json(path,cfg);runtime=Path(__file__).parent;start=time.monotonic();processes=[];offsets={};samples=[]
    def launch(slot):
        env=dict(os.environ,CUDA_VISIBLE_DEVICES=devices[slot],OMP_NUM_THREADS=str(cfg['CPU_THREADS']),OPENBLAS_NUM_THREADS=str(cfg['CPU_THREADS']),MKL_NUM_THREADS=str(cfg['CPU_THREADS']),PYTHONUNBUFFERED='1');log=control/f'worker_{slot}.log'
        with log.open('w') as f:p=subprocess.Popen([sys.executable,'-u',str(runtime/'study.py'),str(path),s.CODECS[slot],str(slot)],cwd=runtime,env=env,stdout=f,stderr=subprocess.STDOUT)
        processes.append((slot,p,log));offsets[slot]=0
    def save(status):write_json(control/'telemetry.json',dict(status=status,parallel_workers=parallel,physical_devices=devices,mode=cfg['MODE'],wall_seconds=time.monotonic()-start,samples=samples,allocated_gpu_seconds_estimate=None if synth else (2 if parallel else 1)*(time.monotonic()-start)))
    def poll(group):
        while True:
            for slot,proc,log in group:
                with log.open() as f:f.seek(offsets[slot]);tail=f.read();offsets[slot]=f.tell()
                if tail:print(f'[WORKER {slot}] '+tail,end='',flush=True)
            states=[p.poll() for _,p,_ in group]
            if not synth:samples.append(dict(elapsed_sec=time.monotonic()-start,nvidia_smi=query_gpu(),worker_status=states))
            save('RUNNING');ensure(not any(v not in (0,None) for v in states),'Worker failed; see logs '+str([(i,p.poll(),str(l)) for i,p,l in group]));
            if all(v==0 for v in states):break
            time.sleep(.5 if synth else 5)
    print('[GPU PLAN]',devices,'parallel=',parallel,flush=True)
    try:
        if parallel:launch(0);launch(1);poll(processes)
        else:
            for i in range(2):launch(i);poll([processes[-1]])
    except BaseException:
        for _,p,_ in processes:
            if p.poll() is None:p.terminate()
        for _,p,_ in processes:
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:p.kill()
        save('INTERRUPTED');raise
    save('COMPLETE');attempts=[read_json(p) for p in sorted(control.parent.glob('*/telemetry.json'))];telemetry=dict(attempts=attempts,wall_seconds_local_sum=sum(a['wall_seconds'] for a in attempts),note='Local history persists across local resume; remote snapshot restore does not carry parent telemetry. Not Kaggle quota accounting.');merge(cfg,[read_json(control/f'worker_{i}_result.json') for i in range(2)],telemetry)
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()))
