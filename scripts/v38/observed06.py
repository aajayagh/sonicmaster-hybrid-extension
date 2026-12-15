"""Blind spectral controls using a shared Mel pass. Private Kaggle only."""
from pathlib import Path

import numpy as np

SR=44100
N=1320960


def _power(wave):
    import librosa
    if wave.shape!=(N,2) or wave.dtype!=np.float32 or not np.isfinite(wave).all():
        raise ValueError('A finite stereo PCM window is required')
    return librosa.feature.melspectrogram(y=wave.mean(axis=1),sr=SR,n_fft=2048,
        hop_length=512,n_mels=128,center=True,power=2.0)


def _modulation(power):
    envelope=np.sqrt(power.astype('float64').reshape(32,4,-1).sum(axis=1))
    blocks=np.lib.stride_tricks.sliding_window_view(envelope,512,axis=-1)[:,::256,:]
    centered=blocks-blocks.mean(axis=-1,keepdims=True)
    spectrum=(np.abs(np.fft.rfft(centered*np.hanning(512),axis=-1))**2).mean(axis=1)
    hz=np.fft.rfftfreq(512,512/SR)
    def mass(low,high):
        return spectrum[:,(hz>=low)&(hz<high)].sum(axis=1)
    fast,slow=mass(20,40),mass(2,12)
    floor=max(float(np.max(fast+slow))*1e-8,1e-20)
    return 10*np.log10((fast+floor)/(slow+floor))


def measure(degraded,teacher,hybrid_pcm):
    """The teacher must be in its ORIGINAL time base. The hybrid must be decoded PCM24."""
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Kaggle only')
    import librosa
    from .mel_frozen import mel_ssim
    x,s,m=map(_power,(degraded,teacher,hybrid_pcm))
    xd,sd,md=(librosa.power_to_db(power,ref=np.max) for power in (x,s,m))
    xm,xs=mel_ssim(xd,md),mel_ssim(xd,sd)
    left,right=_modulation(x),_modulation(s)
    answer=(xm,xs,max(0.,xm-xs),float(np.median(left)),float(np.median(right)),
            float(np.median(right-left)))
    assert np.isfinite(answer).all()
    return answer
