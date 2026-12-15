"""Time allocation within a stereo band. Operations run in private Kaggle sessions."""
from pathlib import Path

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from scripts.extension.v4_models import lr_to_ms, ms_to_lr, stft_ms, istft_ms
from .method16 import WIDTHS, guard, interpolate, smooth

TRAIN=('fitpair','fitinput','fitteacher')
USE={'time20':'fitpair','free20':'fitpair','input20':'fitinput','teacher20':'fitteacher','mean20':None}


def tracks(z):
    """Log energy relative to the temporal mean of the same band."""
    guard()
    assert z.ndim==4 and z.shape[1:3]==(2,1025)
    power=z.abs().square().sum(1)
    band=torch.stack([block.sum(1) for block in power.split(WIDTHS,1)],1)
    def relative(width):
        energy=smooth(band,width).clamp_min(1e-12)
        return torch.log(energy/energy.mean(-1,keepdim=True))
    return relative(3),relative(43)


def observations(x,s,role):
    guard()
    assert role in TRAIN
    a,b=s if role=='fitteacher' else x
    c,d=x if role=='fitinput' else s
    delta=(a-c).clamp(-10.,10.)
    freq=torch.linspace(-1,1,64,dtype=a.dtype,device=a.device)[None,:,None].expand_as(a)
    f=torch.stack((a/5,b/5,c/5,d/5,delta/5,delta.abs()/5,freq),1)
    return f,.5*(a+c)


class Allocation(nn.Module):
    def __init__(self):
        super().__init__()
        guard()
        self.start=nn.Conv2d(7,24,1)
        self.blocks=nn.ModuleList(nn.Conv2d(24,24,3,padding=d,dilation=d)
                                  for d in ((1,1),(1,2),(2,4),(2,8),(4,16)))
        self.end=nn.Conv2d(24,1,1)
        nn.init.zeros_(self.end.weight)
        nn.init.zeros_(self.end.bias)

    def forward(self,x,s,role):
        inputs,center=observations(x,s,role)
        y=F.silu(self.start(inputs))
        for conv in self.blocks:
            y=y+.5*F.silu(conv(y))
        return center+6*torch.tanh(self.end(y).squeeze(1)/3)


def network(path):
    guard()
    model=Allocation()
    with np.load(path,allow_pickle=False) as z:
        assert set(z.files)==set(model.state_dict())
        params={k:torch.from_numpy(z[k]) for k in z.files}
    assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in params.values())
    model.load_state_dict(params,strict=True)
    return model.eval()


def energy(z):
    return z.abs().double().square().sum((1,3),keepdim=True)


def conserve(z,raw):
    """One positive scale per Fourier bin, shared by both stereo components."""
    before=energy(z)
    after=energy(z*raw)
    scale=torch.where(before>0,(before/after.clamp_min(1e-100)).sqrt(),torch.ones_like(before))
    result=z*(raw*scale.float())
    error=((energy(result)-before).abs()/before.clamp_min(1e-20)).amax()
    assert torch.isfinite(result).all() and error<=1e-5
    return result,float(error)


@torch.inference_mode()
def correct(x,s,paired,model,mode,smoke):
    guard()
    role=USE[mode]
    assert (model is None)==(role is None)
    def tensor(w):
        assert w.shape==(1320960,2)
        return torch.from_numpy(w.T.copy()).float()[None]
    a,b,y=map(tensor,(x,s,paired))
    xlev=tracks(stft_ms(lr_to_ms(a)))
    slev=tracks(stft_ms(lr_to_ms(b)))
    z=stft_ms(lr_to_ms(y))
    base=tracks(z)[0]
    target=.5*(xlev[0]+slev[0]) if role is None else model(xlev,slev,role)
    # A normalized geometric mean is the no-network ablation.
    ratio=target.log_softmax(-1)-base.log_softmax(-1)
    db=smooth(4*torch.tanh((10/np.log(10))*ratio/4),3)
    assert torch.isfinite(db).all() and db.abs().amax()<=4.000001
    gain=(10.**(interpolate(db)/20))[:,None]
    if mode=='free20':
        out,drift=z*gain,None
    else:
        out,drift=conserve(z,gain)
    gap=None
    if smoke:
        ident,_=conserve(z,torch.ones_like(gain))
        reconstructed=ms_to_lr(istft_ms(ident,length=y.size(-1)))
        gap=float((reconstructed-y).abs().max())
        assert gap<=1e-5
        if role in ('fitinput','fitteacher'):
            side=xlev if role=='fitinput' else slev
            assert torch.equal(target,model(side,side,role))
        if role is None:
            assert torch.equal(target,observations(xlev,slev,'fitpair')[1])
    result=ms_to_lr(istft_ms(out,length=y.size(-1)))
    level,ref=[(v.square().mean()+1e-12).sqrt() for v in (result,b)]
    if level>1e-6 and ref>1e-6:
        result=result*(ref/level)
    assert result.shape==y.shape and torch.isfinite(result).all()
    return result[0].T.contiguous().numpy(),gap,drift
