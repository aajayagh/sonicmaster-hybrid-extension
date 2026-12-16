"""Common stereo gains with fixed band energy and three within-band allocations."""
from pathlib import Path

import numpy as np
import torch
from scripts.extension.v4_models import BAND_WIDTHS, stft_ms, istft_ms

from .covariance_gain import band_power

MODES=('free','constant','projected')


def guard():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')


def matrix(z):
    # Use the trace-normalized left/right second moment, not the mid/side ratio.
    a=z.reshape(2,-1).astype(np.complex128)
    gram=a@a.conj().T
    trace=float(gram.trace().real)
    return gram/trace if trace else gram,trace


def difference(a,b):
    # Frobenius distance in the convention of R17.
    return float(np.linalg.norm(a-b)/np.sqrt(2.))


def audit_bands(original,replayed):
    guard()
    assert original.shape==replayed.shape and original.shape[:2]==(2,sum(BAND_WIDTHS))
    offset=0
    total=weighted=0.
    for width in BAND_WIDTHS:
        section=slice(offset,offset+width)
        c,w=matrix(original[:,section])
        delta=difference(c,matrix(replayed[:,section])[0])
        weighted+=w*delta
        total+=w
        offset+=width
    return weighted/total if total else 0.


def gains(z,db):
    guard()
    assert z.ndim==3 and z.shape[:2]==(2,sum(BAND_WIDTHS)) and np.iscomplexobj(z)
    assert db.shape==z.shape[1:] and np.isfinite(db).all() and np.max(abs(db))<=4.000001
    changes=np.clip(db.astype(np.float64),-4.,4.)
    free=10.**(changes/10.)
    projected=np.empty_like(free)
    const=np.empty_like(free)
    offset=0
    bands=[]
    for width in BAND_WIDTHS:
        section=slice(offset,offset+width)
        current=z[:,section].reshape(2,-1)
        before,total=matrix(current)
        gain,alpha,rank=band_power(current,changes[section].ravel())
        total_requested=matrix(current*np.sqrt(free[section].ravel()))[1]
        projected[section]=gain.reshape(width,-1)
        const[section]=total_requested/total if total else 1.
        bands.append(dict(retained=alpha,rank=rank,power=total_requested,covariance=before))
        offset+=width
    amplitudes={k:np.sqrt(v).astype(np.float32)
                for k,v in zip(MODES,(free,const,projected),strict=True)}
    return amplitudes,bands


@torch.inference_mode()
def apply(wave,teacher,db):
    """Float32 CPU, normalized to the aligned teacher RMS. The caller performs PCM24 export."""
    guard()
    assert wave.shape==teacher.shape and wave.ndim==2 and wave.shape[1]==2
    assert wave.dtype==teacher.dtype==np.float32 and np.isfinite(wave).all() and np.isfinite(teacher).all()
    n=len(wave)
    source=torch.from_numpy(wave.T.copy())[None]
    target=(torch.from_numpy(teacher.T.copy()).square().mean()+1e-12).sqrt()
    spec=stft_ms(source)[0].contiguous().numpy()
    gains_by_mode,bands=gains(spec,db)
    diagnostics={}
    output={}
    for key,multiplier in gains_by_mode.items():
        changed=spec*multiplier[None]
        power_error=0.
        matrix_error=0.
        start=0
        for width,expected in zip(BAND_WIDTHS,bands,strict=True):
            matrix_out,total=matrix(changed[:,start:start+width])
            energy=expected['power']
            power_error=max(power_error,abs(total-energy)/max(energy,1e-25))
            matrix_error=max(matrix_error,difference(expected['covariance'],matrix_out))
            start+=width
        result=istft_ms(torch.from_numpy(changed)[None],length=n)
        scale=(result.square().mean()+1e-12).sqrt()
        if scale>1e-6 and target>1e-6:
            result=result*(target/scale)
        assert torch.isfinite(result).all()
        output[key]=result[0].T.contiguous().numpy()
        diagnostics[key]=dict(energy=power_error,covariance=matrix_error,
                              peak_db=float(abs(20*np.log10(multiplier.astype(np.float64))).max()))
    return output,diagnostics,[b['retained'] for b in bands]
