"""Kaggle reducer for the registered utility-discounted structural policies."""
import time
from itertools import combinations

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS, REVERB
from scripts.v37.paired import draw_weights, guard, interval
from .worker import OUTPUT, load, save, sha
from .worker07 import inputs, check_pack, matrix_hash, positions
from .summary import FIELDS, MAIN, checks, flags, match, score_inputs, treatment


def rebuild(build, evidence, weights):
    assert matrix_hash(weights) == evidence['weights']
    assert np.__version__ == evidence['numpy']
    old = set(build['old'])
    new = set(build['arms'])-old
    series = {}
    for index, digest, targets, wanted in [
        ('r06-index.json', build['old_fad'], old, evidence['parts']),
        ('r07-index.json', build['reduction'], new, build['parts'])
    ]:
        paths = check_pack(index, digest)
        assert set(paths) == {f'part{i}.bin' for i in range(8)}
        seen = np.zeros(len(weights), dtype=int)
        columns = {a: np.full(len(weights), np.nan) for a in targets}
        for i in range(8):
            path = paths[f'part{i}.bin']
            assert sha(path) == wanted[i]
            with np.load(path, allow_pickle=False) as chunk:
                assert set(chunk.files) == targets | {'indices'}
                idx = chunk['indices']
                assert idx.tolist() == positions(i)
                seen[idx] += 1
                for a in columns:
                    vals = chunk[a]
                    assert vals.shape == idx.shape and np.isfinite(vals).all()
                    columns[a][idx] = vals
        assert (seen == 1).all()
        series.update(columns)
    assert set(series) == set(build['arms'])
    return series


def envelope_grid(controls, scores):
    """Precompute shared support columns. Target-dependent bracketing is rebuilt in each draw."""
    assert len(controls) == len(set(controls)) and len(list(combinations(controls, 2))) > 0
    assert all(np.isfinite(scores[k]['pq']).all() and np.isfinite(scores[k]['ssim']).all() for k in controls)
    return controls


def interactions(points, retained, spec):
    cells = [[f'p{t}k{k}' for k in (0,5)] for t in spec['cutoffs_milli']]
    effects = {}
    for field in (*FIELDS,'fad_clap','coverage'):
        grid = np.array([[retained[a] if field=='coverage' else points[a][field] for a in row] for row in cells])
        t, k = grid.mean(1), grid.mean(0)
        effects[field] = dict(cutoff=t.tolist(), kappa=k.tolist(), cells=grid.tolist(),
                              interaction=(grid-t[:,None]-k[None,:]+grid.mean()).tolist())
    return dict(arms=cells, effects=effects)


def run():
    start = time.monotonic()
    checks()
    spec, build, ids, src, rules, w, n, g = inputs()
    assert build['role'] == 'summary'
    evidence = load('receipts.json')
    assert spec['data']['inputs'] == evidence['archives']
    fad = rebuild(build, evidence, w)
    values = score_inputs(ids, spec, evidence)
    treatment(values, rules)
    # Decisions were formed using a label-free module. Tags appear only after assignment.
    tags = load('tags_for_scoring_only.json')
    assert sorted(tags) == ids
    order = np.unique(src).tolist()
    reverb = [i for i, sid in enumerate(ids) if set(tags[sid]) & REVERB]
    wr,nr,gr = draw_weights([src[i] for i in reverb])
    assert (len(reverb), nr) == (214, 79)
    scores, systems, guards, gates, leave, rev = {}, {}, {}, {}, {}, {}
    denom = w.sum(1)
    for arm in build['arms']:
        x = values[arm]
        scores[arm] = {k: w@x[k]/denom for k in FIELDS}
        scores[arm]['fad_clap'] = fad[arm]
        systems[arm] = {k:float(v[0]) for k,v in scores[arm].items()}
        table = {}
        for t in GUARDS:
            idx = [i for i,sid in enumerate(ids) if t in tags[sid]]
            vectors = [[values[k]['err'][i][t] for i in idx] for k in ('X','A0',arm)]
            table[t] = guard([src[i] for i in idx], *vectors)
        guards[arm] = table
        gates[arm] = flags(arm,scores,table)
        leave[arm] = {s:flags(arm,scores,table,j,s) for j,s in enumerate(order,10001)}
        rev[arm] = {k:interval(wr@(x[k][reverb]-values['A0'][k][reverb])/wr.sum(1),nr,gr,False)
                    for k in ('pq','ssim')}
    from .worker import M0
    def compare(reference):
        drift = {}
        for key, base in reference['systems'].items():
            a = {M0:'M0','M2':'t50k0'}.get(key,key)
            drift[a] = {k:abs(systems[a][k]-v) for k,v in base.items()}
            if key in reference['guards']:
                drift[a]['guard'] = max(abs(guards[a][tag]['guard']-value)
                    for tag,value in reference['guards'][key].items())
        return drift
    drift = compare(load('r06_reference.json'))
    assert set(drift)==set(spec['frozen_controls']) and all('guard' in r for r in drift.values())
    anchors = compare(load('anchors.json'))
    technical = all(v <= spec['technical']['point_tolerance'][k] for group in (drift,anchors)
                    for row in group.values() for k,v in row.items())
    contrasts = {}
    for arm in build['arms']:
        for base in ('A0','M0','t50k0'):
            if arm==base:
                continue
            contrasts[arm+'_minus_'+base] = {
                k:interval(v-scores[base][k], n,g,k=='fad_clap') for k,v in scores[arm].items()
            }
    proposals = spec['alternatives']
    controls = envelope_grid(spec['control_names'],scores)
    assert len(proposals) == 4 and len(controls) == 49 and len(systems) == 53
    matched = {a:{label:match(a,arms,scores,order,len(proposals))
                  for label,arms in [('simple',controls),('m1',MAIN)]} for a in proposals}
    eligible = [k for k in proposals if gates[k]['passed'] and matched[k]['simple']['supported']
                and matched[k]['simple']['conservative_lower'] > 0]
    eligible.sort(key=lambda k:(-matched[k]['simple']['conservative_lower'],-systems[k]['ssim'],int(k[1:-2])))
    coverage = {a:float(mask.mean()) for a,(mask,_) in rules.items()}
    report = dict(protocol=build['protocol'], version='r07', sources=n, clips=len(ids), draws=10000, seed=42,
        systems=systems,gates=gates,guards=guards,leave_source_out=leave,coverage=coverage,paired_contrasts=contrasts,
        matched=matched,importance=interactions(systems,coverage,spec),technical=dict(passed=technical,
        drifts=drift,previous_r05=anchors,checks=5,resamples_sha256=evidence['weights']),reverb=dict(clips=len(reverb),sources=nr,
        paired_vs_A0=rev),decision=dict(eligible=eligible if technical else [],
        proposed=eligible[0] if technical and eligible else None,status='review_required' if technical else 'technical_hold'))
    save('result.json',report)
    save('proof.json',dict(index=None,protocol=build['protocol'],build=sha('build.json'),
         payload=sha(OUTPUT/'result.json'),weights=evidence['weights'],numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
