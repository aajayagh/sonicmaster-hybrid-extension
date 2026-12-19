"""Frozen-weight TRACE-B2 post evaluation. No training or test-set access."""
import os, sys, json, math, io, time, hashlib, zipfile, platform
from pathlib import Path
from collections import defaultdict
import numpy as np
import pandas as pd
import torch
import soundfile as sf
from scipy import signal
from skimage.metrics import structural_similarity
import librosa
import trace_b2 as b
import r64_generator as gen
SCHEMA='TRACE-B2-POST-v1'
BASE=tuple(b.METHODS)
DIAG=('UNIFIED_FIRST_PASS','UNIFIED_ZERO_RESIDUAL','UNIFIED_MISMATCHED_CODE','UNIFIED_TRANSFER_CODE')
REPLAY=BASE+DIAG
M19=('COPY44','COPY16','CLEAN16_CEILING')+BASE[1:]
KINDS=tuple(k for k in gen.KINDS if k!='real_room')
COMP={'mixed2':('muddiness','compression'),'mixed3':('clipping','destereo','volume'),'mono':('destereo',)}
# Locked explicit R64-inspired analysis bands. Not authors' official metric implementation.
BANDS=[(0,80),(80,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,22051)]
EQ=dict(gen.EQ)
EPS=1e-12

def hraw(x):return hashlib.sha256(x).hexdigest()
def jsonraw(x):return json.loads(x)
def arrays_hash(x):return hraw(np.ascontiguousarray(x,dtype='<f4').tobytes())
def assert_ok(cond,msg):
    if not cond:raise RuntimeError(msg)

def bundles(root, marker, schema, id_key='identity'):
    """Handle flat/extracted dirs, renamed archives and nested dataset ZIPs. Verify member hashes before use."""
    root=Path(root); found={}
    def add(m,read,where,archive_sha=None):
        if m.get('schema')!=schema:return
        files=m.get('files',{});assert_ok(bool(files),'Missing manifest files '+where)
        blob={}
        for n,h in files.items():
            assert_ok(Path(n).name==n,'Unsafe manifest name '+n)
            raw=read(n);assert_ok(hraw(raw)==h,'Hash mismatch '+where+'/'+n);blob[n]=raw
        ident=m[id_key]; fingerprint=b.digest(m)
        if ident in found:assert_ok(found[ident][0]==fingerprint,'Conflicting manifests '+ident)
        else:found[ident]=(fingerprint,m,blob,where,archive_sha)
        if archive_sha and not found[ident][4]:found[ident]=(fingerprint,m,blob,where,archive_sha)
    for p in sorted(root.rglob(marker)):
        if marker=='model_manifest.json' and (p.parent/'TRACE_B2_COMPLETE.json').is_file() and not (p.parent/'DIRECT_weights.pth').is_file():continue
        add(jsonraw(p.read_bytes()),lambda n:(p.parent/n).read_bytes(),str(p.parent))
    def walk(z,where,depth=0,archive_sha=None):
        assert_ok(depth<=3,'Too many archive levels '+where)
        names=z.namelist(); name_set=set(names)
        for n in names:
            if Path(n).name==marker:
                pre=n[:-len(marker)]
                if marker=='model_manifest.json' and pre+'TRACE_B2_COMPLETE.json' in name_set and pre+'DIRECT_weights.pth' not in name_set:continue
                add(jsonraw(z.read(n)),lambda k:z.read(pre+k),where+'!'+pre,archive_sha if not pre else None)
        # Only recurse small ZIP containers; individual model archives are bounded.
        for inf in z.infolist():
            if inf.filename.lower().endswith('.zip') and inf.file_size<512*1024**2:
                raw=z.read(inf); 
                with zipfile.ZipFile(io.BytesIO(raw)) as sub:walk(sub,where+'!'+inf.filename,depth+1,hraw(raw))
    for p in sorted(root.rglob('*.zip')):
        with zipfile.ZipFile(p) as z:
            # Ignore unrelated files, including large datasets with no nested reports.
            walk(z,str(p),archive_sha=b.sha(p) if p.stat().st_size<512*1024**2 else None)
    return list(found.values())

def load_job(cfg,contract,device):
    root=cfg['INPUT_ROOT'];job=int(cfg['JOB_ID']);mode=cfg['MODE'];oldschema=b.SCHEMA
    reports=bundles(root,'TRACE_B2_COMPLETE.json',oldschema)
    rr=[r for r in reports if r[1]['job_id']==job and jsonraw(r[2]['run_identity.json'])['common']['mode']==mode]
    assert_ok(len(rr)==1,'Need exactly one complete B2 report for job '+str(job)+' mode '+mode)
    _,mark,rep,where,_=rr[0];ident=jsonraw(rep['run_identity.json']);common=ident['common'];identity=b.digest(ident)
    assert_ok(identity==mark['identity'] and b.digest(common)==mark['common_id'] and mark['status']=='JOB_COMPLETE' and not mark['test_used'] and not common['test_used'],'Report identity/status mismatch')
    assert_ok(common['source_sha256']==b.sha(Path(b.__file__)),'B2 runtime source mismatch; use exact B2 release')
    assert_ok(common['reference_contract']==contract and ident['seed']==b.JOBS[job][0] and ident['holdout']==list(b.JOBS[job][1]),'Contract/job mismatch')
    assert_ok(common['mode']==mode and common['variants']==list(BASE),'Variant mismatch')
    if mode=='FULL':assert_ok(common['updates']==2000 and common['sr']==16000 and common['samples']==32768 and common['width']==24 and common['embedding']==32,'Not the FULL B2 protocol')
    history=jsonraw(rep['training_history.json']);assert_ok(set(history)==set(BASE[1:]) and all(v and v[-1]['step']==common['updates'] for v in history.values()),'Training incomplete')
    plan=jsonraw(rep['eval_plan.json']);assert_ok(b.digest(plan)==common['eval_plan_sha'] and len(plan)==mark['cases'] and mark['rows']==len(plan)*len(BASE),'Plan mismatch')
    models=bundles(root,'model_manifest.json',oldschema)
    mm=[r for r in models if r[1]['identity']==identity];assert_ok(len(mm)==1,'Attach matching B2 models ZIP for job '+str(job))
    _,manifest,weights,mwhere,zipsha=mm[0]
    assert_ok(manifest==jsonraw(rep['model_manifest.json']) and jsonraw(weights['run_identity.json'])==ident,'Model/report pairing mismatch')
    if zipsha:assert_ok(zipsha==mark['model_zip_sha256'],'Original model ZIP hash mismatch')
    sr,n,w,d=[common[k] for k in ('sr','samples','width','embedding')]
    assert_ok(manifest['architecture']==dict(width=w,embedding=d,sample_rate=sr,patch_samples=n),'Architecture mismatch')
    loaded={}
    for name in BASE[1:]:
        state=torch.load(io.BytesIO(weights[name+'_weights.pth']),map_location=device,weights_only=True)
        assert_ok(state['identity']==identity and state['method']==name,'Weight identity mismatch '+name)
        model=b.Shared(w,d,name,sr).to(device);model.load_state_dict(state['model'],strict=True);model.eval();loaded[name]=model
    df=pd.read_csv(io.BytesIO(rep['case_metrics.csv']));assert_ok(len(df)==mark['rows'] and not df.duplicated(['case_id','method']).any(),'Original metric coverage mismatch')
    print('[B2 WEIGHTS PASS]',job,identity[:12],where,mwhere,flush=True)
    return ident,loaded,plan,df

def dataset_dir(cfg,contract):
    root=Path(cfg['INPUT_ROOT']);override=cfg.get('DATA_OVERRIDE','');dirs=[Path(override)] if override else sorted({p.parent for p in root.rglob('restoration64_manifest.json')})
    for d in dirs:
        if b.digest(b.readj(d/'restoration64_manifest.json'))==contract['manifest_sha256'] and b.sha(d/'metadata.csv')==contract['metadata_sha256'] and b.sha(d/'degradation_generator.py')==contract['generator_sha256']:return d
    raise RuntimeError('Exact Restoration64 dataset not found')

def fullband_tracks(cfg,contract,split,tracks,sr):
    if cfg['MODE']=='SYNTHETIC':return {k:resample(tracks[k],sr,44100) for k in split['validation']}
    d=dataset_dir(cfg,contract);meta=pd.read_csv(d/'metadata.csv').set_index('track',verify_integrity=True);out={}
    for k in split['validation']:
        p=d/'ground_truth'/f'{k}.wav';assert_ok(b.sha(p)==str(meta.loc[k,'wav_sha256']),'Fullband WAV hash mismatch')
        x,s=sf.read(p,dtype='float32',always_2d=True);assert_ok(s==44100 and x.shape==(90*s,2) and np.isfinite(x).all(),'Fullband WAV format')
        out[k]=x.T.copy()
    return out

def resample(x,s,t):
    if s==t:return x.copy()
    d=math.gcd(s,t);return signal.resample_poly(x,t//d,s//d,axis=-1).astype(np.float32)
def fitlen(x,n):return x[...,:n] if x.shape[-1]>=n else np.pad(x,((0,0),(0,n-x.shape[-1])))
def rms(x):return np.sqrt(np.mean(np.square(x,dtype=np.float64)))
def nmse(x,y):return float(np.mean(np.square(x-y,dtype=np.float64))/max(np.mean(np.square(y,dtype=np.float64)),1e-8))

# Metric definitions: exact frame RMS geometry from paper; explicit conventions for otherwise under-specified settings.
# Mono onset envelope via librosa, per-channel averaged power STFT, six modulation bands and 8 spectral bands.
MEL={}
def features(x,sr):
    assert_ok(x.ndim==2 and x.shape[0]==2 and np.isfinite(x).all(),'Invalid metric waveform')
    nfft=2048; hop=512
    if x.shape[-1]<nfft:x=np.pad(x,((0,0),(0,nfft-x.shape[-1])))
    f,_,st=signal.stft(x,fs=sr,nperseg=nfft,noverlap=nfft-hop,boundary=None,padded=False,axis=-1)
    p=np.abs(st)**2;power=p.mean((0,2),dtype=np.float64);total=max(power.sum(),EPS)
    bands=np.array([power[(f>=a)&(f<c)].sum()/total for a,c in BANDS]);en=np.sqrt(p.sum(1)+EPS);mod=np.abs(np.fft.rfft(en-en.mean(-1,keepdims=True),axis=-1))**2;mf=np.fft.rfftfreq(en.shape[-1],hop/sr);mb=np.array([mod[:,(mf>=a)&(mf<c)].sum() for a,c in ((.1,1),(1,2),(2,4),(4,8),(8,16),(16,32))]);mb/=max(mb.sum(),EPS)
    fr=np.lib.stride_tricks.sliding_window_view(x,2048,axis=-1)[:,::1024,:];rv=np.sqrt(np.mean(fr*fr,axis=-1,dtype=np.float64))
    if sr not in MEL:MEL[sr]=librosa.filters.mel(sr=sr,n_fft=nfft,n_mels=128,dtype=np.float32)
    mel=(MEL[sr]@p.mean(0)).clip(EPS);logmel=10*np.log10(mel);onset=float(librosa.onset.onset_strength(S=logmel,sr=sr,hop_length=hop).mean())
    flat=float((np.exp(np.log(p+EPS).mean(axis=1))/(p.mean(axis=1)+EPS)).mean())
    return dict(bands=bands,mod=mb,compression=float(rv.std(axis=-1).mean()),punch=onset,clipping=flat,volume=rms(x),destereo=rms((x[0]-x[1])*.5)/max(rms(x.mean(0)),1e-8),mel=mel,logmel=logmel)
def errors(a,g,sr):
    u,v=a['bands'],g['bands'];cos=float(1-np.clip(u@v/max(np.linalg.norm(u)*np.linalg.norm(v),EPS),-1,1));e={k:float(abs(u[ids].sum()-v[ids].sum())) if (k!='airiness' or sr>16000) else None for k,ids in EQ.items()}
    e.update(microphone=cos,xband=cos)
    for k in ('compression','punch','clipping','volume','destereo'):e[k]=float(abs(a[k]-g[k]))
    for k in ('small_room','big_room','mixed_room','real_room'):e[k]=float(np.linalg.norm(a['mod']-g['mod']))
    # Defined here, not claimed as official SonicMaster implementation.
    am,gm=a['mel'].mean(1,dtype=np.float64)+EPS,g['mel'].mean(1,dtype=np.float64)+EPS;am/=am.sum();gm/=gm.sum();kl=float((gm*np.log(gm/am)).sum())
    ar,gr=a['logmel'],g['logmel'];dr=max(float(max(ar.max(),gr.max())-min(ar.min(),gr.min())),1e-6);win=min(7,min(ar.shape));win=win if win%2 else win-1
    ssim=float(structural_similarity(gr,ar,data_range=dr,win_size=win)) if win>=3 else None
    return e,max(0.,kl),ssim

def metric_row(y,g,sr,gfeat=None):
    assert_ok(y.shape==g.shape,'Metric waveform shape mismatch');gfeat=gfeat or features(g,sr);err,kl,ssim=errors(features(y,sr),gfeat,sr);return {'NMSE':nmse(y,g),'KL_mel':kl,'SSIM_logmel':ssim,'peak':float(np.abs(y).max()),**{'err_'+k:v for k,v in err.items()}}

@torch.no_grad()
def restore(m,x,z=None,style='NORMAL'):
    if style=='NORMAL':return m.restore(x)[0]
    z=m.encoder(x) if z is None else z
    p=m.inverse(torch.cat([x,x,torch.zeros_like(x)],1),z)
    if style=='FIRST':return p
    err=torch.zeros_like(p) if style=='ZERO' else (x-m.forward_model(p,z))*m.reliability(x,z)*m.confidence(z)[:,None,None]
    return m.inverse(torch.cat([p,x,err],1),z)

def simulate_one(tracks,r,sr,n,device,donor=False):
    k,s=('donor','donor_start') if donor else ('track','start');g=torch.from_numpy(b.get_patch(tracks,r[k],r[s],n).copy())[None].to(device);params=[torch.tensor([p],device=device,dtype=torch.float32) for p in r['params']];x=b.simulate(g,r['chain'],params,sr,r['regime']);return g,x

def append_unit(out,case,rows):b.atomic_json(out/'units'/f'{case}.json',rows)

def replay(cfg,ident,models,tracks,plan,old,device,out):
    sr,n=[ident['common'][k] for k in ('sr','samples')];m=models['UNIFIED'];rows=[];codes={};old=old.set_index(['case_id','method'],verify_integrity=True);diffmax=0.
    with torch.no_grad():
        for r in plan:
            _,x=simulate_one(tracks,r,sr,n,device);codes[r['case_id']]=m.encoder(x).cpu()
        for i,r in enumerate(plan):
            g,x=simulate_one(tracks,r,sr,n,device);_,donor=simulate_one(tracks,r,sr,n,device,True);other=next(plan[(i+j)%len(plan)] for j in range(1,len(plan)) if plan[(i+j)%len(plan)]['chain']!=r['chain']);zg=m.encoder(donor);zb=codes[other['case_id']].to(device)
            variants={'COPY':x,**{k:restore(v,x) for k,v in models.items()},'UNIFIED_FIRST_PASS':restore(m,x,style='FIRST'),'UNIFIED_ZERO_RESIDUAL':restore(m,x,style='ZERO'),'UNIFIED_MISMATCHED_CODE':restore(m,x,zb,'OTHER'),'UNIFIED_TRANSFER_CODE':restore(m,x,zg,'OTHER')}
            gg=g[0].cpu().numpy();xx=x[0].cpu().numpy();gf=features(gg,sr);base=nmse(xx,gg);one=[]
            for method,y in variants.items():
                yy=y[0].cpu().numpy();mr=metric_row(yy,gg,sr,gf);o=None
                if method in BASE:
                    o=float(old.loc[(r['case_id'],method),'NMSE']);err=abs(mr['NMSE']-o);diffmax=max(diffmax,err);assert_ok(err<=2e-5+2e-3*abs(o),'B2 replay parity failed '+r['case_id']+' '+method+' '+str((mr['NMSE'],o)))
                one.append(dict(job_id=ident['job_id'],case_id=r['case_id'],track=r['track'],regime=r['regime'],chain='+'.join(r['chain']) or 'clean',method=method,old_NMSE=o,copy_NMSE=base,harm10=bool(mr['NMSE']>1.1*base+1e-8) if r['chain'] else None,input_sha=arrays_hash(xx),**mr))
            append_unit(out,'R_'+r['case_id'],one);rows.extend(one)
            if (i+1)%24==0 or i+1==len(plan):print('[REPLAY]',i+1,len(plan),'max abs NMSE diff',diffmax,flush=True)
    return pd.DataFrame(rows),diffmax

def m19_plan(keys,mode,real_hash):
    ks=list(KINDS)+(['real_room'] if real_hash else [])+['mono','mixed2','mixed3'];sevs=(1,2,3)
    if mode=='SYNTHETIC':ks=['brightness','airiness','small_room','clipping','mono','mixed3']+(['real_room'] if real_hash else []);sevs=(2,);keys=keys[:2]
    rows=[]
    for j,k in enumerate(ks+['clean']):
        for sev in ((0,) if k=='clean' else sevs):
            for i,t in enumerate(keys):rows.append(dict(case_id=f'M_{j:02d}_{sev}_{i:02d}_{t}',track=t,kind=k,severity=sev,seed=715019+j*100003+sev*1009+i))
    return rows

@torch.no_grad()
def overlap(m,x,n,device):
    length=x.shape[-1];hop=n//2;starts=list(range(0,max(1,length-n+1),hop));last=max(0,length-n)
    if starts[-1]!=last:starts.append(last)
    win=np.maximum(np.hanning(n).astype(np.float64),1e-3);out=np.zeros((2,length),np.float64);den=np.zeros(length,np.float64)
    for j in range(0,len(starts),4):
        ss=starts[j:j+4];batch=torch.from_numpy(np.stack([fitlen(x[:,s:s+n],n) for s in ss])).to(device);pred=restore(m,batch).cpu().numpy()
        for s,p in zip(ss,pred):
            l=min(n,length-s);out[:,s:s+l]+=p[:,:l]*win[:l];den[s:s+l]+=win[:l]
    return (out/den.clip(1e-10)).astype(np.float32)

def m19_eval(cfg,ident,models,full,plan,device,out):
    sr,n=[ident['common'][k] for k in ('sr','samples')];rows=[];isreal=cfg['MODE']=='FULL';dur=10 if isreal else 1;context=30 if isreal else 3;S=44100
    # Degrade on longer context first (same R64 generator); score the center excerpt only.
    cache={}
    for i,r in enumerate(plan):
        t,k,sev=r['track'],r['kind'],r['severity'];a=full[t];mid=a.shape[-1]//2;start=mid-context*S//2;g=np.ascontiguousarray(a[:,start:start+context*S]);assert_ok(g.shape[-1]==context*S,'Context length mismatch')
        x,params=gen.degrade(g,k,sev,r['seed']);off=(context-dur)*S//2;g=g[:,off:off+dur*S].copy();x=x[:,off:off+dur*S].copy();gl=resample(g,S,sr);xl=resample(x,S,sr)
        lift=lambda a:fitlen(resample(a,sr,S),g.shape[-1]);gf=features(g,S);glf=features(gl,sr);base44=nmse(x,g);base16=nmse(xl,gl);one=[]
        variants={'COPY44':(x,xl),'COPY16':(lift(xl),xl),'CLEAN16_CEILING':(lift(gl),gl)}
        variants.update({key:(None,overlap(m,xl,n,device)) for key,m in models.items()})
        comps=COMP.get(k,(k,)) if k!='clean' else ()
        for method,(y,yl) in variants.items():
            if y is None:y=lift(yl)
            a44=metric_row(y,g,S,gf);a16=metric_row(yl,gl,sr,glf);a44={key+'_44':v for key,v in a44.items()};a16={key+'_16':v for key,v in a16.items()};a16['err_airiness_16']=None
            one.append(dict(job_id=ident['job_id'],case_id=r['case_id'],track=t,kind=k,severity=sev,method=method,components='+'.join(comps),input_sha=arrays_hash(x),input16_sha=arrays_hash(xl),gt_sha=arrays_hash(g),copy_NMSE_44=base44,copy_NMSE_16=base16,params_json=json.dumps(params,sort_keys=True),**a44,**a16))
        append_unit(out,r['case_id'],one);rows.extend(one)
        if (i+1)%12==0 or i+1==len(plan):print('[M19]',i+1,len(plan),k,sev,flush=True)
    return pd.DataFrame(rows)

def run(cfg,contract):
    t=time.monotonic();mode=cfg['MODE'];assert_ok(mode in ('FULL','SYNTHETIC'),'Invalid mode');torch.set_num_threads(int(cfg.get('CPU_THREADS',2)))
    device=b.preflight(cfg); # import/functional preflight, before touching data
    zz=np.random.default_rng(1).normal(size=(2,4096)).astype(np.float32)*.01;assert_ok(np.isfinite(metric_row(zz,zz,44100)['KL_mel']),'Metric preflight failed')
    assert_ok(b.sha(Path(gen.__file__))==contract['generator_sha256'],'Embedded R64 generator mismatch')
    ident,models,plan,old=load_job(cfg,contract,device);sr,n=[ident['common'][k] for k in ('sr','samples')]
    tracks,split,data_hash=b.synthetic_data(sr) if mode=='SYNTHETIC' else b.load_data(cfg,contract,sr)
    assert_ok(data_hash==ident['common']['data_hash'] and split==ident['common']['split'],'Training dataset parity mismatch')
    assert_ok(b.digest(b.make_eval(tracks,split['validation'],n,sr,mode))==b.digest(plan),'Replay plan parity mismatch')
    ir=cfg.get('REAL_IR_PATH','');ih=cfg.get('REAL_IR_SHA256','');assert_ok(bool(ir)==bool(ih),'Provide both real IR path and expected SHA256 or neither')
    if ir:
        assert_ok(b.sha(ir)==ih,'Measured IR SHA256 mismatch');a,s=sf.read(ir,dtype='float32',always_2d=True);assert_ok(s==44100 and a.shape[1] in (1,2) and np.isfinite(a).all() and np.any(a!=0),'Measured IR must be nonzero, 44.1kHz mono/stereo');gen.IR_PATH=str(ir)
    else:gen.IR_PATH=''
    mp=m19_plan(split['validation'],mode,ih);full=fullband_tracks(cfg,contract,split,tracks,sr)
    common=dict(schema=SCHEMA,mode=mode,b2_common_id=b.digest(ident['common']),source=b.sha(Path(__file__)),data_hash=data_hash,replay_plan_sha=b.digest(plan),m19_plan_sha=b.digest(mp),real_ir_sha=ih,metric_version='R64-M19-proxy-v1',sr=sr,patch_samples=n,test_used=False,versions={k:__import__(k).__version__ for k in ('numpy','scipy','librosa','skimage','soundfile','torch')})
    info=dict(common=common,job_id=ident['job_id'],b2_identity=b.digest(ident));identity=b.digest(info);out=Path(cfg['WORK_ROOT'])/f'TRACE_B2_POST_{mode}_J{ident["job_id"]}_{identity[:10]}';assert_ok(not out.exists(),'Use fresh WORK_ROOT; no automatic resume');out.mkdir(parents=True);b.atomic_json(out/'run_identity.json',info);b.atomic_json(out/'replay_plan.json',plan);b.atomic_json(out/'m19_plan.json',mp)
    rp,err=replay(cfg,ident,models,tracks,plan,old,device,out);me=m19_eval(cfg,ident,models,full,mp,device,out)
    for df,pl,methods in ((rp,plan,REPLAY),(me,mp,M19)):
        assert_ok(len(df)==len(pl)*len(methods) and not df.duplicated(['case_id','method']).any(),'Output coverage error')
    rp.to_csv(out/'replay_metrics.csv',index=False);me.to_csv(out/'m19_metrics.csv',index=False);b.atomic_json(out/'audit.json',dict(max_replay_abs_NMSE_error=err,real_ir_included=bool(ih),seconds=time.monotonic()-t,replay_cases=len(plan),m19_cases=len(mp),per_case_atomic=True,train_updates=0))
    files={k:out/k for k in ('run_identity.json','replay_plan.json','m19_plan.json','replay_metrics.csv','m19_metrics.csv','audit.json')};b.atomic_json(out/'POST_COMPLETE.json',dict(schema=SCHEMA,status='COMPLETE',identity=identity,common_id=b.digest(common),job_id=ident['job_id'],files={k:b.sha(v) for k,v in files.items()}));files['POST_COMPLETE.json']=out/'POST_COMPLETE.json';final=out.parent/(out.name+'_reports.zip');b.zip_atomic(final,files);print('[COMPLETE]',final,flush=True);return final
