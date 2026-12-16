"""Private synthetic screen of energy and stereo constraints. No recordings or model."""
from pathlib import Path
import json
import time
import numpy as np
import soundfile as sf
import torch
from threadpoolctl import threadpool_limits

from . import lapped_stereo as method
from .screen16_worker import fixture, export, save, sha, OUT
from .spatial_gain import apply as gain


def norm(x):
    return np.linalg.norm(x,axis=(-2,-1))


def trace(x):
    return np.trace(x,axis1=-2,axis2=-1)


def probes():
    eye = np.eye(2,dtype=np.float64)
    # Constrained to Gram I, the nearest matrix to this nonsymmetric scaled rotation is R.
    r = np.array([[0.,-1.],[1.,0.]])
    base = np.stack([eye, eye*0, eye, np.ones((2,2)),eye])
    target = np.stack([r@np.diag([3.,2.]),eye,eye*0,np.ones((2,2))*3,np.diag([1.,0.])])
    out,rank,fallback = method.project(base,target)
    return dict(polar=bool(np.allclose(out[0],r,atol=1e-12,rtol=0)),
                silent=bool((out[1]==0).all()), unavailable=bool((out[2]==eye).all()),
                mono=bool(rank.tolist()==[False,False,False,True,False] and
                          np.allclose(out[3],base[3],atol=1e-12,rtol=0)),
                deficient=bool(fallback.tolist()==[False,False,True,False,True]
                               and (out[4]==eye).all()))


def assess(y,t,z,role,flags):
    # Independent two-by-two nuclear norm based on trace and determinant, without an SVD.
    plan = method.layout(len(y)) if role!='direct' else None
    ya,ta,za = (method.rotate(a,plan) for a in (y,t,z))
    triple = zip(method.chunks(ya),method.chunks(ta),method.chunks(za),flags,strict=True)
    energy = local = gap = 0.
    block_count = rank_one = fallback = 0
    scale = max(1e-24,float(np.sum(y*y))/(len(y)//method.BLOCK))
    for a,b,c,(rank,skip) in triple:
        g,h,k = map(method.gram,(a,b,c))
        ey,et = trace(g),trace(h)
        den = np.maximum(ey,scale*1e-10)
        energy = max(energy,float(np.max(abs(trace(k)-ey)/den)))
        local = max(local,float(np.max(norm(k-g)/den)))
        prod = np.maximum(np.linalg.det(g),0)*np.maximum(np.linalg.det(h),0)
        bound = np.sqrt(np.maximum(trace(g@h)+2*np.sqrt(prod),0))
        if role=='energy':
            bound = np.sqrt(ey*et)
        attained = np.sum(c*b,axis=(1,2))
        rel = np.abs(bound-attained)/np.maximum(np.sqrt(ey*et),scale*1e-10)
        gap = max(gap,float(np.max(rel[~skip],initial=0.)))
        assert np.all(np.abs(c[skip]-a[skip])<1e-10)
        block_count += len(a)
        rank_one += int(rank.sum())
        fallback += int(skip.sum())
    return dict(blocks=block_count,rank_one=rank_one,fallback=fallback,
                block_energy=energy,block_gram=local,objective=gap)


def case(label,n,rng,spec):
    source,db = fixture(label,n,rng)
    proposal = gain(source,source,db)[0]['free']
    y,t = (a.astype(np.float64) for a in (source,proposal))
    plan = method.layout(n)
    restored = method.rotate(method.rotate(y,plan),plan,True)
    replay = float(abs(restored-y).max())
    g = method.gram(y)
    denom = max(float(trace(g)),1e-24)
    rows = {}
    for role in method.ROLES:
        z,flags = method.apply(y,t,role)
        q = assess(y,t,z,role,flags)
        swapped,_ = method.apply(y[:,::-1],t[:,::-1],role)
        decoded = export(z.astype(np.float32)).astype(np.float64)
        after = method.gram(decoded)
        q.update(global_gram=float(norm(method.gram(z)-g)/denom),
                 exchange=float(abs(z-swapped[:,::-1]).max()),
                 movement=float(norm(z-y)/np.sqrt(denom)),
                 identity=float(abs(z-y).max()) if label in ('silent','identity') else None,
                 clipped=int((np.abs(z)>1).sum()),after_export=float(norm(after-g)/denom),
                 pcm=float(abs(decoded-np.clip(z.astype(np.float32),-1.,1.)).max()))
        ok = q['blocks']==n//method.BLOCK and max(q['objective'],q['block_energy'])<=spec['pre']
        ok = ok and q['exchange']<=spec['wave'] and q['pcm']<=spec['pcm']
        if role!='energy':
            ok = ok and max(q['global_gram'],q['block_gram'])<=spec['pre']
        if label in ('identity','silent'):
            ok = ok and q['identity']<=spec['wave']
        if label in ('noise','wide'):
            ok = ok and q['movement']>spec['wave'] and q['fallback']==0
        if label=='overload':
            ok = ok and q['clipped']>0
        if label=='silent':
            ok = ok and q['movement']==q['after_export']==0.
        rows[role]=dict(q,passed=bool(ok))
    return dict(kind=label,n=n,replay=replay,rows=rows,
                passed=replay<=spec['pre'] and all(q['passed'] for q in rows.values()))


def run():
    start=time.monotonic()
    method.guard()
    assert __debug__ and not torch.cuda.is_available()
    config,binding = [json.loads(Path(f+'.json').read_bytes()) for f in ('screen','binding')]
    assert binding['protocol']==sha('screen.json') and config['id']=='screen20'
    assert all(sha(k)==v for k,v in binding['files'].items())
    assert config['payload']=={k:v for k,v in binding['files'].items() if k!='screen.json'}
    assert config['clean_manifest']==sha('plans.json')
    assert config['modes']==list(method.ROLES) and config['block']==method.BLOCK
    plans = json.loads(Path('plans.json').read_bytes())
    assert plans==config['plans']
    tests = probes()
    rng = np.random.default_rng(config['seed'])
    values = [case(name,n,rng,config) for name,n in plans]
    passed = all(tests.values()) and all(row['passed'] for row in values)
    save('result.json',dict(stage=config['stage'],protocol=binding['protocol'],probes=tests,cases=values,
                            performance_scored=False,constructed_only=True,proposed=None,passed=passed))
    save('proof.json',dict(role=config['stage'],protocol=binding['protocol'],revision=binding['revision'],
                           gpu=False,meta=sha('plans.json'),build=sha('binding.json'),
                           numpy=np.__version__,torch=str(torch.__version__),soundfile=sf.__version__,
                           payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    torch.set_num_threads(1)
    with threadpool_limits(limits=1):
        run()
