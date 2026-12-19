"""EQ_M2 reusable inference extracted from D028E. One configured device per process.
Waveform API: float32 stereo [2, samples], 44100 Hz, at least 1 second.
The original research worker is retained separately for full benchmark parity.
"""
import math
import hashlib
from pathlib import Path
import numpy as np
from scipy import signal
import torch
from torch import nn
from torch.nn import functional as F
SR=44100
EPS=1e-12
FEATURE_NAMES=[]
NFFT=4096
EHOP=1024
DEVICE=None
EW=None
D028_EQ={}
MASTER_NET=None
MASTER_MU=None
MASTER_SD=None
DEFAULT_WEIGHTS=Path(__file__).resolve().parents[1]/"weights"
def checked(y,ref):
 y=np.asarray(y,np.float32);assert y.shape==ref.shape and np.isfinite(y).all();return y


def rms_np(a): return np.sqrt(np.mean(np.square(a,dtype=np.float64)))


def router_features(x):
 x=np.asarray(x,dtype=np.float32);assert x.ndim==2 and x.shape[0]==2 and x.shape[1]>=SR and np.isfinite(x).all()
 mid=x.mean(0);side=(x[0]-x[1])*.5;eps=1e-12;feat={}
 def log(v):return float(np.log10(max(float(v),eps)))
 def quant(a,qs):return np.quantile(a,qs)
 def add(name,vs):
  for i,v in enumerate(np.atleast_1d(vs)):feat[f'{name}_{i}']=float(v)
 power=np.mean(x*x,dtype=np.float64);peak=float(np.max(np.abs(x)))
 feat.update(log_rms=.5*log(power),log_peak=log(peak),crest=log(peak)-.5*log(power),side_ratio=log(np.mean(side*side))-log(np.mean(mid*mid)),side_fraction=float(np.mean(side*side)/max(float(np.mean(side*side+mid*mid)),eps)),stereo_corr=float(np.dot(x[0],x[1])/max(float(np.linalg.norm(x[0])*np.linalg.norm(x[1])),eps)))
 # Stereo-linked level, local dynamics, flat-top evidence and transient statistics.
 frame=441;n=x.shape[-1]//frame;env=np.sqrt(np.mean(x[:,:n*frame].reshape(2,n,frame)**2,axis=(0,2))+eps);le=np.log10(env)
 add('env_quant',quant(le,[.05,.2,.5,.8,.95,.99]));feat['env_std']=float(le.std());add('env_diff',quant(abs(np.diff(le)),[.5,.9,.99]));feat['env_cv']=float(env.std()/max(env.mean(),eps))
 rel=np.abs(x)/max(peak,eps);add('near_peak',[(rel>=t).mean() for t in (.8,.95,.99,.999,.99999)])
 feat['flat_near_peak']=float(np.mean((rel[:,1:]>.8)&(abs(np.diff(x,axis=1))<max(peak,eps)*1e-5)))
 feat['zero_fraction']=float((abs(x)<1e-8).mean())
 # PSD and short-time spectral distributions, retaining stereo energy information.
 f,_,Z=signal.stft(x,fs=SR,nperseg=1024,noverlap=512,axis=-1,boundary=None,padded=False)
 p=np.mean(abs(Z)**2,axis=0,dtype=np.float64);avg=p.mean(1);total=max(float(avg.sum()),eps);framepower=np.maximum(p.sum(0),eps)
 edges=[0,60,150,250,400,700,1200,2000,3500,4000,6000,8000,10000,14000,18000,SR/2+1]
 for j,(lo,hi) in enumerate(zip(edges,edges[1:])):
  mask=(f>=lo)&(f<hi);v=p[mask].sum(0)/framepower
  feat[f'band{j}']=log(avg[mask].sum()/total);add(f'band_q{j}',quant(np.log10(np.maximum(v,eps)),[.1,.5,.9]))
 flat=np.exp(np.mean(np.log(p+eps),axis=0))/np.maximum(p.mean(0),eps);add('flatness',quant(flat,[.1,.5,.9]));cent=(f[:,None]*p).sum(0)/framepower/(SR/2);add('centroid',quant(cent,[.1,.5,.9]))
 normp=p/framepower;flux=np.sqrt(np.sum(np.diff(normp,axis=1)**2,axis=0));add('flux',quant(flux,[.1,.5,.9,.99]))
 # Decay/modulation proxies, not an explicit RT60 estimate.
 v=le-le.mean();spec=abs(np.fft.rfft(v))**2;mf=np.fft.rfftfreq(len(v),frame/SR);ss=max(float(spec.sum()),eps)
 for j,(lo,hi) in enumerate([(0.1,1),(1,3),(3,8),(8,20),(20,50)]):feat[f'mod{j}']=log(spec[(mf>=lo)&(mf<hi)].sum()/ss)
 arr=np.asarray(list(feat.values()),dtype=np.float64);assert np.isfinite(arr).all()
 if not FEATURE_NAMES:FEATURE_NAMES.extend(feat.keys())
 assert FEATURE_NAMES==list(feat.keys())
 return arr


def interp_weights(b):
 # Partition of unity on log-frequency grid, shared stereo gains.
 f=np.maximum(np.fft.rfftfreq(NFFT,1/SR),40.);c=np.geomspace(40,SR/2,b);w=np.stack([np.interp(np.log(f),np.log(c),np.eye(b)[j]) for j in range(b)],axis=1)
 assert np.allclose(w.sum(1),1.) and w.sum(0).min()>0
 return torch.tensor(w,dtype=torch.float32,device=DEVICE)


def getz(a):return torch.stft(a,NFFT,EHOP,window=EW,return_complex=True)


def band_db(z,w,local):
 p=z.abs().square().mean(0);b=(w.T@p)/w.sum(0)[:,None]
 if local:b=F.avg_pool1d(b[None],9,1,4,count_include_pad=False)[0].T
 else:b=b.mean(1)[None]
 return 10*torch.log10(b.clamp_min(1e-9))


def eqfeat(db):
 level=db.mean(-1,keepdim=True);return torch.cat([(db-level)/30,level/60],-1).clamp(-6,6)


class EQNet(nn.Module):
 def __init__(self,b):
  super().__init__();self.net=nn.Sequential(nn.Linear(b+1,96),nn.SiLU(),nn.Linear(96,64),nn.SiLU(),nn.Linear(64,b));nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
 def forward(self,x):return 12*torch.tanh(self.net(x))


@torch.no_grad()
def eq_predict(net,x,w,local,alpha=1.):
 z=getz(torch.from_numpy(x).to(DEVICE));db=band_db(z,w,local);gain=net(eqfeat(db))*alpha
 # Low-energy bins are not blindly boosted; limit unsupported bands by observed relative energy.
 available=((db-db.max(-1,keepdim=True).values+70)/30).clamp(0,1);gain=torch.where(gain>0,gain*available,gain)
 if local:gain=F.avg_pool1d(gain.T[None],9,1,4,count_include_pad=False)[0].T
 smooth=w@gain.T; y=torch.istft(z*10**(smooth[None]/20),NFFT,EHOP,window=EW,length=x.shape[-1]);return checked(y.cpu().numpy(),x)


class MasterNet(nn.Module):
 def __init__(self,d):
  super().__init__();self.net=nn.Sequential(nn.Linear(d,96),nn.SiLU(),nn.Linear(96,64),nn.SiLU(),nn.Linear(64,7));nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
 def forward(self,x):return torch.tanh(self.net(x))*torch.tensor([6.,.5,3.,6.,4.,4.,4.],device=x.device)


def envelope(x,win):
 # Pool stereo-linked RMS on 10ms blocks; smooth at frame rate, interpolate later.
 n=x.shape[-1];pad=(-n)%441;v=F.pad(x,(0,pad)).reshape(x.shape[0],2,-1,441).square().mean((1,3)).clamp_min(1e-10).sqrt();return F.avg_pool1d(v[:,None],win,1,win//2,count_include_pad=False)[:,0]


def dsp_controls(x,p):
 n=x.shape[-1];fast=envelope(x,3);slow=envelope(x,31);ref=slow.mean(-1,keepdim=True).clamp_min(1e-5)
 shape=(20*torch.log10(slow/ref)).clamp(-18,18)*p[:,1:2];trans=(20*torch.log10(fast/slow.clamp_min(1e-5))/12).clamp(-1,1)*p[:,2:3];gdb=(shape+trans+p[:,0:1]).clamp(-12,12)
 y=x*10**(F.interpolate(gdb[:,None],size=n,mode='linear',align_corners=False)/20)
 mid=y.mean(1);side=(y[:,0]-y[:,1])*.5*10**(p[:,3:4]/20);y=torch.stack([mid+side,mid-side],1)
 f=torch.fft.rfftfreq(n,1/SR,device=x.device);low=1-torch.sigmoid((torch.log(f.clamp_min(1))-math.log(250))/.4);high=torch.sigmoid((torch.log(f.clamp_min(1))-math.log(4000))/.4);midw=1-low-high
 db=p[:,4:5]*low+p[:,5:6]*midw+p[:,6:7]*high
 return torch.fft.irfft(torch.fft.rfft(y)*10**(db[:,None]/20),n=n)


@torch.no_grad()
def d028_eq(x,name,alpha=1.):
    net,w,local=D028_EQ[name]
    return eq_predict(net,x,w,local,alpha)


@torch.no_grad()
def d028_master(x,alpha=1.,group='ALL'):
    f=torch.as_tensor(router_features(x).astype(np.float32)[None],device=DEVICE)
    p=MASTER_NET(((f-MASTER_MU)/MASTER_SD).clamp(-8,8))*alpha
    if group=='LEVEL_DYN':p[:,3:]=0
    elif group!='ALL':raise ValueError(group)
    return checked(dsp_controls(torch.from_numpy(x[None]).to(DEVICE),p)[0].cpu().numpy(),x)


def d028_level(x):
    db=float(np.clip(-18-20*np.log10(max(rms_np(x),EPS)),-24,24))
    return checked(x*10**(db/20),x)


def eq_blend(x,a=1.):
    return checked(.5*d028_eq(x,'EQ32',a)+.5*d028_eq(x,'EQ_TF32',a),x)



EQ_CHECKPOINT_SHA='fb8bb8b82dc542b344159419a32060196b55cb3a42cbc391890ed8aca385072b'
M2_CHECKPOINT_SHA='6560acc7339ae91427dbbde98822e93fc9bf328ab1c55cf48ef9cdcf4a4036c8'

def _verified_load(path, digest):
    import io
    b=Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest:
        raise ValueError(f'Weight checksum mismatch: {path}')
    return torch.load(io.BytesIO(b),map_location='cpu',weights_only=True)

def configure(device='cpu',weights_dir=DEFAULT_WEIGHTS):
    global DEVICE,EW,D028_EQ,MASTER_NET,MASTER_MU,MASTER_SD
    weights_dir=Path(weights_dir)
    eq=_verified_load(weights_dir/'eq_models.pt',EQ_CHECKPOINT_SHA)
    m2=_verified_load(weights_dir/'master_controller.pt',M2_CHECKPOINT_SHA)
    assert eq['identity']=='a7318885bf0067545958c554129723b44ab1dd672241cdacaa4c3d6c2c65446a'
    assert m2['identity']=='8ec1559dcdff08efe7b94f6d42789d1040dda7a5840404b8ea3919141fc5527b'
    assert eq['fft']==NFFT and eq['hop']==EHOP
    DEVICE=torch.device(device)
    EW=torch.hann_window(NFFT,device=DEVICE)
    D028_EQ={}
    for name,local in [('EQ32',False),('EQ_TF32',True)]:
        net=EQNet(32).to(DEVICE)
        net.load_state_dict(eq['models'][name],strict=True)
        D028_EQ[name]=(net.eval().requires_grad_(False),interp_weights(32),local)
    # Initialize the same waveform feature order deterministically.
    router_features(np.zeros((2,SR),np.float32))
    assert m2['feature_names']==FEATURE_NAMES and m2['mu'].shape==m2['sd'].shape==(99,)
    assert torch.isfinite(m2['mu']).all() and (m2['sd']>0).all()
    MASTER_NET=MasterNet(99).to(DEVICE)
    MASTER_NET.load_state_dict(m2['state'],strict=True)
    MASTER_NET.eval().requires_grad_(False)
    MASTER_MU=m2['mu'].to(DEVICE)
    MASTER_SD=m2['sd'].to(DEVICE)

def restore(x, method='EQ_M2_FULLTRACK', sample_rate=44100):
    # Unnormalized same-length waveform, no prompt or GT; fulltrack D028E formulas.
    if MASTER_NET is None:
        raise RuntimeError('Call configure(device, weights_dir) first')
    if sample_rate!=SR:
        raise ValueError('Expected 44100 Hz; resample explicitly before calling')
    x=np.ascontiguousarray(x,dtype=np.float32)
    if x.ndim!=2 or x.shape[0]!=2 or x.shape[1]<SR or not np.isfinite(x).all():
        raise ValueError('Expected finite stereo [2, samples], >=1 second')
    if method=='EQ32':return d028_eq(x,'EQ32')
    if method=='EQ_TF32':return d028_eq(x,'EQ_TF32')
    if method=='M2':return d028_master(x)
    if method=='EQ_BLEND':return eq_blend(x)
    e=eq_blend(x)
    if method in ('EQ_M2','EQ_M2_FULLTRACK'):return d028_master(e)
    if method in ('EQ_M2_HALF','EQ_M2_HALF_FULLTRACK'):return d028_master(checked(x+.5*(e-x),x),.5)
    raise ValueError(method)
