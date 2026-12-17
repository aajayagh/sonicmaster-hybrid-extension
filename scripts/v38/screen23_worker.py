"""No songs, scores or fitted models. All PCM24 writes to memory only."""
import json
from pathlib import Path
import time

import numpy as np
import scipy
from scipy.optimize import brentq
from scipy.special import huber
import soundfile as sf
import torch
from threadpoolctl import threadpool_limits

from . import mel_step as ms
from .bounded_shape import center, coordinates, project
from .screen16_worker import fixture, spectrum, export, save, sha, OUT
from .screen21_worker import inverse


def maximum(x):
    return float(np.abs(x).max())


def reference(v):
    def objective(b):
        return sum(min(4.,max(-4.,float(x)-b)) for x in v)
    b=brentq(objective,min(v)-4.,max(v)+4.,xtol=1e-13,rtol=1e-14)
    return np.asarray([min(4.,max(-4.,float(x)-b)) for x in v])


def probes():
    v=np.repeat([9.,-9.],64)
    # A flat interval of optimal locations, and a column with only one active bound.
    out=project(np.column_stack((v,np.zeros(128),np.r_[8.,np.zeros(127)])))[0]
    check=np.r_[4.,np.full(127,-4./127.)]
    # Opposite offsets in the flat interval must give equal costs.
    return dict(plateau=bool(maximum(out[:,0]-np.sign(v)*4.)<1e-12 and
                             huber(4.,v-1.).sum()==huber(4.,v+1.).sum()),
                silent=bool(maximum(out[:,1])==0.),
                unique=bool(maximum(out[:,2]-check)<1e-12),
                drift=bool(abs(np.clip(center(np.r_[8.,np.zeros(127)][:,None]),-4.,4.).sum())>3.),
                brent=bool(max(maximum(reference(x)-y) for x,y in zip((v,np.r_[8.,np.zeros(127)]),
                                                                  out[:,[0,2]].T,strict=True))<1e-10))


def trial(kind,n,rng,cfg):
    x,request=fixture(kind,n,rng)
    z=spectrum(x)
    a=ms.basis()
    base=coordinates(z,a)
    frames=z.shape[-1]
    # Exaggerate the inherited fixture command to force saturation before synthesis.
    delta=center(2.*(a@request)/a.sum(axis=1,keepdims=True))
    target=base+delta
    d=target-base
    t,b=project(d)
    column=np.linspace(-32.,32.,frames)
    offset=maximum(project(d+column)[0]-t)
    again=maximum(project(t)[0]-t)
    oracle=max(maximum(reference(d[:,k])-t[:,k]) for k in (0,frames//2,frames-1))
    # The normal cone must point out at either bound, and vanish in the interior.
    r=d-b-t
    normal=maximum(np.where(t==4.,np.minimum(r,0.),np.where(t==-4.,np.maximum(r,0.),r)))
    # Recover the same coordinates via dB of normalized shares minus silent shares.
    mono=(z[0].astype(np.complex128)+z[1])*.5
    q=ms.REFERENCE*a.sum(axis=1,keepdims=True)
    raw=a@(abs(mono)**2)+q
    shares=(raw/raw.sum(axis=0))/(q/q.sum())
    equivalent=maximum(center(10.*np.log10(shares))-base)
    v=d[:,frames//2]
    u=v-v.mean()
    pair_error=abs(float(((v[:,None]-v[None,:])**2).sum()/256.-u@u))
    errors=dict(equivalent=equivalent,brent=oracle,zero_sum=maximum(t.sum(axis=0)),offset=offset,
                idempotent=again,normal=normal,pairs=pair_error)
    saturated=int(np.sum(abs(t)==4.))
    before=float(abs(delta).mean())
    original=export(x)
    records={}
    results={}
    for mode in cfg['modes']:
        y,g,_,info=ms.update(z,t,mode)
        w=inverse(y,n)
        pcm=export(w)
        restored=coordinates(spectrum(pcm),a)
        pcm_error=maximum(pcm-np.clip(w,-1.,1.))
        records[mode]=dict(residual=info['residual'],peak=info['peak'],pcm=pcm_error,
                           changed=int((pcm!=original).sum()),over=int((abs(w)>1.).sum()),
                           target_error=float(abs(restored-target).mean()),
                           execution_error=float(abs(restored-(base+t)).mean()))
        results[mode]=(g,pcm,restored)
    gains,waves,shapes=[u-v for u,v in zip(*results.values(),strict=True)]
    return dict(kind=kind,n=n,frames=frames,errors=errors,peak=maximum(t),saturated=saturated,before=before,
                rows=records,delta_gain=maximum(gains),delta_pcm=maximum(waves),changed=int((waves!=0.).sum()),
                delta_shape=float(abs(shapes).mean()))


def run():
    from .screen23_audit import assess
    start=time.monotonic()
    ms.guard()
    assert not torch.cuda.is_available() and Path.cwd()==Path('/kaggle/temp/screen23')
    cfg,binding=[json.loads(Path(f+'.json').read_bytes()) for f in ('screen','binding')]
    assert binding['protocol']==sha('screen.json') and cfg['id']=='screen23'
    assert all(sha(k)==v for k,v in binding['files'].items())
    assert cfg['payload']=={k:v for k,v in binding['files'].items() if k!='screen.json'}
    assert cfg['clean_manifest']==sha('plans.json') and cfg['modes']==list(ms.MODES)
    assert cfg['bands']==ms.BANDS and cfg['limit']==ms.LIMIT
    plans=json.loads(Path('plans.json').read_bytes())
    assert plans==cfg['plans']
    checks=probes()
    rng=np.random.default_rng(cfg['seed'])
    cases=[trial(k,n,rng,cfg) for k,n in plans]
    result=dict(stage=cfg['stage'],protocol=binding['protocol'],probes=checks,cases=cases,
                performance_scored=False,constructed_only=True,proposed=None)
    result['passed']=assess(result,cfg,binding['protocol'])
    save('result.json',result)
    save('proof.json',dict(role=cfg['stage'],protocol=binding['protocol'],revision=binding['revision'],
                           gpu=False,meta=sha('plans.json'),build=sha('binding.json'),
                           numpy=np.__version__,torch=str(torch.__version__),scipy=scipy.__version__,
                           soundfile=sf.__version__,payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    torch.set_num_threads(1)
    with threadpool_limits(limits=1):
        run()
