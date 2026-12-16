"""Unscored column transport and routing on a wholly fabricated R31 roster."""
import json
from pathlib import Path
import time

import numpy as np
from threadpoolctl import threadpool_limits

from .screen17_worker import dummy, save, sha, OUT
from .fresh_panel import Assignments, feature_hash
from .fresh_panel31 import Assignments31, SPATIAL
from .panel_join import digest, roster_hash
from .sealed_outputs import VerifiedOutputs, column_hash, schema


def fixture(plan, n, width, spec, rng):
    size = n*7
    keys = [f'synthetic{i:05d}' for i in range(size)]
    src = [f'group{i//7:04d}' for i in range(size)]
    split = size//3
    rows = {k:[.75 if i<split else .25, (i%9)*.025, (-1.,-0.,0.,1.)[i%4],
               *rng.integers(-1,2,30).tolist()] for i,k in enumerate(keys)}
    params = dummy(plan['r29']['settings'])
    perm = rng.permutation(size)
    ids, sources = [[q[i] for i in perm] for q in (keys,src)]
    roster = roster_hash(ids, sources)
    pins = dict(roster_sha=roster, feature_sha=feature_hash(ids, sources, rows, roster),
                parameter_sha=digest(params))
    panel = Assignments31(plan, ids, sources, rows, params, plan_sha=spec['plan'], **pins)
    base = Assignments(plan['r29'], ids, sources, rows, params, plan_sha=SPATIAL, **pins)
    assert panel.signature != base.signature and panel.order == tuple(keys)
    assert panel.routes == base.routes and len(panel.routes)==141
    assert list(panel.direct)==plan['direct'] and len(panel.direct)==61 and len(panel.arms)==202
    names = [f'field{i}' for i in range(width)]
    dtype = '<f4'
    signature = panel.signature
    layout = schema(panel, signature, names, dtype)
    columns, expected = {}, {}
    labels = {arm:i for i,arm in enumerate(panel.direct)}
    # Integer codes are exactly representable in binary32 for all registered cases.
    assert len(labels)*size*width < 2**24
    def codes(index, positions):
        return ((index*size+positions[:,None])*width + np.arange(width)[None,:]).astype(dtype)
    for arm, i in labels.items():
        order = rng.permutation(size)
        column = ([keys[j] for j in order], codes(i,order))
        columns[arm] = column
        expected[arm] = column_hash(arm,*column,layout,roster)
    seal = digest([layout, roster, expected])
    def assemble(c=columns, h=expected, f=names, dt=dtype, s=signature, r=roster, m=seal):
        return VerifiedOutputs(panel,s,r,f,dt,c,h,m)
    bound = assemble()
    for arm in panel.arms:
        if arm in ('R1_matched_k0','R1_matched_k5'):
            dst = 'M0' if arm.endswith('k0') else 'k05'
            endpoints = [dst]*(size-split)+['A0']*split
        elif arm in ('rise28','reverse28'):
            endpoints = ['n100k5' if ((rows[k][2]>0)==(arm=='rise28')) else 'h100k5' for k in keys]
        elif arm in labels:
            endpoints = [arm]*size
        else:
            endpoints = base.endpoints(arm,base.signature)
        wanted = codes(np.array([labels[k] for k in endpoints])[:,None], np.arange(size))
        actual = bound.resolve(arm,seal)
        assert actual.shape==(size,width) and not actual.flags.writeable
        assert np.array_equal(wanted, actual)
    rejected = []
    def reject(label, call):
        try:
            call()
        except ValueError:
            rejected.append(label)
        else:
            raise AssertionError(label)
    first = 'joint31'
    keys0, data = columns[first]
    def tamper(ids=keys0, values=data, rehash=False):
        bad = {**columns,first:(ids,values)}
        changed = expected if not rehash else {**expected,first:column_hash(first,ids,values,layout,roster)}
        assemble(c=bad,h=changed)
    reject('old_signature', lambda:assemble(s=base.signature))
    reject('old_roster', lambda:assemble(r=roster_hash(keys,src)))
    reject('reversed_fields', lambda:assemble(f=names[::-1]))
    reject('wrong_dtype', lambda:assemble(dt='<f8'))
    reject('old_manifest', lambda:assemble(m=base.signature))
    reject('absent_direct', lambda:assemble(c={k:v for k,v in columns.items() if k!='shape23'}))
    reject('stale_arm', lambda:tamper(*columns['project29']))
    reject('same_keys_wrong_arm', lambda:tamper(values=codes(labels['project29'],
                                                        np.array([int(k[-5:]) for k in keys0]))))
    reject('moved_payload', lambda:tamper(values=data[::-1]))
    reject('duplicate_key', lambda:tamper(ids=[keys0[1],*keys0[1:]]))
    reject('changed_precision', lambda:tamper(values=data.astype('<f8')))
    reject('rehash', lambda:tamper(values=data[::-1], rehash=True))
    reject('wrong_lookup', lambda:bound.resolve(first,base.signature))
    reject('unknown', lambda:bound.resolve('other',seal))
    before = bound.resolve(first,seal)
    data[0,0] = -1.
    assert np.array_equal(before,bound.resolve(first,seal))
    reject('modified_after_export',lambda:assemble())
    assert sorted(rejected)==spec['invalid_cases']
    return dict(sources=n, clips=size, fields=width, direct=len(panel.direct), policies=len(panel.arms),
                routes=len(panel.routes), checked=size*width*len(panel.arms), low=size-split,
                rejected=sorted(rejected), passed=True)


def run():
    start = time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/screen19') and OUT.is_dir()
    spec,lock = [json.loads(Path(k).read_bytes()) for k in ('screen.json','binding.json')]
    assert spec['id']=='screen19' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['clean_manifest']==sha('plans.json') and spec['seed']==42
    plan = json.loads(Path('plans.json').read_bytes())
    assert digest(plan)==spec['plan']
    rng = np.random.default_rng(spec['seed'])
    cases = [fixture(plan,n,w,spec,rng) for n,w in spec['fixtures']]
    save('result.json',dict(stage=spec['stage'],protocol=lock['protocol'],seed=42,cases=cases,
         constructed_only=True,performance_scored=False,proposed=None,passed=all(c['passed'] for c in cases)))
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=spec['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
