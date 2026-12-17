"""R36 time-varying trust in an existing residual. No metadata or clean signal inputs."""
from pathlib import Path
import numpy as np

HOP=512
ARMS=('uniform36','agree36')


def guard():
    if not __debug__ or Path.cwd()!=Path('/kaggle/temp/r36') or not Path('/kaggle/working').is_dir():
        raise RuntimeError('R36 private worker only')


def blocks(a):
    """Squared norm on each hop, summed over both channels."""
    assert a.dtype==np.float64 and a.ndim==2 and a.shape[1]==2 and len(a)%HOP==0
    return np.einsum('ij,ij->i',a,a).reshape(-1,HOP).sum(axis=1)


def pool(values):
    # Centers 0,512,...,N. Truncate the four-hop window at clip edges.
    return np.convolve(np.pad(values,2),np.ones(4),mode='valid')


def coefficients(teacher,views,verify=False):
    guard()
    assert teacher.ndim==2 and teacher.shape[1]==2 and teacher.dtype==np.float32
    assert len(views)==4 and all(v.shape==teacher.shape and v.dtype==np.float32 for v in views)
    assert all(np.isfinite(v).all() for v in views) and np.isfinite(teacher).all()
    residual=tuple(v.astype(np.float64)-teacher for v in views)
    energy=pool(sum(blocks(v) for v in residual))
    power=pool(blocks(sum(residual)))
    assert energy.shape==power.shape==(len(teacher)//HOP+1,)
    score=(np.divide(power,energy,out=np.ones_like(power),where=energy>0)-1.)/3.
    assert np.isfinite(score).all() and score.max()<=1.+1.e-12 and score.min()>=-1./3.-1.e-12
    knots=score.clip(0.,1.)
    w=np.interp(np.arange(len(teacher)),np.arange(len(knots))*HOP,knots)
    if verify:
        # Independent direct inner products on the first, middle and last window.
        for j in (0,len(knots)//2,len(knots)-1):
            t=j*HOP
            v=[r[max(t-2*HOP,0):t+2*HOP].ravel() for r in residual]
            den=sum(z@z for z in v)
            cross=sum(x@y for i,x in enumerate(v) for y in v[i+1:])
            expected=2*cross/(3*den) if den else 0.
            assert abs(score[j]-expected)<=1.e-12
        assert np.array_equal(w[::HOP],knots[:-1])
    return w,knots,energy


def mix(teacher,proposal,views,arm,verify=False):
    guard()
    assert teacher.shape==proposal.shape and teacher.dtype==proposal.dtype==np.float32
    assert len(teacher)>=4*HOP and arm in ARMS and np.isfinite(proposal).all()
    w,knots,energy=coefficients(teacher,views,verify)
    r=proposal.astype(np.float64)-teacher
    e=np.einsum('ij,ij->i',r,r)
    base=e.sum()
    local=(e*w*w).sum()
    c=float(np.sqrt(local/base)) if base>0 else 0.
    assert np.isfinite(c) and 0<=c<=1.+1.e-12
    c=min(c,1.)
    update=r*(w[:,None] if arm==ARMS[-1] else c)
    actual=blocks(update).sum()
    budget=float(abs(actual-local)/base) if base>0 else float(abs(actual-local))
    assert budget<=1.e-10
    out=(teacher+update).astype(np.float32)
    assert np.isfinite(out).all()
    # This is the unquantized mathematical energy constraint, prior to the float32 cast.
    info=dict(budget_error=budget,actual_energy=float(actual),target_energy=float(local),
              base_energy=float(base),uniform=c,mean_gate=float(w.mean()),variation=float(w.std()),
              knots=len(knots),zero=int((knots==0).sum()),silent=int((energy==0).sum()),
              displacement=float(np.sqrt(local/r.size)),full_displacement=float(np.sqrt(base/r.size)),
              clipped=int((abs(out)>1.).sum()),peak_change=float(abs(out-proposal).max()))
    return out,info


def probes():
    guard()
    t=np.arange(8*HOP,dtype=np.float32)
    a=np.column_stack((np.sin(.01*t),np.cos(.021*t))).astype(np.float32)
    zero=np.zeros_like(a)
    partial=a.copy()
    partial[:len(a)//2]*=-1
    views=(a,a,partial,partial)
    w,knots,_=coefficients(zero,views,True)
    u,d=mix(zero,a,views,'uniform36',True)
    v,q=mix(zero,a,views,'agree36',True)
    assert 0<d['uniform']<1 and np.max(abs(u-v))>.1
    assert abs(blocks(u.astype(float)).sum()-blocks(v.astype(float)).sum())<=1.e-6*blocks(a.astype(float)).sum()
    assert np.array_equal(mix(zero,a,(a,)*4,'agree36',True)[0],a)
    assert np.array_equal(mix(zero,a,(a,-a,a,-a),'agree36',True)[0],zero)
    assert np.array_equal(mix(a,zero,(a,)*4,'agree36',True)[0],a)
    assert np.array_equal(mix(a,a,views,'uniform36',True)[0],a)
    # A single surviving view has positive energy and zero cross terms.
    assert not coefficients(zero,(a,zero,zero,zero),True)[0].any()
    # An unequal, parallel set should be attenuated despite perfect cosine agreement.
    unequal=coefficients(zero,(a,a,a,2*a),True)[0]
    assert np.allclose(unequal,6./7.,rtol=0,atol=1.e-12)
    assert knots[0]==0 and knots[-1]==1 and np.all(np.diff(w)>=-1.e-12)
    assert np.allclose(coefficients(zero,views[::-1])[0],w,rtol=0,atol=1.e-12)
    assert np.allclose(coefficients(zero,tuple(-2*x[:,::-1] for x in views))[0],w,rtol=0,atol=1.e-12)
    assert d['budget_error']<=1.e-10 and q['budget_error']<=1.e-10
    return True
