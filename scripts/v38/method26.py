"""Input-only stereo waveform regression. Compute these functions only inside a Kaggle worker."""
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

WIDTH=(2,8,16,24,40)
DILATIONS=(1,2,4,8,16,32,64,128)
ARMS=('direct26','linear26','blend26')


def guard():
    assert Path.cwd()==Path('/kaggle/temp/r26') and Path('/kaggle/working').is_dir()


def scale(x):
    return x.square().mean((-1,-2),keepdim=True).clamp_min(1.e-8).sqrt()


class Block(nn.Module):
    def __init__(self,c,d):
        super().__init__()
        self.local=nn.Conv1d(c,c,3,dilation=d,padding=d,groups=c)
        self.gate=nn.Conv1d(c,2*c,1)

    def forward(self,x):
        return x+.5*F.glu(self.gate(F.silu(self.local(x))),dim=1)


class StereoResidual(nn.Module):
    def __init__(self):
        super().__init__()
        guard()
        pairs=list(zip(WIDTH,WIDTH[1:]))
        self.enc=nn.ModuleList(nn.Conv1d(a,b,8,4,2) for a,b in pairs)
        self.blocks=nn.Sequential(*(Block(WIDTH[-1],d) for d in DILATIONS))
        self.dec=nn.ModuleList(nn.Conv1d(b,4*a,3,1,1) for a,b in reversed(pairs))
        nn.init.zeros_(self.dec[-1].weight)
        nn.init.zeros_(self.dec[-1].bias)

    def forward(self,x):
        assert x.ndim==3 and x.shape[1]==2
        n=x.shape[-1]
        h=F.pad(x,(0,(-n)%256))
        skip=[]
        for layer in self.enc:
            h=F.silu(layer(h))
            skip.append(h)
        h=self.blocks(h)
        for idx,layer in enumerate(self.dec):
            if idx:
                h=h+skip[-1-idx]
            z=layer(h)
            batch,width,t=z.shape
            h=z.reshape(batch,width//4,4,t).transpose(2,3).reshape(batch,width//4,t*4)
            if idx+1<len(self.dec):
                h=F.silu(h)
        assert h.shape[-1]>=n
        return x+h[...,:n]


def restore(path):
    guard()
    net=StereoResidual()
    with np.load(path,allow_pickle=False) as archive:
        assert set(archive.files)==set(net.state_dict())
        params={k:torch.from_numpy(archive[k]) for k in archive.files}
    assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in params.values())
    net.load_state_dict(params,strict=True)
    return net.eval()


@torch.inference_mode()
def direct(net,x):
    guard()
    assert x.ndim==2 and x.shape[0]==2
    u=x.unsqueeze(0)
    level=scale(u)
    u=u/level
    pair=net(torch.cat((u,u.flip(1)),dim=0))
    return (.5*(pair[0]+pair[1].flip(0)))*level[0]


def mix(observation,teacher):
    goal=scale(teacher)
    aligned=observation*(goal/scale(observation)).clamp(.1,10.)
    mean=.5*(aligned+teacher)
    return mean*(goal/scale(mean)).clamp(.1,10.)


@torch.inference_mode()
def predict(net,x,s,smoke):
    guard()
    assert x.shape==s.shape==(2,1320960)
    x,s=(torch.as_tensor(np.ascontiguousarray(v),dtype=torch.float32) for v in (x,s))
    y=direct(net,x)
    arms=dict(direct26=y,linear26=mix(x,s),blend26=mix(y,s))
    assert tuple(arms)==ARMS
    residual=None
    if smoke:
        swapped=direct(net,x.flip(0)).flip(0)
        residual=float(torch.max(torch.abs(y-swapped)))
        assert residual<=1.e-5 and float((mix(x,x)-x).abs().amax())<=1.e-5
    assert all(z.shape==x.shape and torch.isfinite(z).all() and z.abs().amax()>0 for z in arms.values())
    return {k:v.numpy().T.copy() for k,v in arms.items()},residual
