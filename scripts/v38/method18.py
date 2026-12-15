"""Stereo-shared complex filtering of aligned observations. Private Kaggle only."""
from pathlib import Path
import math

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from scripts.extension.v4_models import lr_to_ms, ms_to_lr, stft_ms, istft_ms

WIDTHS=(2,)*16+(6,)*16+(16,)*16+(40,)*15+(41,)
TRAIN=('fitphase','fitreal','fitpower')
USE={'f100k5':'fitphase','direct18':'fitphase','real18':'fitreal','level18':'fitpower','simple18':None}


def guard():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')


def norm(wave):
    return (wave.square().mean((1,2),keepdim=True)+1e-12).sqrt()


def analyze(wave):
    guard()
    assert wave.ndim==3 and wave.size(1)==2 and wave.dtype==torch.float32
    assert torch.isfinite(wave).all()
    return stft_ms(lr_to_ms(wave/norm(wave)))


def cross(a,b):
    # Sum over both orthonormal channels, then average within each band.
    # 1536 = two channels times squared norm of a length-2048 periodic Hann window.
    z=(a.conj()*b).sum(1)
    return torch.stack([chunk.mean(1) for chunk in z.split(WIDTHS,1)],1)/1536.


def observe(x,s):
    guard()
    z=cross(x,s)
    return torch.stack((cross(x,x).real.clamp_min(0),cross(s,s).real.clamp_min(0),z.real,z.imag),1)


def inputs(obs,kind):
    guard()
    assert kind in TRAIN
    x,s,cr,ci=obs.unbind(1)
    def scale(power):
        return ((10*torch.log10(power.clamp_min(1e-7))+15)/25).clamp(-3,3)
    def slow(v):
        return scale(F.avg_pool1d(F.pad(v,(10,10),mode='reflect'),21,stride=1))
    if kind=='fitpower':
        real,imag=torch.zeros_like(x),torch.zeros_like(s)
    else:
        den=(x*s).clamp_min(1e-14).sqrt()
        real=(cr/den).clamp(-1,1)
        imag=(ci/den).clamp(-1,1)
    freq=torch.linspace(-1,1,len(WIDTHS),device=x.device,dtype=x.dtype)[None,:,None].expand_as(x)
    return torch.stack((scale(x),scale(s),slow(x),slow(s),real,imag,freq),1)


class SharedFilter(nn.Module):
    def __init__(self):
        super().__init__()
        guard()
        self.start=nn.Conv2d(7,24,1)
        self.blocks=nn.ModuleList(nn.Conv2d(24,24,3,padding=step,dilation=step)
                                  for step in ((1,1),(1,2),(2,4),(2,8),(4,16)))
        self.end=nn.Conv2d(24,4,1)
        nn.init.zeros_(self.end.weight)
        nn.init.zeros_(self.end.bias)

    def forward(self,obs,kind):
        h=F.silu(self.start(inputs(obs,kind)))
        for layer in self.blocks:
            h=h+.5*F.silu(layer(h))
        select,gain,tx,ts=self.end(h).unbind(1)
        w=torch.sigmoid(select)
        a=torch.exp(math.log(2.)*torch.tanh(gain))
        # Keep the bands touching DC or Nyquist real in both training and synthesis.
        index=torch.arange(len(WIDTHS),device=w.device)
        rotate=((index>0)&(index<len(WIDTHS)-1)).to(w.dtype)[None,:,None]
        if kind=='fitreal':
            rotate=rotate*0
        tx,ts=[(math.pi/3)*rotate*torch.tanh(t) for t in (tx,ts)]
        return a*w*tx.cos(),a*w*tx.sin(),a*(1-w)*ts.cos(),a*(1-w)*ts.sin()


def apply_spectrum(x,s,coef):
    ar,ai,br,bi=coef
    indices=torch.repeat_interleave(torch.arange(len(WIDTHS)),torch.tensor(WIDTHS)).to(x.device)
    a=torch.complex(ar,ai).index_select(1,indices)
    b=torch.complex(br,bi).index_select(1,indices)
    return a[:,None]*x+b[:,None]*s


def network(path):
    model=SharedFilter()
    with np.load(path,allow_pickle=False) as arrays:
        assert set(arrays.files)==set(model.state_dict())
        params={k:torch.from_numpy(arrays[k]) for k in arrays.files}
    assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in params.values())
    model.load_state_dict(params,strict=True)
    return model.eval()


@torch.inference_mode()
def correct(x,s,paired,net,role,smoke):
    guard()
    assert role in USE and (net is None)==(USE[role] is None)
    def stereo(a):
        assert a.shape==(1320960,2)
        return torch.from_numpy(a.T.copy())[None].float()
    a,b=stereo(x),stereo(s)
    zx,zs=analyze(a),analyze(b)
    obs=observe(zx,zs)
    if net is None:
        half=torch.full_like(obs[:,0],.5)
        coef=(half,half*0,half,half*0)
    else:
        coef=net(obs,USE[role])
    combined=apply_spectrum(zx,zs,coef)
    def synth(z):
        return ms_to_lr(istft_ms(z,length=a.shape[-1]))
    def level(y):
        return y*(norm(b)/norm(y))
    direct=level(synth(combined))
    if role=='direct18':
        assert paired is None
        out=direct
    else:
        out=level((direct+stereo(paired))*.5)
    gap=None
    if smoke:
        gap=float((synth(stft_ms(lr_to_ms(b)))-b).abs().max())
        assert gap<=1e-5
        assert torch.isfinite(obs).all() and torch.isfinite(combined).all()
        assert torch.allclose(observe(zx.flip(1),zs.flip(1)),obs,atol=1e-5,rtol=1e-5)
        if role=='simple18':
            assert torch.allclose(combined,(zx+zs)*.5,atol=1e-5,rtol=1e-5)
        elif role=='level18':
            changed=obs.clone()
            changed[:,2:]=0.
            assert all(torch.equal(v,t) for v,t in zip(coef,net(changed,USE[role]),strict=True))
        elif role=='real18':
            assert not coef[1].count_nonzero() and not coef[3].count_nonzero()
    assert out.shape==b.shape and torch.isfinite(out).all() and out.abs().amax()>0
    return out[0].T.contiguous().numpy(),gap
