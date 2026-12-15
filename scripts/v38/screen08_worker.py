"""Private constructed checks of one roster and the frozen marginal scaling routine."""
import time
import numpy as np
from threadpoolctl import threadpool_limits
from .matrix21 import AXES,TOL,LIMIT,constructed,factors
from .screen07_worker import OUT,fixture,read,save,sha


def analytic_checks():
    assert constructed()
    # Margins (2,2) on both axes leave one free cell. Diagonal scaling
    # preserves the cross ratio, whose positive square root is x/(2-x).
    e=np.ones((2,2))
    q=np.array([[2.,.7],[.6,1.5]])
    w=np.sqrt(q[0,0]*q[1,1]/(q[0,1]*q[1,0]))
    x=2*w/(1+w)
    target=np.array([[x,2-x],[2-x,x]])
    out,steps,error=factors(e,q,'balance21')
    deviation=float(np.abs(out-target).sum()/4)
    near=np.array([[1.,1e-5],[1e-5,1.]])
    try:
        factors(near,np.array([[1.,2.],[.5,1.]]),'balance21')
    except RuntimeError as exc:
        stopped=str(exc)=='Registered scaling tolerance unavailable'
    else:
        stopped=False
    return dict(analytic_l1=deviation,iterations=steps,residual=error,near_disconnected_stopped=stopped)


def total(z):
    return np.sum(z.real.astype('float64')**2+z.imag.astype('float64')**2,axis=0)


def trial(kind,shape,rng):
    z=(rng.standard_normal((2,*shape))+1j*rng.standard_normal((2,*shape))).astype('complex64')
    if kind=='blocks':
        a,b=shape[0]//2,shape[1]//2
        z[:,:a,b:]=0
        z[:,a:,:b]=0
        z[:,::13,:]=0
        z[:,:,::11]=0
    elif kind=='range':
        z*=np.exp(rng.uniform(-10.,0.,size=shape)).astype('float32')
    else:
        assert kind=='full'
    proposal=np.power(10.,rng.uniform(-4.,4.,size=shape)/10.)
    e=total(z)
    out=[]
    for arm,axes in AXES.items():
        if arm in ('mean21','inverse21'):
            # The same double scaling solver, with no model or signal as input.
            continue
        ratio,iters,res=factors(e,proposal,arm)
        amp=np.sqrt(ratio).astype('float32')
        y=z*amp[None]
        measured=total(y)
        drift=[float(np.linalg.norm(measured.sum(j)-e.sum(j),ord=1)/e.sum()) for j in (1,0)]
        support=bool(np.array_equal(z==0,y==0))
        diff=float(np.linalg.norm((y[0]*z[1]-y[1]*z[0]).ravel().astype('complex128'))/
                   max(np.linalg.norm((z[0]*z[1]).ravel().astype('complex128')),1e-12))
        err=max(v for check,v in zip(axes,drift,strict=True) if check)
        out.append(dict(fixture=kind,shape=shape,arm=arm,steps=iters,solver_l1=res,
                        frequency_l1=drift[0],frame_l1=drift[1],required_l1=err,
                        support=support,stereo_cross=diff))
    return out


def run():
    start=time.monotonic()
    assert OUT.is_dir()
    spec,lock=read('screen.json'),read('binding.json')
    assert spec['id']=='screen08' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert sha('plans.json')==spec['clean_manifest']
    assert spec['draws']==10000 and spec['seed']==42
    cfg=spec['matrix']
    assert cfg['solver']==TOL and cfg['steps']==LIMIT
    plan,=read('plans.json')
    assert plan['protocol']==spec['r21_protocol']
    rng=np.random.default_rng(spec['seed'])
    cases=[fixture(plan,n,rng,spec) for n in spec['sizes']]
    assert all(item['rejected']==spec['invalid_cases'] for item in cases)
    exact=analytic_checks()
    scaling=[row for key,shape in cfg['shapes'].items() for row in trial(key,shape,rng)]
    ok=all(case['passed'] for case in cases) and exact['near_disconnected_stopped']
    ok=ok and exact['analytic_l1']<=cfg['required'] and exact['residual']<=TOL
    ok=ok and all(t['support'] and t['required_l1']<=cfg['required'] and t['solver_l1']<=TOL
                  and t['stereo_cross']<=cfg['stereo'] and 1<=t['steps']<=LIMIT for t in scaling)
    result=dict(stage=spec['stage'],protocol=lock['protocol'],seed=spec['seed'],cases=cases,
                exact=exact,scaling=scaling,constructed_only=True,performance_scored=False,
                proposed=None,passed=bool(ok))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
