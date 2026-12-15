"""Extract the 30 frozen M3 inputs from one aligned stereo pair, without the audio decoder."""
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from scripts.extension.v4_models import compute_track_norm, lr_to_ms, stft_ms
from scripts.extension.v5_core import extract_standalone_blind_features, upsample_gate_to_stft


def windows(x, length, step):
    if x.shape[-1] <= length:
        return x
    padded = F.pad(x, (step, step), mode='reflect')
    end = padded.shape[-1] - length
    starts = list(range(0, end+1, step))
    if starts[-1] != end:
        starts.append(end)
    return torch.cat([padded[...,i:i+length] for i in starts], dim=0)


@torch.inference_mode()
def capture(model, x, s, batched=True):
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')
    assert not model.training and not model.use_iter_gamma
    assert x.shape==s.shape and x.ndim==3 and x.shape[:2]==(1,2)
    assert x.dtype==s.dtype==torch.float32 and x.is_cuda and s.is_cuda
    x, s, _, stats = compute_track_norm(x, s)
    left, right = (windows(a, 352800, 176400) for a in (x,s))
    raw = torch.exp(stats[:,0].float())
    assert left.shape==right.shape
    size = len(left) if batched else 1
    values, hidden = [], []

    def observe(_module, _args, normalized):
        assert normalized.ndim==4 and normalized.shape[2:]==(4,28)
        hidden.extend(normalized.mean(dim=(1,2)).cpu().numpy())

    hook = model.utility_net.in_norm.register_forward_hook(observe)
    try:
        for a,b in zip(left.split(size),right.split(size),strict=True):
            za,zb = (stft_ms(lr_to_ms(v),n_fft=model.n_fft,hop=model.hop) for v in (a,b))
            feats = extract_standalone_blind_features(a,b,za,zb,rms_x_raw=raw.expand(len(a)))
            util = torch.sigmoid(model.utility_net(feats))
            loc = upsample_gate_to_stft(util,n_frames=za.shape[-1],band_map_4=model.band_map_4)
            span = max(model.u_deadzone_hi-model.u_deadzone_lo,1e-4)
            eff = ((loc-model.u_deadzone_lo)/span).clamp(0.,1.)
            values.extend(torch.stack([z.mean((1,2,3)) for z in (loc,eff)],1).cpu().tolist())
    finally:
        hook.remove()
    assert len(hidden)==len(values)==len(left)
    row=np.r_[np.mean(values,axis=0,dtype=np.float64),np.mean(hidden,axis=0,dtype=np.float64)]
    assert row.shape==(30,) and np.isfinite(row).all()
    return row,len(left)
