"""B3: full-band shared reconstruction, cross-content physical operator and learned local trust.
All variants are independently trained on identical sampled pairs. No inference labels or candidate selection.
"""
import gc,math,time,random
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
import torch.nn.functional as F
from next_common import *

METHODS=('DIRECT','OPERATOR','UNIFIED')

class MultiEncoder(nn.Module):
    def __init__(self,w,d,sr):
        super().__init__();self.sr=sr;self.c=nn.Sequential(nn.Conv1d(2,w,31,16,15),nn.SiLU(),nn.Conv1d(w,w,9,4,4),nn.SiLU(),nn.Conv1d(w,w*2,9,4,4),nn.SiLU(),nn.Conv1d(w*2,w*2,9,4,4),nn.SiLU());self.fc=nn.Sequential(nn.Linear(4*w+16+12+8,d*2),nn.LayerNorm(d*2),nn.SiLU(),nn.Linear(d*2,d));self.sig=nn.Linear(d,36)
    def forward(self,x):
        f=self.c(x);h=torch.cat([f.mean(-1),f.std(-1,unbiased=False)],1);stats=descriptor(x,self.sr);return self.fc(torch.cat([h,stats],1))

def descriptor(x,sr):
    # Global spectral + multi-scale envelope + lagged stereo-aware correlations.
    n=x.shape[-1];power=torch.fft.rfft(x).abs().square().mean(1);bands=F.adaptive_avg_pool1d(power[:,None],16).squeeze(1);bands=(bands.clamp_min(1e-8).log()-math.log(n))*.25
    out=[]
    for sec in (.01,.1,.5):
        k=min(n,max(1,int(sr*sec)));a=F.avg_pool1d(x.square(),k,stride=max(1,k//2)).clamp_min(1e-9).log()*.5
        out.extend([a.mean(-1),a.std(-1,unbiased=False)])
    rms=x.square().mean((1,2)).clamp_min(1e-8);corr=[]
    for sec in (.002,.01,.035,.075,.15,.3,.6,1.):
        j=min(n-1,max(1,round(sr*sec)));corr.append((x[...,j:]*x[...,:-j]).mean((1,2))/rms)
    return torch.cat([bands,*out,torch.stack(corr,1)],1)

class RestoreNet(nn.Module):
    """Polyphase channel packing: no resampling or lossy low-band bottleneck."""
    def __init__(self,w,d):
        super().__init__();self.e0=nn.Conv1d(6*8,w,7,padding=3);self.e1=nn.Conv1d(w,w*2,9,4,4);self.e2=nn.Conv1d(w*2,w*3,9,4,4);self.e3=nn.Conv1d(w*3,w*4,9,4,4);self.blocks=nn.ModuleList(nn.Conv1d(w*4,w*4,3,padding=k,dilation=k) for k in (1,2,4,8,16,32,64));self.cond=nn.Linear(d,w*8);self.u2=nn.Conv1d(w*7,w*3,5,padding=2);self.u1=nn.Conv1d(w*5,w*2,5,padding=2);self.u0=nn.Conv1d(w*3,w,5,padding=2);self.last=nn.Conv1d(w,16,7,padding=3);nn.init.normal_(self.last.weight,std=.002);nn.init.zeros_(self.last.bias)
    def forward(self,x,z):
        n=x.shape[-1];p=F.pad(x,(0,(-n)%8));bs,ch,l=p.shape;a=F.silu(self.e0(p.reshape(bs,ch,l//8,8).permute(0,1,3,2).reshape(bs,ch*8,l//8)));b=F.silu(self.e1(a));c=F.silu(self.e2(b));h=F.silu(self.e3(c));gain,bias=self.cond(z).chunk(2,1);h=h*(1+.5*torch.tanh(gain[:,:,None]))+bias[:,:,None]
        for v in self.blocks:h=h+.35*F.silu(v(h))
        def up(h,s,layer):return F.silu(layer(torch.cat([F.interpolate(h,size=s.shape[-1],mode='linear',align_corners=False),s],1)))
        h=up(h,c,self.u2);h=up(h,b,self.u1);h=up(h,a,self.u0);delta=self.last(h).reshape(bs,2,8,l//8).permute(0,1,3,2).reshape(bs,2,l)[...,:n];return x[:,:2]+delta

class LongPhysical(nn.Module):
    """A continuous structured forward family, not a selector of degradation-specific networks.
    Sparse signed FIR delay basis up to 1 s, smooth spectral response, soft nonlinear/dynamics/stereo.
    It cannot represent arbitrary measured RIRs exactly; that is an explicit hypothesis to test.
    """
    def __init__(self,d,sr):
        super().__init__();self.sr=sr;self.head=nn.Linear(d,16+48+8);nn.init.normal_(self.head.weight,std=.005);nn.init.zeros_(self.head.bias)
        with torch.no_grad():self.head.bias[-8]=-4;self.head.bias[-5]=-4
        delays=np.unique(np.round(np.geomspace(max(1,sr*.001),sr,48)).astype(int));self.register_buffer('delays',torch.tensor(delays,dtype=torch.long));self.nt=len(delays)
    def forward(self,x,z):
        p=self.head(z);n=x.shape[-1];L=2**math.ceil(math.log2(n+self.sr+1));h=x.new_zeros((len(x),1,self.sr+1));tap=.65*torch.tanh(p[:,16:16+self.nt]);tap=tap/(tap.norm(dim=1,keepdim=True)/1.2).clamp_min(1.);h=h.scatter(2,self.delays[None,None].expand(len(x),1,-1),tap[:,None]);h=h+F.pad(torch.ones_like(h[...,:1]),(0,self.sr));mag=F.interpolate(2.5*torch.tanh(p[:,:16,None].transpose(1,2)),size=L//2+1,mode='linear',align_corners=True).exp();a=torch.fft.irfft(torch.fft.rfft(x,n=L)*torch.fft.rfft(h,n=L)*mag,n=L)[...,:n]
        q=p[:,-8:];rms=a.square().mean((1,2),keepdim=True).clamp_min(1e-8).sqrt();th=rms*(.3+3.7*torch.sigmoid(q[:,1,None,None]));neg=th*(.5+torch.sigmoid(q[:,2,None,None]));c=torch.maximum(torch.minimum(a,th),-neg);a=a+torch.sigmoid(q[:,0,None,None])*(c-a)
        # Envelope-dependent dynamics, continuous over input, no donor envelope reuse.
        e=b.env(a,max(3,int(self.sr*.02)));threshold=e.mean(-1,keepdim=True).clamp_min(1e-6)*(.5+torch.sigmoid(q[:,4,None,None]));a=a*(e/threshold).clamp(1,100).pow(-.9*torch.sigmoid(q[:,3,None,None]));mid=a.mean(1,keepdim=True);s=(a[:,0:1]-a[:,1:2])*.5*torch.exp(2.5*torch.tanh(q[:,5,None,None]));bal=.3*torch.tanh(q[:,6,None,None]);cross=.2*torch.tanh(q[:,7,None,None]);return torch.cat([(mid+s+cross*s)*(1+bal),(mid-s+cross*s)*(1-bal)],1)

class Net(nn.Module):
    def __init__(self,w,d,sr,method):
        super().__init__();self.method=method;self.sr=sr;self.enc=MultiEncoder(w,d,sr);self.restore_net=RestoreNet(w,d);self.forward_op=LongPhysical(d,sr);self.trust=nn.Sequential(nn.Conv1d(4,16,9,padding=4),nn.SiLU(),nn.Conv1d(16,2,9,padding=4));self.trust_z=nn.Linear(d,2)
    def first(self,y,z):return self.restore_net(torch.cat([y,y,torch.zeros_like(y)],1),z)
    def gate(self,y,err,z):
        # Local learned reliability (100 ms context) controls only correction, not COPY selection.
        k=max(1,min(y.shape[-1],self.sr//100));a=F.avg_pool1d(torch.cat([y.abs(),err.abs()],1),k,stride=k);v=self.trust(a)+self.trust_z(z)[:,:,None];return F.interpolate(torch.sigmoid(v),size=y.shape[-1],mode='linear',align_corners=False)
    def forward(self,y,style='NORMAL',z_override=None):
        z=self.enc(y) if z_override is None else z_override;p=self.first(y,z);gate=None
        if style=='FIRST':return p,z,p,gate
        if self.method=='UNIFIED':
            # Forward estimator is trained from paired counterfactuals only.
            with torch.no_grad():err=y-self.forward_op(p.detach(),z.detach())
            gate=self.gate(y,err,z);err=err*gate
            if style=='ZERO_CORRECTION':err=torch.zeros_like(err)
            candidate=self.restore_net(torch.cat([p,y,err],1),z);return p+gate*(candidate-p),z,p,gate
        return self.restore_net(torch.cat([p,y,y-p],1),z),z,p,gate

def train_batch(tracks,keys,n,sr,seed,step,pairs,device):
    r=np.random.default_rng(seed*1000003+step);ops=list(b.OPS)+['room'];chains=[(),('gain','spectral'),('room','gain'),('clip','stereo'),('dynamics','spectral'),('bandwidth','stereo'),('echo','gain')];choice=r.random();chain=() if choice<.12 else chains[int(r.integers(1,len(chains)))] if choice<.45 else (ops[int(r.integers(len(ops)))],)
    aa=[];bb=[]
    for _ in range(pairs):
        ka,kb=r.choice(keys,2,replace=False)
        for k,dest in ((ka,aa),(kb,bb)):
            for _ in range(20):
                s=int(r.integers(0,tracks[k].shape[-1]-n+1));a=b.get_patch(tracks,k,s,n)
                if np.mean(a*a)>1e-5:break
            dest.append(a)
    a=torch.from_numpy(np.stack(aa)).to(device);c=torch.from_numpy(np.stack(bb)).to(device);combined=torch.cat([a,c]);y=combined
    for op in chain:
        if op=='room':
            # Different from the frozen R64 generator: independent sparse/dense mixed IRs, varied tail/early delays.
            rt=r.uniform(.15,1.1,pairs);wet=r.uniform(.10,.60,pairs);L=max(1,int(sr*1.2));t=np.arange(L)/sr;ir=[]
            for j in range(pairs):
                h=r.normal(size=(2,L))*np.exp(-6.91*t/rt[j]);h[:,:max(1,int(sr*r.uniform(.005,.03)))]=0;h=h/np.maximum(np.sqrt((h*h).sum(-1,keepdims=True)),1e-8);h*=wet[j];h[:,0]+=1-wet[j];ir.append(h.astype(np.float32))
            h=torch.from_numpy(np.stack(ir)).to(device).repeat(2,1,1);N=2**math.ceil(math.log2(n+L-1));y=torch.fft.irfft(torch.fft.rfft(y,n=N)*torch.fft.rfft(h,n=N),n=N)[...,:n]
        else:
            p=b.draw_params(op,'id',r,pairs)
            if op=='gain':p[:,0]=r.uniform(-18,6,pairs)
            if op=='echo':p[:,1]=r.uniform(.01,.3,pairs)
            if op=='spectral':p[:,1]=r.uniform(.04,.8,pairs)
            y=b.apply_op(y,op,torch.from_numpy(p).to(device).repeat(2,1),sr,shift=False)
    # Paired identical operator; no peak renormalization; clean controls retain level.
    return combined,y,len(chain)==0

def nm(a,g):return (a-g).square().mean((1,2))/g.square().mean((1,2)).clamp_min(1e-8)
def reconstruction(a,g):
    # Waveform and pooled multi-resolution. Fixed weights across variants.
    loss=torch.log1p(nm(a,g)).mean()
    for k in (8,64):
        if a.shape[-1]>=k:loss=loss+.12*torch.log1p(nm(F.avg_pool1d(a,k),F.avg_pool1d(g,k))).mean()
    return loss

def train(method,tracks,split,cfg,d,seed,sr,n,w,dim,steps,st):
    torch.manual_seed(seed);np.random.seed(seed);model=Net(w,dim,sr,method).to(d);opt=torch.optim.AdamW(model.parameters(),lr=2e-4,weight_decay=1e-4);hist=[];begin=0
    ck=st.load_checkpoint(method)
    if ck:
        ensure(ck['method']==method and 0<=ck['step']<=steps,'Invalid checkpoint step');model.load_state_dict(ck['model'],strict=True);opt.load_state_dict(ck['optimizer']);hist=ck['history'];begin=ck['step'];print('[RESUME]',method,begin,flush=True)
    last=time.monotonic();t=time.monotonic();pairs=int(cfg.get('PAIRS',2));model.train()
    for i in range(begin,steps):
        x,y,clean=train_batch(tracks,split['fit'],n,sr,seed,i,pairs,d);p,z,first,gate=model(y);rec=reconstruction(p,x);firstloss=reconstruction(first,x);base=nm(y,x);harm=torch.relu(nm(p,x)-base*1.05).mean();loss=rec+.35*firstloss+.1*harm;aux=rec.new_zeros(());unc=rec.new_zeros(())
        if clean:loss=loss+2*reconstruction(p,y)
        if method!='DIRECT':
            # Cross-content prediction and relative descriptor target, content transfer uses same simulator rule.
            swap=torch.cat([z[pairs:],z[:pairs]]);pred=model.forward_op(x,swap);aux=reconstruction(pred,y);sig=(descriptor(y,sr)-descriptor(x,sr)).detach();sigloss=F.smooth_l1_loss(model.enc.sig(z),sig);align=(z[:pairs]-z[pairs:]).square().mean();# anti-collapse via target variance, not an assertion of independence
            std=(z.var(0,unbiased=False)+1e-4).sqrt();var=torch.relu(.3-std).mean();loss=loss+.45*aux+.35*sigloss+.02*align+.025*var
            if method=='UNIFIED':
                with torch.no_grad():truth=model.forward_op(x,z.detach());e=(truth-y).square();k=max(1,min(n,sr//100));rel=F.avg_pool1d(e,k,stride=k)/(F.avg_pool1d(y.square(),k,stride=k)+1e-6);target=F.interpolate(torch.exp(-rel.clamp(0,20)),size=n,mode='linear',align_corners=False)
                unc=F.mse_loss(gate,target);loss=loss+.15*unc
                frozen={k:v.detach() for k,v in model.forward_op.named_parameters()};fwd=torch.func.functional_call(model.forward_op,frozen,(p,z.detach()));loss=loss+.10*(torch.log1p(nm(fwd,y))*target.mean((1,2))).mean()
        ensure(torch.isfinite(loss).item(),'Nonfinite loss');opt.zero_grad(set_to_none=True);loss.backward();gn=torch.nn.utils.clip_grad_norm_(model.parameters(),5,error_if_nonfinite=True);opt.step()
        if i%25==0 or i+1==steps:
            hist.append(dict(step=i+1,loss=float(loss.detach()),rec=float(rec.detach()),forward=float(aux.detach()),uncertainty=float(unc.detach()),grad=float(gn)));print('[TRAIN]',method,i+1,steps,'loss',round(float(loss.detach()),5),'sec',round(time.monotonic()-t,1),flush=True)
        if i+1==steps or time.monotonic()-last>=cfg['CHECKPOINT_INTERVAL_SEC']:
            st.checkpoint(method,dict(method=method,step=i+1,model=model.state_dict(),optimizer=opt.state_dict(),history=hist));st.tick(True);last=time.monotonic()
    return model.eval(),hist

@torch.no_grad()
def overlap_full(net,x,n,device,style='NORMAL',return_diag=False):
    L=x.shape[-1];hop=n//2;starts=list(range(0,max(1,L-n+1),hop));last=max(0,L-n)
    if starts[-1]!=last:starts.append(last)
    win=np.maximum(np.hanning(n),1e-3);out=np.zeros((2,L),np.float64);den=np.zeros(L,np.float64);codes=[];trust=[]
    for s in starts:
        a=torch.from_numpy(m.fitlen(x[:,s:s+n],n))[None].to(device);pred,z,_,gate=net(a,style=style);y=pred[0].cpu().numpy();codes.append(z[0].cpu().numpy());
        if gate is not None:trust.append(float(gate.mean()))
        l=min(n,L-s);out[:,s:s+l]+=y[:,:l]*win[:l];den[s:s+l]+=win[:l]
    result=(out/den.clip(1e-12)).astype(np.float32)
    if return_diag:return result,dict(code=np.mean(codes,axis=0).tolist(),trust_mean=float(np.mean(trust)) if trust else None)
    return result

def run(cfg):
    start=time.monotonic();d=device(cfg);seed=int(cfg['SEED']);isfull=cfg['MODE']=='FULL';sr=SR if isfull else 4000;n=4*sr if isfull else 2048;w=24 if isfull else 8;dim=48 if isfull else 16;steps=int(cfg['UPDATES']) if isfull else int(cfg.get('SYNTH_UPDATES',2));tracks,split=load_tracks(cfg,fit=True);plan=plan_for(cfg,split);parity_canary(cfg,tracks,plan)
    protocol=dict(study='B3',job=int(cfg['JOB_ID']),mode=cfg['MODE'],seed=seed,sr=sr,samples=n,width=w,embedding=dim,steps=steps,pairs=int(cfg.get('PAIRS',2)),methods=METHODS,plan_sha=digest(plan),m19_ref=M19['source_report_sha256'],code=cfg['CODE_ID'],versions=runtime_versions(),device=str(d),gpu=torch.cuda.get_device_name(0) if d.type=='cuda' else 'CPU',split=split,train_simulator='B3-wide-1',test_used=False)
    st=Store(cfg,f'TRACE_B3_{cfg["MODE"]}_J{cfg["JOB_ID"]}',protocol);models={};history={}
    # The first optimizer step is finite-checked; FULL-shape CPU gradient QA is bundled.
    for method in METHODS:
        models[method],history[method]=train(method,tracks,split,cfg,d,seed,sr,n,w,dim,steps,st)
    # Do not reserialize finalized weights on resume. A unique run UUID binds both reports and models.
    weight_files={f'{method}_weights.pth':st.out/f'{method}_weights.pth' for method in METHODS};weight_files['run_identity.json']=st.idfile;mp=st.out/'model_manifest.json'
    if mp.exists():
        manifest=read_json(mp);ensure(manifest['identity']==st.id and manifest['run_uuid']==st.ident['run_uuid'] and set(manifest['files'])==set(weight_files),'Final model manifest mismatch');ensure(all(sha(weight_files[k])==v for k,v in manifest['files'].items()),'Final model weights corrupted')
        for method,model in models.items():
            check=torch.load(weight_files[f'{method}_weights.pth'],map_location='cpu',weights_only=True);ensure(all(torch.equal(v.cpu(),check['model'][k]) for k,v in model.state_dict().items()),'Resume changed final tensors')
    else:
        for method,model in models.items():
            p=weight_files[f'{method}_weights.pth'];b.atomic_torch(p,dict(run_uuid=st.ident['run_uuid'],identity=st.id,method=method,architecture={'sr':sr,'samples':n,'width':w,'embedding':dim},model={k:v.detach().cpu() for k,v in model.state_dict().items()}))
        manifest={'identity':st.id,'run_uuid':st.ident['run_uuid'],'files':{n:sha(p) for n,p in weight_files.items()},'architecture':{'sr':sr,'samples':n,'width':w,'embedding':dim}};write_json(mp,manifest)
    weight_files['model_manifest.json']=mp;model_zip=st.out.parent/(st.out.name+'_'+st.ident['run_uuid'][:8]+'_models.zip')
    if model_zip.exists():
        import zipfile
        with zipfile.ZipFile(model_zip) as z:ensure(set(z.namelist())==set(weight_files) and all(hashlib.sha256(z.read(k)).hexdigest()==sha(v) for k,v in weight_files.items()),'Existing model ZIP mismatch')
    else:b.zip_atomic(model_zip,weight_files)
    write_json(st.out/'training_history.json',history)
    rows=[]
    for i,r in enumerate(plan):
        cid=r['case_id'];old=st.get(cid)
        if old is None:
            g,x,gc,xc,gl,xl,p,hs=case_audio(cfg,tracks,r);inputsr=xc if sr==SR else m.resample(xc,SR,sr);lift=lambda a:m.fitlen(m.resample(a,sr,SR),gc.shape[-1]);waves={'COPY44':xc}
            diagnostics={}
            for name,model in models.items():
                pred,diagnostics[name]=overlap_full(model,inputsr,n,d,return_diag=True);waves[name]=lift(pred)
            waves['UNIFIED_FIRST']=lift(overlap_full(models['UNIFIED'],inputsr,n,d,'FIRST'));waves['UNIFIED_ZERO_CORRECTION']=lift(overlap_full(models['UNIFIED'],inputsr,n,d,'ZERO_CORRECTION'));old=score_rows(r,waves,gc,xc,gl,xl,hs,int(cfg['JOB_ID']))
            for row in old:
                if row['method'] in diagnostics:row.update(operator_code=json.dumps(diagnostics[row['method']]['code']),trust_mean=diagnostics[row['method']]['trust_mean'])
            st.put(cid,old)
        rows.extend(old);st.tick();print('[B3 M19]',i+1,len(plan),r['kind'],flush=True)
    rank=[]
    for method in METHODS:
        sub=[r for r in rows if r['method']==method and r['kind']!='clean'];codes=np.asarray([json.loads(r['operator_code']) for r in sub]);svals=np.linalg.svd(codes-codes.mean(0),compute_uv=False);p=svals**2/max(float(np.sum(svals**2)),1e-12);nz=p>0;effective=float(np.exp(-np.sum(p[nz]*np.log(p[nz]))));rank.append(dict(method=method,dimension=dim,effective_rank=effective,cases=len(sub),mean_trust=float(np.mean([r['trust_mean'] for r in sub])) if method=='UNIFIED' else None))
    write_json(st.out/'operator_diagnostics.json',rank)
    write_json(st.out/'audit.json',dict(seconds=time.monotonic()-start,train_updates=steps*len(METHODS),model_zip_sha256=sha(model_zip),test_used=False,fullband=isfull,metric='M19-proxy-v1',perceptual=False))
    return st.finish(rows,plan,{k:st.out/k for k in ('audit.json','model_manifest.json','training_history.json','operator_diagnostics.json')})
