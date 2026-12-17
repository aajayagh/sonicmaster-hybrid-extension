"""Offline integrity test using synthetic identifiers, tied scores and integer codes."""
from pathlib import Path
import json
import time

import numpy as np
from scipy.special import ndtr, ndtri
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS, REVERB
from . import fresh_attributes as fresh
from .fresh_panel import Assignments, feature_hash
from .fresh_panel31 import SPATIAL
from .panel_join import digest, roster_hash
from .screen17_worker import OUT, dummy, save, sha
from .sealed_outputs import schema, column_hash


def reference_ci(point, draws, omissions):
    # Independent BCa implementation. Use midranks and linearly interpolated order statistics.
    if len(omissions) < 3 or not np.isfinite(omissions).all():
        return None
    draws = np.sort(draws[np.isfinite(draws)])
    if len(draws) < 2:
        return None
    rank = sum(int(draws.searchsorted(point, side)) for side in ('left', 'right')) / 2
    bias = ndtri(max(.5, min(len(draws)-.5, rank)) / len(draws))
    d = np.mean(omissions) - omissions
    scale = 6*np.sum(d*d)**1.5
    acceleration = np.sum(d**3)/scale if scale > 1e-24 else 0.
    z = ndtri([.025, .975]) + bias
    if np.any(acceleration*z >= 1):
        return None
    positions = ndtr(bias + z/(1-acceleration*z)) * (len(draws)-1)
    return np.interp(positions, np.arange(len(draws)), draws)


def compare(report, groups, x, s, y):
    count = len(groups)
    assert report['n'] == count and report['eligible'] == (count >= 10)
    names = sorted(set(groups))
    n = len(names)
    assert report['sources'] == n
    if not count:
        assert report['guard'] is None and report['status'] == 'absent'
        assert not report['violated'] and report['ci95'] is None and not report['leave_source_out']
        return 0.
    assert report['status'] == ('evaluated' if count >= 10 else 'below_minimum')
    # Aggregate by explicit source first. Index source totals directly, without a clip-weight matrix.
    data = np.array([[sum(v for g,v in zip(groups,values,strict=True) if g == k)
                      for values in (x,s,y)] for k in names], dtype=np.int64)
    def ratio(t):
        den, base, out = t.T
        return np.divide(out-base, den, out=np.full(den.shape, np.nan), where=den>0)
    total = data.sum(axis=0)
    point = float(ratio(total[None,:])[0])
    draws = np.random.default_rng(42).integers(n, size=(10000,n))
    boots = ratio(data[draws].sum(axis=1))
    loo = ratio(total - data)
    assert report['violated'] == (count >= 10 and point > .05)
    assert report['undefined'] == int(np.isnan(boots).sum())
    assert report['loo_undefined'] == int(np.isnan(loo).sum())
    assert report['flips'] == int(np.sum((loo[~np.isnan(loo)] > .05) != (point > .05)))
    assert set(report['leave_source_out']) == set(names)
    errors = [abs(report['guard'] - point)]
    for name, estimate in zip(names, loo, strict=True):
        got = report['leave_source_out'][name]
        if np.isnan(estimate):
            assert got is None
        else:
            errors.append(abs(got - estimate))
    ci = reference_ci(point, boots, loo)
    if ci is None:
        assert report['ci95'] is None
    else:
        errors.extend(abs(a-b) for a,b in zip(report['ci95'],ci,strict=True))
    assert np.isfinite(errors).all()
    return float(max(errors))


def fixture(plan, name, n, rng, spec):
    old = plan if name == 'r35' else plan['r35']
    base = old['r34']['r32']['r31']['r29']
    params = dummy(base['settings'])
    m = n*7
    keys = [f'code_{i:04d}' for i in range(m)]
    truth = {k:f'group_{(i % n):03d}' for i,k in enumerate(keys)}
    ids = [keys[i] for i in rng.permutation(m)]
    sources = [truth[k] for k in ids]
    features = {k:[.75 if i < m//3 else .25, (i%9)*.025, (-1.,-0.,0.,1.)[i%4],
                   *rng.integers(-1,2,30).tolist()] for i,k in enumerate(keys)}
    def assign(src, roster):
        return fresh.from_observations(plan,ids,src,features,params,plan_sha=spec['panels'][name],
            roster_sha=roster, feature_sha=feature_hash(ids,src,features,roster),parameter_sha=digest(params))
    incoming = roster_hash(ids, sources)
    cohort = assign(sources, incoming)
    canon = [truth[k] for k in keys]
    assert cohort.order == tuple(keys) and cohort.index.sources == tuple(canon)
    assert sources != canon and cohort.index.canonical == roster_hash(keys, canon) != incoming
    ref = Assignments(base,keys,canon,features,params,plan_sha=SPATIAL,roster_sha=cohort.index.canonical,
                      feature_sha=feature_hash(keys,canon,features,cohort.index.canonical),
                      parameter_sha=digest(params))
    codes = {a:i for i,a in enumerate(plan['direct'])}
    def expected(a,i):
        if a in codes:
            return a
        if a in ('R1_matched_k0','R1_matched_k5'):
            return ('M0' if a.endswith('k0') else 'k05') if i < m-m//3 else 'A0'
        if a in ('rise28','reverse28'):
            return 'n100k5' if (features[keys[i]][2]>0) == (a=='rise28') else 'h100k5'
        return ref.routes[a][i]
    # Outcomes are fabricated only after routing. The producers permute each block separately.
    tags = {}
    for i,k in enumerate(keys):
        active = [t for j,t in enumerate(GUARDS) if j>=5 and (i+j)%7 == 0]
        if i < 9:
            active.append(GUARDS[1])
        if i < 10:
            active.append(GUARDS[2])
        if i%n in (0,1):
            active.append(GUARDS[3])
        if i%n == 2:
            active.append(GUARDS[4])
        tags[k] = active if active and i<m-1 else ['small']
    expected_tags, sig = fresh.layout(cohort,tags,GUARDS,REVERB)
    columns, receipts, arrays, marks = {}, {}, {}, {}
    fields = ['arm','clip']
    layout = schema(cohort,cohort.signature,fields,'<f4')
    def error(arm,i,tag):
        if tag == GUARDS[2]:
            return 20 if arm == 'X' else 0 if arm == 'A0' else 1 if arm == plan['arms'][-1] else 2
        if tag == GUARDS[3] and arm == 'X':
            return int(i%n == 0)
        return 1 + codes[arm]*m + i
    for arm in plan['direct']:
        perm = rng.permutation(m).tolist()
        arrays[arm] = ([keys[i] for i in perm],np.array([[codes[arm],i] for i in perm],dtype='<f4'))
        marks[arm] = column_hash(arm,*arrays[arm],layout,cohort.index.canonical)
        columns[arm] = {keys[i]:{t:error(arm,i,t) for t in tags[keys[i]] if t in GUARDS}
                        for i in rng.permutation(m).tolist()}
        receipts[arm] = fresh.verify_rows(arm,columns[arm],expected_tags,schema_sha=sig)[1]
    manifest = digest([sig,receipts])
    seal = digest([layout,cohort.index.canonical,marks])
    def load(c=cohort,labels=tags,values=columns,r=receipts):
        return fresh.FreshErrors(c,labels,values,receipts=r,manifest=manifest)
    def dense(c=cohort,values=arrays):
        return c.dense(fields,'<f4',values,marks,seal)
    bank, block = load(), dense()
    selection = ['X','A0','M0','R1_matched_k0','R1_matched_k5','rise28','reverse28',plan['arms'][-1]]
    worst = 0.
    for a in plan['arms']:
        targets = [expected(a,i) for i in range(m)]
        assert targets == list(cohort.endpoints(a,cohort.signature))
        assert np.array_equal(block.resolve(a,seal),[[codes[t],i] for i,t in enumerate(targets)])
        for tag in GUARDS:
            ii = [i for i,k in enumerate(keys) if tag in tags[k]]
            wanted = [error(targets[i],i,tag) for i in ii]
            assert bank.values(a,tag) == wanted
            if a not in selection:
                continue
            report = bank.measure(a,tag)
            worst = max(worst,compare(report,[truth[keys[i]] for i in ii],
                        [error('X',i,tag) for i in ii],[error('A0',i,tag) for i in ii],wanted))
            if tag == GUARDS[2] and a == selection[-1]:
                assert report['guard'] == .05 and not report['violated']
            if tag == GUARDS[3]:
                assert report['loo_undefined'] == 1 and report['undefined'] > 0
    rejected = []
    def reject(label,fn):
        try:
            fn()
        except ValueError:
            rejected.append(label)
        else:
            raise AssertionError(label)
    changed = sources[1:] + sources[:1]
    reject('source_pin',lambda:fresh.canonical_order(ids,changed,incoming))
    other = assign(changed,roster_hash(ids,changed))
    reject('sparse_source',lambda:load(c=other))
    reject('dense_source',lambda:dense(c=other))
    reject('missing_x',lambda:load(values={a:v for a,v in columns.items() if a!='X'}))
    reject('reverb',lambda:load(labels={**tags,keys[-1]:['big']}))
    reject('wrong_field_order',lambda:cohort.dense(fields[::-1],'<f4',arrays,marks,seal))
    reject('arm_swap',lambda:dense(values={**arrays,'A0':arrays['M0']}))
    reject('sparse_swap',lambda:load(values={**columns,'M0':columns['A0']}))
    reject('missing_tag',lambda:load(values={**columns,'X':{**columns['X'],keys[0]:{}}}))
    columns['X'][keys[0]][GUARDS[2]] = 90
    reject('mutated',lambda:load())
    new = fresh.verify_rows('X',columns['X'],expected_tags,schema_sha=sig)[1]
    reject('rehashed',lambda:load(r={**receipts,'X':new}))
    assert bank.values('X',GUARDS[2]) == [20.]*10 and sorted(rejected)==spec['faults']
    return dict(panel=name,sources=n,clips=m,policies=len(cohort.arms),direct=len(codes),
                routes=len(cohort.choices),dense=m*2*len(cohort.arms),lookups=len(GUARDS)*len(cohort.arms),
                comparisons=len(GUARDS)*len(selection),rejected=sorted(rejected),worst=worst,
                passed=worst<=spec['tolerance'])


def run():
    start = time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/screen22') and OUT.is_dir()
    spec,lock = [json.loads(Path(k).read_bytes()) for k in ('screen.json','binding.json')]
    assert spec['id']=='screen22' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['clean_manifest']==sha('plans.json') and spec['seed']==42 and spec['draws']==10000
    plans = json.loads(Path('plans.json').read_bytes())
    assert {k:digest(v) for k,v in plans.items()}==spec['panels']
    rng = np.random.default_rng(42)
    cases = [fixture(plans[k],k,n,rng,spec) for k in ('r35','r36') for n in spec['sizes']]
    save('result.json',dict(stage=spec['stage'],protocol=lock['protocol'],seed=42,cases=cases,
         constructed_only=True,performance_scored=False,proposed=None,passed=all(c['passed'] for c in cases)))
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=spec['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
