"""One conditional complex residual network; same parameter count in every arm."""
import torch
from torch import nn
from torch.nn import functional as F
SR=44100
CROP=3*SR
VARIANTS={
 'A':dict(anchor=False,phase=False,dynamics=False,identity=False),
 'B':dict(anchor=True,phase=False,dynamics=False,identity=False),
 'C':dict(anchor=True,phase=True,dynamics=False,identity=False),
 'D':dict(anchor=True,phase=False,dynamics=True,identity=False),
 'E':dict(anchor=True,phase=True,dynamics=True,identity=True),
}
def ms(x):
    return torch.stack([(x[:,0]+x[:,1])*.5,(x[:,0]-x[:,1])*.5],1)
def lr(x):
    return torch.stack([x[:,0]+x[:,1],x[:,0]-x[:,1]],1)
def spectra(x,n,hop=None):
    b,c,t=x.shape
    return torch.stft(x.reshape(b*c,t),n,hop or n//4,window=torch.hann_window(n,device=x.device,dtype=x.dtype),return_complex=True).reshape(b,c,n//2+1,-1)
def inverse(z,length,n=1024,hop=256):
    b,c,f,t=z.shape
    return torch.istft(z.reshape(b*c,f,t),n,hop,window=torch.hann_window(n,device=z.device,dtype=z.real.dtype),length=length).reshape(b,c,length)
class Block(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.body=nn.Sequential(nn.GroupNorm(4,32),nn.SiLU(),nn.Conv2d(32,32,3,padding=(1,d),dilation=(1,d),groups=32),nn.Conv2d(32,32,1),nn.GroupNorm(4,32),nn.SiLU(),nn.Conv2d(32,32,1))
    def forward(self,x):return x+self.body(x)
class Residual(nn.Module):
    def __init__(self):
        super().__init__()
        self.stem=nn.Conv2d(12,32,5,stride=(4,2),padding=2)
        self.ctx=nn.Sequential(nn.Linear(8,32),nn.SiLU(),nn.Linear(32,32))
        self.blocks=nn.Sequential(*(Block(d) for d in (1,2,4,8,1,2)))
        self.head=nn.Conv2d(32,4,1)
        self.gain=nn.Linear(32,1)
        for p in (self.head,self.gain):nn.init.zeros_(p.weight);nn.init.zeros_(p.bias)
    def forward(self,x,a,c):
        scale=x.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
        zx=spectra(ms(x/scale),1024)/32
        za=spectra(ms(a/scale),1024)/32
        def feat(z):return torch.cat([torch.asinh(z.real),torch.asinh(z.imag),torch.log1p(z.abs())],1)
        h=self.blocks(self.stem(torch.cat([feat(zx),feat(za)],1))+self.ctx(c)[:,:,None,None])
        q=F.interpolate(self.head(h),size=za.shape[-2:],mode='bilinear',align_corners=False)
        # A low nonzero energy floor allows synthesis of missing side information.
        cap=za.abs()+.15*za.abs().mean((1,2,3),keepdim=True)+.01
        residual=torch.complex(q[:,:2].tanh(),q[:,2:].tanh())*cap
        gain=10**(self.gain(h.mean((2,3))).tanh()*6/20)
        out=lr(inverse((za+residual)*32,x.shape[-1]))*scale
        return out*gain[:,:,None]
def loss(y,g,x,clean,variant):
    c=VARIANTS[variant]
    s=g.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
    yn,gn=y/s,g/s
    l=(yn-gn).abs().mean()
    for n in (512,1024,2048):
        a,b=spectra(yn,n).abs(),spectra(gn,n).abs()
        l=l+.15*(torch.log1p(a)-torch.log1p(b)).abs().mean()
    rms=lambda v:v.square().mean((1,2)).add(1e-8).sqrt()
    l=l+.1*(rms(yn).log()-rms(gn).log()).abs().mean()
    if c['phase']:
        a,b=spectra(ms(yn),1024)/32,spectra(ms(gn),1024)/32
        l=l+.25*(a-b).abs().mean()+.25*(ms(yn)[:,1]-ms(gn)[:,1]).abs().mean()
    if c['dynamics']:
        def env(v):
            return F.avg_pool1d(v.square().mean(1,keepdim=True),441,441).add(1e-6).sqrt().log()
        a,b=env(yn),env(gn)
        l=l+.2*(a-b).abs().mean()+.2*(a.diff()-b.diff()).abs().mean()
        l=l+.15*(F.avg_pool1d(a,31,1)-F.avg_pool1d(b,31,1)).abs().mean()
        l=l+.2*(yn.diff()-gn.diff()).abs().mean()
    if c['identity']:
        per=((y-x)/s).abs().mean((1,2))
        l=l+.5*(per*clean).mean()
    return l
@torch.no_grad()
def infer(model,x,a,c):
    # 3s, 50% overlap, normalized full-length synthesis; no prompt or task labels.
    n=x.shape[-1];step=CROP//2
    starts=list(range(0,max(n-CROP+1,1),step))
    if starts[-1]!=max(0,n-CROP):starts.append(max(0,n-CROP))
    out=torch.zeros_like(x);norm=torch.zeros(n,device=x.device)
    w=torch.hann_window(CROP,periodic=False,device=x.device).clamp_min(.01)
    for start in starts:
        xx=x[...,start:start+CROP];aa=a[...,start:start+CROP]
        length=xx.shape[-1]
        if length<CROP:xx=F.pad(xx,(0,CROP-length));aa=F.pad(aa,(0,CROP-length))
        y=model(xx,aa,c)[...,:length]
        out[...,start:start+length]+=y*w[:length];norm[start:start+length]+=w[:length]
    return out/norm.clamp_min(1e-5)
