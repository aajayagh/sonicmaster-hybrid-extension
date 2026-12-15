"""Paired band residuals. No tags, evaluator, source identity or clean target at inference."""
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from scripts.extension.v4_models import BAND_WIDTHS, lr_to_ms, ms_to_lr, stft_ms, istft_ms

MODES = ('paired', 'intercept', 'single', 'stationary')
NCOLS = 13
SINGLE = 4


def guard():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')


def smooth(p, width):
    assert p.ndim == 2 and width % 2 == 1 and p.size(1) > width//2
    r = width//2
    return F.avg_pool1d(F.pad(p[None],(r,r),mode='reflect'),width,stride=1)[0]


def describe(z):
    # The same frequency partition, temporal smoothing and relative reference for all inputs.
    power = z[0].abs().square().sum(0)
    p = torch.stack([v.sum(0) for v in power.split(BAND_WIDTHS,dim=0)])
    total = p.sum(0,keepdim=True)
    ref = smooth(total,87).clamp_min(1e-16)
    short = smooth(p,9)
    fast = 10*torch.log10(short/ref + 1e-8)
    slow = 10*torch.log10(smooth(p,87)/ref + 1e-8)
    level = 10*torch.log10(smooth(total,9)/ref + 1e-8)
    return fast, slow, level.expand_as(fast)


def spectrum(samples):
    guard()
    assert samples.ndim==3 and samples.shape[:2]==(1,2) and samples.dtype==torch.float32
    assert torch.isfinite(samples).all()
    return stft_ms(lr_to_ms(samples))


def features(x,s,e):
    """Return [24, frames, features] and local log powers for use in the training loss."""
    guard()
    b,l,a = describe(e)
    stack = [b,l,b-l,a]
    for other in (x,s):
        f,g,k = describe(other)
        d = (f-b).clamp(-24.,24.)
        stack.extend([d,d.abs(),(g-l).clamp(-24.,24.),(k-a).clamp(-24.,24.)])
    stack.append((stack[4]-stack[8]).abs())
    phi = torch.stack(stack,-1)
    assert phi.shape==(24,b.size(1),NCOLS) and torch.isfinite(phi).all()
    return phi,b


def interp(db):
    edges = np.r_[0,np.cumsum(BAND_WIDTHS)]
    centers = (edges[1:]+edges[:-1]-1)/2
    loc = np.log(np.clip(np.arange(edges[-1]),centers[0],centers[-1]))
    freq = np.log(centers)
    hi = np.clip(np.searchsorted(freq,loc),1,len(centers)-1)
    lo = hi-1
    alpha = torch.as_tensor((loc-freq[lo])/(freq[hi]-freq[lo]),dtype=db.dtype,device=db.device)
    return (1-alpha[:,None])*db[lo]+alpha[:,None]*db[hi]


def predict(phi, model, mode):
    guard()
    assert mode in MODES
    name='paired' if mode=='stationary' else mode
    w = torch.as_tensor(model[name],device=phi.device,dtype=torch.float64)
    assert w.shape==(24,1+NCOLS)
    raw = (phi.double()*w[:,None,1:]).sum(-1)+w[:,:1]
    value = 0.5*raw.clamp(-6.,6.)
    if mode=='stationary':
        value = value.mean(1,keepdim=True).expand_as(value)
    out = smooth(value.float(),9).clamp(-3,3)
    assert torch.isfinite(out).all()
    return out


def apply_db(z,db,length):
    gain = 10.0**(interp(db)/20.)
    out = ms_to_lr(istft_ms(z*gain[None,None], length=length))
    assert torch.isfinite(out).all()
    return out


@torch.inference_mode()
def render(degraded, teacher, corrected, model, mode, smoke=False):
    guard()
    def to_wave(y):
        assert y.shape==(1320960,2)
        return torch.from_numpy(y.T.copy())[None]
    x,s,e = map(to_wave,(degraded,teacher,corrected))
    ex = spectrum(e)
    phi,_ = features(spectrum(x),spectrum(s),ex)
    db = predict(phi,model,mode)
    gap=None
    if smoke:
        test=apply_db(ex,torch.zeros_like(db),len(corrected))
        gap=float((test-e).abs().max())
        assert gap<=1e-5
        if mode in ('intercept','stationary'):
            assert (db-db[:,:1]).abs().max()<=1e-6
        if mode in ('intercept','single'):
            changed = phi.clone()
            changed[...,SINGLE:] = 0.
            assert torch.equal(predict(changed,model,mode),db)
    out = apply_db(ex,db,len(corrected))
    a,b = [(t.square().mean()+1e-12).sqrt() for t in (out,s)]
    if a>1e-6 and b>1e-6:
        out = out*(b/a)
    assert db.abs().max()<=3. and out.shape==e.shape and torch.isfinite(out).all()
    return out[0].T.contiguous().numpy(),gap
