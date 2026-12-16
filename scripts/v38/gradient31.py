"""Free-boundary screened Poisson reconstruction of a real dB correction on a band/time grid."""
import numpy as np
from scipy.fft import dctn,idctn


def diff(x):
    return np.diff(x,axis=0),np.diff(x,axis=1)


def circulation(f,t):
    """Difference between the increments on the two shortest paths across a cell."""
    assert (f.shape[0]+1,f.shape[1]-1)==t.shape
    return np.diff(t,axis=0)-np.diff(f,axis=1)


def adjoint(f,t):
    h,w=f.shape[0]+1,f.shape[1]
    assert t.shape==(h,w-1) and min(h,w)>1
    z=np.zeros((h,w),dtype=np.float64)
    z[:-1]-=f
    z[1:]+=f
    z[:,:-1]-=t
    z[:,1:]+=t
    return z


def solve(b,f,t):
    """Minimize ||u-b||^2 + ||D_f u-f||^2 + ||D_t u-t||^2 over real u."""
    h,w=b.shape
    assert f.shape==(h-1,w) and t.shape==(h,w-1)
    assert all(x.dtype==np.float64 and np.isfinite(x).all() for x in (b,f,t))
    def spectrum(n):
        return 4*np.sin(np.pi*np.arange(n)/(2*n))**2
    rhs=b+adjoint(f,t)
    divisor=1+spectrum(h)[:,None]+spectrum(w)[None,:]
    out=idctn(dctn(rhs,type=2,norm='ortho',workers=1)/divisor,type=2,norm='ortho',workers=1)
    residual=out+adjoint(*diff(out))-rhs
    error=float(np.max(np.abs(residual)))
    assert np.isfinite(out).all() and error<=1e-9 and abs(out.mean()-b.mean())<=1e-10
    return out,error


def constructed():
    """Check the stationarity system independently against small dense operators."""
    rng=np.random.default_rng(42)
    worst=0.
    for h,w in ((2,2),(3,7),(8,5)):
        n=h*w
        df=np.kron(np.diff(np.eye(h),axis=0),np.eye(w))
        dt=np.kron(np.eye(h),np.diff(np.eye(w),axis=0))
        a=np.vstack([np.eye(n),df,dt])
        b=rng.normal(size=(h,w))
        f=rng.normal(size=(h-1,w))
        t=rng.normal(size=(h,w-1))
        assert np.max(np.abs(circulation(*diff(b))))<=1e-12
        # A unit step across the first band edge produces just one nonzero cycle.
        single=np.zeros_like(f)
        single[0,0]=1
        curl=circulation(single,np.zeros_like(t))
        assert curl.shape==(h-1,w-1) and curl[0,0]==1 and np.count_nonzero(curl)==1
        by_dense=np.linalg.lstsq(a,np.r_[b.ravel(),f.ravel(),t.ravel()],rcond=None)[0]
        joint,e=solve(b,f,t)
        local=solve(b,*diff(b))[0]
        damp=solve(b,np.zeros_like(f),np.zeros_like(t))[0]
        edge=solve(np.zeros_like(b),f,t)[0]
        flipped=solve(b.T,t.T,f.T)[0].T
        shifted=solve(b+2.,f,t)[0]
        for v in (joint.ravel()-by_dense,local-b,damp+edge-joint,flipped-joint,shifted-joint-2.):
            worst=max(worst,e,float(abs(v).max()))
    assert worst<=1e-10
    return worst
