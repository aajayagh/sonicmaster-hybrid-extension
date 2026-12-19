"""Paired oracle pilot, two isolated processes; all inference privileged unless explicitly noted."""
import os,sys,time,json,hashlib,collections,zipfile
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
import trace_b2 as b
import physics as p
from common import digest,sha,write_json,read_json,atomic_csv,atomic_bytes,runtime_versions
from store import Store,ensure
HERE=Path(__file__).resolve().parent

def arrhash(x):return hashlib.sha256(np.ascontiguousarray(x.detach().cpu().numpy() if torch.is_tensor(x) else x).tobytes()).hexdigest()
def data(cfg,sr):
    return b.synthetic_data(sr) if cfg['MODE']=='SYNTHETIC' else b.load_data(cfg,read_json(HERE/'reference_contract_b2.json'),sr)
def plan(split,mode,sr,n):
    keys=split['validation'];specs=p.panel()
    if mode=='SYNTHETIC':keys=keys[:2];specs=[v for v in specs if v['name'] in ('identity','swap','mono','bandlimit','clip','gain_then_clip')]
    return [dict(case_id=f"{k}_{v['name']}",track=k,spec=v,start=(sr if mode=='SYNTHETIC' else 20*sr),samples=n) for k in keys for v in specs]
def patch(tracks,k,start,n):
    x=np.ascontiguousarray(tracks[k][:,start:start+n]);ensure(x.shape==(2,n) and np.isfinite(x).all(),'Patch shape');return x
@torch.no_grad()
def batch(tracks,keys,sr,n,block,step,seed,dev,bs):
    r=np.random.default_rng(seed*1000003+step);xs=[];ys=[];ds=[];obs=[];meta=[]
    for j in range(bs):
        s=p.train_spec(r,step*bs+j);k=str(r.choice(keys));a=tracks[k];start=int(r.integers(0,a.shape[-1]-n+1));x=patch(tracks,k,start,n)
        # Do not reject difficult cases. Both arms see exactly the same sample and operator draws.
        meta.append(dict(track=k,start=start,gt_sha=arrhash(x),spec=s));g=torch.from_numpy(x[None]).to(dev);y=p.forward(g,s,block,sr);d,o=p.oracle_maps(g,y,s,block,sr);xs.append(g);ys.append(y);ds.append(d);obs.append(o)
    return torch.cat(xs),torch.cat(ys),torch.cat(ds),torch.cat(obs),digest(meta),meta

def worker(cfg,arm,slot):
    start_time=time.monotonic();mode=cfg['MODE'];synthetic=mode=='SYNTHETIC';sr=8000 if synthetic else 44100;block=sr//10;n=block*(4 if synthetic else 20);bs=2;steps=int(cfg['SYNTH_UPDATES'] if synthetic else cfg['PILOT_UPDATES']);width=8 if synthetic else 24;seed=int(cfg['SEED']);torch.set_num_threads(int(cfg['CPU_THREADS']));dev=torch.device('cpu' if synthetic else 'cuda:0')
    if not synthetic:
        ensure(torch.cuda.is_available() and torch.cuda.device_count()==1,'Worker must see exactly one CUDA device');torch.cuda.set_device(dev);torch.cuda.reset_peak_memory_stats(dev);torch.backends.cudnn.deterministic=True;torch.backends.cudnn.benchmark=False;torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        assert torch.isfinite(torch.fft.rfft(torch.ones(1,2,block,device=dev))).all()
        # Actual per-device full-shape forward/backward canary before reading expensive data.
        can=p.Restorer(width).to(dev);x=torch.randn(bs,2,n,device=dev)*.05;cd=torch.zeros(bs,24,n//block,device=dev);z=can(x,cd);p.loss(z,x,block).backward();ensure(all(t.grad is not None and torch.isfinite(t.grad).all().item() for t in can.parameters()),'GPU gradient preflight');del can,x,cd,z;torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats(dev);print('[FULL SHAPE CUDA PREFLIGHT PASS]',flush=True)
    print('[WORKER]',arm,slot,dev,torch.cuda.get_device_name(0) if not synthetic else 'CPU synthetic',flush=True)
    tracks,split,dh=data(cfg,sr);pl=plan(split,mode,sr,n);contract=dict(schema=p.SCHEMA,mode=mode,job=slot,arm=arm,code_id=cfg['CODE_ID'],data_sha=dh,plan_sha=digest(pl),seed=seed,sr=sr,block=block,samples=n,batch=bs,steps=steps,width=width,versions=runtime_versions(),device='CPU' if synthetic else torch.cuda.get_device_name(0),objective='log1p waveform NMSE + pooled waveform + log tile spectra; no harm guard',training_draw_rule='seed*1000003+step',deterministic_cudnn=True)
    cc=dict(cfg);cc['RESTORE_SNAPSHOT']=cfg.get('RESTORE_A' if slot==0 else 'RESTORE_B','');st=Store(cc,f'TRACE_C1R_{mode}_{arm}',contract)
    torch.manual_seed(seed+2000);net=p.Restorer(width).to(dev);opt=torch.optim.AdamW(net.parameters(),lr=3e-4,weight_decay=1e-4);init_sha=digest({k:arrhash(v) for k,v in net.state_dict().items()});hist=[];draws=[];begin=0;ck=st.load_checkpoint('TRAIN')
    if ck:
        ensure(ck['method']==arm and ck['init_sha']==init_sha and 0<=ck['step']<=steps,'Training checkpoint mismatch');net.load_state_dict(ck['model'],strict=True);opt.load_state_dict(ck['optimizer']);begin=ck['step'];hist=ck['history'];draws=ck['draws'];ensure(len(draws)==begin,'Draw audit incomplete');print('[RESUME]',arm,begin,flush=True)
    if not cfg.get('ENABLE_HF_BACKUP'):print('[BACKUP LIMIT] Local snapshots do not survive total session loss; export externally or enable private HF backup.',flush=True)
    net.train();last=time.monotonic();train_start=time.monotonic()
    for i in range(begin,steps):
        g,y,d,o,draw,meta=batch(tracks,split['fit'],sr,n,block,i,seed,dev,bs);draws.append(draw);v=net(y,p.conditioning(d,o,arm));loss=p.loss(v,g,block);ensure(torch.isfinite(loss).item(),'Nonfinite training loss');opt.zero_grad(set_to_none=True);loss.backward();gn=nn.utils.clip_grad_norm_(net.parameters(),5,error_if_nonfinite=True);opt.step()
        if i%20==0 or i+1==steps:
            hist.append(dict(step=i+1,loss=float(loss.detach()),nmse=float(p.nm(v,g).mean().detach()),grad=float(gn)));print('[TRAIN]',arm,i+1,steps,hist[-1],flush=True)
        if (i+1)%30==0 or i+1==steps or time.monotonic()-last>=cfg['CHECKPOINT_INTERVAL_SEC']:
            st.checkpoint('TRAIN',dict(method=arm,step=i+1,model=net.state_dict(),optimizer=opt.state_dict(),history=hist,draws=draws,init_sha=init_sha));st.tick(i+1==steps);last=time.monotonic()
    if dev.type=='cuda':torch.cuda.synchronize(dev)
    train_sec=time.monotonic()-train_start;net.eval().requires_grad_(False);eval_start=time.monotonic();rows=[]
    with torch.no_grad():
        for i,r in enumerate(pl):
            key=f'eval_{i:04d}';saved=st.get(key)
            if saved is None:
                # Both workers generate the evaluation observation and oracle labels on CPU for byte parity.
                g=torch.from_numpy(patch(tracks,r['track'],r['start'],n)[None]);s=r['spec'];y=p.forward(g,s,block,sr);d,o=p.oracle_maps(g,y,s,block,sr);c=p.conditioning(d,o,arm).to(dev);yd=y.to(dev);v=net(yd,c).cpu();mn=p.project(torch.zeros_like(y),y,s,block,sr);pr=p.project(v,y,s,block,sr);wrong=p.project(v,y,p.wrong_gain(s),block,sr)
                waves={'COPY':y,'KNOWN_MINNORM':mn,'COPY_PROJECTED':p.project(y,y,s,block,sr),arm:v,arm+'_PROJECTED':pr,arm+'_WRONG_GAIN':wrong}
                if arm=='ORACLE_LRR':
                    for a in ('NEUTRAL','PERMUTE'):waves[arm+'_'+a]=net(yd,p.conditioning(d,o,a).to(dev)).cpu()
                saved=[];gsha,ysha=arrhash(g),arrhash(y);base=p.metrics(y,g,y,s,block,sr)['nmse'];o_sha=arrhash(o);d_sha=arrhash(d)
                for method,w in waves.items():
                    ensure(w.shape==g.shape and torch.isfinite(w).all().item(),'Invalid model output');m=p.metrics(w,g,y,s,block,sr);saved.append(dict(case_id=r['case_id'],track=r['track'],operator=s['name'],regime=s['regime'],operator_kind=s['kind'],method=method,gt_sha=gsha,input_sha=ysha,oracle_dist_sha=d_sha,oracle_obs_sha=o_sha,copy_nmse=base,**m,delta_vs_raw=None if method in ('COPY','KNOWN_MINNORM','COPY_PROJECTED') else float(p.nm(w,v)),harm10=bool(m['nmse']>1.1*base+1e-6)))
                # Correct projection should not increase distance to a feasible true reference.
                raw=next(q for q in saved if q['method']==arm);proj=next(q for q in saved if q['method']==arm+'_PROJECTED');ensure(proj['measurement_nmse']<1e-6 and proj['nmse']<=raw['nmse']+max(1e-5,raw['nmse']*1e-4),'Projection consistency or nonexpansiveness failed '+r['case_id']);st.put(key,saved);st.tick()
            rows.extend(saved)
            if (i+1)%20==0 or i+1==len(pl):print('[EVAL]',arm,i+1,len(pl),flush=True)
    eval_sec=time.monotonic()-eval_start;weight=st.out/f'{arm}_weights.pth';b.atomic_torch(weight,dict(schema=p.SCHEMA,identity=st.id,arm=arm,steps=steps,width=width,model={k:v.detach().cpu() for k,v in net.state_dict().items()}));man=dict(arm=arm,identity=st.id,filename=weight.name,sha256=sha(weight),parameters=sum(t.numel() for t in net.parameters()));write_json(st.out/'model_manifest.json',man);write_json(st.out/'training_history.json',hist);write_json(st.out/'training_draws.json',dict(init_sha=init_sha,draws=draws,draws_sha=digest(draws)))
    audit=dict(schema=p.SCHEMA,arm=arm,test_used=False,privileged=True,actual_music=not synthetic,train_steps=steps,train_sec_this_attempt=train_sec,eval_sec_this_attempt=eval_sec,worker_elapsed_sec_this_attempt=time.monotonic()-start_time,peak_allocated_bytes=int(torch.cuda.max_memory_allocated(dev)) if dev.type=='cuda' else None,peak_reserved_bytes=int(torch.cuda.max_memory_reserved(dev)) if dev.type=='cuda' else None,visible_device=os.environ.get('CUDA_VISIBLE_DEVICES',''),resume_step=begin,observability='fixed local directions; exact for restricted tilewise model, finite differences for clip')
    write_json(st.out/'audit.json',audit);report=st.finish(rows,pl,{k:st.out/k for k in ('model_manifest.json','training_history.json','training_draws.json','audit.json')});modelzip=Path(cfg['WORK_ROOT'])/f'{st.out.name}_{st.ident["run_uuid"][:8]}_models.zip';b.zip_atomic(modelzip,{weight.name:weight,'model_manifest.json':st.out/'model_manifest.json','run_identity.json':st.idfile});result=dict(report=str(report),models=str(modelzip),snapshot=str(st.latest),identity=st.id,arm=arm);write_json(Path(cfg['CONTROL_DIR'])/f'worker_{slot}_result.json',result);print('[WORKER COMPLETE]',result,flush=True)

def read_report(path):
    with zipfile.ZipFile(path) as z:
        ensure(z.testzip() is None,'CRC failure');mark=json.loads(z.read('NEXT_COMPLETE.json'));ensure(mark['status']=='COMPLETE','Incomplete worker');
        for k,v in mark['files'].items():ensure(hashlib.sha256(z.read(k)).hexdigest()==v,'Report SHA mismatch '+k)
        import io
        df=pd.read_csv(io.BytesIO(z.read('case_metrics.csv')));ident=json.loads(z.read('run_identity.json'));ensure(digest(ident)==mark['identity'] and digest(ident['protocol'])==mark['protocol_id'],'Run identity mismatch');pl=json.loads(z.read('plan.json'));ensure(digest(pl)==ident['protocol']['plan_sha'] and len(pl)==mark['cases'],'Plan mismatch');expected={'COPY','KNOWN_MINNORM','COPY_PROJECTED',ident['protocol']['arm'],ident['protocol']['arm']+'_PROJECTED',ident['protocol']['arm']+'_WRONG_GAIN'}
        if ident['protocol']['arm']=='ORACLE_LRR':expected|={'ORACLE_LRR_NEUTRAL','ORACLE_LRR_PERMUTE'}
        ensure(len(df)==len(pl)*len(expected)==mark['rows'] and not df.duplicated(['case_id','method']).any(),'Wrong report coverage');ensure(set(zip(df.case_id,df.method))=={(r['case_id'],m) for r in pl for m in expected},'Unexpected case/method');ensure(np.isfinite(df[['nmse','measurement_nmse','ambiguous_nmse','observed_nmse']].to_numpy()).all(),'Nonfinite metrics')
        return df,ident,pl,json.loads(z.read('training_draws.json')),json.loads(z.read('model_manifest.json')),json.loads(z.read('audit.json'))
def verify_model(path,manifest,ident):
    with zipfile.ZipFile(path) as z:
        ensure(z.testzip() is None,'Model CRC');ensure(json.loads(z.read('model_manifest.json'))==manifest and json.loads(z.read('run_identity.json'))==ident,'Model identity mismatch');ensure(hashlib.sha256(z.read(manifest['filename'])).hexdigest()==manifest['sha256'],'Weight SHA mismatch');import io
        model=torch.load(io.BytesIO(z.read(manifest['filename'])),map_location='cpu',weights_only=True);ensure(model['identity']==manifest['identity']==digest(ident) and model['arm']==manifest['arm'] and model['steps']==ident['protocol']['steps'],'Weight payload mismatch');net=p.Restorer(model['width']);net.load_state_dict(model['model'],strict=True);ensure(all(torch.isfinite(t).all().item() for t in net.state_dict().values()),'Nonfinite weights')
def bootstrap(a,b,seed=882,metric='nmse'):
    # Paired source bootstrap. Positive is improvement of b over a.
    q=a[['case_id','track',metric]].merge(b[['case_id',metric]],on='case_id',validate='one_to_one',suffixes=('_a','_b'));ensure(len(q)==len(a)==len(b) and len(q)>0,'Pair mismatch');t=q.groupby('track')[[metric+'_a',metric+'_b']].mean().to_numpy();r=np.random.default_rng(seed);sel=r.integers(0,len(t),size=(10000,len(t)));z=t[sel].mean(1);rel=(z[:,0]-z[:,1])/np.maximum(z[:,0],1e-12)*100
    return dict(mean_a=float(t[:,0].mean()),mean_b=float(t[:,1].mean()),relative_reduction_pct=float(100*(t[:,0].mean()-t[:,1].mean())/max(t[:,0].mean(),1e-12)),ci95_low=float(np.quantile(rel,.025)),ci95_high=float(np.quantile(rel,.975)),sources=len(t))
def merge(cfg,results,telemetry):
    rec=[read_report(q['report']) for q in results];a,ia,pa,da,ma,aa=rec[0];c,ic,pc,dc,mc,ac=rec[1]
    ensure([ia['protocol']['arm'],ic['protocol']['arm']]==list(p.ARMS),'Wrong arm pair');ensure({k:v for k,v in ia['protocol'].items() if k not in ('job','arm','device')}=={k:v for k,v in ic['protocol'].items() if k not in ('job','arm','device')},'Matched training protocol mismatch');ensure(pa==pc and da==dc,'Plan, initialization or training draw mismatch');verify_model(results[0]['models'],ma,ia);verify_model(results[1]['models'],mc,ic)
    baseline=['COPY','KNOWN_MINNORM','COPY_PROJECTED'];k=['case_id','method'];ab=a[a.method.isin(baseline)].sort_values(k).reset_index(drop=True);cb=c[c.method.isin(baseline)].sort_values(k).reset_index(drop=True)
    checks=['case_id','track','operator','method','gt_sha','input_sha','oracle_dist_sha','oracle_obs_sha'];ensure(ab[checks].equals(cb[checks]),'CPU waveform/teacher parity mismatch');numeric=['nmse','observed_nmse','ambiguous_nmse','measurement_nmse','log_spectral_mae','peak','correction_nmse'];ensure(np.allclose(ab[numeric],cb[numeric],rtol=1e-6,atol=1e-8),'Baseline numerical parity');df=pd.concat([a,c[~c.method.isin(baseline)]],ignore_index=True);ensure(len(df)==len(pa)*11 and not df.duplicated(k).any(),'Merged coverage mismatch');df['is_ambiguous']=df['ambiguous_reference_energy']>1e-6
    cols=['nmse','observed_nmse','ambiguous_nmse','measurement_nmse','log_spectral_mae','correction_nmse','harm10','delta_vs_raw'];deg=df[df.regime!='identity'];amb=deg[deg.is_ambiguous];group=deg.groupby('method')[cols].mean();byop=df.groupby(['operator','method'])[cols].mean().reset_index();compare=bootstrap(deg[deg.method=='ORACLE_DIST'],deg[deg.method=='ORACLE_LRR']);comparisons=[dict(contrast='LRR_vs_DIST',scope='all_degraded',metric='nmse',**compare)]
    for arm in p.ARMS:
        for baseline_method,method,scope,source in [(arm,arm+'_PROJECTED','all_degraded',deg),('KNOWN_MINNORM',arm+'_PROJECTED','ambiguous_only',amb),('COPY_PROJECTED',arm+'_PROJECTED','ambiguous_only',amb),(arm+'_PROJECTED',arm+'_WRONG_GAIN','all_degraded',deg)]:
            metric='ambiguous_nmse' if scope=='ambiguous_only' else 'nmse';comparisons.append(dict(contrast=method+'_vs_'+baseline_method,scope=scope,metric=metric,**bootstrap(source[source.method==baseline_method],source[source.method==method],metric=metric)))
    screen=dict(schema=p.SCHEMA,mode=cfg['MODE'],single_seed=int(cfg['SEED']),oracle_LRR_screen=bool(compare['relative_reduction_pct']>=5 and compare['ci95_low']>0),projection_correct_operator_verified=bool(df[df.method.str.endswith('_PROJECTED')].measurement_nmse.max()<1e-6),note='Single-seed privileged pilot only. Projection correctness is mathematical control, not blind restoration success. A null result does not prove observability can never help; no C2 promotion without confirmatory evidence.')
    for arm in p.ARMS:
        qs=[q for q in comparisons if q['contrast'] in (arm+'_PROJECTED_vs_KNOWN_MINNORM',arm+'_PROJECTED_vs_COPY_PROJECTED')];ensure(len(qs)==2,'Missing ambiguity contrasts');screen[arm+'_ambiguous_prior_screen']=bool(all(q['relative_reduction_pct']>=5 and q['ci95_low']>0 for q in qs))
    root=Path(cfg['WORK_ROOT'])/('TRACE_C1R_'+cfg['MODE']+'_MERGED_'+digest([ia,ic])[:12]);root.mkdir(parents=True,exist_ok=True);atomic_csv(df,root/'case_metrics.csv');atomic_csv(group.reset_index(),root/'summary_degraded.csv');atomic_csv(byop,root/'by_operator.csv');atomic_csv(amb.groupby('method')[cols].mean().reset_index(),root/'summary_ambiguous.csv');atomic_csv(pd.DataFrame(comparisons),root/'paired_bootstrap.csv');write_json(root/'SCREEN.json',screen);write_json(root/'plan.json',pa);write_json(root/'merge_audit.json',dict(identities=[ia,ic],audit=[aa,ac],training_draws_sha=da['draws_sha'],init_sha=da['init_sha'],models_verified=True,rows=len(df),cases=len(pa),telemetry=telemetry,snapshots=[q['snapshot'] for q in results]));files={f.name:f for f in root.iterdir() if f.is_file() and f.name!='COMPLETE.json'};write_json(root/'COMPLETE.json',dict(schema=p.SCHEMA,mode=cfg['MODE'],status='COMPLETE',cases=len(pa),rows=len(df),files={k:sha(v) for k,v in files.items()}));files['COMPLETE.json']=root/'COMPLETE.json';dest=root.with_name(root.name+'_reports.zip');b.zip_atomic(dest,files)
    # Combined model archive preserves each original ZIP, rather than renaming weights.
    b.zip_atomic(root.with_name(root.name+'_models.zip'),{Path(q['models']).name:Path(q['models']) for q in results});b.zip_atomic(root.with_name(root.name+'_snapshots.zip'),{f'worker_{i}_snapshot.zip':Path(q['snapshot']) for i,q in enumerate(results)});print(group.to_string(),flush=True);print(pd.DataFrame(comparisons).to_string(index=False),flush=True);print('[SCREEN]',screen,flush=True);print('[MERGED]',dest,flush=True);return dest
@torch.no_grad()
def cpu_audit(cfg):
    sr=44100;block=4410;n=88200;torch.set_num_threads(int(cfg['CPU_THREADS']));tracks,split,dh=b.load_data(cfg,read_json(HERE/'reference_contract_b2.json'),sr,validation_only=True);pl=plan(split,'PILOT',sr,n)
    contract=dict(schema=p.SCHEMA,mode='CPU_R64',job=-1,code_id=cfg['CODE_ID'],data_sha=dh,plan_sha=digest(pl),versions=runtime_versions(),device='CPU',samples=n,block=block,scope='restricted noiseless operator known exactly or wrong gain')
    cc=dict(cfg,RESTORE_SNAPSHOT=cfg.get('RESTORE_CPU',''));st=Store(cc,'TRACE_C1R_A_CPU_R64',contract);rows=[]
    for i,r in enumerate(pl):
        key=f'case_{i:04d}';saved=st.get(key)
        if saved is None:
            g=torch.from_numpy(patch(tracks,r['track'],r['start'],n)[None]);s=r['spec'];y=p.forward(g,s,block,sr);mn=p.project(torch.zeros_like(y),y,s,block,sr);wrong=p.project(torch.zeros_like(y),y,p.wrong_gain(s),block,sr);proj=p.project(y,y,s,block,sr);wrong_proj=p.project(y,y,p.wrong_gain(s),block,sr)
            waves={'COPY':y,'KNOWN_MINNORM':mn,'COPY_PROJECTED':proj,'WRONG_GAIN_MINNORM':wrong,'COPY_WRONG_GAIN':wrong_proj,'COPY_WRONG_GAIN_RELAXED':.5*y+.5*wrong_proj};saved=[]
            for method,w in waves.items():saved.append(dict(case_id=r['case_id'],track=r['track'],operator=s['name'],regime=s['regime'],method=method,input_sha=arrhash(y),gt_sha=arrhash(g),**p.metrics(w,g,y,s,block,sr)))
            st.put(key,saved);st.tick()
        rows.extend(saved)
        if (i+1)%20==0 or i+1==len(pl):print('[CPU EVAL]',i+1,len(pl),flush=True)
    df=pd.DataFrame(rows);summary=df.groupby(['operator','method'])[['nmse','observed_nmse','ambiguous_nmse','measurement_nmse']].mean().reset_index();atomic_csv(summary,st.out/'by_operator.csv');return st.finish(rows,pl,{'by_operator.csv':st.out/'by_operator.csv'})

if __name__=='__main__':worker(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2],int(sys.argv[3]))
