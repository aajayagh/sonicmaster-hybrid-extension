"""R24, a paired within-recording diagnostic on the existing anonymous development scores."""
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import draw_weights, interval

OUT = Path('/kaggle/working')
SCALE = 420  # divisible by each possible number of marked or unmarked versions


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, value):
    with (OUT/name).open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def fractions(w, tagged, other, hits_t, hits_o):
    """Retain zero-overlap sources in the full comparison and in every resampling index."""
    assert all(a.dtype == np.int64 for a in (w, tagged, other, hits_t, hits_o))
    assert (tagged+other == 7).all() and (w >= 0).all()
    for events, counts in ((hits_t,tagged),(hits_o,other)):
        assert ((events >= 0) & (events <= counts)).all()
    n1,n0,k1,k0 = (w @ a for a in (tagged,other,hits_t,hits_o))
    both = (tagged > 0) & (other > 0)
    t = hits_t * (SCALE // np.maximum(tagged,1)) * both
    u = hits_o * (SCALE // np.maximum(other,1)) * both
    base = SCALE * (w @ both.astype(np.int64))
    # The contrast weighted by all discordant tag pairs equals the within-source
    # least squares slope because each recording has exactly seven versions.
    num = other*hits_t - tagged*hits_o
    den = tagged*other
    assert np.array_equal(num*SCALE,den*(t-u))
    return dict(pooled_tagged=(k1,n1), pooled_other=(k0,n0),
                pooled_gap=(k1*n0-k0*n1,n1*n0),
                paired_tagged=(w @ t,base), paired_other=(w @ u,base),
                paired_gap=(w @ (t-u),base), pair_weighted_gap=(w @ num,w @ den))


def summary(ratio, n, g):
    num,den = ratio
    assert num.shape == den.shape == (10001+n+g,)
    assert num.dtype == den.dtype == np.int64 and np.all(den > 0)
    assert den.max() <= 560**2 and (np.abs(num) <= den).all()
    values = num/den
    # Both cross products together have magnitude below 2 * 560**4.
    delta = num[1:10001]*den[0] - num[0]*den[1:10001]
    assert np.array_equal(np.sign(delta),np.sign(values[1:10001]-values[0]))
    record = interval(values,n,g,False)
    omissions = values[10001:10001+n]
    assert record['valid_draws'] == 10000 and np.isfinite(values).all()
    record.update(less=int((delta < 0).sum()), ties=int((delta == 0).sum()),
                  constant=bool(np.ptp(values[1:10001]) == 0), omissions=n,
                  omit_min=float(omissions.min()), omit_max=float(omissions.max()),
                  omit_nonpositive=int((omissions <= 0).sum()),
                  numerator=int(num[0]), denominator=int(den[0]))
    return record


def margins(width, covariance, eps):
    return (width < -eps) & (covariance > eps)


def constructed():
    # The first source has one marked hit, the second has one unmarked hit.
    # The third and fourth have no within-source contrast.
    w = np.array([[1,1,1,1],[2,1,0,1],[0,1,1,0]],dtype=np.int64)
    t = np.array([1,5,0,7],dtype=np.int64)
    ht = np.array([1,0,0,7],dtype=np.int64)
    hu = np.array([0,1,7,0],dtype=np.int64)
    ratios = fractions(w,t,7-t,ht,hu)
    def verify(k, expected):
        a,b = ratios[k]
        assert all(x*v == y*u for x,y,(u,v) in zip(a,b,expected,strict=True))
    verify('paired_gap',[(1,4),(1,2),(-1,2)])
    verify('pair_weighted_gap',[(1,16),(7,22),(-1,2)])
    verify('pooled_gap',[(8*15-8*13,13*15),(9*14-14,14*14),(-8,9)])
    z = np.array([-1e-5,0.,1e-5])
    assert not margins(z,-z,1e-5).any() and margins(z,-z,0.).tolist()==[True,False,False]
    return True


def analyze(plan,spec):
    assert set(plan) == {'groups','stereo','columns'}
    group = np.array(plan['groups'],dtype=np.int64)
    idx = np.array(plan['stereo'],dtype=np.int64)
    assert group.shape == (560,) and np.array_equal(np.bincount(group),np.full(80,7))
    assert idx.shape == (81,) and np.array_equal(idx,np.unique(idx)) and 0<=idx[0] and idx[-1]<560
    marked = np.zeros(560,dtype=bool)
    marked[idx] = True
    def by_source(mask):
        return np.bincount(group[mask],minlength=80).astype(np.int64)
    tagged,other = by_source(marked),by_source(~marked)
    both = (tagged > 0) & (other > 0)
    assert int((tagged > 0).sum()) == 47 and both.sum() >= 10
    w,n,g = draw_weights(np.arange(80))
    w = w.astype(np.int64)
    assert w.shape == (10101,80) and n == 80 and g == 20
    assert hashlib.sha256(w.astype('<i8').tobytes()).hexdigest() == spec['weights']
    fields = plan['columns']
    a,b = spec['pair']
    assert set(fields) == {a,b} and all(set(v)=={'absolute','covariance'} for v in fields.values())
    def change(name):
        x,y = [np.asarray(fields[k][name],dtype=np.float64) for k in (a,b)]
        assert x.shape == y.shape == (560,) and np.isfinite([x,y]).all() and min(x.min(),y.min()) >= 0
        return x-y
    width,cov = change('absolute'),change('covariance')
    cases = []
    for eps, anchor in zip(spec['margins'],spec['anchors'],strict=True):
        hit = margins(width,cov,eps)
        h1,h0 = by_source(hit & marked),by_source(hit & ~marked)
        assert int(h1.sum()) == anchor['tagged']
        if anchor['total'] is not None:
            assert int(hit.sum()) == anchor['total']
        estimates = fractions(w,tagged,other,h1,h0)
        # Reconstruct the main contrast directly from disjoint version indices.
        direct = []
        for i in np.flatnonzero(both):
            sel = group == i
            x,y = hit[sel & marked],hit[sel & ~marked]
            direct.append(float(x.mean()-y.mean()))
        check = np.array([(a.mean()-b.mean()) for a,b in
                          [(hit[marked],hit[~marked])]+[(hit[(group != k)&marked],hit[(group != k)&~marked])
                                                     for k in range(n)]])
        u,v = estimates['pooled_gap']
        assert np.max(np.abs(check-(u/v)[np.r_[0,10001:10001+n]])) <= 1e-12
        support = w[:,both]
        reference = (support @ np.array(direct))/support.sum(1)
        x,y = estimates['paired_gap']
        drift = float(np.max(np.abs(reference-x/y)))
        assert drift <= 1e-12
        records = {k:summary(r,n,g) for k,r in estimates.items()}
        cases.append(dict(margin=eps,tagged_hits=int(h1.sum()),other_hits=int(h0.sum()),
                          total_hits=int(hit.sum()), max_drift=drift, estimates=records))
    return cases,dict(sources=n,clips=len(group),both=int(both.sum()),tagged=int(tagged.sum()),
                      other=int(other.sum()),only_tagged=int((other==0).sum()),
                      only_other=int((tagged==0).sum()),paired_clips=int(7*both.sum()),
                      discordant_pairs=int(tagged @ other))


def run():
    start = time.monotonic()
    assert Path.cwd() == Path('/kaggle/temp/r24') and OUT.is_dir()
    lock = json.loads(Path('binding.json').read_bytes())
    spec = json.loads(Path('screen.json').read_bytes())
    assert spec['id'] == 'r24' and sha('screen.json') == lock['protocol']
    assert all(sha(k) == v for k,v in lock['files'].items())
    assert spec['payload'] == {k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['clean_manifest'] == sha('plans.json')
    assert spec['pair']==['e100k5','power17'] and spec['margins']==[0.,1e-5]
    assert spec['stats']['draws']==10000 and spec['stats']['seed']==42
    assert constructed()
    cases,domain = analyze(json.loads(Path('plans.json').read_bytes()),spec)
    def positive(case):
        p = case['estimates']['paired_gap']
        return not p['constant'] and p['ci95'] is not None and p['ci95'][0] > 0 and p['omit_min'] > 0
    primary,secondary = map(positive,cases)
    result = dict(stage=spec['stage'],protocol=lock['protocol'],parent=spec['parent'],cases=cases,
                  domain=domain,primary_supported=primary,stable_at_margin=primary and secondary,
                  weights=spec['weights'],decision=spec['decision'],pair=spec['pair'],
                  seed=42,draws=10000,new_variants=0,passed=True,constructed=True)
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,weights=spec['weights'],payload=sha(OUT/'result.json'),
         elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
