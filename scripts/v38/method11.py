"""R11 stereo-linked temporal gain. Inputs are two time-aligned stereo renders only."""
import numpy as np
import torch
import torch.nn.functional as F
from scripts.extension.v4_models import BAND_WIDTHS, lr_to_ms, ms_to_lr, stft_ms, istft_ms


def smooth(v, width):
    assert width % 2 == 1 and v.ndim == 2
    n = width // 2
    return F.avg_pool1d(F.pad(v[None], (n,n), mode='reflect'), width, stride=1)[0]


def relative_power(spectrum, broad):
    p = spectrum[0].abs().square().sum(0)
    if broad:
        p = p.sum(0, keepdim=True)
    else:
        p = torch.stack([v.sum(0) for v in p.split(BAND_WIDTHS,dim=0)])
    return smooth(p,17) / p.mean(1,keepdim=True).clamp_min(1e-20)


def linked_gain(signal, teacher, kind):
    assert kind in ('down','broad','symmetric')
    broad = kind=='broad'
    y = relative_power(signal,broad)
    s = relative_power(teacher,broad)
    change = 5.0 * torch.log10((s+1e-3)/(y+1e-3))
    db = smooth(change.clamp(-6.,6. if kind=='symmetric' else 0.),9)
    if broad:
        return db.expand(signal.shape[-2],-1)
    # Interpolate in dB on log frequency. Keep edge bins constant, including DC.
    edges = np.r_[0,np.cumsum(BAND_WIDTHS)]
    centers = (edges[1:]+edges[:-1]-1)/2
    hz = np.log(np.clip(np.arange(edges[-1]),centers[0],centers[-1]))
    freq = np.log(centers)
    right = np.clip(np.searchsorted(freq,hz),1,len(centers)-1)
    left = right-1
    frac = torch.as_tensor((hz-freq[left])/(freq[right]-freq[left]),dtype=db.dtype)[:,None]
    return (1-frac)*db[left]+frac*db[right]


@torch.inference_mode()
def render(corrected, teacher, kind, test=False):
    assert corrected.shape==teacher.shape==(1320960,2)
    x,s=[torch.from_numpy(v.T.copy())[None] for v in (corrected,teacher)]
    y=stft_ms(lr_to_ms(x))
    z=stft_ms(lr_to_ms(s))
    db=linked_gain(y,z,kind)
    assert torch.isfinite(db).all() and db.min()>=-6.00001 and db.max()<=(6.00001 if kind=='symmetric' else 1e-6)
    def inverse(signal):
        return ms_to_lr(istft_ms(signal,length=len(corrected)))
    gap=None
    if test:
        identity=linked_gain(y,y,kind)
        assert float(identity.abs().max())<1e-6
        gap=float((inverse(y)-x).abs().max())
        assert gap<=1e-5
    out=inverse(y*(10.0**(db/20.0))[None,None])
    rms=lambda a: torch.sqrt(a.float().square().mean()+1e-12)
    a,b=rms(out),rms(s)
    if a>1e-6 and b>1e-6:
        out=out*(b/a)
    assert torch.isfinite(out).all()
    return out[0].T.contiguous().numpy(),gap
