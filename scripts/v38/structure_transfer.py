"""Candidate for a future registered round. No measurements or scoring on the host."""
from pathlib import Path

import torch
import torch.nn.functional as F
from scripts.extension.v4_models import lr_to_ms, ms_to_lr, stft_ms, istft_ms

MODES = ('joint', 'uncertain', 'oriented', 'uniform')
FRAMES = 1320960
WIDTH = 17


def median_last(p):
    """Reflect into a centered odd window and bound transient workspace."""
    n = WIDTH // 2
    parts = []
    for rows in p.split(64,dim=0):
        z = F.pad(rows[None],(n,n),mode='reflect')[0]
        parts.append(z.unfold(1,WIDTH,1).median(dim=-1).values)
    return torch.cat(parts,dim=0)


def ambiguity(z):
    power = z[0].abs().square().sum(dim=0)
    h = median_last(power)
    p = median_last(power.T.contiguous()).T
    live = (h+p) > ((h+p).amax()*1e-8).clamp_min(1e-20)
    # 1 - h/(h+4p) - p/(p+4h) = 15hp / ((h+4p)(p+4h)).
    # Its maximum is 3/5 at h=p. Normalize to [0,1] without subtractive cancellation.
    ratio = h / (h+p).clamp_min(1e-20)
    prod = ratio*(1-ratio)
    residual = (25*prod/(4+9*prod)).clamp(0,1)
    return residual, live


def weights(x, s, delta, kind):
    assert kind in MODES
    rx, valid_x = ambiguity(x)
    rs, valid_s = ambiguity(s)
    u = rx
    v = 1-rs
    active = (valid_x & valid_s).to(u.dtype)*.5
    joint = active*u*v
    base = {'joint':joint, 'uncertain':active*u, 'oriented':active*v, 'uniform':active}[kind]
    assert torch.isfinite(base).all() and (joint>=0).all() and (joint<=base+1e-7).all()
    def mass(mask):
        change = delta*mask[None,None]
        return change.abs().square().sum(dtype=torch.float64)
    target, available = mass(joint), mass(base)
    assert target <= available*(1+1e-6)+1e-20
    scale = (target/available).sqrt().clamp_max(1.) if available>0 else 0.
    mask = base*scale
    error = float((mass(mask)-target).abs()/target.clamp_min(1e-20))
    assert error <= 1e-6 and mask.min()>=0 and mask.max()<=.5
    return mask, dict(target=float(target),scale=float(scale),relative_error=error)


@torch.inference_mode()
def check_masks():
    """Run only as an explicit technical step of a future private job."""
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')
    z = torch.ones((1,2,65,71),dtype=torch.complex64)
    x = z.clone()
    s = z.clone()
    s[:,:,32,:] *= 16.
    s[:,:,:,41] *= 8.
    a,valid = ambiguity(x)
    assert valid.all() and (a==1).all()
    clear,_ = ambiguity(s)
    assert clear[32,10] < .1 and clear[11,41] < .1
    silent = z*0
    assert not ambiguity(silent)[1].any()
    x[:,0,6:15] *= 2
    delta = (s-.25j*x)
    reference = None
    differences = {}
    for kind in MODES:
        m,record = weights(x,s,delta,kind)
        assert record['target']>0
        value = (m[None,None]*delta).abs().square().sum(dtype=torch.float64)
        if reference is None:
            reference = value
        assert torch.isclose(value,reference,rtol=1e-6,atol=0)
        assert (weights(x,s,delta*0,kind)[0]==0).all()
        assert (weights(silent,s,delta,kind)[0]==0).all()
        assert (weights(x,silent,delta,kind)[0]==0).all()
        transformed = weights(x.flip(1)*2,s.flip(1)*2,delta.flip(1)*2,kind)[0]
        assert (m-transformed).abs().max() <= 1e-6
        differences[kind] = record['relative_error']
    return differences


@torch.inference_mode()
def render(degraded, corrected, teacher, kind):
    """Use paired stereo signals in the same alignment. Do not accept tags or a reference."""
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')
    assert degraded.shape == corrected.shape == teacher.shape == (FRAMES,2)
    def stereo(a):
        b = torch.from_numpy(a.T.copy())[None]
        assert b.dtype==torch.float32 and torch.isfinite(b).all()
        return b
    sx, y, s = map(stereo, (degraded, corrected, teacher))
    xz, yz, sz = [stft_ms(lr_to_ms(a)) for a in (sx,y,s)]
    diff = sz-yz
    mask, audit = weights(xz,sz,diff,kind)
    out = ms_to_lr(istft_ms(yz+mask[None,None]*diff,length=FRAMES))
    out_rms, teacher_rms = [(z.square().mean()+1e-12).sqrt() for z in (out,s)]
    if out_rms>1e-6 and teacher_rms>1e-6:
        out = out*(teacher_rms/out_rms)
    assert out.shape==s.shape and torch.isfinite(out).all()
    return out[0].T.contiguous().numpy(), audit
