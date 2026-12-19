import numpy as np,torch
from torch.nn import functional as F
from scipy.signal import resample_poly
from math import gcd
from store import ensure
from common import sha
from pathlib import Path

def rs(x,a,b):
    if a==b:return np.ascontiguousarray(x,dtype=np.float32)
    g=gcd(a,b);return np.ascontiguousarray(resample_poly(x,b//g,a//g,axis=-1),dtype=np.float32)
class Codec:
    def __init__(self,name,asset,device,source_sr):
        self.name=name;self.asset=asset;self.dev=device;self.source_sr=source_sr;self.sr=asset['sr'];self.hop=asset['hop'];self.ch=asset['channels'];self.synthetic=asset.get('synthetic',False)
        if not self.synthetic:
            from diffusers import AutoencoderOobleck,AutoencoderKLKVAEAudio
            for f,h in asset['sha256'].items():ensure(sha(Path(asset['path'])/f)==h,'Asset changed after preflight')
            cls=AutoencoderOobleck if name=='OOBLECK' else AutoencoderKLKVAEAudio
            self.net=cls.from_pretrained(asset['path'],local_files_only=True,torch_dtype=torch.float32).to(device).float().eval().requires_grad_(False)
    @torch.no_grad()
    def encode(self,x):
        x=rs(x,self.source_sr,self.sr);t=torch.from_numpy(x.copy())[None].to(self.dev);n=t.shape[-1];t=F.pad(t,(0,(-n)%self.hop+self.hop))
        if self.synthetic:
            # Non-learned toy codec only for plumbing QA, not comparable to real codecs.
            z=F.avg_pool1d(t,self.hop,self.hop);z=z.repeat(1,self.ch//2,1)
        else:z=self.net.encode(t).latent_dist.mode()
        ensure(z.ndim==3 and z.shape[1]==self.ch and torch.isfinite(z).all().item(),'Codec latent shape/finite');return z[0].detach().cpu().float()
    @torch.no_grad()
    def decode(self,z,n):
        z=z[None].to(self.dev);a=F.interpolate(z[:,:2],scale_factor=self.hop,mode='linear',align_corners=False) if self.synthetic else self.net.decode(z).sample
        ensure(a.ndim==3 and a.shape[1]==2 and torch.isfinite(a).all().item(),'Codec output shape/finite');native_n=round(n*self.sr/self.source_sr);ensure(a.shape[-1]>=native_n,'Codec too short; no silent zero padding');a=rs(a[0,:,:native_n].detach().cpu().float().numpy(),self.sr,self.source_sr);ensure(a.shape[-1]>=n,'Resampling length');return a[:,:n].copy()
    def native(self,x):return self.decode(self.encode(x),x.shape[-1])
    def canary(self,n):
        t=np.arange(n)/self.source_sr;x=np.stack([.05*np.sin(2*np.pi*173*t+90*t*t),.05*np.sin(2*np.pi*231*t+40*t*t)]).astype(np.float32);z=self.encode(x);a=self.decode(z,n);ensure(a.shape==x.shape and np.isfinite(a).all(),'Codec API canary');return dict(latent_shape=list(z.shape),native_nmse=float(np.mean((a-x)**2)/np.mean(x*x)),output_samples=n)
    def windowed(self,x,seconds=10,hop_seconds=5,score=None):
        n=x.shape[-1];w=min(n,seconds*self.source_sr);h=min(w,hop_seconds*self.source_sr);starts=list(range(0,n-w+1,h));
        if starts[-1]!=n-w:starts.append(n-w)
        a=np.zeros_like(x);weight=np.zeros(n,np.float32);win=np.maximum(np.hanning(w).astype(np.float32),.001)
        for off in starts:
            if score is not None and (off+w<=score.start or off>=score.stop):continue
            a[:,off:off+w]+=self.native(x[:,off:off+w])*win;weight[off:off+w]+=win
        if score is not None:ensure((weight[score]>0).all(),"OLA coverage")
        return a/np.maximum(weight,1e-8)
