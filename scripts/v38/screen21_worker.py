"""Constructed Mel response tests only. No external files, training, or music evaluation."""
import json
from pathlib import Path
import time

import numpy as np
import soundfile as sf
import torch
from threadpoolctl import threadpool_limits

from scripts.extension.v4_models import istft_ms
from .screen16_worker import fixture, spectrum, export, save, sha, OUT
from . import mel_step as ms


def probes(a):
    # Independent Slaney formula, evaluating the two flanks one filter at a time.
    edges=np.linspace(0,15+27*np.log(22.05)/np.log(6.4),130)
    hz=np.asarray([x*1000/15 if x<=15 else 1000*6.4**((x-15)/27) for x in edges])
    axis=np.fft.rfftfreq(2048,1./44100)
    test=np.array([np.interp(axis,hz[j:j+3],[0.,1.,0.],left=0.,right=0.) for j in range(128)])
    pure=np.zeros((1025,3))
    pure[17,0]=1.
    pure[18,1]=1.e-20
    wave=np.linspace(-4.,4.,128)[:,None]*np.ones((1,3))
    out,_,info=ms.step(a,pure,wave,'coupled')
    initial=np.linspace(0.,1.,1025)**2
    def flat(p):
        q=np.maximum(1.e-10,p*p)
        return np.exp(np.log(q).mean())/q.mean()
    return dict(geometry=bool(abs(test-a).max()<=1.e-12),
                endpoints=bool(np.all(out[[0,-1]]==0)),
                isolated=bool(0.<abs(out[:,0]).max()<=4. and info['residual']<=1.e-10),
                quiet=bool(abs(out[:,1]).max()<=1.e-10 and (out[:,2]==0.).all()),
                floor=bool(flat(initial)<.99 and abs(flat(initial*1e-8)-1)<1.e-12))


def oracle(a,p,t,frame,h,mode):
    """Check a dense Gram solve, with all off-band entries retained, against the fast result."""
    y=p[:,frame]
    m=a@y
    gram=(a*y[None])@a.T
    d=m+ms.REFERENCE*a.sum(1)
    matrix=gram+np.diag(2*d)
    rhs=t[:,frame]*m
    ref=np.linalg.solve(matrix,rhs) if mode=='coupled' else rhs/matrix.sum(1)
    return float(abs(ref-h[:,frame]).max())


def criterion(a,p,t,g):
    m=a@p
    d=m+ms.REFERENCE*a.sum(1)[:,None]
    error=a@(p*g)-m*t
    return (error**2/d).sum(0)+2*(p*g**2).sum(0)


def inverse(z,n):
    return istft_ms(torch.from_numpy(z[None]),n)[0].T.contiguous().numpy()


def trial(kind,n,rng,cfg):
    x,request=fixture(kind,n,rng)
    z=spectrum(x)
    a=ms.basis()
    t=(a@request)/a.sum(1)[:,None]
    p=abs(.5*(z[0].astype(np.complex128)+z[1]))**2
    t0=criterion(a,p,t,np.zeros_like(p))
    rows={}
    objectives={}
    for mode in cfg['modes']:
        y,g,h,info=ms.update(z,t,mode)
        scores=objectives[mode]=criterion(a,p,t,g)
        dense=max(oracle(a,p,t,k,h,mode) for k in (0,t.shape[1]//2,t.shape[1]-1))
        w=inverse(y,n)
        pcm=export(w)
        error=float(abs(pcm-np.clip(w,-1.,1.)).max())
        mirror=ms.update(z[::-1],t,mode)[0]
        swap=float(abs(inverse(mirror,n)[:,::-1]-w).max())
        movement=float(abs(w-x).max())
        clipped=int((abs(w)>1.).sum())
        ident=kind in ('silent','identity','antiphase')
        low=ms.step(a,p*2.**-64,t,mode)[2]
        info.update(dense=dense,exchange=swap,pcm=error,movement=movement,clipped=clipped,
                    low_peak=low['peak'],low_bound=low['bound'])
        ok=(info['residual']<=cfg['tol'] and dense<=cfg['tol'] and
            info['peak']<=info['bound']+cfg['tol'] and info['bound']<=ms.LIMIT+cfg['tol'] and
            low['residual']<=cfg['tol'] and low['peak']<=low['bound']+cfg['tol']
            and low['bound']<=cfg['low'] and error<=cfg['pcm'] and swap<=cfg['wave'])
        if ident:
            ok=ok and movement<=cfg['wave'] and info['peak']<=cfg['tol']
        if kind in ('noise','wide'):
            ok=ok and movement>cfg['wave']
        if kind=='overload':
            ok=ok and clipped>0
        rows[mode]=dict(info,low_residual=low['residual'],passed=bool(ok))
    scale=np.maximum(t0,1e-24)
    excess=float(np.max((objectives['coupled']-objectives['diagonal'])/scale,initial=0.))
    improvement=float(np.max((objectives['diagonal']-objectives['coupled'])/scale,initial=0.))
    no_op=float(np.max((objectives['coupled']-t0)/scale,initial=0.))
    ok=excess<=cfg['tol'] and no_op<=cfg['tol'] and all(q['passed'] for q in rows.values())
    if kind in ('noise','wide'):
        ok=ok and improvement>cfg['tol']
    return dict(kind=kind,n=n,frames=t.shape[1],rows=rows,excess=excess,no_op=no_op,
                improvement=improvement,passed=bool(ok))


def run():
    start=time.monotonic()
    ms.guard()
    assert not torch.cuda.is_available() and Path.cwd()==Path('/kaggle/temp/screen21')
    cfg,binding=[json.loads(Path(f+'.json').read_bytes()) for f in ('screen','binding')]
    assert binding['protocol']==sha('screen.json') and cfg['id']=='screen21'
    assert all(sha(k)==v for k,v in binding['files'].items())
    assert cfg['payload']=={k:v for k,v in binding['files'].items() if k!='screen.json'}
    assert cfg['clean_manifest']==sha('plans.json') and cfg['modes']==list(ms.MODES)
    assert cfg['bands']==ms.BANDS and cfg['limit']==ms.LIMIT
    plans=json.loads(Path('plans.json').read_bytes())
    assert plans==cfg['plans']
    tests=probes(ms.basis())
    rng=np.random.default_rng(cfg['seed'])
    values=[trial(k,n,rng,cfg) for k,n in plans]
    complete=all(tests.values()) and all(row['passed'] for row in values)
    save('result.json',dict(stage=cfg['stage'],protocol=binding['protocol'],probes=tests,cases=values,
                            performance_scored=False,constructed_only=True,proposed=None,passed=complete))
    save('proof.json',dict(role=cfg['stage'],protocol=binding['protocol'],revision=binding['revision'],
                           gpu=False,meta=sha('plans.json'),build=sha('binding.json'),
                           numpy=np.__version__,torch=str(torch.__version__),soundfile=sf.__version__,
                           payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    torch.set_num_threads(1)
    with threadpool_limits(limits=1):
        run()
