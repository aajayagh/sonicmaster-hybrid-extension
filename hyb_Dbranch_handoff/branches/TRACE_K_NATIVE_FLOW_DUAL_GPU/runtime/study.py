"""TRACE-K: two codec workers. K01 inference-only; K2 matched native-latent paired transport.
No task routing, labels or true operator at learned inference. Projection is privileged audit only.
"""
import os,sys,time,json,math,hashlib,collections
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
from scipy import signal
import trace_b2 as b,physics as p,r64_generator as gen
from common import digest,sha,write_json,read_json,atomic_csv,runtime_versions
from store import Store,ensure
from codec import Codec,rs
HERE=Path(__file__).resolve().parent
SCHEMA='TRACE-K-v1';CODECS=('OOBLECK','KVAE');ARMS=('DIRECT','FLOW');KINDS=('brightness','airiness','compression','clipping','small_room','destereo')
def ah(x):return hashlib.sha256(np.ascontiguousarray(x.detach().cpu().numpy() if torch.is_tensor(x) else x,dtype='<f4').tobytes()).hexdigest()
def data(cfg,sr,fit):
    if cfg['MODE']=='SYNTHETIC':return b.synthetic_data(sr)
    return b.load_data(cfg,read_json(HERE/'reference_contract_b2.json'),sr,validation_only=not fit)
def mplan(split,synth):
    if synth:return [dict(case_id=f'MS_{k}_{kind}',track=k,kind=kind,severity=0 if kind=='clean' else 2,seed=123) for k in split['validation'][:2] for kind in ('clean','clipping')]
    c=read_json(HERE/'m19_contract.json');pl=[r for r in c['plan'] if r['kind']=='clean' or (r['severity']==2 and r['kind'] in KINDS)];ensure(len(pl)==84,'M19 subset mismatch');return pl
def panel(split,synth,sr):
    keys=split['validation'][:2] if synth else split['validation'];specs=p.panel();specs=[v for v in specs if v['name'] in ('identity','mono','clip','bandlimit')] if synth else specs
    return [dict(case_id=k+'_'+v['name'],track=k,kind=v['name'],regime=v['regime'],spec=v,start=(sr if synth else 20*sr)) for k in keys for v in specs]
def panel_pair(tracks,r,sr,synth):
    # Match C1R central two seconds at 20s, with 1s context on both sides. Tile boundaries align.
    n=sr if synth else 2*sr;pad=sr//2 if synth else sr;start=r['start']-pad;g=np.ascontiguousarray(tracks[r['track']][:,start:start+n+2*pad]);ensure(g.shape==(2,n+2*pad),'Panel shape')
    pieces=[g[:,:pad],g[:,pad:pad+n],g[:,pad+n:]];y=np.concatenate([p.forward(torch.from_numpy(np.ascontiguousarray(v)[None]),r['spec'],sr//10,sr)[0].numpy() for v in pieces],axis=-1);return g,np.ascontiguousarray(y),slice(pad,pad+n)
def m19_pair(tracks,r,sr,synth):
    a=tracks[r['track']];n=3*sr if synth else 30*sr;m=sr if synth else 10*sr;g=np.ascontiguousarray(a[:,a.shape[-1]//2-n//2:a.shape[-1]//2+n//2]);cut=slice((n-m)//2,(n+m)//2)
    if synth:y=g.copy() if r['kind']=='clean' else np.clip(g,-.035,.035)
    else:
        y,_=gen.degrade(g,r['kind'],r['severity'],r['seed']);ex=read_json(HERE/'m19_contract.json')['wave_hashes'][r['case_id']];ensure(ah(g[:,cut])==ex['gt_sha'] and ah(y[:,cut])==ex['input_sha'] and ah(rs(y[:,cut],sr,16000))==ex['input16_sha'],'M19 input hash mismatch '+r['case_id'])
    return g,np.ascontiguousarray(y,dtype=np.float32),cut
def nm(a,g):return float(np.mean((np.asarray(a,np.float64)-g)**2)/max(float(np.mean(np.asarray(g,np.float64)**2)),1e-8))
def quality(a,g,y,sr):
    ensure(a.shape==g.shape and np.isfinite(a).all(),'Nonfinite or wrong shape waveform');e=nm(a,g);nfft=min(2048,len(g[0]));_,_,A=signal.stft(a,fs=sr,nperseg=nfft,noverlap=3*nfft//4,boundary=None,padded=False);_,_,G=signal.stft(g,fs=sr,nperseg=nfft,noverlap=3*nfft//4,boundary=None,padded=False);w=np.abs(G)**2;ph=1-np.real(A*np.conj(G))/np.maximum(np.abs(A)*np.abs(G),1e-12)
    side=lambda x:(x[0]-x[1])*.5;mid=lambda x:x.mean(0)
    freq=np.fft.rfftfreq(nfft,1/sr);mask=freq>=min(8000,sr*.35);hf_error=float(np.sum(np.abs((A-G)[:,mask])**2)/max(float(np.sum(np.abs(G[:,mask])**2)),1e-10));return dict(nmse=e,nmse_to_input=nm(a,y),hf_nmse=hf_error,copy_nmse=nm(y,g),harm10=e>1.1*nm(y,g)+1e-6,phase_cos_error=float((w*ph).sum()/max(float(w.sum()),1e-12)),side_nmse=nm(side(a),side(g)),mid_nmse=nm(mid(a),mid(g)),log_spectral_mae=float(np.mean(np.abs(np.log1p(100*np.abs(A))-np.log1p(100*np.abs(G))))),peak=float(np.max(np.abs(a))),correction_nmse=float(np.mean((a-y)**2)/max(float(np.mean(g*g)),1e-8)),sdr_db=-10*math.log10(max(e,1e-12)))
def record(r,cohort,method,v,g,y,sr,codec):
    q=quality(v,g,y,sr);meta={k:r[k] for k in ('case_id','track','kind')};meta.update(cohort=cohort,regime=r.get('regime',str(r.get('severity',''))),codec=codec,method=method,input_sha=ah(y),gt_sha=ah(g),**q)
    if cohort=='C1R':meta.update(p.metrics(torch.from_numpy(v[None]),torch.from_numpy(g[None]),torch.from_numpy(y[None]),r['spec'],sr//10,sr))
    return meta
def project(v,y,r,sr,wrong=False):
    s=p.wrong_gain(r['spec']) if wrong else r['spec'];return p.project(torch.from_numpy(v[None]),torch.from_numpy(y[None]),s,sr//10,sr)[0].numpy()
def k01_eval(cfg,net,tracks,split,st,sr,synth):
    rows=[];pl=[dict(r,cohort='M19') for r in mplan(split,synth)]+[dict(r,cohort='C1R') for r in panel(split,synth,sr)];clean_cache={}
    for i,r in enumerate(pl):
        key='EVAL_'+str(i);saved=st.get(key)
        if saved is None:
            panel_case=r['cohort']=='C1R';g,y,cut=panel_pair(tracks,r,sr,synth) if panel_case else m19_pair(tracks,r,sr,synth);gc=np.ascontiguousarray(g[:,cut]);yc=np.ascontiguousarray(y[:,cut]);c_key=(r['cohort'],r['track'])
            if c_key not in clean_cache:clean_cache[c_key]=(net.native(g) if panel_case else net.windowed(g,score=cut))[:,cut].copy()
            clean=clean_cache[c_key];v=(net.native(y) if panel_case else net.windowed(y,score=cut))[:,cut].copy();roundtrip=rs(rs(y,sr,net.sr),net.sr,sr)[:,:y.shape[-1]][:,cut].copy()
            waves={'COPY':yc,'RESAMPLE_ONLY':roundtrip,'NATIVE_INPUT':v,'NATIVE_CLEAN_ORACLE':clean}
            if panel_case:waves.update(KNOWN_MINNORM=project(np.zeros_like(yc),yc,r,sr),COPY_PROJECTED=project(yc,yc,r,sr),NATIVE_INPUT_PROJECTED=project(v,yc,r,sr),NATIVE_CLEAN_PROJECTED_ORACLE=project(clean,yc,r,sr),NATIVE_INPUT_WRONG_GAIN=project(v,yc,r,sr,True))
            saved=[record(r,r['cohort'],m,a,gc,yc,sr,net.name) for m,a in waves.items()];st.put(key,saved);st.tick()
        rows.extend(saved)
        if (i+1)%12==0 or i+1==len(pl):print('[K01]',net.name,i+1,len(pl),flush=True)
    return rows,pl,{}
class Transport(nn.Module):
    def __init__(self,ch,width):
        super().__init__();self.inp=nn.Conv1d(2*ch+1,width,1);self.blocks=nn.ModuleList([nn.Sequential(nn.GroupNorm(8,width),nn.SiLU(),nn.Conv1d(width,width,3,padding=d,dilation=d),nn.SiLU(),nn.Conv1d(width,width,1)) for d in (1,2,4,8,16,1)]);self.out=nn.Conv1d(width,ch,1);nn.init.zeros_(self.out.weight);nn.init.zeros_(self.out.bias)
    def forward(self,z,c,t):
        h=self.inp(torch.cat([z,c,t[:,None,None].expand(-1,1,z.shape[-1])],1))
        for block in self.blocks:h=h+block(h)
        return self.out(h)
def train_cache(cfg,net,tracks,split,st,sr,synth):
    # Fixed draw plan, source-disjoint training, same cases both codecs.
    draws=int(cfg['SYNTH_CACHE'] if synth else cfg['TRAIN_CACHE']);rng=np.random.default_rng(cfg['SEED']+710);keys=split['fit'];n=2*sr if synth else 4*sr;allx=[];ally=[];meta=[]
    for i in range(draws):
        k=keys[i%len(keys)];start=int(rng.integers(0,tracks[k].shape[-1]-n+1));s=p.train_spec(rng,i);g=np.ascontiguousarray(tracks[k][:,start:start+n]);y=np.ascontiguousarray(p.forward(torch.from_numpy(g[None]),s,sr//10,sr)[0].numpy());info=dict(track=k,start=start,spec=s,gt_sha=ah(g),input_sha=ah(y));path=st.out/f'CACHE_{i:04d}.pt';unit='cache_'+str(i);saved=st.get(unit)
        if saved is not None:
            ensure(saved['draw']==digest(info) and path.is_file() and sha(path)==saved['sha'],'Latent cache mismatch');d=torch.load(path,map_location='cpu',weights_only=True);x,z=d['x'],d['g']
        else:
            x,z=net.encode(y),net.encode(g);ensure(x.shape==z.shape,'Latent geometry mismatch');b.atomic_torch(path,dict(x=x,g=z));st.put(unit,dict(draw=digest(info),sha=sha(path)));st.tick()
        allx.append(x);ally.append(z);meta.append(info)
        if (i+1)%12==0 or i+1==draws:print('[LATENT CACHE]',net.name,i+1,draws,flush=True)
    x=torch.stack(allx);g=torch.stack(ally);mu=g.mean((0,2),keepdim=True);std=g.std((0,2),keepdim=True).clamp_min(1e-3);return (x-mu)/std,(g-mu)/std,mu,std,meta

def train_arm(cfg,arm,net,x,g,st,dev,synth):
    steps=int(cfg['SYNTH_UPDATES'] if synth else cfg['PILOT_UPDATES']);bs=int(cfg['BATCH']);width=16 if synth else 96;seed=int(cfg['SEED']);torch.manual_seed(seed+123);model=Transport(net.ch,width).to(dev);opt=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-4);init=digest({k:ah(v) for k,v in model.state_dict().items()});hist=[];draws=[];start=0;elapsed=0.;ck=st.load_checkpoint(arm)
    if ck:
        ensure(ck['arm']==arm and ck['init']==init and ck['step']<=steps,'Training resume identity');model.load_state_dict(ck['model'],strict=True);opt.load_state_dict(ck['optimizer']);start=ck['step'];hist=ck['history'];draws=ck['draws'];elapsed=ck.get('elapsed',0.)
    tic=time.monotonic();model.train()
    for i in range(start,steps):
        r=np.random.default_rng(seed*1000003+i);ind=r.integers(0,len(x),bs);ts=r.uniform(0,1,bs).astype(np.float32);xx=x[ind].to(dev);gg=g[ind].to(dev);t=torch.from_numpy(ts).to(dev);delta=gg-xx;draws.append(digest(dict(index=ind.tolist(),t=ts.tolist())))
        z=xx+t[:,None,None]*delta if arm=='FLOW' else xx;t_in=t if arm=='FLOW' else torch.zeros_like(t);pred=model(z,xx,t_in);loss=(pred-delta).square().mean();ensure(torch.isfinite(loss).item(),'Training loss');opt.zero_grad(set_to_none=True);loss.backward();gn=nn.utils.clip_grad_norm_(model.parameters(),5,error_if_nonfinite=True);opt.step()
        if i%25==0 or i+1==steps:hist.append(dict(step=i+1,loss=float(loss.detach()),grad=float(gn)));print('[TRAIN]',net.name,arm,i+1,steps,hist[-1],flush=True)
        if (i+1)%50==0 or i+1==steps:
            if dev.type=='cuda':torch.cuda.synchronize()
            st.checkpoint(arm,dict(arm=arm,step=i+1,init=init,model=model.state_dict(),optimizer=opt.state_dict(),history=hist,draws=draws,elapsed=elapsed+time.monotonic()-tic));st.tick(i+1==steps)
    model.eval().requires_grad_(False);weight=st.out/f'{arm}_weights.pth';b.atomic_torch(weight,dict(schema=SCHEMA,identity=st.id,codec=net.name,arm=arm,steps=steps,model={k:v.detach().cpu() for k,v in model.state_dict().items()}));return model,dict(arm=arm,steps=steps,init=init,draw_hash=digest(draws),history=hist,sha256=sha(weight),parameters=sum(v.numel() for v in model.parameters()),training_seconds_cumulative=elapsed+time.monotonic()-tic),weight
@torch.no_grad()
def k2_predict(model,c,arm,nfe):
    if arm=='DIRECT':return c+model(c,c,torch.zeros(len(c),device=c.device))
    z=c.clone()
    for i in range(nfe):z=z+model(z,c,torch.full((len(c),),i/nfe,device=c.device))/nfe
    return z

def k2_eval(cfg,net,tracks,split,st,sr,synth):
    x,g,mu,std,drawmeta=train_cache(cfg,net,tracks,split,st,sr,synth);dev=net.dev;models={};audits={};weights={}
    for arm in ARMS:models[arm],audits[arm],weights[arm]=train_arm(cfg,arm,net,x,g,st,dev,synth)
    ensure(audits['DIRECT']['init']==audits['FLOW']['init'] and audits['DIRECT']['draw_hash']==audits['FLOW']['draw_hash'],'Matched train control failed');norm=st.out/'normalization.pt';b.atomic_torch(norm,dict(mu=mu,std=std));write_json(st.out/'training_audit.json',dict(draws=drawmeta,draw_sha=digest(drawmeta),latent_shape=list(x.shape),normalization_sha=sha(norm),arms=audits));pl=panel(split,synth,sr);rows=[];clean_cache={}
    for i,r in enumerate(pl):
        key='EVAL_'+str(i);saved=st.get(key)
        if saved is None:
            g,y,cut=panel_pair(tracks,r,sr,synth);gc=np.ascontiguousarray(g[:,cut]);yc=np.ascontiguousarray(y[:,cut]);zy=net.encode(y);native=net.decode(zy,y.shape[-1])[:,cut].copy();
            if r['track'] not in clean_cache:clean_cache[r['track']]=net.native(g)[:,cut].copy()
            clean=clean_cache[r['track']];c=((zy[None]-mu)/std).to(dev);waves={'COPY':yc,'NATIVE_INPUT':native,'NATIVE_CLEAN_ORACLE':clean,'COPY_PROJECTED':project(yc,yc,r,sr),'KNOWN_MINNORM':project(np.zeros_like(yc),yc,r,sr),'NATIVE_INPUT_PROJECTED':project(native,yc,r,sr),'NATIVE_CLEAN_PROJECTED_ORACLE':project(clean,yc,r,sr)}
            for arm,nfe in [('DIRECT',1),('FLOW',1),('FLOW',8)]:
                name=arm if arm=='DIRECT' else f'FLOW{nfe}';pred=k2_predict(models[arm],c,arm,nfe);z=(pred.cpu()*std+mu)[0];v=net.decode(z,y.shape[-1])[:,cut].copy();wrp=yc+v-native
                waves.update({name:v,name+'_WRP':wrp,name+'_PROJECTED':project(v,yc,r,sr),name+'_WRP_PROJECTED':project(wrp,yc,r,sr),name+'_WRONG_GAIN':project(v,yc,r,sr,True)})
            saved=[record(r,'C1R',m,v,gc,yc,sr,net.name) for m,v in waves.items()];st.put(key,saved);st.tick()
        rows.extend(saved)
        if (i+1)%12==0 or i+1==len(pl):print('[K2 EVAL]',net.name,i+1,len(pl),flush=True)
    # Explicit normalization + model hashes. Not a pretrained music prior.
    man={'schema':SCHEMA,'codec':net.name,'identity':st.id,'asset':net.asset,'normalization_sha256':sha(norm),'weights':{a:audits[a] for a in ARMS}}
    write_json(st.out/'model_manifest.json',man);b.zip_atomic(st.out.parent/(st.out.name+'_models.zip'),{**{w.name:w for w in weights.values()},norm.name:norm,'model_manifest.json':st.out/'model_manifest.json'})
    return rows,pl,{'training_audit.json':st.out/'training_audit.json','model_manifest.json':st.out/'model_manifest.json'}

def worker(cfg,name,slot):
    start=time.monotonic();synth=cfg['MODE']=='SYNTHETIC';sr=8000 if synth else 44100;dev=torch.device('cpu' if synth else 'cuda:0');torch.set_num_threads(int(cfg['CPU_THREADS']))
    if not synth:
        ensure(torch.cuda.device_count()==1,'Worker must see exactly one CUDA device');torch.cuda.set_device(0);torch.backends.cudnn.deterministic=True;torch.backends.cudnn.benchmark=False;torch.backends.cudnn.allow_tf32=False;torch.backends.cuda.matmul.allow_tf32=False;torch.cuda.reset_peak_memory_stats()
    net=Codec(name,cfg['ASSETS'][name],dev,sr);canary=net.canary(2*sr if synth else (10*sr if cfg['STAGE']=='K01' else 4*sr));print('[CODEC CANARY]',name,canary,flush=True)
    if cfg['STAGE']=='K2':
        torch.manual_seed(123);n=Transport(net.ch,16 if synth else 96).to(dev);z=torch.randn(cfg['BATCH'],*canary['latent_shape'],device=dev);t=torch.full((len(z),),.5,device=dev);loss=(n(z,z,t)-z).square().mean();loss.backward();ensure(all(q.grad is not None and torch.isfinite(q.grad).all().item() for q in n.parameters()),'Train canary gradient');del n,z,t,loss
        print('[TRANSPORT BACKWARD CANARY PASS]',name,flush=True)
    ensure(sha(HERE/'r64_generator.py')==read_json(HERE/'reference_contract_b2.json')['generator_sha256'],'R64 generator mismatch');tracks,split,dh=data(cfg,sr,cfg['STAGE']=='K2');pl=panel(split,synth,sr);mp=mplan(split,synth) if cfg['STAGE']=='K01' else [];asset={k:v for k,v in net.asset.items() if k not in ('path','sources')};protocol=dict(schema=SCHEMA,stage=cfg['STAGE'],job=slot,mode=cfg['MODE'],codec=name,code_id=cfg['CODE_ID'],k01_gate=cfg.get('K01_GATE'),data_sha=dh,plan_sha=digest([mp,pl]),asset=asset,seed=cfg['SEED'],sr=sr,train_cache=cfg['SYNTH_CACHE'] if synth else cfg['TRAIN_CACHE'],steps=cfg['SYNTH_UPDATES'] if synth else cfg['PILOT_UPDATES'],batch=cfg['BATCH'],versions=runtime_versions(),device='CPU synthetic' if synth else torch.cuda.get_device_name(0),window='M19 10s/5s overlap 30s context center10; C1R 4s center2; synthetic smaller')
    cc=dict(cfg,RESTORE_SNAPSHOT=cfg.get('RESTORE_'+name,''));st=Store(cc,f'TRACE_K_{cfg["STAGE"]}_{cfg["MODE"]}_{name}',protocol);rows,plan,extra=(k01_eval if cfg['STAGE']=='K01' else k2_eval)(cfg,net,tracks,split,st,sr,synth)
    write_json(st.out/'audit.json',dict(schema=SCHEMA,stage=cfg['STAGE'],codec=name,asset=asset,synthetic_backend=synth,test_used=False,oracle_projection_privileged=True,canary=canary,seconds_this_attempt=time.monotonic()-start,peak_vram_bytes=None if synth else torch.cuda.max_memory_allocated(),scope='native codec and paired deterministic latent flow, not SonicMaster generation',flow_nfe=[1,8] if cfg['STAGE']=='K2' else [],backup_remote_enabled=bool(cfg.get('ENABLE_HF_BACKUP')),backup_note='Only external verified snapshots protect against total session loss' ));extra['audit.json']=st.out/'audit.json';dest=st.finish(rows,plan,extra);result=dict(report=str(dest),snapshot=str(st.latest),identity=st.id,codec=name,models=str(st.out.parent/(st.out.name+'_models.zip')) if cfg['STAGE']=='K2' else None);write_json(Path(cfg['CONTROL_DIR'])/f'worker_{slot}_result.json',result)

if __name__=='__main__':worker(read_json(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
