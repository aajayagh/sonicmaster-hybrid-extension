"""D031-only controlled degradation operators. Numpy render; Torch counterpart in loss.
No change to historical D029/D030 waveform contract."""
import math
import numpy as np
from scipy import signal,ndimage
from plan31 import SR,PAPER19,seed

ROOM={'small_room','big_room','mixed_room','real_rir'}
BAND={'clarity':(4000,10000,-1),'boominess':(45,150,-1),'airiness':(10000,22050,-1),
      'brightness':(6000,22050,1),'darkness':(6000,22050,-1),'muddiness':(200,500,1),
      'warmth':(45,400,-1),'vocals':(350,3500,-1)}
def spec(kind,sev,rng,irs):
    db={1:5.,2:10.,3:17.}[sev]
    if kind in BAND or kind in ('microphone','xband'):
        f=np.linspace(0,SR/2,513)
        if kind in BAND:
            lo,hi,sign=BAND[kind];lo*=rng.uniform(.9,1.1);hi=min(SR/2,hi*rng.uniform(.95,1.05))
            def rise(c):return 1/(1+np.exp(-np.clip((np.log(np.maximum(f,10))-np.log(c))*10,-60,60)))
            w=rise(lo)*(1-rise(hi)) if hi<SR/2*.98 else rise(lo); g=sign*db*w
        elif kind=='microphone':g=np.interp(f,[0,100,300,1000,2500,5000,10000,22050],[-db,-db*.65,-3,0,3,1,-db*.55,-db])
        else:g=np.interp(np.log(np.maximum(f,20)),np.log(np.geomspace(20,22050,10)),rng.uniform(-db*.55,db*.55,10))
        ir=signal.firwin2(513,f/(SR/2),10**(g/20),window='hann').astype(np.float32)
        return dict(kind='conv',offset=256,h=np.stack([ir,ir]))
    if kind in ROOM:
        if kind=='real_rir':
            assert irs,'Measured partition RIR missing'
            ir=irs[int(rng.integers(len(irs)))].copy(); ir=ir[:,:2*SR]
            # Fixed measured IR truncated to 2s, normalized and add direct dry component.
            norm=np.sqrt(np.sum(ir**2,axis=1,keepdims=True)).clip(1e-8);ir=ir/norm
        else:
            rt={'small_room':.28,'big_room':.9,'mixed_room':.65}[kind]*[.75,1.,1.3][sev-1]
            n=min(2*SR,int(SR*rt*1.6));t=np.arange(n)/SR
            ir=rng.normal(size=(2,n))*np.exp(-6.91*t/rt);ir[:,:int(.018*SR)]=0
            if kind=='mixed_room':ir[:,int(.05*SR):]+=rng.normal(size=(2,n-int(.05*SR)))*np.exp(-6.91*t[int(.05*SR):]/(rt*.6))
            ir/=np.sqrt(np.sum(ir**2,axis=1,keepdims=True)).clip(1e-8)
        mix=[.25,.45,.65][sev-1];ir=(ir*mix).astype(np.float32);ir[:,0]+=1-mix
        return dict(kind='conv',offset=0,h=ir)
    if kind=='volume':return dict(kind='volume',gain=float(10**(rng.choice([-1,1])*db/20)))
    if kind=='destereo':return dict(kind='stereo',gain=[.65,.35,.10][sev-1])
    if kind=='clipping':return dict(kind='clip',threshold=None,quantile=[.995,.97,.9][sev-1])
    if kind=='compression':return dict(kind='comp',threshold=[.16,.10,.065][sev-1],ratio=[2.,4.,8.][sev-1])
    if kind=='punch':return dict(kind='punch',amount=[.35,.6,.85][sev-1])
    if kind=='clean':return dict(kind='identity')
    raise ValueError(kind)
def envelope_np(y,n):
    p=np.mean(y*y,axis=0,dtype=np.float32);return np.sqrt(np.maximum(ndimage.uniform_filter1d(p,n,mode='constant'),1e-10))
def apply_np(y,o):
    k=o['kind']
    if k=='conv':return np.stack([signal.fftconvolve(y[i],o['h'][i])[o['offset']:o['offset']+y.shape[-1]] for i in range(2)]).astype(np.float32)
    if k=='volume':return y*o['gain']
    if k=='stereo':
        m=y.mean(0);s=(y[0]-y[1])*.5*o['gain'];return np.stack([m+s,m-s])
    if k=='clip':
        if o['threshold'] is None:o['threshold']=max(1e-4,float(np.quantile(np.abs(y),o['quantile'])))
        return np.clip(y,-o['threshold'],o['threshold'])
    if k=='comp':
        e=envelope_np(y,883);gain=np.maximum(e/o['threshold'],1.)**(1/o['ratio']-1);return y*gain
    if k=='punch':
        a=envelope_np(y,221);b=envelope_np(y,4411);gain=1-o['amount']*np.clip((a/b-1)/2,0,1);return y*gain
    if k=='identity':return y.copy()
    raise ValueError(k)
def make(g,row,irs):
    rng=np.random.default_rng(row['seed']);k=row['kind'];sev=row['severity']
    # At most one reverb per mixed chain to retain enough observed interior.
    kinds=[k]
    if k=='mixed3':
        n=int(rng.integers(2,5));pool=list(PAPER19);kinds=[]
        for _ in range(n):
            v=pool.pop(int(rng.integers(len(pool))));kinds.append(v)
            if v in ROOM:pool=[w for w in pool if w not in ROOM]
    y=g.copy();ops=[]
    for v in kinds:
        o=spec(v,sev if sev else 1,rng,irs);y=np.ascontiguousarray(apply_np(y,o),np.float32);ops.append(o)
    assert np.isfinite(y).all() and y.shape==g.shape
    return y,ops,kinds
def encode(ops):
    meta=[];arr={}
    for i,o in enumerate(ops):
        q={k:v for k,v in o.items() if k!='h'}
        if 'h' in o:arr[f'ir{i}']=o['h'];q['hkey']=f'ir{i}'
        meta.append(q)
    return meta,arr
def decode(z,meta):
    return [({**{k:v for k,v in o.items() if k!='hkey'},'h':z[o['hkey']].copy()} if 'hkey' in o else dict(o)) for o in meta]
def margins(ops):
    left=right=0
    for o in ops:
        if o['kind']=='conv':left+=o['h'].shape[-1]-1-o['offset'];right+=o['offset']
        elif o['kind']=='comp':left+=441;right+=441
        elif o['kind']=='punch':left+=2205;right+=2205
    return left,right

def apply_torch(y,ops):
    import torch
    from torch.nn import functional as F
    for o in ops:
        k=o['kind']
        if k=='conv':
            h=torch.as_tensor(o['h'],device=y.device,dtype=y.dtype);n=y.shape[-1]+h.shape[-1]-1;fft=1<<(n-1).bit_length()
            z=torch.fft.irfft(torch.fft.rfft(y,n=fft)*torch.fft.rfft(h,n=fft),n=fft);y=z[...,o['offset']:o['offset']+y.shape[-1]]
        elif k=='volume':y=y*o['gain']
        elif k=='stereo':
            m=y.mean(0);s=(y[0]-y[1])*.5*o['gain'];y=torch.stack([m+s,m-s])
        elif k=='clip':y=y.clamp(-o['threshold'],o['threshold'])
        elif k in ('comp','punch'):
            def env(n):
                q=F.pad(y.square().mean(0),(n//2,n//2));cs=F.pad(q.cumsum(0,dtype=torch.float64),(1,0));return ((cs[n:]-cs[:-n])/n).float().clamp_min(1e-10).sqrt()
            if k=='comp':y=y*(env(883)/o['threshold']).clamp_min(1).pow(1/o['ratio']-1)
            else:y=y*(1-o['amount']*((env(221)/env(4411)-1)/2).clamp(0,1))
        elif k!='identity':raise ValueError(k)
    return y
