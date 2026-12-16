"""Projection of an axis-aligned region for (PQ, SSIM) differences onto the matched gap.

Coordinates are control minus candidate. This module runs on the private worker.
"""
import numpy as np
from scipy.optimize import linprog
from .r25_worker import hull_point


def height(x,y):
    points={i:dict(pq=[a],ssim=[b]) for i,(a,b) in enumerate(zip(x,y,strict=True))}
    return hull_point(points,points,0.)


def half(x,y):
    """min over t>=0 of max_i y_i - t*x_i, when at least one x_i<=0."""
    assert x.min()<=0
    top=y.max()
    if x[y==top].min()<=0:
        return float(top)
    # The right derivative at zero is negative. A minimum occurs on this half line.
    return height(x,y)


def project(center,radius):
    assert center.ndim==2 and center.shape[1]==2 and radius.shape==center.shape
    assert len(center)>=2 and np.isfinite([center,radius]).all() and (radius>=0).all()
    l,b=(center-radius).T
    h,t=(center+radius).T
    possible=bool(l.min()<=0<=h.max())
    guaranteed=bool(h.min()<=0<=l.max())
    lower=upper=None
    if possible:
        # The greatest feasible control height over all boxes uses their top edges.
        lower=-height(np.r_[l,h],np.r_[t,t])
    if guaranteed:
        # The infimum over configurations and the infimum over slopes commute.
        # Positive slopes pick right endpoints, negative slopes pick left ones.
        upper=-min(half(h,b),half(-l,b))
        assert lower<=upper+1e-10
    return dict(possible=possible,guaranteed=guaranteed,lower=lower,upper=upper)


def independent(center,radius,answer):
    """Cross-check each extremum against linear programs on the private CPU."""
    l,b=(center-radius).T
    h,t=(center+radius).T
    err=0.
    options=dict(primal_feasibility_tolerance=1e-10,dual_feasibility_tolerance=1e-10)
    if answer['possible']:
        # Nonnegative mixture weights can interpolate zero in [w.l,w.h].
        out=linprog(-t,A_ub=np.stack([l,-h]),b_ub=[0.,0.],
                    A_eq=np.ones((1,len(t))),b_eq=[1.],method='highs',options=options)
        assert out.success
        err=abs(float(out.fun)-answer['lower'])
    if answer['guaranteed']:
        values=[]
        for x in (h,-l):
            # For a single sign the dual is max_b w.b, w.x <= 0.
            p=linprog(-b,A_ub=x[None,:],b_ub=[0.],A_eq=np.ones((1,len(b))),
                      b_eq=[1.],method='highs',options=options)
            assert p.success
            values.append(float(p.fun))
        err=max(err,abs(max(values)-answer['upper']))
    assert err<=1e-7
    return err


def constructed():
    cases=[
        ([[-1,-.2],[1,0]],0.,(True,True,.1,.1)),
        ([[-1,-.2],[1,0]],.1,(True,True,-.01,.21)),
        ([[0,.1],[0,.2]],0.,(True,True,-.2,-.2)),
        ([[0,.1],[0,.2]],.2,(True,False,-.4,None)),
        ([[1,0],[2,1]],.1,(False,False,None,None)),
        ([[-2,1],[-1,0]],.1,(False,False,None,None)),
        ([[-1,.6],[1,.6],[0,.9]],0.,(True,True,-.9,-.9)),
        ([[-1,.6],[1,.6],[0,.9]],.1,(True,True,-1.,-.77)),
        ([[-1,1],[1,-1]],.5,(True,True,-1.,1.)),
    ]
    for xy,r,expected in cases:
        for sign in (-1.,1.):
            a=np.array(xy)*np.array([sign,1.])
            d=np.full_like(a,r)
            out=project(a,d)
            independent(a,d,out)
            assert (out['possible'],out['guaranteed'])==expected[:2]
            for v,w in zip((out['lower'],out['upper']),expected[2:],strict=True):
                assert (v is w) if w is None else abs(v-w)<1e-10
    return 2*len(cases)
