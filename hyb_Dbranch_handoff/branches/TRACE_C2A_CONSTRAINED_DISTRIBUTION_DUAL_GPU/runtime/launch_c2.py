"""Isolated two-device execution and strict automatic merge, C2A pilot."""
import sys,os,time,json,uuid,subprocess,io,hashlib,zipfile
from pathlib import Path
from launch import preflight,checked_report,query_gpu
HERE=Path(__file__).resolve().parent

def merge(cfg,results,telemetry):
    import numpy as np,pandas as pd
    from common import digest,sha,write_json,atomic_csv,atomic_bytes,read_json
    from store import ensure
    import trace_b2 as b,c2
    rows=[];dist=[];ids=[];plans=[];audits=[];training={};base=None;distbase=None
    for slot,q in enumerate(results):
        m,f,_=checked_report(q['report'],'NEXT_COMPLETE.json');ident=json.loads(f['run_identity.json']);pr=ident['protocol'];ensure(digest(ident)==q['identity']==m['identity'] and pr['job']==slot and pr['code_id']==cfg['CODE_ID'] and pr['mode']==cfg['MODE'] and pr['schema']=='TRACE-C2A-v1','Worker identity/protocol mismatch');ensure(pr['arms']==list(c2.JOBS[slot]),'Arm mismatch');ids.append(ident);plan=json.loads(f['plan.json']);plans.append(plan);a=json.loads(f['audit.json']);audits.append(a);man=json.loads(f['model_manifest.json']);ensure(man['identity']==m['identity'],'Model manifest mismatch')
        with zipfile.ZipFile(q['models']) as z:
            ensure(z.testzip() is None,'Model zip CRC');ensure(hashlib.sha256(z.read('normalization.pt')).hexdigest()==man['normalization_sha256'],'Normalization SHA mismatch')
            for arm in c2.JOBS[slot]:
                ensure(hashlib.sha256(z.read(arm+'_weights.pth')).hexdigest()==man['arms'][arm]['sha256'],'Model SHA mismatch '+arm);training[arm]=a['train'][arm]
        df=pd.read_csv(io.BytesIO(f['case_metrics.csv']));dd=pd.read_csv(io.BytesIO(f['distribution.csv']));expected={'COPY','COPY_PROJECTED','KNOWN_MINNORM'}|{a+'_'+v for a in c2.JOBS[slot] for v in c2.SUFFIX};dm=set(c2.BASE)|set(c2.JOBS[slot]);ensure(len(df)==m['rows'] and set(map(tuple,df[['case_id','method']].itertuples(index=False,name=None)))=={(r['case_id'],k) for r in plan for k in expected} and not df.duplicated(['case_id','method']).any(),'Case/method coverage');ensure(set(map(tuple,dd[['case_id','method']].itertuples(index=False,name=None)))=={(r['case_id'],k) for r in plan for k in dm} and not dd.duplicated(['case_id','method']).any(),'Distribution coverage')
        bas=df[df.method.isin(['COPY','COPY_PROJECTED','KNOWN_MINNORM'])].sort_values(['case_id','method']).reset_index(drop=True);db=dd[dd.method.isin(c2.BASE)].sort_values(['case_id','method']).reset_index(drop=True)
        if base is None:base=bas;distbase=db;rows.append(bas);dist.append(db)
        else:
            for l,r in ((base,bas),(distbase,db)):
                for k in ('case_id','method','input_sha','gt_sha'):ensure(l[k].equals(r[k]),'Cross-worker base hash mismatch '+k)
                numeric=l.select_dtypes(include='number').columns;ensure(np.allclose(l[numeric],r[numeric],atol=1e-7,rtol=1e-6,equal_nan=True),'Cross-worker baseline metric mismatch')
        rows.append(df[~df.method.isin(['COPY','COPY_PROJECTED','KNOWN_MINNORM'])]);dist.append(dd[~dd.method.isin(c2.BASE)])
    ensure(plans[0]==plans[1] and ids[0]['protocol']['data_sha']==ids[1]['protocol']['data_sha'] and ids[0]['protocol']['asset']==ids[1]['protocol']['asset'],'Data or asset mismatch');ensure(audits[0]['cache_draw_sha']==audits[1]['cache_draw_sha'] and audits[0]['feature_sha']==audits[1]['feature_sha'],'Training cache draws or features mismatch')
    for k in ('init','draw_hash','parameters','steps'):ensure(len({v[k] for v in training.values()})==1,'Unmatched arm '+k)
    df=pd.concat(rows,ignore_index=True);dd=pd.concat(dist,ignore_index=True);n=len(plans[0]);ensure(len(df)==n*31 and len(dd)==n*7,'Merged record count');ensure(not df.duplicated(['case_id','method']).any() and not dd.duplicated(['case_id','method']).any(),'Merged duplicate');ensure(cfg['MODE']=='SYNTHETIC' or n==240,'Pilot coverage')
    h=base[base.method=='COPY'].set_index('case_id');ensure(all(df.input_sha==df.case_id.map(h.input_sha)) and all(df.gt_sha==df.case_id.map(h.gt_sha)) and all(dd.input_sha==dd.case_id.map(h.input_sha)) and all(dd.gt_sha==dd.case_id.map(h.gt_sha)),'Method waveform parity')
    # Inherited exact historical comparison. K2 is point-prediction only, no historical energy score inferred.
    history=None;old=None
    if cfg['MODE']!='SYNTHETIC':
        history=read_json(HERE/'c2_history.json');ensure(sha(HERE/'k2_reference.csv')==history['subset_sha256'],'K2 history checksum');old=pd.read_csv(HERE/'k2_reference.csv');z=old[old.method=='COPY'].set_index('case_id').reindex(h.index);ensure(len(z)==240 and h.input_sha.equals(z.input_sha) and h.gt_sha.equals(z.gt_sha),'K2 waveform parity');ensure(np.allclose(h.nmse,z.nmse,atol=1e-7,rtol=1e-6),'K2 COPY metric parity')
    root=Path(cfg['WORK_ROOT'])/('TRACE_C2A_'+cfg['MODE']+'_MERGED_'+digest(ids)[:12]);root.mkdir(parents=True,exist_ok=True)
    atomic_csv(df,root/'case_metrics.csv');atomic_csv(dd,root/'distribution.csv');write_json(root/'plan.json',plans[0]);write_json(root/'training_audit.json',training)
    nm=['nmse','observed_nmse','ambiguous_nmse','measurement_nmse','harm10','hf_nmse','side_nmse','phase_cos_error'];dm=['energy_score','energy_score_u','diversity','mean_sample_ambiguous_nmse','mean_wave_ambiguous_nmse'];amb=dd[dd.ambiguous_reference_energy>1e-8];cl=amb.kind.str.contains('clip');groups={'AMBIGUOUS':amb,'NONCLIP':amb[~cl],'CLIPPING':amb[cl],'MONO':amb[amb.kind=='mono'],'BANDWIDTH':amb[amb.kind.isin(['bandlimit','bandlimit_severe','gain_band','delay_band'])],'SIDE_BAND':amb[amb.kind=='side_band']}
    atomic_csv(df[~df.kind.eq('identity')].groupby('method')[nm].mean().reset_index(),root/'degraded_summary.csv');atomic_csv(df[df.kind.eq('identity')].groupby('method')[nm].mean().reset_index(),root/'clean_summary.csv');atomic_csv(df.groupby(['kind','method'])[nm].mean().reset_index(),root/'by_kind.csv');atomic_csv(pd.concat([q.groupby('method')[dm].mean().reset_index().assign(subset=k,cases=q.case_id.nunique()) for k,q in groups.items() if len(q)],ignore_index=True),root/'distribution_summary.csv')
    collision=dd[dd.kind=='mono'].copy();cc=['collision_energy_score','collision_pos_fraction','collision_neg_fraction','collision_both','collision_mean_abs_coeff','collision_oracle_empirical_es'];atomic_csv(collision.groupby('method')[cc].mean().reset_index(),root/'collision_summary.csv')
    comps=[]
    def paired(group,name,metric,new,ref):
        u=group[group.method==new][['case_id','track',metric]];v=group[group.method==ref][['case_id',metric]];j=u.merge(v,on='case_id',suffixes=('_new','_ref'),validate='one_to_one').dropna();ensure(len(j)==len(u)==len(v),'Comparison coverage');
        if len(j)==0:return
        t=j.groupby('track')[[metric+'_new',metric+'_ref']].mean();a=t.to_numpy();rng=np.random.default_rng(20261215);idx=rng.integers(0,len(a),(10000,len(a)));delta=a[idx].mean(1);ci=np.quantile(delta[:,0]-delta[:,1],[.025,.975]);mn=a.mean(0);comps.append(dict(subset=name,metric=metric,new=new,ref=ref,cases=len(j),tracks=len(t),track_mean_new=float(mn[0]),track_mean_ref=float(mn[1]),case_mean_new=float(j[metric+'_new'].mean()),case_mean_ref=float(j[metric+'_ref'].mean()),relative_gain=float(1-mn[0]/max(mn[1],1e-12)),ci95_low=float(ci[0]),ci95_high=float(ci[1])))
    for name,group in groups.items():
        if not len(group):continue
        for m in ('DIRECT_CONSTR','DET_FLOW_CONSTR','STOCH_POST','COPY_PROJECTED','KNOWN_MINNORM','NOISE_PROJECTED'):
            for metric in ('energy_score','mean_wave_ambiguous_nmse','mean_sample_ambiguous_nmse'):paired(group,name,metric,'STOCH_CONSTR',m)
        paired(group,name,'energy_score','DET_FLOW_CONSTR','DIRECT_CONSTR')
    for m in ('DIRECT_CONSTR','DET_FLOW_CONSTR','STOCH_POST','COPY_PROJECTED','KNOWN_MINNORM','NOISE_PROJECTED'):paired(collision,'MONO_COLLISION','collision_energy_score','STOCH_CONSTR',m)
    cf=pd.DataFrame(comps);atomic_csv(cf,root/'paired_bootstrap.csv')
    def criterion(subset,metric,ref,threshold=.05):
        z=cf[(cf.subset==subset)&(cf.metric==metric)&(cf.ref==ref)&(cf.new=='STOCH_CONSTR')];ensure(len(z)==1,'Missing criterion');r=z.iloc[0];return dict(relative_gain=float(r.relative_gain),ci95=[float(r.ci95_low),float(r.ci95_high)],pass_screen=bool(r.relative_gain>=threshold and r.ci95_high<0))
    screen={'nonclip_es_vs_direct':criterion('NONCLIP','energy_score','DIRECT_CONSTR'),'nonclip_es_vs_det_flow':criterion('NONCLIP','energy_score','DET_FLOW_CONSTR'),'nonclip_es_vs_noise':criterion('NONCLIP','energy_score','NOISE_PROJECTED'),'mono_collision_es_vs_direct':criterion('MONO_COLLISION','collision_energy_score','DIRECT_CONSTR'),'constraint_effect_vs_post':criterion('AMBIGUOUS','energy_score','STOCH_POST')}
    coverage=float(collision[collision.method=='STOCH_CONSTR'].collision_both.mean());screen['mono_both_signs_amplitude_gt_025']=dict(fraction=coverage,pass_screen=coverage>=.5)
    m=df[df.method.str.match(r'^(DIRECT_CONSTR|DET_FLOW_CONSTR|STOCH_POST|STOCH_CONSTR)_PROJECTED_S[0-3]$')];screen['true_operator_consistency']=dict(max=float(m.measurement_nmse.max()),pass_screen=bool(m.measurement_nmse.max()<1e-7))
    q=cf[(cf.subset=='NONCLIP')&(cf.metric=='mean_wave_ambiguous_nmse')&(cf.new=='STOCH_CONSTR')&(cf.ref=='DIRECT_CONSTR')].iloc[0];screen['mean_wave_risk_guard']=dict(relative_gain=float(q.relative_gain),pass_screen=bool(q.relative_gain>=-.05));screen['interpretation']='Single-seed mechanism pilot, no automatic C2 decision or blind claim. Bootstrap over tracks, not samples.'
    write_json(root/'SCREEN.json',screen)
    if old is not None:
        atomic_csv(old,root/'historical_K2.csv');jj=old[(old.ambiguous_reference_energy>1e-8)&(old.method.isin(['COPY_PROJECTED','KNOWN_MINNORM','NATIVE_INPUT_PROJECTED','DIRECT_PROJECTED','FLOW8_PROJECTED','DIRECT_WRP_PROJECTED','FLOW8_WRP_PROJECTED']))];atomic_csv(jj.groupby('method')[['ambiguous_nmse','observed_nmse','measurement_nmse']].mean().reset_index(),root/'historical_K2_ambiguous_summary.csv')
    write_json(root/'merge_audit.json',dict(schema='TRACE-C2A-v1',mode=cfg['MODE'],code_id=cfg['CODE_ID'],case_count=n,rows=len(df),distribution_rows=len(dd),identities=ids,workers=audits,telemetry=telemetry,history=history,test_used=False,operator_privileged=True,codec_encoder_only=True,posterior_claim=False));fs={f.name:f for f in root.iterdir() if f.is_file() and f.name!='C2A_COMPLETE.json'};write_json(root/'C2A_COMPLETE.json',dict(schema='TRACE-C2A-v1',status='COMPLETE',mode=cfg['MODE'],cases=n,rows=len(df),distribution_rows=len(dd),files={k:sha(v) for k,v in fs.items()}));fs['C2A_COMPLETE.json']=root/'C2A_COMPLETE.json';dest=root.with_name(root.name+'_reports.zip');b.zip_atomic(dest,fs);b.zip_atomic(root.with_name(root.name+'_snapshots.zip'),{f'J{i}_snapshot.zip':Path(q['snapshot']) for i,q in enumerate(results)});b.zip_atomic(root.with_name(root.name+'_models.zip'),{f'J{i}_models.zip':Path(q['models']) for i,q in enumerate(results)});print('[SCREEN]',screen,flush=True);print('[COMPLETE]',dest,flush=True);return dest

def main(cfg):
    preflight(cfg);import torch
    from common import write_json,read_json,digest
    from store import ensure
    from assets import prepare
    synth=cfg['MODE']=='SYNTHETIC';ensure(cfg['MODE'] in ('PILOT','SYNTHETIC'),'Invalid mode');work=Path(cfg['WORK_ROOT']);work.mkdir(parents=True,exist_ok=True)
    if synth:devices=['',''];parallel=True
    else:
        count=torch.cuda.device_count();ensure(count>=2 or (count==1 and cfg['ALLOW_SINGLE_GPU']),'Select T4 x2. No silent fallback.');vis=os.getenv('CUDA_VISIBLE_DEVICES','');tokens=vis.split(',') if vis else [str(i) for i in range(count)];devices=[tokens[0],tokens[1] if count>=2 else tokens[0]];parallel=count>=2
    cfg['PARALLEL']=parallel;cfg['CODECS_REQUIRED']=['KVAE'];cfg['ASSETS']=prepare(cfg)
    if not synth:
        expected=read_json(HERE/'c2_history.json')['kv_asset'];actual={k:v for k,v in cfg['ASSETS']['KVAE'].items() if k not in ('path','sources')};ensure(expected==actual,'KVAE asset not identical to K2')
    identity=digest({k:v for k,v in cfg.items() if k not in ('WORK_ROOT','INPUT_ROOT','DATA_OVERRIDE','BANK_OVERRIDE','RESTORE_ROOT','ASSETS')});control=work/'telemetry'/identity[:16]/uuid.uuid4().hex;control.mkdir(parents=True);cfg['CONTROL_DIR']=str(control);path=control/'config.json';write_json(path,cfg);start=time.monotonic();processes=[];offsets={};samples=[]
    def launch(slot):
        env=dict(os.environ,CUDA_VISIBLE_DEVICES=devices[slot],OMP_NUM_THREADS=str(cfg['CPU_THREADS']),OPENBLAS_NUM_THREADS=str(cfg['CPU_THREADS']),MKL_NUM_THREADS=str(cfg['CPU_THREADS']),PYTHONUNBUFFERED='1');log=control/f'worker_{slot}.log'
        with log.open('w') as f:proc=subprocess.Popen([sys.executable,'-u',str(HERE/'c2.py'),str(path),str(slot)],cwd=HERE,env=env,stdout=f,stderr=subprocess.STDOUT)
        processes.append((slot,proc,log));offsets[slot]=0
    def save(status):write_json(control/'telemetry.json',dict(status=status,mode=cfg['MODE'],devices=devices,parallel=parallel,wall_seconds=time.monotonic()-start,samples=samples,allocated_gpu_seconds_estimate=None if synth else (2 if parallel else 1)*(time.monotonic()-start)))
    def poll(group):
        while True:
            for slot,proc,log in group:
                with log.open() as f:f.seek(offsets[slot]);tail=f.read();offsets[slot]=f.tell()
                if tail:print(f'[WORKER {slot}] '+tail,end='',flush=True)
            states=[p.poll() for _,p,_ in group]
            if not synth:samples.append(dict(elapsed_sec=time.monotonic()-start,nvidia_smi=query_gpu(),worker_status=states))
            save('RUNNING');ensure(not any(v not in (0,None) for v in states),'Worker failure '+str([(i,p.poll(),str(l)) for i,p,l in group]));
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
    save('COMPLETE');attempts=[read_json(p) for p in sorted(control.parent.glob('*/telemetry.json'))];telemetry=dict(attempts=attempts,wall_seconds_local_sum=sum(a['wall_seconds'] for a in attempts),note='Local telemetry across local resume; remote restore does not carry parent telemetry. Not Kaggle quota accounting.');merge(cfg,[read_json(control/f'worker_{i}_result.json') for i in range(2)],telemetry)
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()))
