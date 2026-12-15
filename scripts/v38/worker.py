"""Kaggle-only functions. The route sees no clean signal, label, PQ or source identity."""
from pathlib import Path
import hashlib
import json
import time

import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import PooledFAD, draw_weights

OUTPUT = Path('/kaggle/working')
ROOT = Path('/kaggle/input')
M0 = 'c4_v3_learned_gamma1'


def load(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, data):
    with (OUTPUT/name).open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)


def inputs():
    spec, build = load('protocol.json'), load('build.json')
    assert spec['run_id'] == 'r06' and sha('protocol.json') == build['protocol']
    assert all(sha(k) == v for k, v in build['files'].items())
    ids, utility = load('routing.json')
    assert len(ids) == len(set(ids)) == len(utility) == 560
    sources = [i.rsplit('_', 1)[0] for i in ids]
    assert set(ids) == {f'{src}_deg{j}' for src in set(sources) for j in range(1, 8)}
    assert len(set(sources)) == 80
    routes = policy(np.array(utility), spec)
    w, n, g = draw_weights(sources)
    assert n == 80 and g == 20 and w.shape == (10101, 560)
    assert np.all(w[1:10001].sum(axis=1) == 560)
    assert set(build['arms']) == set(spec['alternatives'] + spec['control_names'])
    return spec, build, ids, sources, routes, w, n, g


def policy(u, spec):
    assert np.all((u >= 0) & (u <= 1))
    return {f't{t}k{k}': (u < t/100, arm) for t in (35, 50, 65)
            for k, arm in [(0, 'M0'), (5, 'k05'), (10, 'k1')]}


def mounted(build):
    idx, = ROOT.rglob('r06-index.json')
    assert sha(idx) == build['manifest']
    data = load(idx)
    assert data['protocol'] == build['protocol']
    files = {k: idx.parent/k for k in data['files']}
    assert all(sha(f) == data['files'][key] for key, f in files.items())
    return files


def fad():
    begin = time.monotonic()
    spec, build, ids, _, routes, w, n, g = inputs()
    files = mounted(build)
    mapping = {'a0.bin': {'clean': 'clean', 'A0': 'A0'}, 'p0.bin': {'M0': M0},
               'p2.bin': {'k05': 'k05', 'k1': 'k1'}}
    for i, name in enumerate(('r0.25', 'r0.5', 'r0.75', 'r1')):
        mapping[f'm{i}.bin'] = {name: name}
    assert set(files) == set(mapping)
    emb = {}
    for key, keys in mapping.items():
        with np.load(files[key], allow_pickle=False) as ar:
            assert list(ar['ids']) == ids
            for arm, field in keys.items():
                emb[arm] = ar[field]
                assert emb[arm].shape == (560, 512) and np.isfinite(emb[arm]).all()
    for arm, (keep, ref) in routes.items():
        emb[arm] = np.where(keep[:, None], emb[ref], emb['A0'])
    part = build['part']
    indices = ([0] if part['first'] else []) + list(range(1+part['start'], 1+part['stop']))
    if part['last']:
        indices += list(range(10001, 10001+n+g))
    print('Validated measurements and source resamples', len(indices), flush=True)
    columns = {}
    for name in build['arms']:
        scorer = PooledFAD(emb['clean'], emb[name])
        columns[name] = np.asarray([scorer(w[i]) for i in indices])
        assert np.all(np.isfinite(columns[name]))
        print('FAD columns', len(columns), flush=True)
    with (OUTPUT/'draws.bin').open('xb') as f:
        np.savez_compressed(f, indices=np.asarray(indices), **columns)
    save('proof.json', dict(index=part['index'], protocol=build['protocol'], manifest=build['manifest'],
         count=len(indices), draws_sha256=sha(OUTPUT/'draws.bin'), build=sha('build.json'),
         weights=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest(), numpy=np.__version__,
         elapsed=time.monotonic()-begin))


if __name__ == '__main__':
    with threadpool_limits(1):
        fad()
