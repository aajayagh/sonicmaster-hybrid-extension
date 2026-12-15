"""Check ranks at the empirical BCa tie boundary using exact integer cross products."""
import time
from pathlib import Path
import hashlib
import json
import math
import numpy as np
from scipy import stats
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import draw_weights, interval

OUT = Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, data):
    with (OUT / name).open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)


def ranks(num, den):
    assert num.dtype == den.dtype == np.int64
    assert (num >= 0).all() and (num <= den).all() and (den > 0).all()
    assert den.max() <= 420 * 80
    # Each product fits in signed int64, even for the common denominator 420.
    delta = num[1:10001] * den[0] - num[0] * den[1:10001]
    return int((delta < 0).sum()), int((delta == 0).sum())


def check(num, den, early, original, n, g, tol):
    less, tied = ranks(num, den)
    exact = num / den
    bootstrap = early[1:10001]
    old_less = int((bootstrap < early[0]).sum())
    old_equal = int((bootstrap == early[0]).sum())
    error = float(np.max(np.abs(exact - early)))
    assert error <= tol
    # A rational double conversion occurs only after division of the final
    # integers. Check all comparisons, not just the number of equalities.
    cmp = num[1:10001] * den[0] - num[0] * den[1:10001]
    assert np.array_equal(np.sign(exact[1:10001] - exact[0]), np.sign(cmp))
    b = exact[1:10001]
    j = exact[10001:10001+n]
    residual = j.mean() - j
    scale = 6 * (residual @ residual)**1.5
    accel = float(np.sum(residual**3) / scale) if scale > 1e-24 else 0.
    bias = stats.norm.ppf(np.clip((less + 0.5*tied) / 10000, 0.5/10000, 1-0.5/10000))
    z = bias + stats.norm.ppf([.025, .975])
    assert (1 - accel*z > 0).all()
    levels = stats.norm.cdf(bias + z / (1 - accel*z))
    ci = np.quantile(b, levels)
    late = interval(exact, n, g, False)
    assert late['valid_draws'] == 10000 and np.allclose(ci, late['ci95'], rtol=0, atol=tol)
    assert abs(original['estimate'] - late['estimate']) <= tol
    assert abs(j.min() - original['omit_min']) <= tol and abs(j.max() - original['omit_max']) <= tol
    before = interval(early, n, g, False)
    replay = bool(np.allclose(before['ci95'], original['ci95'], rtol=0, atol=tol))
    return dict(less=less, ties=tied, early_less=old_less, early_ties=old_equal,
                point=late['estimate'], ci95=ci.tolist(), published=original['ci95'],
                early_ci95=before['ci95'], replay=replay, max_drift=error,
                span_change=float(np.max(np.abs(ci - original['ci95']))),
                valid_draws=len(b), omissions=len(j), constant=bool(np.ptp(b) == 0))


def case(plan, item, tol):
    src = plan['inputs']
    ids = src['stereo'] if item['scope'] == 'stereo' else list(range(len(src['groups'])))
    groups, index = np.unique([src['groups'][i] for i in ids], return_inverse=True)
    w, n, g = draw_weights(np.arange(len(groups)))
    assert hashlib.sha256(w.astype('<i8').tobytes()).hexdigest() == plan['weights'][item['scope']]
    a, b = [src['columns'][key] for key in item['arms']]
    field, eps = item['definition'], item['margin']
    per = np.zeros(n, dtype=np.int64)
    counts = np.zeros(n, dtype=np.int64)
    grid = [[0]*3 for _ in range(3)]
    def sign(x):
        return 0 if x < -eps else (2 if x > eps else 1)
    for j, i in enumerate(ids):
        k = j if field == 'tagged_guard' else i
        row = sign(a[field][k] - b[field][k])
        col = sign(a['covariance'][i] - b['covariance'][i])
        grid[row][col] += 1
        per[index[j]] += int((row, col) == (0, 2))
        counts[index[j]] += 1
    assert grid == item['counts'] and 1 <= counts.min() and counts.max() <= 7
    factor = math.lcm(*map(int, counts))
    total = w.sum(axis=1)
    raw_hits, raw_count = w @ per, w @ counts
    fair_hits = w @ (per * (factor // counts))
    fair_count = total * factor
    early = (w @ (per.astype(float) / counts)) / total
    clip = check(raw_hits, raw_count, raw_hits.astype(float) / raw_count, item['clip_fraction'], n, g, tol)
    fair = check(fair_hits, fair_count, early, item['recording_fraction'], n, g, tol)
    if item['scope'] == 'all':
        assert (counts == 7).all()
        assert np.array_equal(raw_hits * fair_count, fair_hits * raw_count)
        assert clip['ci95'] == fair['ci95']
    return dict(scope=item['scope'], arms=item['arms'], field=field, margin=eps,
                clips=len(ids), sources=n, multiple=factor, clip=clip, recording=fair)


def run():
    start = time.monotonic()
    assert Path.cwd() == Path('/kaggle/temp/screen11') and OUT.is_dir()
    lock = json.loads(Path('binding.json').read_bytes())
    spec = json.loads(Path('screen.json').read_bytes())
    assert sha('screen.json') == lock['protocol'] and spec['id'] == 'screen11'
    assert all(sha(k) == v for k, v in lock['files'].items())
    assert spec['payload'] == {k: v for k, v in lock['files'].items() if k != 'screen.json'}
    assert sha('plans.json') == spec['clean_manifest'] and spec['seed'] == 42 and spec['draws'] == 10000
    plan = json.loads(Path('plans.json').read_bytes())
    rows = [case(plan, item, spec['tolerance']) for item in plan['cases']]
    assert len(rows) == 8
    def both(row):
        return all(not row[k]['constant'] and row[k]['ci95'][0] > .5 for k in ('clip', 'recording'))
    result = dict(stage=spec['stage'], protocol=lock['protocol'], parent=spec['parent'],
                  cases=rows, primary=both(rows[0]), margin_sensitivity=both(rows[1]),
                  all_early_reproduced=all(r[k]['replay'] for r in rows for k in ('clip', 'recording')),
                  performance_scored=False, proposed=None, passed=True)
    save('result.json', result)
    save('proof.json', dict(protocol=lock['protocol'], revision=lock['revision'], role=result['stage'],
         build=sha('binding.json'), meta=spec['clean_manifest'], gpu=False, numpy=np.__version__,
         payload=sha(OUT / 'result.json'), elapsed=time.monotonic() - start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
