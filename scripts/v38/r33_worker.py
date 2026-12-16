"""Retrospective R23 decomposition. Run only on the registered private Kaggle CPU."""
from collections import Counter
import hashlib
from itertools import combinations
from pathlib import Path
import time

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v37.frozen_stats import draw_weights, interval
from .r25_worker import B, PAIR, hull_point
from .r27_worker import read_scores
from .worker import ROOT, OUTPUT, load, save, sha

N = 80
ROWS = 1 + B + N
TOL = 1e-9
FIXED = ('e100k5', 'sum23')


def restore(cfg):
    scores, _ = read_scores(cfg)
    assert len(scores) == 180
    del scores['X']
    extra = load('extra.json')
    assert extra['parents'] == cfg['parent'] and extra['order'] == cfg['order']
    assert sorted(extra['new']) == cfg['extra_outputs'] and len(extra['new']) == 10
    assert not set(extra['new']).intersection(scores)
    manifest, = ROOT.rglob('r25-index.json')
    assert load(manifest)['provenance']['source_order'] == cfg['order']
    w, n, g = draw_weights(np.repeat(np.arange(N), 7))
    assert (n, g, w.shape) == (N, 20, (10101, 560))
    assert hashlib.sha256(w.astype('<i4').tobytes()).hexdigest() == cfg['weights']
    for arm, row in extra['new'].items():
        a = np.asarray([row[k] for k in PAIR], dtype=float)
        assert set(row) == set(PAIR) and a.shape == (2, 560) and np.isfinite(a).all()
        scores[arm] = np.stack([w @ v / w.sum(axis=1) for v in a], axis=1)
    assert set(scores) == set(extra['means']) == set(cfg['control_names']) | {'shape23'}
    assert len(scores) == 189 and 'X' not in scores
    errors = {k: float(max(abs(a[0, j] - extra['means'][arm][k]) for arm, a in scores.items()))
              for j, k in enumerate(PAIR)}
    assert all(v <= cfg['tolerances'][k] for k, v in errors.items())
    return {k: a[:ROWS] for k, a in scores.items()}, errors, extra['reference']


def pair(x, left, right):
    p, a = left.T
    q, b = right.T
    ok = (x >= np.minimum(p, q)) & (x <= np.maximum(p, q))
    prob = np.divide(x-p, q-p, out=(b > a).astype(float), where=q != p)
    assert np.all((prob[ok] >= 0) & (prob[ok] <= 1))
    return np.where(ok, (1-prob)*a + prob*b, np.nan), np.where(ok, prob, np.nan)


def maximize(scores, names, x):
    """Use the R23 comparison order and strict improvement to break exact ties."""
    combos = list(combinations(names, 2))
    best = np.full(len(x), -np.inf)
    winner = np.full(len(x), -1, dtype=int)
    prob = np.full(len(x), np.nan)
    for i, (a, b) in enumerate(combos):
        height, weight = pair(x, scores[a], scores[b])
        improve = height > best
        best[improve], winner[improve], prob[improve] = height[improve], i, weight[improve]
    best[winner < 0] = np.nan
    return best, winner, prob, combos


def validate_hulls(scores, controls, x, best):
    """Independently build the monotone upper chain in every draw and omission."""
    assert np.isfinite(best).all()
    err = 0.
    for i in range(len(x)):
        table = {k: {'pq': scores[k][i:i+1, 0], 'ssim': scores[k][i:i+1, 1]} for k in controls}
        h = hull_point(table, controls, x[i])
        assert h is not None and np.isfinite(h)
        err = max(err, abs(h - best[i]))
    assert err <= TOL
    return float(err)


def constructed():
    x = np.array([1., 1., 2., -1., 1.])
    s = {k: np.array(v, float) for k, v in {
        'a': [[0, 0], [1, 0], [0, 0], [0, 0], [2, 0]],
        'b': [[2, 2], [1, 2], [2, 2], [2, 2], [0, 2]],
        'c': [[1, 3], [2, 1], [1, 1], [1, 1], [1, 1]]}.items()}
    y, p = pair(x, s['a'], s['b'])
    assert np.allclose(y, [1, 2, 2, np.nan, 1], equal_nan=True)
    assert np.allclose(p, [.5, 1, 1, np.nan, .5], equal_nan=True)
    h, j, _, names = maximize(s, list(s), x)
    assert names == [('a','b'), ('a','c'), ('b','c')]
    assert np.allclose(h, [3, 2, 2, np.nan, 1], equal_nan=True)
    assert j.tolist() == [1, 0, 0, -1, 0]
    return len(x)


def number(v):
    return float(v) if np.isfinite(v) else None


def stats(v, bca=False):
    assert v.shape == (ROWS,) and not np.isinf(v).any()
    boot = v[1:B+1]
    valid = boot[np.isfinite(boot)]
    omit = v[B+1:]
    rec = dict(point=number(v[0]), support=len(valid), nonpositive=int((valid <= 0).sum()),
               percentile95=np.quantile(valid, [.025, .975]).tolist() if len(valid) else None,
               omit=[number(x) for x in omit])
    if bca:
        assert np.isfinite(v).all()
        rec['bca95'] = interval(v, N, 20, False)['ci95']
    return rec


def attribution(direct, fixed, edge, full, winner, names):
    """Disjoint accounting, including failed brackets. Never impute a missing gap."""
    assert np.isfinite([direct, fixed, full]).all() and np.isfinite(edge[0])
    feasible = np.isfinite(edge)
    assert (full[feasible] <= edge[feasible]+TOL).all()
    terms = (fixed-direct, edge-fixed, full-edge)
    check = direct + terms[0] + terms[1] + terms[2]
    two = direct + terms[0] + (full-fixed)
    residual = max(float(np.nanmax(abs(check-full))), float(np.max(abs(two-full))))
    assert residual <= TOL
    groups = {'fixed_nonpositive': fixed <= 0,
              'unsupported': (fixed > 0) & ~feasible,
              'retuned': (fixed > 0) & feasible & (edge <= 0),
              'reoptimized': (fixed > 0) & feasible & (edge > 0)}
    assert np.all(sum(v.astype(int) for v in groups.values()) == 1)
    stat = slice(1, B+1)
    neg = full <= 0
    counts = {k: int((v & neg)[stat].sum()) for k, v in groups.items()}
    losses = int(neg[stat].sum())
    assert sum(counts.values()) == losses and losses > 0
    old = names.index(FIXED)
    assert winner[0] == old and (winner >= 0).all()
    assert np.all(feasible[winner == old])
    assert np.max(np.abs((edge-full)[winner == old])) <= TOL
    assert np.all(winner[groups['reoptimized'] & neg] != old)
    per_pair = Counter(winner[stat].tolist())
    hist = [dict(left=names[i][0], right=names[i][1], draws=count,
                 nonpositive=int(((winner == i) & neg)[stat].sum())) for i, count in sorted(per_pair.items())]
    def sign(a):
        return 'missing' if not np.isfinite(a) else ('positive' if a > 0 else 'nonpositive')
    cells = Counter('/'.join(map(sign, row)) for row in zip(direct[stat], fixed[stat], edge[stat], full[stat]))
    flips = losses-counts['fixed_nonpositive']
    return dict(losses=losses, reversals=flips, majority=2*flips > losses, reasons=counts,
                support_lost=int((~feasible[stat]).sum()), switched=B-per_pair[old],
                strict_gain=int(((edge-full)[stat] > TOL).sum()), optimizer=hist, signs=dict(sorted(cells.items())),
                max_residual=residual, omission_pairs=[list(names[i]) for i in winner[B+1:]],
                increments={k: stats(v) for k, v in zip(('F-D','E-F','M-E','M-F'), (*terms,full-fixed))})


def run():
    start = time.monotonic()
    assert Path.cwd() == Path('/kaggle/temp/r33') and OUTPUT.is_dir()
    cfg, lock = load('screen.json'), load('binding.json')
    assert cfg['id'] == 'r33' and sha('screen.json') == lock['protocol']
    assert lock['files'] == {**cfg['payload'], 'screen.json': lock['protocol'], 'extra.json': cfg['attachment']['sha']}
    assert all(sha(k) == v for k, v in lock['files'].items())
    assert sha('extra.json') == cfg['attachment']['sha']
    count = constructed()
    scores, errors, ref = restore(cfg)
    names = cfg['control_names']
    assert len(names) == len(set(names)) == 188 and {'A0','M0'} <= set(names)
    x, y = scores['shape23'].T
    h, winner, prob, combos = maximize(scores, names, x)
    errors['hull'] = validate_hulls(scores, names, x, h)
    a, b = (scores[k] for k in FIXED)
    p = cfg['fixed']['prob_right']
    assert combos[winner[0]] == FIXED and abs(prob[0]-p) <= TOL
    assert cfg['fixed'] == dict(left=FIXED[0], right=FIXED[1], prob_right=p)
    anchor = (1-p)*a+p*b
    same, q = pair(x, a, b)
    direct, fixed, edge, full = y-b[:,1], y-anchor[:,1], y-same, y-h
    cases = {k: stats(v, bca=k != 'E') for k, v in zip('DFEM', (direct,fixed,edge,full))}
    errors['direct'] = float(np.max(np.abs(np.array([direct[0], *cases['D']['bca95']])-ref['direct'])))
    errors['matched'] = float(np.max(np.abs(np.array([full[0], *cases['M']['percentile95'], *full[B+1:]])-ref['matched'])))
    assert max(errors['direct'], errors['matched'], abs(full[0]-fixed[0]), abs(full[0]-edge[0]),
               abs(x[0]-anchor[0])) <= TOL
    result = dict(stage=cfg['stage'], protocol=lock['protocol'], decision=cfg['decision'],
                  parent=cfg['parent'], weights=cfg['weights'], seed=42, draws=B, sources=N, clips=560,
                  passed=True, new_variants=0, constructed=count, errors=errors, cases=cases,
                  decomposition=attribution(direct, fixed, edge, full, winner, combos),
                  diagnostic={'D_pq': stats(x-b[:,0]), 'F_pq': stats(x-anchor[:,0]),
                              'E_right': stats(q), 'M_right': stats(prob)})
    assert 0 < time.monotonic()-start < 3600*cfg['compute']['cpu_hours_max']
    save('result.json', result)
    save('proof.json', dict(protocol=lock['protocol'], revision=lock['revision'], role=result['stage'],
         build=sha('binding.json'), meta=cfg['clean_manifest'], extra=sha('extra.json'), gpu=False,
         weights=cfg['weights'], numpy=np.__version__, payload=sha(OUTPUT/'result.json'),
         elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
