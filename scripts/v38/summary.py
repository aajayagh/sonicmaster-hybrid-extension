"""Kaggle-only r06 reducer. Decisions are bound before any evaluation label is loaded."""
from itertools import combinations
from pathlib import Path
import hashlib
import time

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS, REVERB
from scripts.v37.paired import draw_weights, guard, interval
from .worker import M0, OUTPUT, ROOT, inputs, load, mounted, save, sha

B = 10000
FIELDS = ('pq', 'ssim', 'kl1000')
MAIN = ['M0', 'r0.25', 'r0.5', 'r0.75', 'r1']


def find(pattern):
    p, = ROOT.rglob(pattern)
    return p


def score_inputs(ids, spec, evidence):
    values = {}

    def pair(p, s, expected, names):
        assert sha(p) == expected['pq.json'] and sha(s) == expected['spectral.json']
        pq, spectral = load(p), load(s)
        assert pq['ids'] == ids == sorted(spectral)
        for name, key in names.items():
            assert name not in values
            row = {'pq': np.asarray(pq['scores'][key], float)}
            for field in FIELDS[1:]:
                row[field] = np.array([spectral[i][key][field] for i in ids], float)
            assert all(v.shape == (560,) and np.isfinite(v).all() for v in row.values())
            row['err'] = [spectral[i][key]['guard_errors'] for i in ids]
            values[name] = row

    ref = find('c3b/summary.json').parent
    p = spec['data']['inputs']
    pair(ref/'pq.json', ref/'spectral.json',
         {x: p['c3b/'+x] for x in ['pq.json', 'spectral.json']}, {'X': 'input', 'A0': 'A0'})
    for i, names in [('0', {'M0': M0}), ('2', {'k05': 'k05', 'k1': 'k1'}), ('3', {'M2': 'M2'})]:
        r = find('panel'+i+'/receipt.json')
        assert sha(r) == evidence['panel'][i]
        pair(r.parent/'pq.json', r.parent/'spectral.json', load(r)['scores'], names)
    m1 = find('m1_score_files.json')
    assert sha(m1) == evidence['m1']
    for j, name in enumerate(MAIN[1:]):
        folder = m1.parent
        rec = folder/f'arm{j}_receipt_json.bin'
        assert sha(rec) == evidence['scores'][j] and load(rec)['arms'] == [name]
        pair(folder/f'arm{j}_pq_json.bin', folder/f'arm{j}_spectral_json.bin', load(rec)['scores'], {name: name})
    return values


def pooled_fad(build, evidence, weights):
    files = mounted(build)
    assert set(files) == {f'part{i}.bin' for i in range(8)}
    assert evidence['weights'] == hashlib.sha256(weights.astype('<i4').tobytes()).hexdigest()
    assert evidence['numpy'] == np.__version__
    length = len(weights)
    slots = {k: np.full(length, np.nan) for k in build['arms']}
    seen = np.zeros(length, dtype=int)
    for i in range(8):
        p = files[f'part{i}.bin']
        assert sha(p) == evidence['parts'][i]
        with np.load(p, allow_pickle=False) as data:
            assert set(data.files) == set(slots) | {'indices'}
            idx = data['indices']
            expected = ([0] if i == 0 else []) + list(range(i*1250+1, (i+1)*1250+1))
            if i == 7:
                expected += list(range(B+1, length))
            assert idx.tolist() == expected
            seen[idx] += 1
            for name in slots:
                assert np.isfinite(data[name]).all() and data[name].shape == idx.shape
                slots[name][idx] = data[name]
    assert (seen == 1).all()
    return slots


def match(target, controls, scores, source_order, tests):
    """Max attainable mean SSIM at target PQ over all signal-independent two-control lotteries."""
    x, y = scores[target]['pq'], scores[target]['ssim']
    best = np.full(len(x), -np.inf)
    support = None
    for left, right in combinations(controls, 2):
        a, b = scores[left], scores[right]
        lo, hi = a['pq'], b['pq']
        valid = (x >= np.minimum(lo, hi)) & (x <= np.maximum(lo, hi))
        prob = np.divide(x-lo, hi-lo, out=(b['ssim'] > a['ssim']).astype(float), where=hi != lo)
        score = (1.-prob)*a['ssim']+prob*b['ssim']
        improve = valid & (score > best)
        if improve[0]:
            support = {'left': left, 'right': right, 'prob_right': float(prob[0])}
        best[improve] = score[improve]
    ok = np.isfinite(best)
    gap = y-best
    point = float(gap[0]) if ok[0] else None
    keep = ok[1:B+1]
    vals = gap[1:B+1][keep]
    bound = float(np.quantile(np.where(keep, gap[1:B+1], -2.), .025/tests))
    limits = np.quantile(vals, [.025, .975]).tolist() if len(vals) else None
    leave = {str(k): float(gap[i]) if ok[i] else None for i, k in enumerate(source_order, B+1)}
    return dict(estimate=point, mixture=support, pq=float(x[0]), conditional_ci95=limits,
                valid_draws=len(vals), undefined=B-len(vals), conservative_lower=bound,
                supported=point is not None and len(vals) >= 9500, leave_source_out=leave)


def checks():
    def make(x, y):
        return {'pq': np.full(B+2, x, float), 'ssim': np.full(B+2, y, float)}
    d = {'a': make(1, .2), 'b': make(3, .6), 'c': make(2, .3), 't': make(2, .5)}
    v = match('t', ['a', 'b', 'c'], d, ['s'], 6)
    assert abs(v['estimate']-.1) < 1e-12 and v['mixture']['prob_right'] == .5
    d['c'] = make(2, .7)
    assert match('t', ['a','c','b'], d, ['s'], 6)['estimate'] < 0
    d['t']['pq'][0] = .5
    assert match('t', ['a','c','b'], d, ['s'], 6)['estimate'] is None
    d['t'] = make(2, .9)
    d['t']['pq'][1:101] = 9.
    v = match('t', ['a', 'b'], d, ['s'], 6)
    assert v['undefined'] == 100 and v['supported'] and v['conservative_lower'] == -2.
    v = match('t', ['c','t'], d, ['s'], 6)
    assert abs(v['estimate']) < 1e-12


def treatment(values, routes):
    for name, (mask, arm) in routes.items():
        y, a = values[arm], values['A0']
        selected = {k: np.where(mask, y[k], a[k]) for k in FIELDS}
        selected['err'] = [y['err'][i] if keep else a['err'][i] for i, keep in enumerate(mask)]
        values[name] = selected


def flags(name, scores, attrs, i=0, omitted=None):
    a = scores[name]
    base = scores['A0']
    failures = []
    for tag, r in attrs.items():
        if not r['eligible']:
            continue
        value = r['guard'] if omitted is None else r['leave_source_out'].get(omitted, r['guard'])
        if value is None or value > .05:
            failures.append(tag)
    pq = bool(a['pq'][i] >= base['pq'][i]-.05)
    ssim = bool(a['ssim'][i] >= base['ssim'][i]+.12)
    kl = bool(a['kl1000'][i] <= 1.05*base['kl1000'][i])
    return dict(pq=pq, ssim=ssim, kl=kl, violations=failures, passed=pq and ssim and kl and not failures)


def importance(systems, coverage):
    table = {}
    for metric in (*FIELDS, 'fad_clap', 'coverage'):
        levels = [[f't{t}k{k}' for k in (0, 5, 10)] for t in (35, 50, 65)]
        grid = np.array([[coverage[a] if metric == 'coverage' else systems[a][metric] for a in row]
                         for row in levels])
        tau, kappa = grid.mean(1), grid.mean(0)
        inter = grid-tau[:,None]-kappa[None,:]+grid.mean()
        table[metric] = dict(tau=tau.tolist(), kappa=kappa.tolist(), interaction=inter.tolist(), cells=grid.tolist())
    return table


def main():
    begin = time.monotonic()
    checks()
    spec, build, ids, sources, routes, w, n, g = inputs()
    assert build['part'] is None
    evidence = load('receipts.json')
    assert evidence['archives'] == spec['data']['inputs']
    fad = pooled_fad(build, evidence, w)
    values = score_inputs(ids, spec, evidence)
    treatment(values, routes)
    # Only now expose evaluation labels, with all output choices fixed.
    tags = load('tags_for_scoring_only.json')
    assert sorted(tags) == ids and n == 80 and B == 10000
    order = np.unique(sources).tolist()
    scores, metrics, guards, gates, leave, contrasts = {}, {}, {}, {}, {}, {}
    rev = [i for i,sid in enumerate(ids) if set(tags[sid]) & REVERB]
    assert len(rev) == 214
    wr, nr, gr = draw_weights([sources[i] for i in rev])
    reverb = {}
    for name in build['arms']:
        x = values[name]
        scores[name] = {k: w@x[k]/w.sum(1) for k in FIELDS}
        scores[name]['fad_clap'] = fad[name]
        metrics[name] = {k: float(a[0]) for k,a in scores[name].items()}
        attrs = {}
        for tag in GUARDS:
            idx = [i for i,sid in enumerate(ids) if tag in tags[sid]]
            v = [[values[a]['err'][i][tag] for i in idx] for a in ('X','A0',name)]
            attrs[tag] = guard([sources[i] for i in idx], *v)
        guards[name] = attrs
        gates[name] = flags(name, scores, attrs)
        leave[name] = {s: flags(name, scores, attrs, j, s) for j,s in enumerate(order, B+1)}
        reverb[name] = {k: interval(wr@(x[k][rev]-values['A0'][k][rev])/wr.sum(1), nr, gr, False)
                        for k in ('pq','ssim')}
    anchors, drift = load('anchors.json'), {}
    for key, baseline in anchors['systems'].items():
        arm = {M0: 'M0', 'M2':'t50k0'}.get(key, key)
        delta = {f: abs(metrics[arm][f]-v) for f, v in baseline.items()}
        if key in anchors['guards']:
            delta['guard'] = max(abs(guards[arm][tag]['guard']-value)
                                 for tag,value in anchors['guards'][key].items())
        drift[arm] = delta
    drift_ok = all(v <= spec['technical']['point_tolerance'][k] for row in drift.values() for k,v in row.items())
    assert all(values['M2']['err'][i].keys() == values['t50k0']['err'][i].keys() for i in range(560))
    for arm in build['arms']:
        for base in ('A0','M0','t50k0'):
            if arm == base:
                continue
            contrasts[arm+'_minus_'+base] = {f: interval(v-scores[base][f],n,g,f=='fad_clap')
                                               for f,v in scores[arm].items()}
    alternatives = spec['alternatives']
    matched = {k: {label:match(k, group, scores, order, len(alternatives))
                   for label,group in [('simple',spec['control_names']),('m1',MAIN)]} for k in alternatives}
    passed = [k for k in alternatives if gates[k]['passed'] and matched[k]['simple']['supported'] and
              matched[k]['simple']['conservative_lower'] > 0]
    passed.sort(key=lambda k: (-matched[k]['simple']['conservative_lower'], -metrics[k]['ssim'],
                                int(k.split('k')[-1]), int(k[1:3])))
    coverage = {name: float(mask.mean()) for name, (mask, _) in routes.items()}
    out = dict(protocol=build['protocol'], version='r06', sources=n, clips=len(ids), draws=B, seed=42,
               systems=metrics, gates=gates, guards=guards, leave_source_out=leave, coverage=coverage,
               paired_contrasts=contrasts, matched=matched, importance=importance(metrics,coverage),
               reverb=dict(clips=len(rev), sources=nr, paired_vs_A0=reverb),
               technical=dict(passed=drift_ok, drifts=drift, checks=5, resamples_sha256=evidence['weights']),
               decision=dict(eligible=passed if drift_ok else [], proposed=passed[0] if drift_ok and passed else None,
                             status='review_required' if drift_ok else 'technical_hold'))
    save('result.json', out)
    save('proof.json', dict(protocol=build['protocol'], manifest=build['manifest'], build=sha('build.json'),
         result_sha256=sha(OUTPUT/'result.json'), elapsed=time.monotonic()-begin, numpy=np.__version__))


if __name__ == '__main__':
    with threadpool_limits(1):
        main()
