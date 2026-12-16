"""Apply the same unconstrained stereo request as free29, then correct on the waveform."""
import numpy as np
import torch
from . import lapped34 as method
from .method32 import target, synth, spectrum
from .phase_step import inverse

FIXED = 'free29'
MODES = {'energy34':'energy','direct34':'direct','lapped34':'lapped'}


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


def frames(x):
    """Unrotated, overlapping Hann-weighted moments, independent of the block constraints."""
    method.guard()
    assert x.shape==(1320960,2) and np.isfinite(x).all()
    padded=np.pad(x.astype(np.float64),((1024,1024),(0,0)))
    windows=np.lib.stride_tricks.sliding_window_view(padded,2048,axis=0)[::512]
    assert windows.shape==(2581,2,2048)
    window=np.hanning(2048)
    grams=(windows*window)@windows.swapaxes(1,2)
    assert np.isfinite(grams).all()
    return grams


def distance(ref, obs):
    scale=float(trace(ref).sum())
    return float(norm(obs-ref).sum()/scale) if scale>0 else 0.


@torch.inference_mode()
def render_local(x,teacher,base,net,arms,smoke):
    method.guard()
    arm,=arms
    role=MODES[arm]
    z=target(x,teacher,base,net)
    rms=(torch.from_numpy(teacher.T.copy()).square().mean()+1e-12).sqrt()
    proposal=synth(z,rms)
    y,t=(wave.astype(np.float64) for wave in (base,proposal))
    out,flags=method.apply(y,t,role)
    test=assess(y,t,out,role,flags)
    g=method.gram(y)
    test['global_gram']=float(norm(method.gram(out)-g)/max(float(trace(g)),1e-24))
    assert test['blocks']==2580 and max(test['block_energy'],test['objective'])<=1e-6
    assert role=='energy' or max(test['block_gram'],test['global_gram'])<=1e-6
    gap=None
    if smoke:
        plan=method.layout(len(y))
        recovered=method.rotate(method.rotate(y,plan),plan,True)
        identity=method.apply(y,y,role)[0]
        gap=float(max(abs(recovered-y).max(),abs(identity-y).max(),
                      abs(base-inverse(spectrum(base),len(base))).max()))
        assert gap<=1e-5
    values={FIXED:proposal,arm:out.astype(np.float32)}
    records={}
    for key,wave in values.items():
        assert wave.shape==base.shape and np.isfinite(wave).all()
        records[key]=dict(clipped=int(np.count_nonzero(np.abs(wave)>1.)),
                          peak_change=float(abs(wave-proposal).max()))
    records[arm].update(test)
    return values,gap,records
