"""Frozen R16 level proposals, with paired power totals as constraints. Kaggle only."""
import numpy as np
import torch
from scripts.extension.v4_models import lr_to_ms,ms_to_lr,stft_ms,istft_ms
from .method16 import guard,commands,interpolate,levels
from .matrix21 import AXES,factors,residual

USE={arm:('fitboth' if arm!='mean21' else None) for arm in AXES}


def power(z):
    # Preserve the energy of the stored one-sided complex coefficients.
    return (z.real.double().square()+z.imag.double().square()).sum(1)[0].numpy()


@torch.inference_mode()
def correct(x,s,paired,model,mode,smoke):
    guard()
    assert (model is None)==(USE[mode] is None)
    def tensor(w):
        assert w.shape==(1320960,2)
        return torch.from_numpy(w.T.copy()).float()[None]
    a,b,y=map(tensor,(x,s,paired))
    z=stft_ms(lr_to_ms(y))
    xlev=levels(stft_ms(lr_to_ms(a)))
    slev=levels(stft_ms(lr_to_ms(b)))
    base=levels(z)[0]
    if model is None:
        center=.5*(xlev[0]+slev[0])
        q=torch.stack((center,center,center),1)
    else:
        q=model(xlev,slev,'fitboth')
    assert torch.isfinite(q).all() and (q[:,1:]>=q[:,:-1]).all()
    db=commands(q,base,'n100k5')
    if mode=='inverse21':
        db=-db
    assert db.shape==base.shape and torch.isfinite(db).all() and db.abs().amax()<=4.000001
    raw=10.**(interpolate(db)/20.)
    initial=power(z)
    factor,steps,internal=factors(initial,raw[0].double().square().numpy(),mode)
    amp=torch.from_numpy(np.sqrt(factor)).float()
    assert torch.isfinite(amp).all() and (amp>0).all()
    out=z*amp[None,None]
    after=power(out)
    assert np.isfinite(after).all() and np.array_equal(initial>0,after>0)
    norm=initial.sum()
    delta=[]
    for axis in (1,0):
        delta.append(residual(initial.sum(axis),after.sum(axis),norm) if norm else 0.)
    required=max(gap for gap,check in zip(delta,AXES[mode]) if check)
    assert required<=1e-6
    def synth(w):
        return ms_to_lr(istft_ms(w,length=y.size(-1)))
    gap=None
    if smoke:
        gap=float((synth(z)-y).abs().max())
        assert gap<=1e-5
        # Tensor-level gain is real and shared. This need not hold after reanalysis.
        for channel in range(2):
            assert torch.allclose(out[:,channel],z[:,channel]*amp,rtol=1e-6,atol=1e-7)
    result=synth(out)
    rms,target=[(v.square().mean()+1e-12).sqrt() for v in (result,b)]
    if rms>1e-6 and target>1e-6:
        result=result*(target/rms)
    assert torch.isfinite(result).all() and result.shape==y.shape
    audit=dict(iterations=steps,internal=internal,frequency=delta[0],frame=delta[1],required=required,
               gain_min=float(amp.min()),gain_max=float(amp.max()))
    return result[0].T.contiguous().numpy(),gap,audit
