"""Learn ordered clean-level and signed adjacent-contrast quantiles, then synthesize stereo gains."""
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from scripts.extension.v4_models import lr_to_ms,ms_to_lr,stft_ms,istft_ms
from .method16 import LocalLevels,features,guard,levels,interpolate,smooth

GROUPS={'local':('local31','damp31'),'joint':('edge31','joint31')}


def fields(level):
    return level,level[:,1:,:]-level[:,:-1,:],level[:,:,1:]-level[:,:,:-1]


class LevelEdges(LocalLevels):
    def __init__(self):
        super().__init__()
        self.end=nn.Conv2d(24,9,1)
        nn.init.zeros_(self.end.weight)
        nn.init.zeros_(self.end.bias)

    def forward(self,x,s):
        inp,mid=features(x,s,'fitboth')
        h=F.silu(self.start(inp))
        for layer in self.blocks:
            h=h+.5*F.silu(layer(h))
        scores=self.end(h)
        # Each oriented edge is owned by the cell at its lower index.
        raw=(scores[:,:3],scores[:,3:6,:-1,:],scores[:,6:9,:,:-1])
        out=[]
        for field,offset in zip(raw,fields(mid),strict=True):
            m,left,right=field.unbind(1)
            center=offset+24.*torch.tanh(m/4.)
            out.append(torch.stack([center-3*F.softplus(left),center,center+3*F.softplus(right)],1))
        return tuple(out)


def network(path):
    guard()
    net=LevelEdges()
    with np.load(path,allow_pickle=False) as z:
        assert set(z.files)==set(net.state_dict())
        weights={k:torch.from_numpy(z[k]) for k in z.files}
    assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in weights.values())
    net.load_state_dict(weights,strict=True)
    return net.eval()


def commands(prediction,base):
    out=[]
    for q,target,limit in zip(prediction,fields(base),(4.,8.,8.),strict=True):
        assert q.shape==(1,3,*target.shape[-2:]) and target.size(0)==1
        lower,center,upper=q.unbind(1)
        assert torch.isfinite(q).all() and (lower<=center).all() and (center<=upper).all()
        change=torch.minimum(upper,torch.maximum(lower,target))-target
        out.append(change.clamp(-limit,limit)[0].double().numpy())
    return tuple(out)


@torch.inference_mode()
def correct(x,s,paired,model,role,smoke):
    guard()
    from .gradient31 import solve,circulation
    def audio(a):
        assert a.shape==(1320960,2) and a.dtype==np.float32 and np.isfinite(a).all()
        return torch.from_numpy(a.T.copy())[None]
    def spec(t):
        return stft_ms(lr_to_ms(t))
    teacher,z=audio(s),audio(paired)
    wave=spec(z)
    prediction=model(levels(spec(audio(x))),levels(spec(teacher)))
    base=levels(wave)[0]
    b,f,t=commands(prediction,base)
    assert b.shape==(64,2581)
    cycle_rms=float(np.sqrt(np.mean(circulation(f,t)**2)))
    assert 0<=cycle_rms<=32.
    if role=='local':
        damp,err=solve(b,np.zeros_like(f),np.zeros_like(t))
        outputs=[(b,0.),(damp,err)]
    else:
        assert role=='joint'
        outputs=[solve(np.zeros_like(b),f,t),solve(b,f,t)]
    def synth(raw):
        command=torch.from_numpy(raw).float()[None].clamp(-4.,4.)
        gain=interpolate(smooth(command,3))
        assert torch.isfinite(gain).all() and gain.abs().max()<=4.000001
        result=ms_to_lr(istft_ms(wave*(10.**(gain[:,None]/20.)),length=z.size(-1)))
        assert result.shape==z.shape and torch.isfinite(result).all()
        return result
    gap=None
    if smoke:
        gap=float((synth(np.zeros_like(b))-z).abs().max())
        assert gap<=1e-5
        test=[torch.stack([a-1,a,a+1],1) for a in fields(base)]
        assert all(not np.any(v) for v in commands(test,base))
    target=(teacher.square().mean()+1e-12).sqrt()
    result,records={},{}
    for key,(raw,err) in zip(GROUPS[role],outputs,strict=True):
        y=synth(raw)
        scale=(y.square().mean()+1e-12).sqrt()
        if scale>1e-6 and target>1e-6:
            y=y*(target/scale)
        assert torch.isfinite(y).all()
        result[key]=y[0].T.contiguous().numpy()
        records[key]=dict(cycle_rms=cycle_rms,normal_error=err,max_raw=float(np.max(np.abs(raw))),
                          limited=int((abs(raw)>4.).sum()),cells=raw.size,
                          request_rms=float(np.sqrt(np.mean(raw**2))))
    return result,gap,records
