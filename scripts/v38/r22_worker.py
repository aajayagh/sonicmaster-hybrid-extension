"""R22. Pair two already archived stereo errors within clips. Kaggle CPU only."""
from pathlib import Path
import hashlib
import json
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import draw_weights, interval

OUT = Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, obj):
    with (OUT / name).open('x') as f:
        json.dump(obj, f, indent=2, allow_nan=False)


def summarize(series, n, g, *, proportion=False):
    assert series.shape == (10001 + n + g,) and np.isfinite(series).all()
    if proportion:
        assert series.min() >= -1e-12 and series.max() <= 1 + 1e-12
    obj = interval(series, n, g, False)
    jack = series[10001:10001+n]
    obj.update(omit_min=float(jack.min()), omit_max=float(jack.max()), omissions=len(jack),
               constant=bool(np.ptp(series[1:10001]) == 0.0))
    assert obj['valid_draws'] == 10000
    return obj


def signs(width, covariance, margin):
    # Rows and columns are ordered decrease, indistinguishable, increase.
    def code(delta):
        return (delta >= -margin).astype(int) + (delta > margin).astype(int)
    cells = code(width) * 3 + code(covariance)
    event = (width < -margin) & (covariance > margin)
    assert np.array_equal(cells == 2, event)
    return np.bincount(cells, minlength=9).reshape(3, 3).tolist(), event


def compare(width, covariance, group, weights, n, g, margin):
    assert width.shape == covariance.shape == group.shape
    assert np.isfinite(width).all() and np.isfinite(covariance).all()
    counts = np.bincount(group)
    assert len(counts) == n and (counts > 0).all()
    den = weights @ counts
    assert den.min() > 0
    def pooled(values):
        totals = np.bincount(group, weights=values)
        return summarize((weights @ totals) / den, n, g)
    grid, event = signs(width, covariance, margin)
    hits = np.bincount(group, weights=event.astype(float))
    assert int(hits.sum()) == grid[0][2]
    ordinary = (weights @ hits) / den
    balanced = (weights @ (hits / counts)) / weights.sum(axis=1)
    # Independent direct check of both averaging conventions at full sample.
    assert abs(ordinary[0] - event.mean()) < 1e-12
    assert abs(balanced[0] - np.mean([event[group == i].mean() for i in range(n)])) < 1e-12
    return dict(counts=grid, recordings_with_event=int(np.count_nonzero(hits)),
                recordings_all_events=int(np.count_nonzero(hits == counts)),
                clip_fraction=summarize(ordinary, n, g, proportion=True),
                recording_fraction=summarize(balanced, n, g, proportion=True),
                width_change=pooled(width), covariance_change=pooled(covariance))


def analyze(table, spec):
    columns = table['columns']
    assert set(columns) == {k for pair in spec['pairs'] for k in pair}
    groups = np.asarray(table['groups'], dtype=int)
    tagged = np.asarray(table['stereo'], dtype=int)
    assert groups.shape == (560,) and np.array_equal(np.bincount(groups), np.full(80, 7))
    assert tagged.shape == (81,) and np.array_equal(np.unique(tagged), tagged)
    assert tagged[0] >= 0 and tagged[-1] < 560
    for arm, row in columns.items():
        has_guard = arm in spec['pairs'][0]
        assert set(row) == ({'absolute', 'covariance', 'tagged_guard'} if has_guard else {'absolute', 'covariance'})
        for field, vec in row.items():
            assert len(vec) == (81 if field == 'tagged_guard' else 560)
            assert np.isfinite(vec).all() and min(vec) >= 0
        assert max(row['covariance']) <= 1 + 1e-5
    out, errors, hashes = [], [], {}
    for scope, idx in [('stereo', tagged), ('all', np.arange(560))]:
        unique, group = np.unique(groups[idx], return_inverse=True)
        n = len(unique)
        assert [n, len(idx)] == spec['domains'][scope]
        weights, m, g = draw_weights(np.arange(n))
        assert m == n and weights.shape == (10001 + n + g, n)
        hashes[scope] = hashlib.sha256(weights.astype('<i8').tobytes()).hexdigest()
        def check_anchor(key, observed):
            ref = spec['anchors'][scope][key]
            for field in ('estimate', 'omit_min', 'omit_max'):
                errors.append(abs(ref[field] - observed[field]))
        for i, (a, b) in enumerate(spec['pairs']):
            def delta(field):
                values = np.asarray(columns[a][field]) - np.asarray(columns[b][field])
                return values if field == 'tagged_guard' else values[idx]
            cov = delta('covariance')
            width = delta('absolute')
            def record(kind, change, margin):
                row = compare(change, cov, group, weights, n, g, margin)
                out.append(dict(scope=scope, arms=[a, b], definition=kind, margin=margin,
                                sources=n, clips=len(idx), **row))
                return row
            direct = record('absolute', width, 0.0)
            check_anchor(a + '_minus_' + b + '_absolute', direct['width_change'])
            check_anchor(a + '_minus_' + b + '_covariance', direct['covariance_change'])
            if i == 0 and scope == 'stereo':
                record('absolute', width, spec['sensitivity_margin'])
                tagged_guard = record('tagged_guard', delta('tagged_guard'), 0.0)
                check_anchor('side_at_power', tagged_guard['width_change'])
    assert len(errors) == 39 and max(errors) <= spec['anchor_tolerance']
    assert len(out) == 8
    return out, max(errors), hashes


def run():
    start = time.monotonic()
    assert Path.cwd() == Path('/kaggle/temp/r22') and OUT.is_dir()
    lock = json.loads(Path('binding.json').read_bytes())
    spec = json.loads(Path('screen.json').read_bytes())
    assert spec['id'] == 'r22' and sha('screen.json') == lock['protocol']
    assert all(sha(k) == v for k, v in lock['files'].items())
    assert spec['payload'] == {k: v for k, v in lock['files'].items() if k != 'screen.json'}
    assert spec['clean_manifest'] == sha('plans.json')
    assert spec['stats']['draws'] == 10000 and spec['stats']['seed'] == 42
    z = np.array([-1., 0., 1.])
    grid, event = signs(np.repeat(z, 3), np.tile(z, 3), 0.0)
    assert grid == [[1, 1, 1]] * 3 and event.sum() == 1
    edge = np.array([-spec['sensitivity_margin'], 0., spec['sensitivity_margin']])
    assert signs(edge, -edge, spec['sensitivity_margin'])[0][1][1] == 3
    cases, drift, hashes = analyze(json.loads(Path('plans.json').read_bytes()), spec)
    def majority(row):
        return not row['constant'] and row['ci95'] is not None and row['ci95'][0] > 0.5
    supported = all(majority(cases[0][k]) for k in ('clip_fraction', 'recording_fraction'))
    result = dict(stage=spec['stage'], protocol=lock['protocol'], cases=cases,
                  anchors_checked=39, max_drift=drift, weights=hashes, decision=spec['decision'],
                  paired_majority_supported=supported, parent_hashes=spec['parent_hashes'],
                  seed=42, draws=10000, new_variants=0, passed=True)
    save('result.json', result)
    save('proof.json', dict(protocol=lock['protocol'], revision=lock['revision'], role=result['stage'],
         build=sha('binding.json'), meta=spec['clean_manifest'], gpu=False, numpy=np.__version__,
         scipy=scipy.__version__, weights=hashes['stereo'], payload=sha(OUT / 'result.json'),
         elapsed=time.monotonic() - start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
