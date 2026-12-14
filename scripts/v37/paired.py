"""Paired bootstrap and sensitivity reports for Kaggle workers only."""
import numpy as np
from scripts.v36.summarize_scores import bca
from scripts.v37.frozen_stats import PooledFAD, draw_weights, interval

def paired(sources, scores, clean, embeddings, contrasts):
    w,n,g=draw_weights(sources)
    t=w.sum(axis=1)
    vals={}
    assert len(set(sources))==n and len(t)==1+10000+n+g
    for arm,metrics in scores.items():
        vals[arm]={k:w@np.asarray(a,dtype=float)/t for k,a in metrics.items()}
        if arm in embeddings:
            f=PooledFAD(clean,embeddings[arm])
            vals[arm]['fad_clap']=np.array([f(row) for row in w])
        assert all(np.isfinite(v).all() for v in vals[arm].values())
    return dict(clips=len(sources),sources=n,draws=10000,seed=42,
        systems={a:{k:float(v[0]) for k,v in m.items()} for a,m in vals.items()},
        paired_contrasts={a+'_minus_'+b:{k:interval(v-vals[b][k],n,g,k=='fad_clap')
          for k,v in vals[a].items()} for a,b in contrasts})

def guard(sources, ex, es, ey):
    from collections import Counter
    src,inv=np.unique(sources,return_inverse=True)
    h=np.asarray(ey)-np.asarray(es)
    x=np.asarray(ex,dtype=float)
    if not np.isfinite([x,h]).all():raise ValueError('nonfinite guard data')
    if not len(src):return dict(n=0,sources=0,eligible=False)
    hsum=np.bincount(inv,weights=h)
    xsum=np.bincount(inv,weights=x)
    if xsum.sum()<=0:raise ValueError('undefined guard denominator')
    point=float(hsum.sum()/xsum.sum())
    w,n,g=draw_weights(sources)
    den=w@x
    v=np.divide(w@h,den,out=np.full(len(den),np.nan),where=den>0)
    loo=v[10001:10001+n]
    valid=np.isfinite(loo)
    iv=interval(v,n,g,False) if valid.all() and n>=3 else dict(ci95=None,method='not estimable')
    influence={str(s):float(q) if np.isfinite(q) else None for s,q in zip(src,loo,strict=True)}
    return dict(n=len(x),sources=n,eligible=len(x)>=10,guard=point,violated=len(x)>=10 and point>.05,
                ci95=iv.get('ci95'),method=iv.get('method'),undefined=int(np.count_nonzero(den[1:10001]<=0)),
                median_delta_over_median_input=float(np.median(h)/np.median(x)) if np.median(x)>0 else None,
                leave_source_out=influence,loo_undefined=int((~valid).sum()),
                max_shift=float(abs(loo[valid]-point).max()) if valid.any() else None,
                flips=int(((loo[valid]>.05)!=(point>.05)).sum()))
