"""Projection onto local uncentered stereo second moments, on a private CPU only."""
from pathlib import Path
import numpy as np

BLOCK = 512
ROLES = ('energy','direct','lapped')
TOL = 1e-12


def guard():
    if Path.cwd()!=Path('/kaggle/temp/screen20') or not Path('/kaggle/working').is_dir():
        raise RuntimeError('Only the registered synthetic worker may run this module')


def layout(n):
    guard()
    assert n>=2*BLOCK
    # Merge any remainder into the last full block. Every sample participates once.
    boundaries = np.arange(1,n//BLOCK)*BLOCK
    dist = np.arange(BLOCK//2)
    left = boundaries[:,None]-1-dist[None,:]
    right = boundaries[:,None]+dist[None,:]
    angle = (np.pi/4)*(1-(dist+.5)/(BLOCK//2))
    return left,right,np.cos(angle)[None,:,None],np.sin(angle)[None,:,None]


def rotate(x, plan, inverse=False):
    guard()
    if plan is None:
        return x.copy()
    i,j,c,s = plan
    if inverse:
        s = -s
    y = x.copy()
    a,b = x[i],x[j]
    y[i],y[j] = c*a+s*b,c*b-s*a
    return y


def gram(x):
    return x.swapaxes(-2,-1)@x


def project(y, target, energy_only=False):
    """Solve a batch of independent problems, with an explicit ambiguous-target fallback."""
    guard()
    assert y.shape==target.shape and y.ndim==3 and y.shape[-1]==2
    out = y.copy()
    sy = np.linalg.norm(y,axis=(1,2))
    st = np.linalg.norm(target,axis=(1,2))
    active = (sy>0)&(st>0)
    deficient = np.zeros(len(y),bool)
    fallback = (sy>0)&(st==0)
    if energy_only:
        out[active] = target[active]*(sy[active]/st[active])[:,None,None]
    else:
        _,singular,vt = np.linalg.svd(y,full_matrices=False)
        deficient = (sy>0)&(singular[:,1]<=TOL*singular[:,0])
        for rank,ids in ((1,active&deficient),(2,active&~deficient)):
            if not ids.any():
                continue
            # B has shape rank x 2 and B'B equals the retained source Gram.
            b = singular[ids,:rank,None]*vt[ids,:rank,:]
            a = target[ids]@b.swapaxes(1,2)
            u,s,v = np.linalg.svd(a,full_matrices=False)
            ok = s[:,-1]>TOL*sy[ids]*st[ids]
            idx = np.flatnonzero(ids)
            out[idx[ok]] = u[ok]@v[ok]@b[ok]
            fallback[idx[~ok]] = True
    assert np.isfinite(out).all()
    return out,deficient,fallback


def chunks(z):
    cut = (len(z)//BLOCK-1)*BLOCK
    yield z[:cut].reshape(-1,BLOCK,2)
    yield z[cut:][None]


def apply(base, proposal, role):
    guard()
    assert role in ROLES and base.shape==proposal.shape and base.ndim==2 and base.shape[1]==2
    assert np.isfinite(base).all() and np.isfinite(proposal).all()
    plan = layout(len(base)) if role!='direct' else None
    y,t = (rotate(x.astype(np.float64),plan) for x in (base,proposal))
    result = np.empty_like(y)
    flags = []
    for a,b,z in zip(chunks(y),chunks(t),chunks(result),strict=True):
        value,rank_one,fallback = project(a,b,role=='energy')
        z[:]=value
        flags.append((rank_one,fallback))
    return rotate(result,plan,True),flags
