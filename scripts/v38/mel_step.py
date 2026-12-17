"""A bounded first-order step on overlapping auditory bands. No clean target or labels."""
import numpy as np
from pathlib import Path

BANDS=128
HOP=512
FFT=2048
RATE=44100
LIMIT=4.
# Variance of a nominal uniform mono PCM16 error propagated through the periodic Hann.
# This is a fixed scale, not an estimate of quantization or source noise.
REFERENCE=(2.**-15)**2/12.*(3.*FFT/8.)
MODES=('diagonal','coupled')


def guard():
    if not __debug__ or not Path('/kaggle/working').is_dir() or Path.cwd().parent!=Path('/kaggle/temp'):
        raise RuntimeError('Private Kaggle execution with assertions required')


def basis():
    """Slaney frequency coordinates, unit peaks, without area normalization."""
    guard()
    step=np.log(6.4)/27.
    mel=np.linspace(0.,15.+np.log((RATE/2)/1000.)/step,BANDS+2)
    hz=np.where(mel<=15.,mel*(200./3.),1000.*np.exp(step*(mel-15.)))
    hz[0],hz[-1]=0.,RATE/2
    bins=np.arange(FFT//2+1)*RATE/FFT
    lo=(bins[None]-hz[:-2,None])/(hz[1:-1]-hz[:-2])[:,None]
    hi=(hz[2:,None]-bins[None])/(hz[2:]-hz[1:-1])[:,None]
    a=np.maximum(0.,np.minimum(lo,hi))
    assert (a.sum(1)>0).all() and (a.sum(0)<=1+1e-14).all()
    assert ((a>0).sum(0)<=2).all()
    assert not (a[:,[0,-1]]!=0).any() and np.all(a[:-2]*a[2:]==0.)
    return a


def solve(diag,edge,rhs):
    """Thomas elimination over bands, vectorized over time, without mutating inputs."""
    guard()
    d=diag.copy()
    x=rhs.copy()
    assert d.shape==x.shape and edge.shape==(len(d)-1,d.shape[1])
    for j in range(len(edge)):
        scale=edge[j]/d[j]
        d[j+1]-=scale*edge[j]
        x[j+1]-=scale*x[j]
    assert np.isfinite(d).all() and d.min()>0
    x[-1]/=d[-1]
    for j in range(len(edge)-1,-1,-1):
        x[j]=(x[j]-edge[j]*x[j+1])/d[j]
    return x


def system(a,p,t):
    guard()
    assert p.ndim==2 and p.shape[0]==FFT//2+1 and t.shape==(BANDS,p.shape[1])
    assert a.shape==(BANDS,FFT//2+1) and p.dtype==t.dtype==a.dtype==np.float64
    assert np.isfinite(p).all() and p.min()>=0 and np.isfinite(t).all() and abs(t).max()<=LIMIT
    m=a@p
    d=m+REFERENCE*a.sum(1)[:,None]
    # Check the Gram row sums at their own scale. Adding 2*d first would
    # round every addition at the floor scale when m is much smaller than q.
    gram_diag=(a*a)@p
    edge=(a[:-1]*a[1:])@p
    gram_mass=gram_diag.copy()
    gram_mass[1:]+=edge
    gram_mass[:-1]+=edge
    assert np.all(gram_mass<=m*(1+1e-12))
    diag=gram_diag+2*d
    mass=gram_mass+2*d
    assert np.all(2*diag>mass)
    return m,d,diag,edge,mass,m*t


def step(a,p,t,mode):
    m,d,diag,edge,mass,rhs=system(a,p,t)
    assert mode in MODES
    if mode=='coupled':
        h=solve(diag,edge,rhs)
        lhs=diag*h
        lhs[1:]+=edge*h[:-1]
        lhs[:-1]+=edge*h[1:]
    else:
        h=rhs/mass
        lhs=mass*h
    gain=a.T@h
    assert np.isfinite(gain).all()
    residual=float(np.max(abs(lhs-rhs)/d))
    peak=float(np.max(abs(gain)))
    bound=float(abs(t).max()*np.max(m/(2*d-m)))
    return gain,h,dict(residual=residual,peak=peak,bound=bound)


def update(z,command,mode):
    """One real gain shared by both stereo channels. The mono null space is not inferred."""
    guard()
    assert z.shape[:2]==(2,FFT//2+1) and z.dtype==np.complex64 and np.isfinite(z).all()
    mid=(z[0].astype(np.complex128)+z[1])*.5
    a=basis()
    gain,h,info=step(a,abs(mid)**2,command,mode)
    result=z*np.power(10.,gain/20.).astype(np.float32)[None]
    assert result.dtype==z.dtype and np.isfinite(result).all()
    return result,gain,h,info
