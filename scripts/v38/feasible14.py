"""Preregistered evaluation-only programs for two distinct policy families. Kaggle only."""
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from .geometry09 import action_hull, all_pairs, pair_hull

TOL=1e-7
DRAWS=10000


def on_kaggle():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Kaggle worker required')


class Audit:
    def __init__(self):
        self.count=Counter()
        self.max_error=Counter()

    def error(self,key,value):
        value=float(value)
        if not np.isfinite(value) or not 0<=value<=TOL:
            raise ValueError('Invalid numerical residual '+key)
        self.max_error[key]=max(value,self.max_error[key])

    def export(self):
        return dict(calls=dict(self.count),maximum=dict(self.max_error))


def minimize(c,G,h,A,b,method,ledger):
    on_kaggle()
    fit=linprog(c,A_ub=G,b_ub=h,A_eq=A,b_eq=b,bounds=(0.,1.),method=method,
                options=dict(presolve=True,primal_feasibility_tolerance=1e-9,
                             dual_feasibility_tolerance=1e-9,ipm_optimality_tolerance=1e-10))
    ledger.count[method]+=1
    if fit.status==2:
        ledger.count['reported_infeasible']+=1
        return None
    if not fit.success or fit.status!=0:
        raise RuntimeError('Solver did not resolve the program, status '+str(fit.status))
    x=fit.x
    u,v,l,r=[t.marginals for t in (fit.ineqlin,fit.eqlin,fit.lower,fit.upper)]
    if not all(np.isfinite(z).all() for z in (x,u,v,l,r)):
        raise ValueError('Nonfinite optimizer or multipliers')
    value=float(c@x)
    ledger.error('equality',np.max(np.abs(A@x-b)))
    ledger.error('inequality',max(0.,(G@x-h).max()))
    ledger.error('box',max(0.,-x.min(),x.max()-1.))
    ledger.error('sign',max(0.,u.max(),-l.min(),r.max()))
    ledger.error('stationarity',np.max(np.abs(G.T@u+A.T@v+l+r-c)))
    ledger.error('objective',abs(fit.fun-value))
    ledger.error('duality',abs(value-h@u-b@v-r.sum()))
    # Weak duality certificate after clipping wrong signs and charging residuals over the box.
    up=np.minimum(u,0.)
    lower=float(h@up+b@v+np.minimum(c-G.T@up-A.T@v,0.).sum())
    ledger.error('bounded_dual',abs(value-lower))
    ledger.count['finite_optimum']+=1
    return dict(value=-value,active=np.flatnonzero(np.abs(G@x-h)<=TOL).tolist(),
                positive=int((x>TOL).sum()),fractional=int(((x>TOL)&(x<1.-TOL)).sum()))


def solve(c,G,h,A,b,ledger,both):
    answer=minimize(c,G,h,A,b,'highs-ds',ledger)
    if both or answer is None:
        other=minimize(c,G,h,A,b,'highs-ipm',ledger)
        if (answer is None)!=(other is None):
            raise RuntimeError('Inconsistent solver feasibility')
        if answer is not None:
            ledger.error('independent_algorithm',abs(answer['value']-other['value']))
        else:
            ledger.count['joint_infeasible']+=1
    return answer


def checks():
    on_kaggle()
    audit=Audit()
    # Equal PQ, two pure policies violate complementary guards. Only a mixture works.
    c=np.array([-.2,-.6])
    G=np.array([[.1,0.],[0.,.1]])
    h=np.array([.05,.05])
    A=np.ones((1,2))
    b=np.ones(1)
    test=solve(c,G,h,A,b,audit,True)
    audit.error('mixture',abs(test['value']-.4))
    assert test['fractional']==2 and solve(c,G,h*.5,A,b,audit,True) is None
    # With a PQ equality and a further active guard, a three-arm optimum can be necessary.
    c=np.array([0.,-1.,0.])
    G=np.array([[0.,1.,0.]])
    h=np.array([.5])
    A=np.array([[1.,1.,1.],[-1.,0.,1.]])
    test=solve(c,G,h,A,np.array([1.,0.]),audit,True)
    assert test['positive']==3
    audit.error('three_arm',abs(test['value']-.5))
    # A tied PQ coordinate and one zero-weight variable cannot change attainable gain.
    c=np.array([-.4,.2,0.])
    G=np.array([[1.,0.,0.]])
    A=np.array([[0.,1.,0.]])
    test=solve(c,G,np.array([.5]),A,np.array([.25]),audit,True)
    audit.error('box_test',abs(test['value']-.15))
    return audit.export()


def describe(y,source_order,nanchors):
    sample=y[1:1+DRAWS]
    usable=np.isfinite(sample)
    seen=sample[usable]
    q=.025/nanchors
    def safe(x):
        return float(x) if np.isfinite(x) else None
    return dict(point=safe(y[0]),supported_draws=int(usable.sum()),
        missing=int((~usable).sum()),conditional_ci95=np.quantile(seen,[.025,.975]).tolist() if len(seen) else None,
        conservative_low=float(np.quantile(np.where(usable,sample,-2.),q)),
        conservative_high=float(np.quantile(np.where(usable,sample,2.),1.-q)),
        leave_source_out={s:safe(v) for s,v in zip(source_order,y[1+DRAWS:],strict=True)})


def constraints(spec,values,scores,source_order,tags,weights,all_tags):
    on_kaggle()
    anchors=spec['operating_points']
    controls=spec['controls']
    assert len(controls)==len(set(controls))==114 and set(anchors)<=set(controls)
    assert len(anchors)==4 and len(source_order)==80
    m=1+DRAWS+len(source_order)
    W=weights[:m].astype(float)
    W/=W.sum(1,keepdims=True)
    n=W.shape[1]
    assert (m,n)==(10081,560)
    point=np.column_stack([scores[a]['pq'][:m] for a in anchors])
    pq,ss,kl=[np.column_stack([scores[a][k][:m] for a in controls]) for k in ('pq','ssim','kl1000')]
    base=controls.index('A0')
    ix=controls.index('k05')
    y0=ss[:,base]
    p0=pq[:,base]
    k0=kl[:,base]
    P,S,K=[np.stack([values[a][k] for a in ('A0','k05')]) for k in ('pq','ssim','kl1000')]
    H=pair_hull(pq,ss,point)
    U=action_hull(weights[:m],P,S,point)
    ledger=Audit()
    ledger.error('unrestricted_H',np.max(np.abs(H[0]-all_pairs(pq[0],ss[0],point[0]))))
    assert np.isfinite(H).all() and np.isfinite(U).all()
    active=[]
    for name in all_tags:
        idx=np.asarray([i for i,row in enumerate(tags) if name in row],int)
        if len(idx)>=10:
            active.append((name,idx))
    assert {tag:len(v) for tag,v in active}==spec['guard_counts']
    numerator=np.zeros((len(active),len(controls),n))
    denominator=np.zeros((len(active),n))
    for j,(name,idx) in enumerate(active):
        def err(arm):
            return np.asarray([values[arm]['err'][i][name] for i in idx],float)
        den,ref=err('X'),err('A0')
        denominator[j,idx]=den
        for k,label in enumerate(controls):
            numerator[j,k,idx]=err(label)-ref
    assert np.isfinite(denominator).all() and np.isfinite(numerator).all()
    D=W@denominator.T
    assert np.all(D[0]>0)
    full=np.asarray([numerator[j]@W[0]/D[0,j] for j in range(len(active))])
    for j,(name,idx) in enumerate(active):
        expected=np.asarray([spec['control_guards'][a][name] for a in controls])
        ledger.error('control_ratios',np.max(np.abs(full[j]-expected)))
    statuses=np.full(point.shape,'',dtype='<U24')
    h=np.full_like(point,np.nan)
    u=np.full_like(point,np.nan)
    notes={}
    desc=['ssim','kl1000']+[k for k,_ in active]
    def card(record,offset):
        if record is None:
            return None
        return dict(optimum=record['value']+offset,active=[desc[j] for j in record['active']],
                    positive=record['positive'],fractional=record['fractional'])
    # Compute in bounded blocks rather than keeping all policy and guard products in memory.
    for lo in range(0,m,128):
        stop=min(m,lo+128)
        global_errors=(W[lo:stop]@numerator.reshape(-1,n).T).reshape(stop-lo,len(active),len(controls))
        for k in range(lo,stop):
            if not (D[k]>0).all():
                statuses[k,:]='denominator'
                continue
            w=W[k]
            # Drop zero-multiplicity variables only within a resample. Retain all for the original point.
            used=w>0
            assert k or used.all()
            Hratio=global_errors[k-lo]/D[k,:,None]
            Urate=numerator[:,ix,:]*w[None,:]/D[k,:,None]
            hineq=np.vstack((-(ss[k]-y0[k]),kl[k]-k0[k],Hratio))
            heq=np.vstack((np.ones(len(controls)),pq[k]-p0[k]))
            uineq=np.vstack((-(S[1]-S[0])*w,(K[1]-K[0])*w,Urate))[:,used]
            ueq=((P[1]-P[0])*w)[None,used]
            bound=np.r_[-.12,.05*k0[k],np.full(len(active),.05)]
            objg=-(ss[k]-y0[k])
            objc=(-(S[1]-S[0])*w)[used]
            for j,a in enumerate(anchors):
                target=point[k,j]
                if target<p0[k]-.05:
                    statuses[k,j]='pq_floor'
                    continue
                delta=target-p0[k]
                gl=solve(objg,hineq,bound,heq,np.array([1.,delta]),ledger,k==0)
                cl=solve(objc,uineq,bound,ueq,np.array([delta]),ledger,k==0)
                if gl is not None:
                    h[k,j]=gl['value']+y0[k]
                    ledger.error('H_order',max(0.,h[k,j]-H[k,j]))
                if cl is not None:
                    u[k,j]=cl['value']+y0[k]
                    ledger.error('U_order',max(0.,u[k,j]-U[k,j]))
                if k==0:
                    notes[a]=dict(global_program=card(gl,y0[k]),clip_program=card(cl,y0[k]))
                b=controls.index(a)
                if np.all(hineq[:,b]<=bound):
                    assert gl is not None and cl is not None
                    ledger.error('anchor_dominance',max(0.,ss[k,b]-min(h[k,j],u[k,j])))
                statuses[k,j]=('both' if gl and cl else 'global_only' if gl else 'clip_only' if cl else 'neither')
        if stop%1024==0:
            print('Checked draws',stop,flush=True)
    assert (statuses!='').all()
    results={}
    for j,a in enumerate(anchors):
        series={'unrestricted':U[:,j]-H[:,j], 'clip_cost':U[:,j]-u[:,j],
                'global_cost':H[:,j]-h[:,j], 'against_full':u[:,j]-H[:,j],
                'joint':u[:,j]-h[:,j]}
        good=np.isfinite(series['joint'])
        if good.any():
            discrepancy=series['joint']-(series['unrestricted']-series['clip_cost']+series['global_cost'])
            ledger.error('identity',np.max(np.abs(discrepancy[good])))
        results[a]=dict(target=float(point[0,j]),control=float(H[0,j]),upper=float(U[0,j]),
                        point_status=str(statuses[0,j]),programs=notes.get(a),
                        draw_status=dict(Counter(map(str,statuses[1:1+DRAWS,j]))),
                        omission_status={sid:str(v) for sid,v in zip(source_order,statuses[1+DRAWS:,j],strict=True)},
                        contrasts={name:describe(v,source_order,len(anchors)) for name,v in series.items()})
    return dict(anchors=results,technical=ledger.export())
