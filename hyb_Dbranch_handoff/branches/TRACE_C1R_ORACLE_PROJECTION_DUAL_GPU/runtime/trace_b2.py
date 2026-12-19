"""TRACE-B: shared operator representation and blind restoration feasibility.
No SonicMaster weights, task labels or true operator parameters at inference.
"""
from __future__ import annotations
import os, sys, json, math, time, hashlib, zipfile, io, uuid, random, subprocess, shutil, platform
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as F

SCHEMA='D027-TRACE-B2-v1'
OPS=('gain','spectral','echo','clip','dynamics','stereo','bandwidth')
TRAIN_PAIRS=(('gain','spectral'),('echo','gain'),('stereo','clip'),('dynamics','spectral'),('bandwidth','stereo'))
NOVEL_PAIRS=(('clip','echo'),('echo','bandwidth'),('spectral','stereo'),('dynamics','gain'),('clip','spectral'))
METHODS=('COPY','DIRECT','ANTI','PHYS','UNIFIED')
JOBS={0:(31,()),1:(59,()),2:(83,()),3:(31,('echo',)),4:(31,('clip','dynamics'))}

def jb(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(jb(x)).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(8<<20),b''):h.update(b)
    return h.hexdigest()
def atomic_json(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+'.tmp');t.write_bytes(jb(x));os.replace(t,p)
def readj(p):return json.loads(Path(p).read_text())
def atomic_torch(p,x):
    p=Path(p);t=p.with_name(p.name+'.tmp');torch.save(x,t);os.replace(t,p)
def zip_atomic(p,files):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+'.tmp')
    with zipfile.ZipFile(t,'w',zipfile.ZIP_STORED,allowZip64=True) as z:
        for n,f in sorted(files.items()):z.write(f,n)
    os.replace(t,p)

def preflight(cfg):
    import soundfile as sf
    from scipy import signal
    assert hasattr(signal,'resample_poly') and hasattr(sf,'read')
    assert hasattr(torch,'fft') and hasattr(torch.linalg,'vector_norm')
    torch.set_num_threads(int(cfg.get('CPU_THREADS',2)))
    device='cpu' if cfg['MODE']=='SYNTHETIC' else 'cuda'
    if device=='cuda' and not torch.cuda.is_available():raise RuntimeError('Enable a GPU in this notebook. No CPU fallback for real benchmark.')
    if device=='cuda':
        z=torch.ones(2,2,256,device=device);assert torch.isfinite(torch.fft.rfft(z)).all().item()
        print('[CUDA]',torch.cuda.get_device_name(0),'visible=',torch.cuda.device_count(),flush=True)
    print('[DEPENDENCY PASS]',torch.__version__,np.__version__,pd.__version__,flush=True)
    return torch.device(device)

def load_data(cfg,contract,sr,validation_only=False):
    """Only the 52 development songs are opened; test file bytes never read."""
    import soundfile as sf
    from scipy.signal import resample_poly
    root=Path(cfg.get('INPUT_ROOT','/kaggle/input'));override=cfg.get('DATA_OVERRIDE','')
    candidates=[Path(override)] if override else sorted({p.parent for p in root.rglob('restoration64_manifest.json')})
    valid=[];reject=[]
    for d in candidates:
        try:
            if digest(readj(d/'restoration64_manifest.json'))!=contract['manifest_sha256']:raise ValueError('manifest identity differs from TRACE-A')
            if sha(d/'metadata.csv')!=contract['metadata_sha256']:raise ValueError('metadata SHA mismatch')
            if sha(d/'degradation_generator.py')!=contract['generator_sha256']:raise ValueError('generator SHA mismatch')
            valid.append(d)
        except Exception as e:reject.append((str(d),str(e)))
    if not valid:raise RuntimeError('Restoration64 matching TRACE-A not found. Attach extracted dataset or set DATA_OVERRIDE. '+str(reject)[:1000])
    data=valid[0];meta=pd.read_csv(data/'metadata.csv').set_index('track',verify_integrity=True);split=contract['split']
    groups=[set(split[k]) for k in ('fit','calibration','validation','test_reserved')]
    assert [len(v) for v in groups]==[30,10,12,12] and len(set.union(*groups))==64 and set(meta.index)==set.union(*groups)
    assert meta.source_id.nunique()==64 and groups[0]|groups[1]==set(meta.index[meta.split=='train']) and groups[2]==set(meta.index[meta.split=='val']) and groups[3]==set(meta.index[meta.split=='test'])
    # verify before decoding, and use only fit/validation. Calibration is locked but not tuned on.
    tracks={}; hashes={}; resampled={};g=math.gcd(sr,44100)
    for t in ([] if validation_only else split['fit'])+split['validation']:
        p=data/'ground_truth'/f'{t}.wav';h=sha(p)
        if h!=str(meta.loc[t,'wav_sha256']):raise RuntimeError('WAV SHA mismatch '+t)
        x,s=sf.read(p,dtype='float32',always_2d=True)
        if s!=44100 or x.shape!=(90*44100,2) or not np.isfinite(x).all():raise RuntimeError('WAV format mismatch '+t)
        a=resample_poly(x.T,sr//g,44100//g,axis=-1).astype(np.float32)
        if a.shape!=(2,90*sr) or not np.isfinite(a).all():raise RuntimeError('Resample mismatch '+t)
        tracks[t]=np.ascontiguousarray(a);hashes[t]=h;resampled[t]=hashlib.sha256(tracks[t].tobytes()).hexdigest()
    print('[DATA PASS]',len(tracks),'development tracks; reserved test not opened',flush=True)
    return tracks,split,digest({'wav_sha256':hashes,'metadata':contract['metadata_sha256'],'sr':sr,'resampling':'scipy_resample_poly','resampled_pcm_sha256':resampled})

def synthetic_data(sr):
    # Distinct procedurally generated tracks, not real music. Same identities in every run.
    tracks={};t=np.arange(sr*5,dtype=np.float32)/sr
    for j in range(24):
        r=np.random.default_rng(20261214+j);x=np.zeros((2,len(t)),np.float32)
        for k in range(7):
            f=float(r.uniform(55,sr*.36));ph=float(r.uniform(0,6.28));mod=.55+.45*np.sin(2*np.pi*r.uniform(.3,3)*t+r.uniform(0,6.28))
            s=(r.uniform(.025,.11)*mod*np.sin(2*np.pi*f*t+ph)).astype(np.float32)
            x[0]+=s;x[1]+=float(r.uniform(.55,1.4))*np.roll(s,int(r.integers(-7,8)))
        for k in range(12):
            at=int(r.integers(0,len(t)-int(sr*.09)));n=int(sr*.08);tt=np.arange(n)/sr
            s=(.11*np.exp(-tt*60)*np.sin(2*np.pi*r.uniform(100,sr*.38)*tt)).astype(np.float32)
            x[0,at:at+n]+=s;x[1,at:at+n]+=s*r.uniform(.5,1.3)
        x*=np.float32(r.uniform(.55,1.2)/max(1,float(np.abs(x).max())))
        tracks[f'synth_{j:02d}']=x
    keys=list(tracks);split={'fit':keys[:16],'calibration':keys[16:18],'validation':keys[18:],'test_reserved':[]}
    return tracks,split,digest({k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in tracks.items()})

# All operators receive the same per-example rules on two unrelated tracks.
# Operator inputs below are available to the simulator/evaluator ONLY.
def draw_params(op,regime,r,n):
    u=lambda a,b:r.uniform(a,b,n).astype(np.float32)
    sign=lambda:r.choice([-1.,1.],n).astype(np.float32)
    if op=='gain':p=u(-12,-3);q=u(0,0)
    elif op=='spectral':p=u(3,8)*sign();q=u(.10,.30)
    elif op=='echo':p=u(.12,.40);q=u(.010,.035)
    elif op=='clip':p=u(1.35,2.25);q=u(.90,1.10)
    elif op=='dynamics':p=u(1.5,3);q=u(0,.40)
    elif op=='stereo':p=u(.35,.80);q=u(-.10,.10)
    elif op=='bandwidth':p=u(.32,.70);q=u(3,5)
    else:raise ValueError(op)
    if regime=='param':
        if op=='gain':p=u(3,9)
        elif op=='spectral':q=u(.48,.72)
        elif op=='echo':q=u(.045,.075)
        elif op=='clip':q=u(.55,.75)
        elif op=='dynamics':q=u(.72,1)
        elif op=='stereo':q=u(.25,.45)*sign()
        elif op=='bandwidth':q=u(8,12)
    if regime=='severe':
        if op=='gain':p=u(-28,-18)
        elif op=='spectral':p=u(12,18)*sign()
        elif op=='echo':p=u(.60,.85)
        elif op=='clip':p=u(.45,.80)
        elif op=='dynamics':p=u(5,9)
        elif op=='stereo':p=u(.04,.15)
        elif op=='bandwidth':p=u(.09,.20)
    return np.stack([p,q],axis=1)

def env(x,k):
    k=int(k)|1
    h=k//2; a=x.square().mean(1,keepdim=True); q=F.pad(a,(h,h)); c=F.pad(q.cumsum(-1),(1,0)); pos=torch.arange(a.shape[-1],device=x.device); count=(torch.minimum(pos+h+1,torch.full_like(pos,a.shape[-1]))-torch.maximum(pos-h,torch.zeros_like(pos))).clamp_min(1);return ((c[...,k:]-c[...,:-k])/count).clamp_min(1e-9).sqrt()

def apply_op(x,op,pq,sr,shift=False):
    p,q=pq[:,0,None,None],pq[:,1,None,None]
    if op=='gain':return x*torch.pow(10.,p/20)
    if op in ('spectral','bandwidth'):
        # Relative-to-Nyquist frequencies. Reflection padding reduces circular edge effects.
        n=x.shape[-1];pad=min(n-1,max(32,sr//30));a=F.pad(x,(pad,pad),mode='reflect');f=torch.linspace(0,1,a.shape[-1]//2+1,device=x.device)[None,None]
        if op=='spectral':
            shape=torch.exp(-.5*((f-q)/(.09 if not shift else .18))**2) if not shift else torch.sigmoid((f-q)*18)
            h=torch.pow(10.,p*shape/20)
        else:
            h=(1+(f/p.clamp_min(.01))**(2*q)).rsqrt() if not shift else torch.sigmoid((p-f)*35)
        return torch.fft.irfft(torch.fft.rfft(a)*h,n=a.shape[-1])[...,pad:pad+n]
    if op=='echo':
        n=x.shape[-1];i=torch.arange(n,device=x.device)[None,None];d=(q*sr).round().long().clamp_min(1);j=i-d
        delayed=torch.gather(x,-1,j.clamp(0,n-1).expand(-1,2,-1))*(j>=0)
        y=x+p*delayed
        if shift:
            j2=i-2*d;d2=torch.gather(x,-1,j2.clamp(0,n-1).expand(-1,2,-1))*(j2>=0);y=y+.55*p*d2
        return y
    if op=='clip':
        th=x.square().mean((1,2),keepdim=True).clamp_min(1e-9).sqrt()*p
        if shift:return torch.where(x>=0,th*torch.tanh(x/th),th*q*torch.tanh(x/(th*q)))
        return torch.maximum(torch.minimum(x,th),-th*q)
    if op=='dynamics':
        a=env(x,max(3,int(sr*.004)));b=env(x,max(3,int(sr*.04)));e=(1-q)*a+q*b;th=.85*e.mean(-1,keepdim=True).clamp_min(1e-6)
        factor=(e/th).clamp_min(1).pow(1/p-1)
        if shift:factor=(1+(e/th).square()).pow((1/p-1)/2)
        return x*factor
    if op=='stereo':
        m=x.mean(1,keepdim=True);s=(x[:,0:1]-x[:,1:2])*.5*p
        return torch.cat([(m+s)*(1+q),(m-s)*(1-q)],1)
    raise ValueError(op)

def simulate(a,chain,params,sr,regime):
    for op,p in zip(chain,params):a=apply_op(a,op,p,sr,shift=regime=='implementation')
    return a

def get_patch(tracks,k,start,n):
    a=tracks[k][:,int(start):int(start)+n]
    if a.shape!=(2,n):raise ValueError('Invalid patch '+k)
    return a

def batch_from_random(tracks,keys,n,sr,seed,step,holdout,batch,device):
    r=np.random.default_rng(seed*1000003+step);available=[v for v in OPS if v not in holdout];pairs=[v for v in TRAIN_PAIRS if not set(v)&set(holdout)]
    chance=float(r.random())
    chain=() if chance<.10 else pairs[int(r.integers(len(pairs)))] if chance<.43 and pairs else (available[int(r.integers(len(available)))],)
    aa=[];bb=[]
    for _ in range(batch):
        ia,ib=r.choice(len(keys),2,replace=False);ka,kb=keys[int(ia)],keys[int(ib)]
        for dest,k in ((aa,ka),(bb,kb)):
            # Reject near-silent patches with bounded attempts, preserving absolute gain.
            for _ in range(12):
                start=int(r.integers(0,tracks[k].shape[-1]-n+1));a=get_patch(tracks,k,start,n)
                if np.mean(a*a)>1e-5:break
            dest.append(a)
    a=torch.from_numpy(np.stack(aa)).to(device);b=torch.from_numpy(np.stack(bb)).to(device)
    p=[torch.from_numpy(draw_params(op,'id',r,batch)).to(device) for op in chain]
    return a,b,simulate(a,chain,p,sr,'id'),simulate(b,chain,p,sr,'id'),chain,p

def make_eval(tracks,keys,n,sr,mode):
    """Identical plan on every GPU; tracks disjoint from fit. No tuning on these rows."""
    specs=[]
    for reg in ('id','param','severe'):
        specs.extend((reg,(op,)) for op in OPS)
    specs.extend(('composition',p) for p in NOVEL_PAIRS)
    specs.extend(('order',p[::-1]) for p in TRAIN_PAIRS)
    specs.extend(('implementation',(op,)) for op in ('spectral','echo','clip','dynamics','bandwidth'))
    specs.append(('clean',()))
    if mode=='SMOKE':specs=[('id',('gain',)),('id',('echo',)),('param',('clip',)),('severe',('stereo',)),('composition',('clip','echo')),('clean',())];keys=keys[:2]
    if mode=='SYNTHETIC':specs=[('id',(op,)) for op in OPS]+[('param',('echo',)),('severe',('clip',)),('composition',('clip','echo')),('order',('spectral','gain')),('implementation',('bandwidth',)),('clean',())]
    rows=[]
    for j,(reg,chain) in enumerate(specs):
        for i,k in enumerate(keys):
            r=np.random.default_rng(650122+j*1009+i);other=keys[(i+1+j%(len(keys)-1))%len(keys)]
            if other==k:other=keys[(i+1)%len(keys)]
            def choose(t):
                for _ in range(20):
                    s=int(r.integers(0,tracks[t].shape[-1]-n+1));a=get_patch(tracks,t,s,n)
                    if np.mean(a*a)>1e-5:return s
                raise RuntimeError('No non-silent patch '+t)
            s,ds=choose(k),choose(other);p=[draw_params(op,reg,r,1)[0].tolist() for op in chain]
            rows.append(dict(case_id=f'{j:02d}_{i:02d}_{k}',regime=reg,chain=list(chain),track=k,start=s,donor=other,donor_start=ds,params=p))
    return rows

class Encoder(nn.Module):
    def __init__(self,w,d):
        super().__init__();self.conv=nn.Sequential(nn.Conv1d(2,w,15,4,7),nn.SiLU(),nn.Conv1d(w,w*2,9,4,4),nn.SiLU(),nn.Conv1d(w*2,w*2,9,4,4),nn.SiLU(),nn.Conv1d(w*2,w*2,9,4,4),nn.SiLU());self.fc=nn.Sequential(nn.Linear(w*4+12,d*2),nn.SiLU(),nn.Linear(d*2,d))
    def forward(self,x):
        h=self.conv(x);stats=torch.cat([h.mean(-1),h.std(-1,unbiased=False)],1)
        rms=x.square().mean(-1).clamp_min(1e-9).sqrt();peak=x.abs().amax(-1);m=x.mean(1);s=(x[:,0]-x[:,1])*.5
        f=torch.fft.rfft(x).abs().square().mean(1);bands=F.adaptive_avg_pool1d(f[:,None],6).squeeze(1);bands=torch.log1p(bands/(f.mean(-1,keepdim=True)+1e-7))
        extra=torch.cat([rms.clamp_min(1e-6).log(),peak.clamp_min(1e-6).log(),m.square().mean(-1,keepdim=True).clamp_min(1e-9).log(),s.square().mean(-1,keepdim=True).clamp_min(1e-9).log(),bands],1)
        return self.fc(torch.cat([stats,extra],1))

class CondNet(nn.Module):
    def __init__(self,w,d,channels=2):
        super().__init__();self.enc0=nn.Conv1d(channels,w,9,padding=4);self.enc1=nn.Conv1d(w,w*2,9,4,4);self.enc2=nn.Conv1d(w*2,w*3,9,4,4);self.enc3=nn.Conv1d(w*3,w*4,9,4,4)
        self.blocks=nn.ModuleList([nn.Conv1d(w*4,w*4,3,padding=v,dilation=v) for v in (1,2,4,8,16)])
        self.cond=nn.Linear(d,w*8);self.up2=nn.Conv1d(w*7,w*3,7,padding=3);self.up1=nn.Conv1d(w*5,w*2,7,padding=3);self.up0=nn.Conv1d(w*3,w,7,padding=3);self.out=nn.Conv1d(w,2,7,padding=3);nn.init.normal_(self.out.weight,std=.002);nn.init.zeros_(self.out.bias)
    def forward(self,x,z):
        a=F.silu(self.enc0(x));b=F.silu(self.enc1(a));c=F.silu(self.enc2(b));h=F.silu(self.enc3(c));gain,bias=self.cond(z).chunk(2,1);h=h*(1+.5*torch.tanh(gain[:,:,None]))+bias[:,:,None]
        for block in self.blocks:h=h+.5*F.silu(block(h))
        def up(h,s,l):return F.silu(l(torch.cat([F.interpolate(h,size=s.shape[-1],mode='linear',align_corners=False),s],1)))
        h=up(h,c,self.up2);h=up(h,b,self.up1);h=up(h,a,self.up0)
        return x[:,:2]+self.out(h)

class PhysicalStage(nn.Module):
    """Continuous bounded DSP composition. No task labels, argmax, or routing."""
    def __init__(self,d,sr):
        super().__init__();self.sr=sr;self.head=nn.Linear(d,20)
        nn.init.normal_(self.head.weight,std=.008);nn.init.zeros_(self.head.bias)
        with torch.no_grad():self.head.bias[12]=-4.;self.head.bias[15]=-4.
    def forward(self,x,z):
        p=self.head(z);n=x.shape[-1];pad=min(n-1,max(32,self.sr//30))
        # 8-knot log amplitude response: gain and spectral attenuation together.
        knots=2.5*torch.tanh(p[:,:8]);a=F.pad(x,(pad,pad),mode='reflect')
        h=F.interpolate(knots[:,None],size=a.shape[-1]//2+1,mode='linear',align_corners=True).exp()
        x=torch.fft.irfft(torch.fft.rfft(a)*h,n=a.shape[-1])[...,pad:pad+n]
        # Continuous fractional delays, two taps. Causal zero padding; no circular wrap.
        i=torch.arange(n,device=x.device,dtype=x.dtype)[None,None,:]
        def delay(q):
            t=i-q[:,None,None]*self.sr;k=t.floor();f=t-k
            def read(j):
                return torch.gather(x,-1,j.long().clamp(0,n-1).expand(-1,2,-1))*((j>=0)&(j<n))
            return (1-f)*read(k)+f*read(k+1)
        d1=.002+.088*torch.sigmoid(p[:,8]);d2=.002+.088*torch.sigmoid(p[:,9]-1.)
        x=x+.85*torch.tanh(p[:,10,None,None])*delay(d1)+.65*torch.tanh(p[:,11,None,None])*delay(d2)
        # Smooth mixture of identity and asymmetric bounded clipping; continuous strength.
        rms=x.square().mean((1,2),keepdim=True).clamp_min(1e-8).sqrt()
        th=rms*(.3+3.7*torch.sigmoid(p[:,13,None,None]));neg=th*(.45+1.1*torch.sigmoid(p[:,14,None,None]))
        clipped=torch.maximum(torch.minimum(x,th),-neg);x=x+torch.sigmoid(p[:,12,None,None])*(clipped-x)
        # Signal-dependent dynamics, not a stored gain envelope from another track.
        e1=env(x,max(3,int(self.sr*.004)));e2=env(x,max(3,int(self.sr*.04)))
        q=torch.sigmoid(p[:,16,None,None]);e=(1-q)*e1+q*e2;th=.85*e.mean(-1,keepdim=True).clamp_min(1e-6)
        exponent=-.9*torch.sigmoid(p[:,15,None,None]);x=x*(e/th).clamp(1,100).pow(exponent)
        # Continuous mid/side transform and channel imbalance.
        m=x.mean(1,keepdim=True);side=(x[:,0:1]-x[:,1:2])*.5*torch.exp(2.5*torch.tanh(p[:,17,None,None]));bal=.6*torch.tanh(p[:,18,None,None]);cross=.25*torch.tanh(p[:,19,None,None])
        return torch.cat([(m+side+cross*side)*(1+bal),(m-side+cross*side)*(1-bal)],1)

class PhysicalForward(nn.Module):
    def __init__(self,d,sr):super().__init__();self.stages=nn.ModuleList([PhysicalStage(d,sr),PhysicalStage(d,sr)])
    def forward(self,x,z):
        for stage in self.stages:x=stage(x,z)
        return x

class Shared(nn.Module):
    def __init__(self,w,d,method,sr):
        super().__init__();self.method=method;self.encoder=Encoder(w,d);self.inverse=CondNet(w,d,6)
        self.forward_model=None if method=='DIRECT' else CondNet(w,d) if method=='ANTI' else PhysicalForward(d,sr)
        if method=='UNIFIED':
            self.map=nn.Conv1d(2,2,9,padding=4);self.map_cond=nn.Linear(d,2);self.trust=nn.Linear(d,1)
    def reliability(self,y,z):return torch.sigmoid(self.map(y.abs())+self.map_cond(z)[:,:,None])
    def confidence(self,z):return torch.sigmoid(self.trust(z)).squeeze(1)
    def restore(self,y):
        z=self.encoder(y);p=self.inverse(torch.cat([y,y,torch.zeros_like(y)],1),z)
        if self.method=='UNIFIED':
            # Stop gradients into the learned operator from the correction step;
            # its forward supervision uses actual training counterfactuals.
            with torch.no_grad():err=y-self.forward_model(p.detach(),z.detach())
            err=err*self.reliability(y,z)*self.confidence(z)[:,None,None]
        else:err=y-p
        return self.inverse(torch.cat([p,y,err],1),z),z

def fixed_probe(n,sr,device):
    r=np.random.default_rng(68431);t=np.arange(n,dtype=np.float32)/sr
    x=r.normal(0,.12,(2,n)).astype(np.float32);x+=.15*np.sin(2*np.pi*173*t)[None,:]+.07*np.sin(2*np.pi*487*t)[None,:]
    x*= (.30+.70*(.5+.5*np.sin(2*np.pi*3.7*t)))[None,:]
    return torch.from_numpy(x).to(device)[None]

def signature(x,y,sr):
    # 12 fixed observable response descriptors on the SAME canonical probe.
    def desc(a):
        rms=a.square().mean((1,2)).clamp_min(1e-8).sqrt();spec=torch.fft.rfft(a).abs().square().mean(1)
        bands=F.adaptive_avg_pool1d(spec[:,None],6).squeeze(1).clamp_min(1e-7).log()*.5
        side=((a[:,0]-a[:,1])*.5).square().mean(-1).clamp_min(1e-8).log()*.5
        crest=a.abs().amax((1,2)).clamp_min(1e-6).log()-rms.log();en=env(a,max(3,int(sr*.012)))
        dyn=(en.std(-1,unbiased=False)/en.mean(-1).clamp_min(1e-6)).squeeze(1)
        cor=[]
        for delay in (.010,.035):
            k=max(1,int(delay*sr));cor.append((a[...,k:]*a[...,:-k]).mean((1,2))/rms.square().clamp_min(1e-8))
        return torch.cat([rms.log()[:,None],bands,side[:,None],crest[:,None],dyn[:,None],torch.stack(cor,1)],1)
    return ((desc(y)-desc(x))/2).clamp(-4,4)

def sensitivity(x,chain,p,sr):
    # Local perturbation transmission proxy, NOT a full inverse Jacobian or identifiability proof.
    i=torch.arange(x.shape[-1],device=x.device);v=torch.sin(i*1.731)[None,None,:]*torch.tensor([1.,-1.],device=x.device)[None,:,None]
    delta=.01*x.square().mean((1,2),keepdim=True).clamp_min(1e-6).sqrt()*v
    dy=simulate(x+delta,chain,p,sr,'id')-simulate(x,chain,p,sr,'id')
    k=33;num=F.avg_pool1d(dy.square(),k,stride=1,padding=k//2);den=F.avg_pool1d(delta.square(),k,stride=1,padding=k//2)
    return (num/den.clamp_min(1e-10)).clamp(0,1).sqrt()

def nmse(a,b):return (a-b).square().mean((1,2))/b.square().mean((1,2)).clamp_min(1e-8)
def loss(a,b):
    val=torch.log1p(nmse(a,b)).mean();return val+.25*torch.log1p(nmse(F.avg_pool1d(a,8),F.avg_pool1d(b,8))).mean()

class Snapshot:
    """Local atomic checkpoint, optional remote publisher. No network calls on training thread."""
    def __init__(self,out,cfg,identity):
        self.out=Path(out);self.cfg=cfg;self.id=identity;self.last=time.monotonic();self.proc=None;self.active=None;self.launched=None;self.latest=None;self.seq=0;self.token=None
        self.interval=int(cfg.get('CHECKPOINT_INTERVAL_SEC',300));assert self.interval>=60
        self.enabled=bool(cfg.get('ENABLE_HF_BACKUP',False));self.repo=cfg.get('HF_REPO','')
        if self.enabled:
            try:
                self.token=os.getenv('HF_CHECKPOINT_TOKEN')
                if not self.token:
                    from kaggle_secrets import UserSecretsClient
                    self.token=UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN')
                assert self.repo and self.token
                import huggingface_hub
            except Exception as e:self.enabled=False;print('[HF OPTIONAL DISABLED]',type(e).__name__,flush=True)
    def poll(self):
        if self.proc is not None and self.proc.poll() is not None:
            print('[HF SNAPSHOT EXIT]',self.proc.returncode,flush=True);self.proc=None;self.active=None
        if self.enabled and self.proc is None and self.latest and self.latest!=self.launched:
            try:
                env=dict(os.environ);env['TRACE_B_HF_TOKEN']=self.token
                self.proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'publish',str(self.latest),self.repo,self.id,str(self.latest)+'.remote.json'],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
                self.active=self.latest;self.launched=self.latest
            except Exception as e:print('[HF LAUNCH FAILED]',type(e).__name__,flush=True)
    def save(self,method,step,model,opt,history,force=False):
        self.poll();now=time.monotonic()
        if not force and now-self.last<self.interval:return
        self.last=now;self.seq+=1
        p=self.out/f'{method}.pt';atomic_torch(p,{'identity':self.id,'method':method,'step':step,'model':model.state_dict(),'optimizer':opt.state_dict(),'history':history})
        files={'run_identity.json':self.out/'run_identity.json'};files.update({v.name:v for v in self.out.glob('*.pt')})
        manifest={'identity':self.id,'files':{k:sha(v) for k,v in files.items()}};atomic_json(self.out/'snapshot_manifest.json',manifest);files['snapshot_manifest.json']=self.out/'snapshot_manifest.json'
        self.latest=self.out/'snapshots'/f'snapshot_{self.seq:05d}_{method}_{step:05d}.zip';zip_atomic(self.latest,files)
        self.poll();keep=set(sorted(self.latest.parent.glob('snapshot_*.zip'))[-2:]);keep.add(self.active)
        for f in self.latest.parent.glob('snapshot_*.zip'):
            if f not in keep:f.unlink()
        print('[CHECKPOINT LOCAL]',method,step,'cloud wait=0',flush=True)

def publish(p,repo,identity,status):
    try:
        from huggingface_hub import HfApi,hf_hub_download
        token=os.environ.pop('TRACE_B_HF_TOKEN');h=sha(p);api=HfApi(token=token);api.create_repo(repo_id=repo,repo_type='dataset',private=True,exist_ok=True)
        if not api.repo_info(repo_id=repo,repo_type='dataset').private:raise RuntimeError('Private repo required')
        rel=f'trace-b2/{identity}/{Path(p).stem}_{h[:16]}.zip';commit=api.upload_file(path_or_fileobj=p,path_in_repo=rel,repo_id=repo,repo_type='dataset',commit_message='TRACE-B periodic snapshot')
        r=hf_hub_download(repo_id=repo,repo_type='dataset',filename=rel,revision=commit.oid,token=token,force_download=True,etag_timeout=30)
        if sha(r)!=h:raise RuntimeError('Readback hash mismatch')
        atomic_json(status,{'status':'VERIFIED','sha256':h,'path':rel,'revision':commit.oid})
    except BaseException as e:atomic_json(status,{'status':'ERROR','type':type(e).__name__});raise SystemExit(1)

def restore_snapshot(path,out,identity):
    if not path:return
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('snapshot_manifest.json'));assert m['identity']==identity
        allowed={'run_identity.json'}|{m+'.pt' for m in METHODS[1:]}
        assert set(m['files'])<=allowed and 'run_identity.json' in m['files']
        for n,h in m['files'].items():
            b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
            if n=='run_identity.json':assert digest(json.loads(b))==identity
            else:
                p=out/n;t=p.with_name(p.name+'.tmp');t.write_bytes(b);os.replace(t,p)
    print('[MANUAL RESTORE VERIFIED]',Path(path).name,flush=True)

def train_one(method,tracks,split,cfg,device,seed,holdout,sr,n,w,d,steps,batch,out,identity,snapshot):
    torch.manual_seed(seed);model=Shared(w,d,method,sr).to(device);opt=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-4)
    history=[];start=0;p=out/f'{method}.pt';probe=fixed_probe(n,sr,device)
    if cfg.get('RESTORE_ZIP') and p.exists():
        st=torch.load(p,map_location=device,weights_only=True);assert st['identity']==identity and st['method']==method
        model.load_state_dict(st['model'],strict=True);opt.load_state_dict(st['optimizer']);history=st['history'];start=int(st['step']);assert 0<=start<=steps
    t=time.monotonic();model.train();micro=int(cfg.get('MICROBATCH',2));assert micro>0
    def reconstruction(pred,target,obs,clean):
        r=loss(pred,target);harm=F.relu(torch.log1p(nmse(pred,target))-torch.log1p(nmse(obs,target))).mean()
        return (3. if clean else 1.)*r+.25*harm
    for i in range(start,steps):
        a,b,y,yd,chain,params=batch_from_random(tracks,split['fit'],n,sr,seed,i,holdout,batch,device)
        opt.zero_grad(set_to_none=True);totals=[];rs=[];auxs=[];sigs=[];conss=[];maps=[]
        for j in range(0,batch,micro):
            aa,bb,yy,dd=[v[j:j+micro] for v in (a,b,y,yd)];ps=[v[j:j+micro] for v in params];frac=len(aa)/batch
            pred,z=model.restore(yy);pred2,z2=model.restore(dd)
            r=.5*(reconstruction(pred,aa,yy,not chain)+reconstruction(pred2,bb,dd,not chain));total=r
            aux=sig=cons=maploss=r.new_zeros(())
            if method!='DIRECT':
                pr=probe.expand(len(aa),-1,-1).contiguous()
                with torch.no_grad():pr_y=simulate(pr,chain,ps,sr,'id');sig_target=signature(pr,pr_y,sr)
                # Both anti-collapse and physical variants share the same forward and probe objectives.
                f1=model.forward_model(bb,z);f2=model.forward_model(aa,z2)
                aux=.5*(loss(f1,dd)+loss(f2,yy))+.15*.5*(loss(model.forward_model(pr,z),pr_y)+loss(model.forward_model(pr,z2),pr_y))
                sig=.5*(F.smooth_l1_loss(z[:,:12],sig_target)+F.smooth_l1_loss(z2[:,:12],sig_target))
                pair=(z[:,:12]-z2[:,:12]).square().mean()
                total=total+.5*aux+.7*sig+.1*pair
                if method=='UNIFIED':
                    with torch.no_grad():
                        sa=sensitivity(aa,chain,ps,sr);sb=sensitivity(bb,chain,ps,sr)
                        ca=torch.exp(-2*nmse(f1,dd));cb=torch.exp(-2*nmse(f2,yy))
                    maploss=.5*(F.mse_loss(model.reliability(yy,z),sa)+F.mse_loss(model.reliability(dd,z2),sb))+.5*(F.mse_loss(model.confidence(z),ca)+F.mse_loss(model.confidence(z2),cb))
                    # Frozen forward parameters in reconstruction consistency; no identity collusion gradient.
                    frozen={k:v.detach() for k,v in model.forward_model.named_parameters()}
                    fwd=lambda x,e:torch.func.functional_call(model.forward_model,frozen,(x,e.detach()))
                    cons=.5*((torch.log1p(nmse(fwd(pred,z),yy))*ca).mean()+(torch.log1p(nmse(fwd(pred2,z2),dd))*cb).mean())
                    total=total+.12*cons+.15*maploss
            if not torch.isfinite(total):raise RuntimeError('Nonfinite training loss '+method)
            (total*frac).backward();totals.append(float(total.detach())*frac);rs.append(float(r.detach())*frac);auxs.append(float(aux.detach())*frac);sigs.append(float(sig.detach())*frac);conss.append(float(cons.detach())*frac);maps.append(float(maploss.detach())*frac)
        grad=torch.nn.utils.clip_grad_norm_(model.parameters(),5.,error_if_nonfinite=True);opt.step()
        if i%25==0 or i==steps-1:
            history.append({'step':i+1,'loss':sum(totals),'restoration_loss':sum(rs),'forward_loss':sum(auxs),'signature_loss':sum(sigs),'consistency_loss':sum(conss),'map_loss':sum(maps),'grad_norm':float(grad)});elapsed=time.monotonic()-t;eta=elapsed/(i+1-start)*(steps-i-1)
            print(f'[TRAIN {method}] {i+1}/{steps} loss={sum(totals):.5f} restore={sum(rs):.5f} ETA compute={eta:.0f}s',flush=True)
        snapshot.save(method,i+1,model,opt,history,force=i+1==steps)
    mods=[model.encoder,model.inverse] if method!='UNIFIED' else [model.encoder,model.inverse,model.forward_model,model.map,model.map_cond,model.trust]
    return model.eval(),history,{'params_total':sum(p.numel() for p in model.parameters()),'params_inference':sum(p.numel() for mod in mods for p in mod.parameters()),'seconds_this_session':time.monotonic()-t,'restored_steps':start,'updates':steps}

def metric_arrays(y,g,sr):
    eps=1e-8;power=g.square().mean((1,2)).clamp_min(eps);v=nmse(y,g);rms=lambda x:x.square().mean((1,2)).clamp_min(eps).sqrt();rms_err=(20*torch.log10(rms(y)/rms(g))).abs()
    def ratio(x):return 10*torch.log10(((x[:,0]-x[:,1])*.5).square().mean(-1).clamp_min(eps)/x.mean(1).square().mean(-1).clamp_min(eps))
    side=(ratio(y)-ratio(g)).abs();pk=y.abs().amax((1,2));crest=(20*torch.log10(pk.clamp_min(1e-5)/rms(y))-20*torch.log10(g.abs().amax((1,2)).clamp_min(1e-5)/rms(g))).abs();ey=env(y,int(sr*.015));eg=env(g,int(sr*.015));dyn=(ey-eg).square().mean((1,2))/eg.square().mean((1,2)).clamp_min(eps)
    lsd=0.;high=0.
    for fft in (256,512):
        def spec(x):return torch.stft(x.flatten(0,1),fft,fft//4,window=torch.hann_window(fft,device=x.device),return_complex=True).abs().reshape(x.shape[0],2,fft//2+1,-1)
        ys,gs=spec(y),spec(g);scale=(power.sqrt()*math.sqrt(fft))[:,None,None,None].clamp_min(1e-5)
        e=(torch.log1p(ys/scale)-torch.log1p(gs/scale)).square();lsd=lsd+e.mean((1,2,3))*.5
        high=high+((ys[:,:,fft//8:]-gs[:,:,fft//8:]).square().mean((1,2,3))/gs[:,:,fft//8:].square().mean((1,2,3)).clamp_min(eps))*.5
    return {'NMSE':v,'SDR_dB':-10*torch.log10(v.clamp_min(1e-12)),'log_spec_mse':lsd,'high_band_NMSE':high,'rms_error_dB':rms_err,'side_ratio_error_dB':side,'crest_error_dB':crest,'envelope_NMSE':dyn,'peak':pk}

PROXY={'gain':'rms_error_dB','spectral':'log_spec_mse','echo':'NMSE','clip':'crest_error_dB','dynamics':'envelope_NMSE','stereo':'side_ratio_error_dB','bandwidth':'high_band_NMSE'}
@torch.no_grad()
def evaluate(models,tracks,plan,sr,n,device,holdout):
    rows=[];groups={};probe=fixed_probe(n,sr,device)
    for r in plan:groups.setdefault((r['regime'],tuple(r['chain'])),[]).append(r)
    for (reg,chain),group in groups.items():
        for j in range(0,len(group),8):
            rr=group[j:j+8];g=torch.from_numpy(np.stack([get_patch(tracks,r['track'],r['start'],n) for r in rr])).to(device);donor=torch.from_numpy(np.stack([get_patch(tracks,r['donor'],r['donor_start'],n) for r in rr])).to(device)
            ps=[torch.tensor([r['params'][i] for r in rr],dtype=torch.float32,device=device) for i in range(len(chain))];x=simulate(g,chain,ps,sr,reg);xd=simulate(donor,chain,ps,sr,reg);base=metric_arrays(x,g,sr);forward_copy=nmse(donor,xd)
            for method in METHODS:
                fwd=None;emb_same=None;emb_diff=None;sigerr=None;shuffle=None;codes=None;obs_err=None;maperr=None
                if method=='COPY':y=x;fwd=forward_copy
                else:
                    m=models[method];y,z=m.restore(x);codes=z.detach().cpu().tolist()
                    if m.forward_model is not None:
                        fwd=nmse(m.forward_model(donor,z),xd);z2=m.encoder(xd);emb_same=(z-z2).square().mean(1);emb_diff=(z-z2.roll(1,0)).square().mean(1) if len(rr)>1 else None
                        pr=probe.expand(len(rr),-1,-1).contiguous();sigerr=(z[:,:12]-signature(pr,simulate(pr,chain,ps,sr,reg),sr)).square().mean(1)
                        shuffle=nmse(m.forward_model(donor,z.roll(1,0)),xd) if len(rr)>1 else None
                        obs_err=nmse(m.forward_model(y,z),x)
                        if method=='UNIFIED' and reg!='implementation':maperr=(m.reliability(x,z)-sensitivity(g,chain,ps,sr)).square().mean((1,2))
                if not torch.isfinite(y).all():raise RuntimeError('Nonfinite output '+method)
                mm=metric_arrays(y,g,sr);change=nmse(y,x).sqrt();peak_ok=mm['peak']<=torch.maximum(g.abs().amax((1,2))+.02,torch.full_like(mm['peak'],1.05));metric_names=sorted(set(PROXY[op] for op in chain));ratios=[];valid=[]
                for name in metric_names:
                    den=base[name];ratios.append(mm[name]/den.clamp_min(1e-6));valid.append(den>1e-6)
                if ratios:
                    R=torch.stack(ratios);V=torch.stack(valid);ratio=(R*V).sum(0)/V.sum(0).clamp_min(1);eligible=V.any(0);no_harm=((R<=1.05)|~V).all(0)
                else:ratio=torch.zeros(len(rr),device=device);eligible=torch.zeros_like(ratio,dtype=torch.bool);no_harm=eligible
                success=eligible & (ratio<=.95) & no_harm & (mm['NMSE']<=.99*base['NMSE']) & (change>=.005) & peak_ok & (method!='COPY')
                for i,r in enumerate(rr):
                    row={k:r[k] for k in ('case_id','track','donor','regime')};row.update(chain='+'.join(chain) or 'clean',method=method,heldout_family=bool(set(chain)&set(holdout)),**{k:float(v[i]) for k,v in mm.items()},copy_NMSE=float(base['NMSE'][i]),relative_change=float(change[i]),harm10=bool(mm['NMSE'][i]>1.1*base['NMSE'][i]+1e-8) if chain else None,proxy_defined=bool(eligible[i]),proxy_ratio=float(ratio[i]) if eligible[i] else None,proxy_success=bool(success[i]) if chain else None,peak_ok=bool(peak_ok[i]),forward_transfer_NMSE=float(fwd[i]) if fwd is not None else None,embedding_same_l2=float(emb_same[i]) if emb_same is not None else None,embedding_shuffled_l2=float(emb_diff[i]) if emb_diff is not None else None)
                    row.update(signature_MSE=float(sigerr[i]) if sigerr is not None else None,forward_shuffled_NMSE=float(shuffle[i]) if shuffle is not None else None,observation_NMSE=float(obs_err[i]) if obs_err is not None else None,sensitivity_MSE=float(maperr[i]) if maperr is not None else None,embedding_json=json.dumps(codes[i],separators=(',',':')) if codes is not None else None)
                    if not all(math.isfinite(v) for v in row.values() if isinstance(v,float)):raise RuntimeError('Nonfinite metric')
                    rows.append(row)
        print('[EVAL]',reg,'+'.join(chain) or 'clean',len(group),'cases',flush=True)
    return pd.DataFrame(rows)

def run(cfg,contract):
    device=preflight(cfg);mode=cfg['MODE'];assert mode in ('SYNTHETIC','SMOKE','FULL');job=int(cfg['JOB_ID']);seed,holdout=JOBS[job]
    sr=4000 if mode=='SYNTHETIC' else 16000;n=2048 if mode=='SYNTHETIC' else 16384 if mode=='SMOKE' else 32768;w=8 if mode=='SYNTHETIC' else 24;d=16 if mode=='SYNTHETIC' else 32;steps=int(cfg.get('SYNTH_UPDATES',8)) if mode=='SYNTHETIC' else 3 if mode=='SMOKE' else int(cfg.get('FULL_UPDATES',2000));batch=4 if mode=='SYNTHETIC' else 4 if mode=='SMOKE' else 8
    if mode=='SYNTHETIC':tracks,split,data_hash=synthetic_data(sr)
    else:tracks,split,data_hash=load_data(cfg,contract,sr)
    plan=make_eval(tracks,split['validation'],n,sr,mode)
    if mode=='FULL':
        assert data_hash==contract['b_data_hash'], 'Resampled audio differs from historical TRACE-B; restore original scipy/soundfile/numpy environment or audit explicitly before comparing'
        assert digest(plan)==contract['b_eval_plan_sha'], 'Evaluation plan differs from frozen TRACE-B'
        print('[B PARITY PASS] exact data and 444-case plan',flush=True)
    common={'schema':SCHEMA,'mode':mode,'source_sha256':sha(Path(__file__).resolve()),'reference_contract':contract,'data_hash':data_hash,'split':split,'test_used':False,'sr':sr,'samples':n,'width':w,'embedding':d,'updates':steps,'batch':batch,'microbatch':int(cfg.get('MICROBATCH',2)),'eval_plan_sha':digest(plan),'training_pairs':[list(p) for p in TRAIN_PAIRS],'variants':list(METHODS),'torch':str(torch.__version__),'numpy':np.__version__,'scipy':__import__('scipy').__version__,'soundfile':__import__('soundfile').__version__,'device_type':device.type}
    ident={'common':common,'job_id':job,'seed':seed,'holdout':list(holdout),'hardware':torch.cuda.get_device_name(0) if device.type=='cuda' else platform.machine()};identity=digest(ident)
    out=Path(cfg.get('WORK_ROOT','/kaggle/working'))/f'TRACE_B2_{mode}_J{job}_{identity[:10]}'
    if out.exists():raise RuntimeError('Output directory already exists. Move it aside or use a fresh WORK_ROOT; manual restore is from explicit ZIP only.')
    out.mkdir(parents=True);atomic_json(out/'run_identity.json',ident);atomic_json(out/'eval_plan.json',plan);restore_snapshot(cfg.get('RESTORE_ZIP',''),out,identity)
    snap=Snapshot(out,cfg,identity);models={};hist={};timing={}
    print('[PLAN]',job,'seed',seed,'heldout',holdout,'eval cases',len(plan),'updates per method',steps,flush=True)
    for method in METHODS[1:]:models[method],hist[method],timing[method]=train_one(method,tracks,split,cfg,device,seed,holdout,sr,n,w,d,steps,batch,out,identity,snap)
    atomic_json(out/'training_history.json',hist);atomic_json(out/'timing.json',timing);df=evaluate(models,tracks,plan,sr,n,device,holdout);assert len(df)==len(plan)*len(METHODS) and not df.duplicated(['case_id','method']).any();df.to_csv(out/'case_metrics.csv',index=False)
    summary=df.groupby(['regime','method'],dropna=False).agg(cases=('case_id','size'),NMSE=('NMSE','mean'),forward_transfer_NMSE=('forward_transfer_NMSE','mean'),log_spec_mse=('log_spec_mse','mean'),proxy_success=('proxy_success','mean'),harm10=('harm10','mean')).reset_index();summary.to_csv(out/'summary.csv',index=False)
    # Portable model bundle; four variants are kept separate, never weight-averaged.
    model_files={'run_identity.json':out/'run_identity.json'}
    for method,m in models.items():
        p=out/f'{method}_weights.pth';atomic_torch(p,{'identity':identity,'method':method,'model':{k:v.detach().cpu() for k,v in m.state_dict().items()}});model_files[p.name]=p
    atomic_json(out/'model_manifest.json',{'identity':identity,'schema':SCHEMA,'architecture':{'width':w,'embedding':d,'sample_rate':sr,'patch_samples':n},'files':{k:sha(v) for k,v in model_files.items()}});model_files['model_manifest.json']=out/'model_manifest.json'
    model_zip=out.parent/f'{out.name}_models.zip';zip_atomic(model_zip,model_files)
    files={k:out/k for k in ('run_identity.json','eval_plan.json','training_history.json','timing.json','case_metrics.csv','summary.csv','model_manifest.json')};marker={'schema':SCHEMA,'status':'JOB_COMPLETE','common_id':digest(common),'identity':identity,'job_id':job,'cases':len(plan),'rows':len(df),'test_used':False,'files':{k:sha(v) for k,v in files.items()},'checkpoints':{p.name:sha(p) for p in out.glob('*.pt')},'model_zip_sha256':sha(model_zip)};atomic_json(out/'TRACE_B2_COMPLETE.json',marker);files['TRACE_B2_COMPLETE.json']=out/'TRACE_B2_COMPLETE.json'
    final=out.parent/f'{out.name}_reports.zip';zip_atomic(final,files);print('[COMPLETE]',final,'local verified; no mandatory HF wait',flush=True)
    if snap.proc is not None:print('[HF OPTIONAL ACTIVE] latest remote snapshot may not finish before session ends',flush=True)
    return final

if __name__=='__main__' and len(sys.argv)>1:
    if sys.argv[1]=='publish':publish(*sys.argv[2:])
    elif sys.argv[1]=='run':run(readj(sys.argv[2]),readj(sys.argv[3]))
