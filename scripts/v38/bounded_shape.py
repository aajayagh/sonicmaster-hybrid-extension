"""Centered log-band powers and bounded zero-sum commands on Kaggle."""
import numpy as np
from . import mel_step as ms


def center(v):
    ms.guard()
    assert v.ndim==2 and v.shape[0]==ms.BANDS and np.isfinite(v).all()
    return v-v.mean(axis=0,keepdims=True)


def coordinates(z, a):
    """Subtract the silent reference after centering. Differences are unchanged."""
    ms.guard()
    assert z.shape[:2]==(2,1025) and z.dtype==np.complex64 and np.isfinite(z).all()
    mid=.5*(z[0].astype(np.complex128)+z[1])
    power=a@(abs(mid)**2)
    ref=ms.REFERENCE*a.sum(axis=1,keepdims=True)
    return center((10./np.log(10.))*np.log1p(power/ref))


def project(d):
    """Project a column at a time. Only the command is unique on saturated frames."""
    ms.guard()
    assert d.ndim==2 and d.shape[0]==ms.BANDS and d.dtype==np.float64 and np.isfinite(d).all()
    low=d.min(axis=0)-ms.LIMIT
    high=d.max(axis=0)+ms.LIMIT
    for _ in range(56):
        b=(high+low)*.5
        s=np.clip(d-b,-ms.LIMIT,ms.LIMIT).sum(axis=0)
        low=np.where(s>0,b,low)
        high=np.where(s<0,b,high)
    shift=(low+high)*.5
    return np.clip(d-shift,-ms.LIMIT,ms.LIMIT),shift
