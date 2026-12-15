"""Local clean-level quantiles and bounded stereo gain. Private Kaggle execution only."""
from pathlib import Path

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from scripts.extension.v4_models import lr_to_ms, ms_to_lr, stft_ms, istft_ms


WIDTHS = (2,)*16 + (6,)*16 + (16,)*16 + (40,)*15 + (41,)
assert len(WIDTHS)==64 and sum(WIDTHS)==1025
TRAIN=('fitboth','fitx','fits')
USE={'n100k5':'fitboth','h100k5':'fitboth','fixed16':'fitboth',
     'onlyx16':'fitx','onlys16':'fits'}


def guard():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')


def smooth(z,width):
    half=width//2
    assert z.ndim==3 and width==2*half+1 and z.size(-1)>half
    return F.avg_pool1d(F.pad(z,(half,half),mode='reflect'),width,stride=1)


def levels(z):
    """Short and medium local band levels relative to broad power, all in dB."""
    guard()
    assert z.ndim==4 and z.shape[1:3]==(2,1025)
    power=z.abs().square().sum(1)
    bands=torch.stack([chunk.sum(1) for chunk in power.split(WIDTHS,1)],1)
    ref=smooth(bands.sum(1,keepdim=True),87).clamp_min(1e-16)
    def relative(n):
        return (10*torch.log10(1e-8+smooth(bands,n)/ref)).clamp(-80,10)
    return relative(3),relative(43)


def features(x,s,which):
    guard()
    assert which in TRAIN
    left=x if which!='fits' else s
    right=s if which!='fitx' else x
    a,b=left
    c,d=right
    delta=(a-c).clamp(-48,48)/24
    freq=torch.linspace(-1,1,64,dtype=a.dtype,device=a.device)[None,:,None].expand_as(a)
    f=torch.stack(((a+30)/20,(b+30)/20,(c+30)/20,(d+30)/20,delta,delta.abs(),freq),1)
    return f,(a+c)*.5


class LocalLevels(nn.Module):
    """A single location and two positive spacings prevent quantile crossing."""
    def __init__(self):
        super().__init__()
        guard()
        self.start=nn.Conv2d(7,24,1)
        self.blocks=nn.ModuleList(nn.Conv2d(24,24,3,padding=step,dilation=step)
                                  for step in ((1,1),(1,2),(2,4),(2,8),(4,16)))
        self.end=nn.Conv2d(24,3,1)
        nn.init.zeros_(self.end.weight)
        nn.init.zeros_(self.end.bias)

    def forward(self,x,s,which):
        f,base=features(x,s,which)
        h=F.silu(self.start(f))
        for layer in self.blocks:
            h=h+0.5*F.silu(layer(h))
        m,l,r=self.end(h).unbind(1)
        median=base+24*torch.tanh(m/4)
        return torch.stack((median-3*F.softplus(l),median,median+3*F.softplus(r)),1)


def commands(q,level,mode):
    assert mode in USE
    lower,mid,upper=q.unbind(1)
    if mode=='fixed16':
        lower=mid-(mid-lower).mean(-1,keepdim=True)
        upper=mid+(upper-mid).mean(-1,keepdim=True)
    if mode in ('h100k5','fixed16'):
        target=torch.minimum(upper,torch.maximum(lower,level))
    else:
        target=mid
    return smooth((target-level).clamp(-4,4),3)


def interpolate(gain):
    edges=np.r_[0,np.cumsum(WIDTHS)]
    centers=(edges[1:]+edges[:-1]-1)/2
    axis=np.log(np.clip(np.arange(1025),centers[0],centers[-1]))
    scale=np.log(centers)
    hi=np.clip(np.searchsorted(scale,axis),1,len(centers)-1)
    lo=hi-1
    w=torch.as_tensor((axis-scale[lo])/(scale[hi]-scale[lo]),device=gain.device,dtype=gain.dtype)
    return (1-w[:,None])*gain[:,lo]+w[:,None]*gain[:,hi]


def network(path):
    guard()
    model=LocalLevels()
    with np.load(path,allow_pickle=False) as arrays:
        assert set(arrays.files)==set(model.state_dict())
        params={k:torch.from_numpy(arrays[k]) for k in arrays.files}
    assert all(x.dtype==torch.float32 and torch.isfinite(x).all() for x in params.values())
    model.load_state_dict(params,strict=True)
    return model.eval()


@torch.inference_mode()
def correct(x,s,paired,model,mode,smoke):
    guard()
    def audio(a):
        assert a.shape==(1320960,2)
        return torch.from_numpy(a.T.copy()).float()[None]
    a,b,z=map(audio,(x,s,paired))
    spec=stft_ms(lr_to_ms(z))
    xlev=levels(stft_ms(lr_to_ms(a)))
    slev=levels(stft_ms(lr_to_ms(b)))
    base=levels(spec)[0]
    q=model(xlev,slev,USE[mode])
    assert torch.isfinite(q).all() and (q[:,1:]>=q[:,:-1]).all()
    db=commands(q,base,mode)
    assert db.shape==base.shape and torch.isfinite(db).all() and db.abs().max()<=4.000001
    def synth(g):
        mul=10.**(interpolate(g)/20.)
        return ms_to_lr(istft_ms(spec*mul[:,None],length=z.size(-1)))
    gap=None
    if smoke:
        gap=float((synth(torch.zeros_like(db))-z).abs().max())
        assert gap<=1e-5
        # An interval containing every level must leave every command at zero.
        identity=torch.stack((base-1,base,base+1),1)
        assert torch.count_nonzero(commands(identity,base,mode))==0
        collapsed=base[:,None].expand_as(q)
        assert torch.count_nonzero(commands(collapsed,base,mode))==0
        if mode in ('onlyx16','onlys16'):
            replace=xlev if mode=='onlyx16' else slev
            assert torch.equal(q,model(replace,replace,USE[mode]))
    result=synth(db)
    out,target=[(v.square().mean()+1e-12).sqrt() for v in (result,b)]
    if out>1e-6 and target>1e-6:
        result=result*(target/out)
    assert torch.isfinite(result).all() and result.shape==z.shape
    return result[0].T.contiguous().numpy(),gap
