"""Interval correction on the frozen crossed-view baseline. No labels, scores or clip IDs."""
import numpy as np
import torch
from scripts.extension.v4_models import lr_to_ms, stft_ms
from .method16 import commands, levels, interpolate
from .spatial_gain import MODES, apply, guard

ARMS=('free29','flat29','project29')


@torch.inference_mode()
def restore(degraded,teacher,base,net,smoke):
    guard()
    def features(x):
        assert x.shape==(1320960,2) and x.dtype==np.float32 and np.isfinite(x).all()
        return levels(stft_ms(lr_to_ms(torch.from_numpy(x.T.copy())[None])))
    q=net(features(degraded),features(teacher),'fitboth')
    assert torch.isfinite(q).all() and (q[:,1:]>=q[:,:-1]).all()
    gain=commands(q,features(base)[0],'h100k5')
    db=interpolate(gain)[0].contiguous().numpy()
    assert db.shape==(1025,2581) and np.max(abs(db))<=4.000001
    outputs,diagnostic,retained=apply(base,teacher,db)
    assert tuple(outputs)==MODES==('free','constant','projected')
    assert len(retained)==24 and 0<=min(retained)<=max(retained)<=1
    for mode,row in diagnostic.items():
        assert row['peak_db']<=4.000001 and row['energy']<=1e-6
        if mode!='free':
            assert row['covariance']<=1e-6
    gap=None
    if smoke:
        control,_,_=apply(base,base,np.zeros_like(db))
        gap=max(float(abs(x-base).max()) for x in control.values())
        assert gap<=1e-5
    return ({key:outputs[mode] for key,mode in zip(ARMS,MODES,strict=True)},gap,
            {key:diagnostic[mode] for key,mode in zip(ARMS,MODES,strict=True)},retained)
