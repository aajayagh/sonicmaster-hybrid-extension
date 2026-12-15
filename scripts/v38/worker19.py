"""R19. Decompose the registered attribute ratios using de-identified development records."""
from pathlib import Path
import hashlib
import json
import time

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v37.frozen_stats import draw_weights, interval

OUT=Path('/kaggle/working')


def load(name):
    return json.loads(Path(name).read_bytes())


def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def save(name,data):
    with (OUT/name).open('x') as f:
        json.dump(data,f,indent=2,allow_nan=False)


def bands(draws,count,cut):
    """Descriptive stratification. The queried source is fixed from X alone."""
    out=[]
    for label,pick in [('none',count==0),('once',count==1),('repeated',count>=2)]:
        a=draws[pick]
        out.append(dict(copies=label,n=len(a),above=int(np.count_nonzero(a>cut)),
                        median=float(np.median(a)) if len(a) else None))
    assert sum(r['n'] for r in out)==10000
    return out


def decompose(name,record,cfg):
    idx=np.asarray(record['index'],dtype=int)
    n=len(set(idx.tolist()))
    assert (n,len(idx))==tuple(cfg['cohorts'][name]) and np.array_equal(np.unique(idx),np.arange(n))
    assert set(record['errors'])=={'X',*cfg['direct']}
    assert set(record['archive'])==set(cfg['systems'] if name=='clip' else cfg['direct'])
    cols={k:np.asarray(v,dtype=np.float64) for k,v in record['errors'].items()}
    assert all(x.shape==idx.shape and np.isfinite(x).all() and (x>=0).all() for x in cols.values())
    x=np.bincount(idx,weights=cols['X'])
    total=x.sum()
    assert total>0
    shares=x/total
    dominant=int(np.argmax(shares))
    assert shares[dominant]<1 and abs(float(shares.sum())-1)<1e-10
    draw,m,g=draw_weights(np.arange(n))
    assert n==m and draw.shape==(10001+n+g,n)
    remaining=draw@shares
    assert np.isfinite(remaining).all() and (remaining>0).all()
    multiplicity=draw[1:10001,dominant]
    guard_rows={}
    parts={}
    max_err=0.
    for arm,raw in record['archive'].items():
        original=np.asarray(raw,dtype=float)
        assert original.shape==(n+1,) and np.isfinite(original).all()
        # R = e_i / total + (1 - w_i) * R_{-i}. A contribution
        # uses the full denominator even when one input error is zero.
        part=original[0]-(1-shares)*original[1:]
        if arm in cols:
            direct=np.bincount(idx,weights=cols[arm]-cols['A0'])/total
            max_err=max(max_err,float(np.abs(part-direct).max()))
            part=direct
        parts[arm]=part
        max_err=max(max_err,abs(part.sum()-original[0]))
    arms=sorted(parts)
    stats=(draw@np.column_stack([parts[a] for a in arms]))/remaining[:,None]
    assert np.isfinite(stats).all()
    scores=dict(zip(arms,stats.T,strict=True))
    limit=cfg['metrics']['absolute_gate']['guard_ratio_max']
    def summary(a):
        iv=interval(a,n,g,False)
        omit=a[10001:10001+n]
        assert iv['valid_draws']==10000 and len(omit)==n
        return dict(estimate=iv['estimate'],ci95=iv['ci95'],valid_draws=iv['valid_draws'],
                    omit_min=float(omit.min()),omit_max=float(omit.max()))
    for arm,a in scores.items():
        omit=a[10001:10001+n]
        orig=np.asarray(record['archive'][arm])
        reconstructed=np.r_[a[0],omit]
        max_err=max(max_err,float(np.abs(reconstructed-orig).max()))
        assert np.array_equal(reconstructed>limit,orig>limit)
        other=np.delete(omit,dominant)
        row=summary(a)
        row.update(dominant_contribution=float(parts[arm][dominant]),
                   dominant_omitted=float(omit[dominant]),
                   dominant_flips=bool((omit[dominant]>limit)!=(a[0]>limit)),
                   other_flips=int(np.count_nonzero((other>limit)!=(a[0]>limit))),
                   conditional=bands(a[1:10001],multiplicity,limit))
        guard_rows[arm]=row
    assert max_err<=cfg['tolerance']
    contrasts={k+'_minus_'+ref:summary(scores[k]-scores[ref])
               for k in cfg['direct'] for ref in ('A0','M0') if k!=ref}
    for a,b in cfg['extra']:
        contrasts[a+'_minus_'+b]=summary(scores[a]-scores[b])
    count=sum(v['dominant_flips'] for v in guard_rows.values())
    return dict(n=len(idx),sources=n,denominator=float(total),max_share=float(shares[dominant]),
                denominator_count=float(1/np.dot(shares,shares)),zero_weights=int(np.count_nonzero(x==0)),
                dominant_clips=int(np.count_nonzero(idx==dominant)),dominant_flips=count,
                marked_is_dominant=bool(record['marked']==dominant) if name=='clip' else None,
                arms=guard_rows,contrasts=contrasts,max_drift=max_err)


def main():
    start=time.monotonic()
    lock=load('binding.json')
    cfg=load('screen.json')
    assert OUT.is_dir() and cfg['run_id']=='r19' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert cfg['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert cfg['data']['anonymous_table']==sha('errors19.json')
    records=load('errors19.json')
    assert set(records)==set(cfg['cohorts']) and len(records)==15
    analysis={name:decompose(name,record,cfg) for name,record in records.items()}
    save('result.json',dict(version='r19',protocol=lock['protocol'],stage='denominator_diagnostic',
         frozen_comparison=cfg['r16_comparison'],attributes=analysis,draws=10000,seed=42,
         sources=80,clips=560,technical=dict(passed=True,max_drift=max(v['max_drift'] for v in analysis.values())),
         decision=dict(status='diagnostic_only',eligible=[],proposed=None)))
    save('proof.json',dict(build=sha('binding.json'),protocol=lock['protocol'],revision=lock['revision'],
         role='diagnostic',numpy=np.__version__,payload=sha(OUT/'result.json'),
         table=sha('errors19.json'),gpu=False,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
