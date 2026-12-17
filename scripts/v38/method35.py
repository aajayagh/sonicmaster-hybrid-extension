"""R35. Predict mid/side power balance from X and S. No tags, clip IDs or scores."""
from pathlib import Path

import numpy as np
import torch
from scripts.extension.v4_models import lr_to_ms, stft_ms
from .method16 import WIDTHS, smooth

ARMS = ('mean35', 'linear35', 'share35')
DIMS = {'linear35': 9, 'share35': 25}
LIMIT = 4.
PRICE = 1.e-3


def guard():
    if not __debug__ or Path.cwd() != Path('/kaggle/temp/r35') or not Path('/kaggle/working').is_dir():
        raise RuntimeError('R35 private Kaggle worker only')


def describe(power):
    """Bandwise mid/side log odds and total power. Batch, channel, bin, time."""
    guard()
    assert power.ndim == 4 and power.shape[1:3] == (2,1025)
    v = torch.stack([x.sum(2) for x in power.split(WIDTHS,2)],2)
    m, s = v.unbind(1)
    ref = smooth((m+s).sum(1,keepdim=True),87).clamp_min(1.e-16)
    def local(n):
        a,b = smooth(m,n)/ref, smooth(s,n)/ref
        balance = (10*torch.log10((a+1.e-8)/(b+1.e-8))).clamp(-24,24)/24
        level = ((10*torch.log10(a+b+1.e-8)).clamp(-80,10)+30)/50
        return balance, level
    a,b = local(3)
    c,d = local(43)
    return a,c,b,d


def observe(wave):
    guard()
    assert wave.dtype == torch.float32 and wave.ndim==3 and wave.size(1)==2
    assert torch.isfinite(wave).all()
    return describe(stft_ms(lr_to_ms(wave)).abs().square())


def design(x,s):
    """64 x (batch * time) x 25. The additive design is an exact prefix."""
    guard()
    a,b,u,v = x
    c,d,w,z = s
    balance, level = (a,c,b,d), (u,w,v,z)
    f = torch.stack((torch.ones_like(a),*balance,*level,
                     *(p*q for p in balance for q in level)),dim=-1)
    assert f.size(1)==64 and f.size(-1)==DIMS['share35'] and torch.isfinite(f).all()
    return f.transpose(0,1).reshape(64,-1,25).double()


def predict(x,s,model,arm):
    guard()
    center = .5*(x[0]+s[0])
    if arm=='mean35':
        return center
    n = DIMS[arm]
    weights = torch.as_tensor(model[arm],dtype=torch.float64)
    assert weights.shape==(64,n) and torch.isfinite(weights).all()
    out = (design(x,s)[:,:,:n] @ weights.unsqueeze(2))
    corr = out.reshape(64,center.size(0),-1).transpose(0,1)
    assert corr.shape==center.shape
    return (center+corr).clamp(-1,1).float()


def redistribute(z,db):
    """Tilt mid power vs side power by db with fixed total stereo energy per cell."""
    guard()
    assert z.shape==(2,*db.shape) and z.dtype==np.complex64
    assert np.isfinite(db).all() and np.max(np.abs(db))<=LIMIT+1.e-6
    l,r = z.astype(np.complex128)
    m,s = (l+r)/np.sqrt(2.),(l-r)/np.sqrt(2.)
    weight = 10.**(db.astype(np.float64)/20.)
    e = abs(m)**2+abs(s)**2
    tilted = weight*m
    den = abs(tilted)**2+abs(s)**2
    scale = np.sqrt(np.divide(e,den,out=np.ones_like(e),where=den>0))
    y,t = tilted*scale,s*scale
    out = np.stack((y+t,y-t))/np.sqrt(2.)
    ee = (abs(out)**2).sum(0)
    power = float(np.max(abs(ee-e)/np.maximum(e,1.e-24)))
    # Verify the ratio without dividing by a possibly silent component.
    odds = float(np.max(abs(y*s-weight*m*t)/np.maximum(e,1.e-24)))
    assert max(power,odds)<=1.e-10 and np.isfinite(out).all()
    return out.astype(np.complex64), power, odds


def probes():
    guard()
    z = np.array([[0,1,1,1,1+1j,0],[0,1,-1,0,2-1j,1]],np.complex64)
    v,p,q = redistribute(z,np.full(6,4.))
    unchanged = redistribute(z,np.zeros(6))[0]
    inv = redistribute(v,np.full(6,-4.))[0]
    rev = redistribute(z[::-1],np.full(6,4.))[0]
    return dict(identity=bool(np.max(abs(unchanged-z))<1.e-6),
                silence=bool((v[:,0]==0).all()), mono=bool((v[:,1]==z[:,1]).all()),
                side=bool((v[:,2]==z[:,2]).all()), energy=bool(max(p,q)<1.e-10),
                exchange=bool(np.max(abs(rev-v[::-1]))<1.e-6),
                invertible=bool(np.max(abs(inv-z))<1.e-6),
                direction=bool(abs(v[0,3]+v[1,3])>abs(v[0,3]-v[1,3])))


@torch.inference_mode()
def exported_balance(wave):
    guard()
    return observe(torch.from_numpy(wave.T.copy()).float()[None])[0].double().numpy()
