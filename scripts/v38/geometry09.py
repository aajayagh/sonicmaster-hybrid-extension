"""Evaluation-only upper hulls. Never expose choices or targets to training or inference."""
import numpy as np
from scipy.optimize import linprog

TOL=1e-7


def pair_hull(p,s,target):
    """Upper boundary of the population lotteries, using the supporting line's dual."""
    v=np.zeros_like(target)
    for row,(x,y,q) in enumerate(zip(p,s,target,strict=True)):
        # Sort by x, keep the higher y at a tie, then discard points below a chord.
        hull=[]
        for a,b in sorted(zip(x,y,strict=True),key=lambda z:(z[0],-z[1])):
            if hull and a==hull[-1][0]:
                continue
            while len(hull)>1:
                l,m=hull[-2:]
                if (m[1]-l[1])*(a-m[0]) > (b-m[1])*(m[0]-l[0]):
                    break
                hull.pop()
            hull.append((a,b))
        xx,yy=zip(*hull,strict=True)
        assert np.min(q)>=xx[0]-1e-9 and np.max(q)<=xx[-1]+1e-9
        v[row]=np.interp(q,xx,yy)
    return v


def all_pairs(p,s,target):
    """Independent point check. No slope sorting or optimization."""
    out=[]
    for t in target:
        vals=[]
        for i in range(len(p)):
            if t==p[i]:
                vals.append(s[i])
            for j in range(i):
                if p[i]==p[j] or not min(p[i],p[j])<=t<=max(p[i],p[j]):
                    continue
                f=(t-p[i])/(p[j]-p[i])
                vals.append((1-f)*s[i]+f*s[j])
        out.append(max(vals))
    return np.asarray(out)


def action_hull(weights, p, s, targets):
    """Exact clip-specific upper boundary for the two registered render choices."""
    assert p.shape==s.shape==(2,weights.shape[1])
    assert np.isfinite(p).all() and np.isfinite(s).all()
    left=np.argmin(p,axis=0)
    i=np.arange(p.shape[1])
    x0=p[left,i]
    y0=s[left,i]
    dx=p[1-left,i]-x0
    y1=s[1-left,i]
    y0=np.where(dx==0,np.maximum(y0,y1),y0)
    dy=y1-y0
    ok=dx>0
    order=np.where(ok)[0][np.argsort(-(dy[ok]/dx[ok]),kind='stable')]
    result=np.empty_like(targets)
    for a in range(0,len(weights),256):
        w=weights[a:a+256].astype(float)
        w/=w.sum(axis=1,keepdims=True)
        low,base=w@x0,w@y0
        cap=w[:,order]*dx[order]
        before=np.cumsum(cap,axis=1)-cap
        for k in range(targets.shape[1]):
            rem=targets[a:a+len(w),k]-low
            assert (rem>=-1e-9).all() and (rem<=cap.sum(axis=1)+1e-9).all()
            take=np.minimum(np.maximum(rem[:,None]-before,0.),cap)
            result[a:a+len(w),k]=base+take@(dy[order]/dx[order])
    return result


def direct_program(p,s,targets):
    """Check each nominal point with the generic LP solver. Do not persist assignments."""
    dp=p[1]-p[0]
    ds=s[1]-s[0]
    out=[]
    for value in targets:
        fit=linprog(-ds,A_eq=dp[None,:],b_eq=[value*p.shape[1]-sum(p[0])],bounds=(0.,1.),method='highs')
        assert fit.success and abs(float(dp@fit.x)+sum(p[0])-value*p.shape[1])<TOL
        out.append((sum(s[0])-fit.fun)/p.shape[1])
    return np.array(out)


def geometry(spec,scores,values,weights,order):
    anchors=spec['operating_points']
    p,s=(np.column_stack([scores[a][key] for a in spec['controls']]) for key in ('pq','ssim'))
    x,y=(np.column_stack([scores[a][key] for a in anchors]) for key in ('pq','ssim'))
    per_p,per_s=(np.stack([values[a][key] for a in ('A0','k05')]) for key in ('pq','ssim'))
    h=pair_hull(p,s,x)
    u=action_hull(weights,per_p,per_s,x)
    checks=dict(H=float(np.max(abs(h[0]-all_pairs(p[0],s[0],x[0])))),
                U=float(np.max(abs(u[0]-direct_program(per_p,per_s,x[0])))))
    assert all(v<=TOL for v in checks.values())
    assert np.isfinite([h,u,y]).all() and (h>=y-TOL).all() and (u>=y-TOL).all()
    def describe(v):
        b=v[1:10001]
        a=.025/len(anchors)
        return dict(point=float(v[0]),interval95=np.quantile(b,[.025,.975]).tolist(),
                    simultaneous_screen=np.quantile(b,[a,1-a]).tolist(),valid_draws=len(b),
                    leave_source_out={k:float(q) for k,q in zip(order,v[10001:10001+len(order)],strict=True)})
    rows={}
    for j,k in enumerate(anchors):
        rows[k]=dict(pq=float(x[0,j]),ssim=float(y[0,j]),upper=float(u[0,j]),control=float(h[0,j]),
                     gap=describe(u[:,j]-h[:,j]),to_anchor=describe(u[:,j]-y[:,j]))
    bounds=[r['gap']['simultaneous_screen'] for r in rows.values()]
    next_step=('test_observable_model' if any(l>.005 for l,_ in bounds) else
               'change_action' if all(b<.005 for _,b in bounds) else 'indeterminate_change_action')
    return dict(anchors=rows,point_discrepancy=checks,next_step=next_step)
