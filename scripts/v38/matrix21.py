"""Kaggle only. Nonnegative matrix scaling with fixed zero support."""
from pathlib import Path
import numpy as np

BOTH=('balance21','mean21','inverse21')
AXES={**{a:(True,True) for a in BOTH},'band21':(True,False),'frame21':(False,True)}
TOL=2e-7
LIMIT=1024


def guard():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Kaggle only')


def residual(want,got,total):
    return float(np.sum(np.abs(want-got))/total)


def factors(energy,proposal,mode):
    """Multipliers for energy, not amplitude. No mass is added to a silent cell."""
    guard()
    rows,cols=AXES[mode]
    assert energy.ndim==2 and energy.shape==proposal.shape and energy.size
    assert energy.dtype==np.float64 and proposal.dtype==np.float64
    assert np.isfinite(energy).all() and np.all(energy>=0)
    assert np.isfinite(proposal).all() and np.all(proposal>0)
    r,c=energy.sum(1),energy.sum(0)
    total=r.sum()
    assert np.isfinite(total)
    if total==0:
        return np.ones_like(energy),0,0.
    z=energy*proposal
    assert np.isfinite(z).all() and np.array_equal(z>0,energy>0)
    u,v=np.ones_like(r),np.ones_like(c)
    for step in range(1,LIMIT+1):
        if rows:
            denom=np.einsum('ij,j->i',z,v)
            np.divide(r,denom,out=u,where=r>0)
        if cols:
            denom=np.einsum('ij,i->j',z,u)
            np.divide(c,denom,out=v,where=c>0)
        if rows and cols:
            # After the column update the column residual vanishes in exact
            # arithmetic. Check the other marginal before materializing the array.
            got=u*np.einsum('ij,j->i',z,v)
            if residual(r,got,total)>TOL:
                continue
        multiplier=proposal*u[:,None]*v[None,:]
        assert np.isfinite(multiplier).all() and np.all(multiplier>0)
        after=energy*multiplier
        error=max(residual(r,after.sum(1),total) if rows else 0.,
                  residual(c,after.sum(0),total) if cols else 0.)
        if error<=TOL:
            return multiplier,step,error
    raise RuntimeError('Registered scaling tolerance unavailable')


def constructed():
    """Self-contained invariants. Never run on project examples."""
    guard()
    e=np.array([[1.,3.,5.,0.],[0.,0.,0.,0.],[4.,0.,2.,0.]],dtype=np.float64)
    a=np.array([.5,1.,2.])[:,None]
    b=np.array([.6,.7,1.1,.9])[None,:]
    one=np.ones_like(e)
    zero=np.zeros_like(e)
    for mode in AXES:
        unchanged,steps,gap=factors(e,one,mode)
        assert steps==1 and gap==0 and np.array_equal(unchanged,one)
        silent,steps,gap=factors(zero,one*2.,mode)
        assert steps==0 and gap==0 and np.array_equal(silent,one)
    for mode,ratio in [('band21',a*one),('frame21',b*one),('balance21',a*b)]:
        mul,_,_=factors(e,ratio,mode)
        assert np.allclose(e*mul,e,rtol=0,atol=e.sum()*TOL)
    m=np.array([[1.,2.],[2.,1.]])
    ratio=np.array([[2.,.5],[.5,2.]])
    gain,_,_=factors(m,ratio,'balance21')
    assert np.allclose(m*gain,np.array([[2.,1.],[1.,2.]]),rtol=0,atol=1e-12)
    for p in (np.array([[1.,-1.],[2.,1.]]),np.array([[1.,np.nan],[2.,1.]])):
        try:
            factors(m,p,'balance21')
        except AssertionError:
            continue
        raise AssertionError('Invalid proposal accepted')
    return True
