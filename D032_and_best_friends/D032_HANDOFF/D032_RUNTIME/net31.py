"""Single differentiable multi-scale inverse model; no task label input."""
import math
import torch
from torch import nn
from torch.nn import functional as F
from d030_model import Residual as Old, spectra, inverse, ms, lr, loss as oldloss
from plan31 import SR

def crop_seconds(arm):return 3 if arm=='A' else 6
def model(arm):return Old() if arm=='A' else Inverse31()

class Sep(nn.Module):
    def __init__(self,channels,d):
        super().__init__();self.body=nn.Sequential(nn.GroupNorm(8,channels),nn.SiLU(),nn.Conv2d(channels,channels,3,padding=(1,d),dilation=(1,d),groups=channels),nn.Conv2d(channels,channels,1))
    def forward(self,x):return x+self.body(x)

class Temporal(nn.Module):
    def __init__(self,d):
        super().__init__();self.body=nn.Sequential(nn.GroupNorm(8,48),nn.SiLU(),nn.Conv1d(48,48,3,padding=d,dilation=d,groups=48),nn.Conv1d(48,48,1))
    def forward(self,x):return x+self.body(x)

class Inverse31(nn.Module):
    def __init__(self):
        super().__init__()
        self.stem=nn.Conv2d(20,48,5,stride=(4,4),padding=2)
        self.ctx=nn.Sequential(nn.Linear(8,48),nn.SiLU(),nn.Linear(48,48))
        self.body=nn.Sequential(*(Sep(48,d) for d in (1,2,4,8,1,2)))
        self.time=nn.Sequential(*(Temporal(d) for d in (1,2,4,8,16,32)))
        # 2 signed log gains, complex cross-channel pair, 4 complex lag taps per MS channel,
        # and complex additive residual per channel.
        self.head=nn.Conv2d(48,2+4+16+4,1)
        self.env=nn.Conv1d(48,1,1)
        self.wave=nn.Sequential(nn.Conv1d(6,12,9,padding=4),nn.SiLU(),nn.Conv1d(12,12,9,padding=4,groups=12),nn.SiLU(),nn.Conv1d(12,2,1))
        for m in (self.head,self.env,self.wave[-1]):nn.init.zeros_(m.weight);nn.init.zeros_(m.bias)

    def forward(self,x,a,c):
        scale=x.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
        xn,an=x/scale,a/scale
        zx,za=[spectra(ms(v),1024)/32 for v in (xn,an)]
        def feat(z):return torch.cat([torch.asinh(z.real),torch.asinh(z.imag),torch.log1p(z.abs())],1)
        base=torch.cat([feat(zx),feat(za)],1)
        extra=[]
        for n in (512,2048):
            for v in (xn,an):
                zz=spectra(ms(v),n)/math.sqrt(n)
                extra.append(F.interpolate(torch.log1p(zz.abs()),size=za.shape[-2:],mode='bilinear',align_corners=False))
        h=self.body(self.stem(torch.cat([base,*extra],1))+self.ctx(c)[:,:,None,None])
        t=h.mean(2);tc=self.time(F.avg_pool1d(t,2,2,ceil_mode=True))
        t=t+F.interpolate(tc,size=h.shape[-1],mode='linear',align_corners=False);h=h+t[:,:,None,:]
        q=F.interpolate(self.head(h),size=za.shape[-2:],mode='bilinear',align_corners=False).tanh()
        gain=torch.pow(10.,q[:,:2]*18/20)
        z=za*gain
        cross=torch.complex(q[:,2:4],q[:,4:6])*.35
        z=z+cross*za.flip(1)
        # Multi-frame complex FIR on observed anchor; no circular time wrapping.
        for j,lag in enumerate((-32,-4,4,32)):
            v=za
            if lag>0:v=F.pad(v[...,:-lag],(lag,0)) if v.shape[-1]>lag else torch.zeros_like(v)
            else:v=F.pad(v[...,-lag:],(0,-lag)) if v.shape[-1]>-lag else torch.zeros_like(v)
            off=6+j*4;z=z+.18*torch.complex(q[:,off:off+2],q[:,off+2:off+4])*v
        # Energy floor shared across mid/side enables synthesis even if side or HF bin is zero.
        floor=.15*zx.abs().mean(dim=(1,2,3),keepdim=True)+.015
        amp=.6*zx.abs().mean(1,keepdim=True)+floor
        z=z+torch.complex(q[:,22:24],q[:,24:26])*amp
        y=lr(inverse(z*32,x.shape[-1]))
        envelope=F.interpolate(self.env(t).tanh(),size=x.shape[-1],mode='linear',align_corners=False)
        y=y*torch.pow(10.,envelope*12/20)
        diff=F.pad(xn.diff(dim=-1),(1,0))
        residual=self.wave(torch.cat([xn,y,diff],1)).tanh()*.35
        return (y+residual)*scale

@torch.no_grad()
def predict(net,x,a,c,arm):
    if arm=='A':
        from d030_model import infer
        return infer(net,x,a,c)
    n=x.shape[-1];length=crop_seconds(arm)*SR;hop=length//2
    starts=list(range(0,max(n-length+1,1),hop))
    if starts[-1]!=max(n-length,0):starts.append(max(n-length,0))
    y=torch.zeros_like(x);den=torch.zeros(n,device=x.device,dtype=x.dtype)
    w=torch.hann_window(length,periodic=False,device=x.device,dtype=x.dtype).clamp_min(.01)
    for st in starts:
        u=x[...,st:st+length];v=a[...,st:st+length];k=u.shape[-1]
        if k<length:u=F.pad(u,(0,length-k));v=F.pad(v,(0,length-k))
        p=net(u,v,c)[...,:k];y[...,st:st+k]+=p*w[:k];den[st:st+k]+=w[:k]
    return y/den.clamp_min(1e-6)

def features(y):
    # Energy-normalized log spectra, temporal envelope and side signal; no target label.
    a=spectra(ms(y),1024)/32
    return a

def targeted(y,g,x,clean,ops,clipmask,grouped=False):
    import augment31
    scale=g.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
    yn,gn=y/scale,g/scale
    a,b=features(yn),features(gn)
    # Relative spectral loss equally weighting fixed bands, floor prevents huge silence penalties.
    edges=(0,3,12,24,47,93,140,233,372,513)
    spec=0.
    for l,h in zip(edges,edges[1:]):
        ga=b[:,:,l:h].abs().square().mean((1,2,3),keepdim=True).sqrt().clamp_min(.02)
        spec=spec+((a[:,:,l:h].abs()-b[:,:,l:h].abs()).abs()/ga).mean()/9
    # phase error weighted by target energy; no undefined-angle division.
    ab=a.abs()*b.abs();cos=(a*b.conj()).real/ab.clamp_min(1e-6)
    phase=((1-cos.clamp(-1,1))*b.abs()).sum()/b.abs().sum().clamp_min(1e-6)
    side=(ms(yn)[:,1]-ms(gn)[:,1]).abs().mean()
    def env(v):
        n=v.shape[-1]//441*441
        return v[...,:n].reshape(v.shape[0],2,-1,441).square().mean((1,3)).clamp_min(1e-6).sqrt().log()
    e,h=env(yn),env(gn)
    dyn=(e-h).abs().mean()+.5*(e.diff()-h.diff()).abs().mean()
    decay=0.
    for lag in (5,20,50,100):
        if e.shape[-1]>lag:decay=decay+((e[:,lag:]-e[:,:-lag])-(h[:,lag:]-h[:,:-lag])).abs().mean()/4
    mask=clipmask.to(y.dtype)
    clip=((yn-gn).abs()*mask).sum()/mask.sum().clamp_min(1)
    identity=(((y-x)/scale).abs().mean((1,2))*clean).mean()
    trans=(yn.diff(dim=-1)-gn.diff(dim=-1)).abs().mean()
    consistency=y.new_zeros(())
    for i,oo in enumerate(ops):
        if not oo:continue # Historical operator not claimed differentiable.
        left,right=augment31.margins(oo);end=y.shape[-1]-right
        if end-left<SR:continue
        yy=augment31.apply_torch(y[i],oo)[...,left:end]
        xx=x[i,:,left:end]
        # FIT-generated data must be reproducible on observed interior. Canary on clean source.
        with torch.no_grad():
            direct=augment31.apply_torch(g[i],oo)[...,left:end]
            tol=(direct-xx).square().mean().sqrt()/xx.square().mean().sqrt().clamp_min(1e-4)
            if tol.item()>0.005:raise RuntimeError(f'Forward operator canary mismatch {float(tol):.6f}')
        consistency=consistency+((yy-xx)/scale[i]).abs().mean()/len(ops)
    if grouped:return (.30*identity+.12*consistency,.16*spec,.12*dyn+.08*decay+.25*clip+.10*trans,.10*phase+.20*side)
    return .16*spec+.10*phase+.20*side+.12*dyn+.08*decay+.25*clip+.30*identity+.10*trans+.12*consistency

def teacher_loss(y,target,weight,g):
    # target is an ensemble of only guarded local teacher signals, mask0 = no supervision.
    scale=g.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
    v=y/scale;t=target/scale
    w=weight[:,None,:]
    # weighted waveform and feature matching; use target for masked regions only.
    time=((v-t).abs()*w).sum()/(w.sum()*2).clamp_min(1)
    sv,st=features(v),features(t);tw=F.interpolate(w,size=sv.shape[-1],mode='linear',align_corners=False)[:,:,None,:]
    freq=((torch.log1p(sv.abs())-torch.log1p(st.abs())).abs()*tw).sum()/(tw.sum()*sv.shape[1]*sv.shape[2]).clamp_min(1)
    return .12*(time+freq)
