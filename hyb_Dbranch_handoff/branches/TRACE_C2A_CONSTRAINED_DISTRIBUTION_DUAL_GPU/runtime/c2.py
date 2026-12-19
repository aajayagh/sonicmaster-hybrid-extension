"""C2A: oracle-conditioned free-waveform conditional distribution pilot.
KVAE encoder is frozen. No decoder, SonicMaster, blind inference, or mastering claim.
All arms share the same oracle anchor, operator metadata, features, and train draws.
"""
import sys,os,json,time,math,hashlib,zipfile
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
from torch.nn import functional as F
import study as s,physics as p,trace_b2 as b
from common import digest,sha,write_json,read_json,atomic_csv,atomic_bytes,runtime_versions
from store import Store,ensure
from codec import Codec
HERE=Path(__file__).resolve().parent
ARMS=('DIRECT_CONSTR','DET_FLOW_CONSTR','STOCH_POST','STOCH_CONSTR')
JOBS=((ARMS[0],ARMS[2]),(ARMS[1],ARMS[3]))
BASE=('COPY_PROJECTED','KNOWN_MINNORM','NOISE_PROJECTED')
SUFFIX=('RAW_FIRST','PROJECTED_S0','PROJECTED_S1','PROJECTED_S2','PROJECTED_S3','PROJECTED_MEAN','WRONG_GAIN_FIRST')

def desc(spec):
    if spec['kind']=='linear':return [0,math.log(spec['gain']),spec['side'],spec['cutoff'],spec['tilt']/18,spec['delay']/.02,0,0,0]
    return [1,0,0,0,0,0,math.log(spec['pre']),math.log(spec['post']),math.log(spec['threshold']/.12)]

def free_one(v,y,spec,sr):
    if spec['kind']=='linear':
        h=p.H(spec,sr//10,sr,v.device);return p.ift(p.ft(v,sr//10)*(h.abs()<=1e-7),sr//10)
    sat=y.abs()>=torch.as_tensor(spec['threshold'],device=y.device,dtype=y.dtype)*spec['post']
    return v*sat

def qfree(v,y,specs,sr):
    return torch.cat([free_one(v[i:i+1],y[i:i+1],sp,sr) for i,sp in enumerate(specs)],0)

def feasible_one(v,y,sp,sr):
    q=free_one(v,y,sp,sr)
    if sp['kind']=='clip':q=y.sign()*(q*y.sign()).clamp_min(0)
    return q

def feasible(v,y,specs,sr):
    return torch.cat([feasible_one(v[i:i+1],y[i:i+1],sp,sr) for i,sp in enumerate(specs)],0)

def anchor(y,sp,sr):return p.project(torch.zeros_like(y),y,sp,sr//10,sr)

def scale_for(y,a):return torch.maximum(y.square().mean((1,2),keepdim=True).sqrt(),a.square().mean((1,2),keepdim=True).sqrt()).clamp_min(.03)

def math_canary(sr):
    r=torch.Generator().manual_seed(182);g=torch.randn(1,2,sr,generator=r)*.13;v=torch.randn(g.shape,generator=r)*.2;errors=[]
    for sp in p.panel():
        y=p.forward(g,sp,sr//10,sr);a=anchor(y,sp,sr);f=a+feasible_one(v-a,y,sp,sr);target=p.project(v,y,sp,sr//10,sr)
        e=float((f-target).abs().max());m=float(p.nm(p.forward(f,sp,sr//10,sr),y));ensure(e<1e-5 and m<1e-7,'Feasible parameterization mismatch '+sp['name']);errors.append(dict(kind=sp['name'],max_abs_error=e,measurement_nmse=m))
    sp=p.linear('mono',side=0);y=p.forward(g,sp,sr//10,sr);ys=p.forward(g.flip(1),sp,sr//10,sr);ensure(float((y-ys).abs().max())<1e-6,'Mono collision failed');return errors

class Model(nn.Module):
    def __init__(self,ch,w=48,pack=64):
        super().__init__();self.pack=pack
        self.x=nn.Conv1d(6*pack,w,1);self.c=nn.Conv1d(ch,w,1);self.d=nn.Linear(10,w)
        self.blocks=nn.ModuleList([nn.Sequential(nn.GroupNorm(8,w),nn.SiLU(),nn.Conv1d(w,w,3,padding=d,dilation=d),nn.SiLU(),nn.Conv1d(w,w,1)) for d in (1,2,4,8,16,32)])
        self.out=nn.Conv1d(w,2*pack,1);nn.init.zeros_(self.out.weight);nn.init.zeros_(self.out.bias)
    def forward(self,z,y,a,features,des,t):
        B,_,n=z.shape;k=self.pack;w=F.pad(torch.cat([z,y,a],1),(0,(-n)%k));L=w.shape[-1]//k
        w=w.reshape(B,6,L,k).permute(0,1,3,2).reshape(B,6*k,L)
        h=self.x(w)+F.interpolate(self.c(features),size=L,mode='linear',align_corners=False)+self.d(torch.cat([des,t[:,None]],1))[:,:,None]
        for block in self.blocks:h=h+block(h)
        return self.out(h).reshape(B,2,k,L).permute(0,1,3,2).reshape(B,2,-1)[...,:n]

def prepare_train(cfg,net,tracks,split,st,sr,synth,slot):
    # Same base draw algorithm as K2. Parallel workers encode disjoint shards,
    # then read the SAME verified cache. No redundant encoder calls in T4x2 mode.
    draws=cfg['SYNTH_CACHE'] if synth else cfg['TRAIN_CACHE'];rng=np.random.default_rng(cfg['SEED']+710);n=2*sr if synth else 4*sr
    X=[];Y=[];A=[];Z=[];S=[];meta=[];shared=Path(cfg['CONTROL_DIR'])/'shared_features';shared.mkdir(exist_ok=True);parallel=cfg['PARALLEL']
    for i in range(draws):
        k=split['fit'][i%len(split['fit'])];start=int(rng.integers(0,tracks[k].shape[-1]-n+1));sp=p.train_spec(rng,i);g=np.ascontiguousarray(tracks[k][:,start:start+n]);y=np.ascontiguousarray(p.forward(torch.from_numpy(g[None]),sp,sr//10,sr)[0].numpy());a=anchor(torch.from_numpy(y[None]),sp,sr)[0]
        info=dict(track=k,start=start,spec=sp,gt_sha=s.ah(g),input_sha=s.ah(y));key='CACHE_'+str(i);path=st.out/f'feat_{i:04d}.pt'
        X.append(torch.from_numpy(g.copy()));Y.append(torch.from_numpy(y.copy()));A.append(a);S.append(sp);meta.append(info)
        if parallel and i%2!=slot:continue
        saved=st.get(key)
        if saved:
            ensure(saved['draw']==digest(info) and path.is_file() and sha(path)==saved['sha'],'Feature cache mismatch')
        else:
            z=net.encode(y);b.atomic_torch(path,dict(z=z));st.put(key,dict(draw=digest(info),sha=sha(path)));st.tick()
        if parallel:
            dst=shared/path.name;atomic_bytes(dst,path.read_bytes());write_json(dst.with_suffix('.json'),dict(draw=digest(info),sha=sha(dst)))
        if (i+1)%12 in (0,1) or i+1==draws:print('[CACHE SHARD]',slot,i+1,draws,flush=True)
    if not synth:ensure(digest(meta)==read_json(HERE/'c2_history.json')['k2_train_draw_sha'],'K2 base training draw identity mismatch')
    for i,info in enumerate(meta):
        key='CACHE_'+str(i);path=st.out/f'feat_{i:04d}.pt';saved=st.get(key)
        if parallel:
            dst=shared/path.name;manifest=dst.with_suffix('.json');deadline=time.monotonic()+900
            while not manifest.is_file():
                ensure(time.monotonic()<deadline,'Timed out waiting for paired encoder shard');time.sleep(.5)
            m=read_json(manifest);ensure(m['draw']==digest(info) and sha(dst)==m['sha'],'Shared encoder cache hash mismatch')
            if saved:
                ensure(saved['draw']==digest(info) and path.is_file() and sha(path)==saved['sha'],'Local encoder cache mismatch')
                old=torch.load(path,map_location='cpu',weights_only=True)['z'];new=torch.load(dst,map_location='cpu',weights_only=True)['z'];ensure(s.ah(old)==s.ah(new),'Restored feature cache differs from shared shard')
            else:atomic_bytes(path,dst.read_bytes());st.put(key,dict(draw=digest(info),sha=sha(path)));st.tick()
        else:ensure(saved and saved['draw']==digest(info) and sha(path)==saved['sha'],'Local encoder cache missing')
        Z.append(torch.load(path,map_location='cpu',weights_only=True)['z'])
    z=torch.stack(Z);mu=z.mean((0,2),keepdim=True);sd=z.std((0,2),keepdim=True,unbiased=False).clamp_min(.001);features=(z-mu)/sd
    feature_sha=digest(dict(z=s.ah(z),mu=s.ah(mu),sd=s.ah(sd),normalized=s.ah(features)));old=st.get('FEATURE_CONTRACT');ensure(old is None or old==feature_sha,'Feature contract changed on resume');st.put('FEATURE_CONTRACT',feature_sha)
    x,y,a=torch.stack(X),torch.stack(Y),torch.stack(A);sc=scale_for(y,a)
    print('[SHARED FEATURES VERIFIED]',slot,feature_sha,flush=True)
    return dict(x=x,y=y,a=a,feat=features,specs=S,scale=sc,mu=mu,sd=sd,meta=meta,feature_sha=feature_sha)

def noise(shape,seed,dev):return torch.randn(tuple(shape),generator=torch.Generator().manual_seed(int(seed)),dtype=torch.float32).to(dev)

def train(cfg,arm,cache,net,st,dev,sr,synth):
    steps=cfg['SYNTH_UPDATES'] if synth else cfg['UPDATES'];bs=cfg['BATCH'];seed=cfg['SEED'];w=16 if synth else cfg['WIDTH'];torch.manual_seed(seed+123)
    model=Model(net.ch,w,cfg['PACK']).to(dev);opt=torch.optim.AdamW(model.parameters(),lr=cfg['LR'],weight_decay=1e-4);init=digest({k:s.ah(v) for k,v in model.state_dict().items()});draws=[];history=[];start=0;elapsed=0.;ck=st.load_checkpoint(arm)
    if ck:
        ensure(ck['arm']==arm and ck['init']==init and ck['step']<=steps,'Resume arm mismatch');model.load_state_dict(ck['model'],strict=True);opt.load_state_dict(ck['optimizer']);start=ck['step'];draws=ck['draws'];history=ck['history'];elapsed=ck['elapsed'];ensure(len(draws)==start,'Draw count mismatch')
    direct=arm=='DIRECT_CONSTR';stoch=arm.startswith('STOCH');constr=arm!='STOCH_POST';tic=time.monotonic();model.train()
    for i in range(start,steps):
        r=np.random.default_rng(seed*1000003+i);idx=r.integers(0,len(cache['x']),bs);times=r.uniform(0,1,bs).astype(np.float32);swaps=r.integers(0,2,bs).tolist();noise_seed=int(r.integers(0,2**31));specs=[cache['specs'][j] for j in idx];g=cache['x'][idx].to(dev);y=cache['y'][idx].to(dev);a=cache['a'][idx].to(dev);sc=cache['scale'][idx].to(dev);feat=cache['feat'][idx].to(dev)
        # Explicit controlled stereo-symmetric target distribution for exact mono. Observation unchanged.
        g=torch.stack([g[j].flip(0) if sp['kind']=='linear' and sp['side']==0 and swaps[j] else g[j] for j,sp in enumerate(specs)])
        des=torch.tensor([desc(v) for v in specs],device=dev,dtype=torch.float32);target=qfree((g-a)/sc,y,specs,sr);t=torch.tensor(times,device=dev);eps=qfree(noise(target.shape,noise_seed,dev)*cfg['NOISE_STD'],y,specs,sr);z0=eps if stoch else torch.zeros_like(target)
        if direct:t=torch.zeros_like(t)
        tt=t[:,None,None];zt=(1-tt)*z0+tt*target;goal=target-z0;raw=model(zt,y/sc,a/sc,feat,des,t);vel=qfree(raw,y,specs,sr) if constr else raw;endpoint=zt+(1-tt)*vel;estimate=feasible(endpoint,y,specs,sr) if constr else endpoint
        loss=(vel-goal).square().mean()+cfg['ENDPOINT_WEIGHT']*(estimate-target).square().mean();ensure(torch.isfinite(loss).item(),'Nonfinite train loss');opt.zero_grad(set_to_none=True);loss.backward();gn=nn.utils.clip_grad_norm_(model.parameters(),5,error_if_nonfinite=True);opt.step();draws.append(digest(dict(idx=idx.tolist(),t=times.tolist(),swap=swaps,noise=noise_seed)))
        if i%25==0 or i+1==steps:history.append(dict(step=i+1,loss=float(loss.detach()),grad=float(gn)));print('[TRAIN]',arm,history[-1],flush=True)
        if (i+1)%cfg['CHECKPOINT_STEPS']==0 or i+1==steps:
            if dev.type=='cuda':torch.cuda.synchronize()
            st.checkpoint(arm,dict(arm=arm,step=i+1,init=init,model=model.state_dict(),optimizer=opt.state_dict(),draws=draws,history=history,elapsed=elapsed+time.monotonic()-tic));st.tick()
    # Export checkpointed state independent of device serialization.
    path=st.out/f'{arm}_weights.pth';b.atomic_torch(path,{k:v.detach().cpu() for k,v in model.state_dict().items()});model.eval()
    return model,dict(arm=arm,steps=steps,init=init,draw_hash=digest(draws),parameters=sum(v.numel() for v in model.parameters()),history=history,sha256=sha(path),tensor_sha=digest({k:s.ah(v) for k,v in model.state_dict().items()}),elapsed=elapsed+time.monotonic()-tic)

@torch.no_grad()
def generate(cfg,arm,model,y,feat,sp,sr,seed,dev,n_draw):
    # Draws are fixed before evaluating. No target, reference, best-of, or operator selection.
    y=y.to(dev);a=anchor(y,sp,sr);sc=scale_for(y,a);n=y.shape[-1];stoch=arm.startswith('STOCH');constr=arm!='STOCH_POST';direct=arm=='DIRECT_CONSTR';count=n_draw if stoch else 1
    yy=y.expand(count,-1,-1);aa=a.expand(count,-1,-1);ff=feat.to(dev).expand(count,-1,-1);ds=torch.tensor([desc(sp)],dtype=torch.float32,device=dev).expand(count,-1)
    z=free_one(noise((count,2,n),seed,dev)*cfg['NOISE_STD'],y,sp,sr) if stoch else torch.zeros_like(aa)
    steps=1 if direct else cfg['FLOW_STEPS']
    for i in range(steps):
        t=torch.full((count,),i/steps,device=dev);v=model(z,yy/sc,aa/sc,ff,ds,t);v=free_one(v,y,sp,sr) if constr else v;z=z+v/steps
    raw=aa+sc*z;projected=aa+sc*feasible_one(z,y,sp,sr)
    if not stoch:raw=raw.expand(n_draw,-1,-1);projected=projected.expand(n_draw,-1,-1)
    ensure(torch.isfinite(raw).all().item() and torch.isfinite(projected).all().item(),'Nonfinite generation')
    return raw.cpu().numpy().copy(),projected.cpu().numpy().copy()

def dist_metrics(w,g,y,sp,sr):
    # Empirical energy score: V-statistic, same four samples for every arm.
    # Scale depends ONLY on observation & assumed operator, not clean reference.
    y=torch.from_numpy(y[None]);g=torch.from_numpy(g[None]);a=anchor(y,sp,sr);sc=float(scale_for(y,a));v=torch.from_numpy(np.ascontiguousarray(w));q=free_one(v-a,y,sp,sr).double();truth=free_one(g-a,y,sp,sr).double();n=len(q)
    def rms(t):return t.square().mean(dim=(-2,-1)).sqrt()/sc
    ds=rms(q-truth);pair=rms(q[:,None]-q[None,:]);d=float(pair.mean());off=float(pair.sum()/max(n*(n-1),1));res=dict(energy_score=float(ds.mean())-.5*d,energy_score_u=float(ds.mean())-.5*off,diversity=float(d),diversity_offdiag=off,mean_sample_ambiguous_nmse=float((q-truth).square().mean()/g.double().square().mean().clamp_min(1e-8)),mean_wave_ambiguous_nmse=float((q.mean(0,keepdim=True)-truth).square().mean()/g.double().square().mean().clamp_min(1e-8)),obs_scale=sc,draws=n)
    if sp['kind']=='linear' and sp['side']==0 and sp['cutoff']==1.:
        # A synthetic two-reference law (original & L/R swapped). Same mono observation, not a natural posterior claim.
        gs=g.flip(1);ensure(float((p.forward(gs,sp,sr//10,sr)-y).abs().max())<2e-6,'Collision waveform mismatch');other=free_one(gs-a,y,sp,sr).double();den=truth.square().sum().clamp_min(1e-10);coef=(q*truth).sum((1,2))/den
        res.update(collision_energy_score=float((ds.mean()+rms(q-other).mean())*.5)-.5*d,collision_pos_fraction=float((coef>.25).double().mean()),collision_neg_fraction=float((coef<-.25).double().mean()),collision_both=bool((coef>.25).any() and (coef<-.25).any()),collision_mean_abs_coeff=float(coef.abs().mean()),collision_oracle_empirical_es=float(rms(truth-other).mean())*.25)
    return res

def evaluate(cfg,models,net,cache,tracks,plan,st,sr,dev,synth,slot,hist):
    rows=[];dr=[];num=4;seed=cfg['SEED'];history_by=hist.set_index('case_id') if hist is not None else None
    for i,r in enumerate(plan):
        key='EVAL_'+str(i);saved=st.get(key)
        if saved is None:
            g,y,cut=s.panel_pair(tracks,r,sr,synth);gc=np.ascontiguousarray(g[:,cut]);yc=np.ascontiguousarray(y[:,cut]);sp=r['spec'];sh=s.ah(yc);gh=s.ah(gc)
            if history_by is not None:
                h=history_by.loc[r['case_id']];ensure(sh==h.input_sha and gh==h.gt_sha,'K2 waveform parity failed '+r['case_id'])
            feat=(net.encode(y)[None]-cache['mu'])/cache['sd'];yt=torch.from_numpy(y[None]);case_seed=int(hashlib.sha256((r['case_id']+'|'+str(seed)).encode()).hexdigest()[:8],16)
            a=anchor(torch.from_numpy(yc[None]),sp,sr)[0].numpy();cp=s.project(yc,yc,r,sr);eps=noise((num,2,y.shape[-1]),case_seed,torch.device('cpu'))*cfg['NOISE_STD'];ca=anchor(yt,sp,sr);nv=(ca+scale_for(yt,ca)*feasible_one(eps,yt,sp,sr)).numpy()[:,:,cut].copy();rr=[];dd=[]
            def add(m,v):rr.append(s.record(r,'C1R',m,np.ascontiguousarray(v),gc,yc,sr,'KVAE_FEATURES'))
            def dist(m,v):
                q=dist_metrics(v,gc,yc,sp,sr);q.update(case_id=r['case_id'],track=r['track'],kind=r['kind'],method=m,input_sha=sh,gt_sha=gh,ambiguous_reference_energy=rr[0]['ambiguous_reference_energy']);dd.append(q)
            # Identical base rows on both workers, verified and deduplicated in merge.
            add('COPY',yc);add('COPY_PROJECTED',cp);add('KNOWN_MINNORM',a)
            for name,w in [('COPY_PROJECTED',np.repeat(cp[None],num,axis=0)),('KNOWN_MINNORM',np.repeat(a[None],num,axis=0)),('NOISE_PROJECTED',nv)]:dist(name,w)
            for arm,model in models.items():
                raw,pr=generate(cfg,arm,model,yt,feat,sp,sr,case_seed,dev,num);_,wrong=generate(cfg,arm,model,yt,feat,p.wrong_gain(sp),sr,case_seed,dev,num);pr=np.ascontiguousarray(pr[:,:,cut]);raw=raw[:,:,cut];wrong=wrong[:,:,cut]
                add(arm+'_RAW_FIRST',raw[0]);
                for j in range(num):add(arm+f'_PROJECTED_S{j}',pr[j])
                add(arm+'_PROJECTED_MEAN',pr.mean(0));add(arm+'_WRONG_GAIN_FIRST',wrong[0]);dist(arm,pr)
            saved=dict(rows=rr,distribution=dd);st.put(key,saved);st.tick()
        rows.extend(saved['rows']);dr.extend(saved['distribution'])
        if (i+1)%12==0 or i+1==len(plan):print('[EVAL]',slot,i+1,len(plan),flush=True)
    return rows,dr

def find_restore(root,pid):
    if not root:return ''
    root=Path(root);ensure(root.exists(),'RESTORE_ROOT missing');matches={}
    def register(path,m):
        if m.get('protocol_id')==pid:
            key=digest(m);matches[key]=str(path)
    def checkzip(path,depth=0):
        with zipfile.ZipFile(path) as z:
            if 'snapshot_manifest.json' in z.namelist():register(path,json.loads(z.read('snapshot_manifest.json')))
            elif depth==0:
                # merged outer zip: extract only snapshot zip members into a dedicated staging directory
                import io
                for n in z.namelist():
                    if not n.endswith('_snapshot.zip'):continue
                    raw=z.read(n)
                    with zipfile.ZipFile(io.BytesIO(raw)) as iz:
                        if 'snapshot_manifest.json' in iz.namelist():
                            m=json.loads(iz.read('snapshot_manifest.json'))
                            if m.get('protocol_id')==pid:
                                dst=Path(os.environ['TRACE_C2_RESTORE_STAGE'])/(pid+'_'+hashlib.sha256(raw).hexdigest()[:12]+'.zip');dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw);register(dst,m)
    if root.is_file():checkzip(root)
    else:
        for f in root.rglob('snapshot_manifest.json'):register(f.parent,read_json(f))
        for f in root.rglob('*.zip'):
            if 'snapshot' in f.name.lower():checkzip(f)
    ensure(len(matches)==1,'Expected exactly one compatible snapshot for '+pid+' got '+str(len(matches)));return next(iter(matches.values()))

def worker(cfg,slot):
    synth=cfg['MODE']=='SYNTHETIC';sr=8000 if synth else 44100;dev=b.preflight(cfg);ensure(dev.type=='cpu' if synth else torch.cuda.device_count()==1,'Worker must see only one GPU');torch.backends.cudnn.benchmark=False;torch.backends.cudnn.deterministic=True
    if dev.type=='cuda':torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    started=time.monotonic();asset=cfg['ASSETS']['KVAE'];net=Codec('KVAE',asset,dev,sr);canary=net.canary(sr);math=math_canary(sr);hist=None
    # All exact source checks before cache or training.
    tracks,split,data_sha=s.data(cfg,sr,True);plan=s.panel(split,synth,sr);history=read_json(HERE/'c2_history.json')
    if not synth:
        ensure(sha(HERE/'k2_reference.csv')==history['subset_sha256'],'Historical report hash changed');hist=pd.read_csv(HERE/'k2_reference.csv');hist=hist[hist.method=='COPY'].copy();h=hist.set_index('case_id');ensure(len(plan)==240 and len(h)==240,'Historical plan count')
        for r in plan:
            g,y,cut=s.panel_pair(tracks,r,sr,synth);q=h.loc[r['case_id']];ensure(s.ah(y[:,cut])==q.input_sha and s.ah(g[:,cut])==q.gt_sha,'Preflight historical hash '+r['case_id'])
        print('[K2 PANEL PARITY PASS]',len(plan),flush=True)
    proto=dict(schema='TRACE-C2A-v1',mode=cfg['MODE'],job=slot,arms=list(JOBS[slot]),code_id=cfg['CODE_ID'],data_sha=data_sha,plan_sha=digest(plan),asset={k:v for k,v in asset.items() if k not in ('path','sources')},training={k:cfg[k] for k in ('SEED','TRAIN_CACHE','UPDATES','BATCH','WIDTH','PACK','LR','NOISE_STD','ENDPOINT_WEIGHT','FLOW_STEPS','SYNTH_CACHE','SYNTH_UPDATES','CHECKPOINT_STEPS')},test_used=False,oracle=True)
    cfg=dict(cfg);tag=f'TRACE_C2A_{cfg["MODE"]}_J{slot}';out=Path(cfg['WORK_ROOT'])/(tag+'_'+digest(proto)[:12]);cfg['RESTORE_SNAPSHOT']=''
    if cfg.get('RESTORE_ROOT') and not (out/'run_identity.json').exists():
        os.environ['TRACE_C2_RESTORE_STAGE']=str(Path(cfg['WORK_ROOT'])/'restore_staging');cfg['RESTORE_SNAPSHOT']=find_restore(cfg['RESTORE_ROOT'],digest(proto))
    st=Store(cfg,tag,proto);cache=prepare_train(cfg,net,tracks,split,st,sr,synth,slot);mods={};train_audit={}
    for arm in JOBS[slot]:mods[arm],train_audit[arm]=train(cfg,arm,cache,net,st,dev,sr,synth)
    rows,dr=evaluate(cfg,mods,net,cache,tracks,plan,st,sr,dev,synth,slot,hist);atomic_csv(pd.DataFrame(dr),st.out/'distribution.csv');b.atomic_torch(st.out/'normalization.pt',dict(mu=cache['mu'],sd=cache['sd']));write_json(st.out/'model_manifest.json',dict(identity=st.id,arms=train_audit,normalization_sha256=sha(st.out/'normalization.pt')));write_json(st.out/'audit.json',dict(schema='TRACE-C2A-v1',device=str(dev),gpu=torch.cuda.get_device_name(0) if dev.type=='cuda' else None,sample_rate=sr,synthetic_backend=synth,oracle=True,cache_draw_sha=digest(cache['meta']),feature_sha=cache['feature_sha'],cache_draws=cache['meta'],train=train_audit,codec_canary=canary,math_canary=math,versions=runtime_versions(),seconds=time.monotonic()-started,peak_vram_bytes=torch.cuda.max_memory_allocated(0) if dev.type=='cuda' else None,history=history if not synth else None))
    report=st.finish(rows,plan,{k:st.out/k for k in ('distribution.csv','model_manifest.json','audit.json')});modelzip=st.out.parent/(report.name.replace('_reports.zip','_models.zip'));b.zip_atomic(modelzip,{k:st.out/k for k in ['model_manifest.json','normalization.pt']+[a+'_weights.pth' for a in JOBS[slot]]});write_json(Path(cfg['CONTROL_DIR'])/f'worker_{slot}_result.json',dict(slot=slot,report=str(report),models=str(modelzip),snapshot=str(st.latest),identity=st.id))

if __name__=='__main__':worker(read_json(sys.argv[1]),int(sys.argv[2]))
