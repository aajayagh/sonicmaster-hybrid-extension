"""R12. Reconstruct earlier paired score arrays and add the four complex-domain treatments."""
import time
import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS, REVERB
from scripts.v37.paired import draw_weights, guard, interval
from .method07 import route as historical
from .worker import OUTPUT, load, save, sha
from .worker07 import check_pack, positions
from .worker08 import inputs
from .summary import FIELDS, MAIN, checks, flags, match, score_inputs, treatment
from .summary07 import envelope_grid
from .summary11 import join_fad as previous_fad
from .worker11 import routing as old_routing
from .worker12 import routing
from .summary import find
from .worker10 import planned


def join_fad(build,evidence,w):
    base = load('lock11.json')
    assert base['arms']==build['old']
    out = previous_fad(base,evidence,w)
    paths = check_pack('r12-index.json', build['reduction'])
    assert set(paths)=={f'part{i}.bin' for i in range(8)}
    new=set(build['arms'])-set(out)
    seen=np.zeros(len(w),int)
    for name in new:
        out[name]=np.full(len(w),np.nan)
    for i in range(8):
        f=paths[f'part{i}.bin']
        assert sha(f)==build['parts'][i]
        with np.load(f, allow_pickle=False) as packed:
            assert set(packed.files)==new|{'indices'}
            idx=packed['indices']
            assert idx.tolist()==positions(i)
            seen[idx]+=1
            for name in new:
                assert packed[name].shape==idx.shape and np.isfinite(packed[name]).all()
                out[name][idx]=packed[name]
    assert (seen==1).all() and len(out)==len(build['arms'])
    return out


def interactions(points, retained, spec):
    cells = [[f'{code}{t}k5' for code in ('t','v','x','o','z','j')] for t in spec['cutoffs']]
    effects = {}
    for field in (*FIELDS,'fad_clap','coverage'):
        grid = np.array([[retained[a] if field=='coverage' else points[a][field] for a in row] for row in cells])
        t, k = grid.mean(1), grid.mean(0)
        effects[field] = dict(cutoff=t.tolist(), method=k.tolist(), cells=grid.tolist(),
                              interaction=(grid-t[:,None]-k[None,:]+grid.mean()).tolist())
    return dict(arms=cells, effects=effects)


def run():
    start = time.monotonic()
    checks()
    spec, build, ids, src, rules, w, n, g = routing()
    prev11,lock11,ids11,src11,rules11,weights11,_,_=old_routing()
    assert ids==ids11 and src==src11 and np.array_equal(w,weights11)
    assert sha('lock11.json')==spec['inputs']['r11_pack'] and build['old']==lock11['arms']
    assert set(rules11).isdisjoint(rules)
    rules.update(rules11)
    prev10,lock10,ids10,src10,rules10,weights10,_,_=planned()
    assert ids==ids10 and src==src10 and np.array_equal(w,weights10)
    assert sha('lock10.json')==spec['inputs']['r10_pack'] and lock11['old']==lock10['arms']
    assert not set(rules10).intersection(rules)
    rules.update(rules10)
    assert sha('build.json')==spec['inputs']['r08_pack']
    old_spec, prior, val_ids, val_src, prior_rules, prev_w, _, _ = inputs()
    assert val_ids==ids and val_src==src and np.array_equal(w,prev_w)
    assert not set(prior_rules).intersection(rules)
    rules.update(prior_rules)
    assert build['role'] == 'summary'
    evidence = load('receipts.json')
    assert spec['data']['inputs'] == evidence['archives']
    old_ids,u,d = load('historical_routing.json')
    assert ids==old_ids and u==load('routing.json')[1]
    old_rules=historical(np.asarray(u),np.asarray(d),load('historical_spec.json'))
    assert set(old_rules) <= set(build['old']) and not set(old_rules)&set(rules)
    rules.update(old_rules)
    fad = join_fad(build, evidence, w)
    values = score_inputs(ids, spec, evidence)
    target_masses={}
    mask_diagnostics={}
    for arm in [*prev11['renders'],*spec['renders']]:
        current=arm in spec['renders']
        folder=find(('wave12-' if current else 'wave11-')+arm+'/pq.json').parent
        hashes=(build if current else lock11)['scores'][arm]
        if current:
            p=folder.parent/'mass.json'
            assert sha(p)==build['mass'][arm]
            record=load(p)
            assert sorted(record)==ids
            current_mass=np.asarray([record[k]['target'] for k in ids],dtype=np.float64)
            assert np.isfinite(current_mass).all() and (current_mass>=0).all()
            target_masses[arm]=current_mass
            assert all(0<=v['relative_error']<=1e-6 and 0<=v['scale']<=1 for v in record.values())
            mask_diagnostics[arm]={'within_max':max(v['relative_error'] for v in record.values()),
                                   'zero_mass':int((current_mass==0).sum())}
        assert sha(folder/'pq.json')==hashes['pq.json']
        assert sha(folder/'spectral.json')==hashes['spectral.json']
        pq=load(folder/'pq.json')
        spectral=load(folder/'spectral.json')
        assert pq['ids']==ids==sorted(spectral) and list(pq['scores'])==[arm]
        row={'pq':np.asarray(pq['scores'][arm],float)}
        for metric in FIELDS[1:]:
            row[metric]=np.asarray([spectral[s][arm][metric] for s in ids],float)
        assert all(v.shape==(560,) and np.isfinite(v).all() for v in row.values())
        row['err']=[spectral[s][arm]['guard_errors'] for s in ids]
        assert arm not in values
        values[arm]=row
    expected=target_masses['joint']
    for arm,xmass in target_masses.items():
        delta=float(np.max(np.abs(xmass-expected)/np.maximum(expected,1e-20)))
        assert delta<=1e-6
        mask_diagnostics[arm]['between_max']=delta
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
    drift = compare(load('r11_reference.json'))
    assert set(drift)==set(spec['frozen_controls']) and all('guard' in r for r in drift.values())
    anchors = compare(load('anchors.json'))
    technical = all(v <= spec['technical']['point_tolerance'][k] for group in (drift,anchors)
                    for row in group.values() for k,v in row.items())
    legacy=load('m3_anchors.json')
    legacy_drift={k:{f:abs(systems[k][f]-v) for f,v in oldrow.items()} for k,oldrow in legacy.items()}
    technical=technical and all(v<=spec['technical']['point_tolerance'][k]
                                for row in legacy_drift.values() for k,v in row.items())
    contrasts = {}
    for arm in build['arms']:
        same=tuple(k+arm[1:] for k in ('t','v','x','o','z')) if arm in spec['alternatives'] else ()
        for base in ('A0','M0','t50k0')+same:
            if arm==base:
                continue
            contrasts[arm+'_minus_'+base] = {
                k:interval(v-scores[base][k], n,g,k=='fad_clap') for k,v in scores[arm].items()
            }
    # Keep percentile endpoints of the very same paired bootstrap as a
    # descriptive companion when the registered fallback changes the center.
    for name,pair in contrasts.items():
        arm,baseline=name.split('_minus_')
        diff=scores[arm]['fad_clap']-scores[baseline]['fad_clap']
        pair['fad_clap']['paired_percentile_ci95']=np.quantile(diff[1:10001],[.025,.975]).tolist()
    proposals = spec['alternatives']
    controls = envelope_grid(spec['control_names'],scores)
    assert len(proposals) == 4 and len(controls) == 130 and len(systems) == 134
    matched = {a:{label:match(a,arms,scores,order,len(proposals))
                  for label,arms in [('simple',controls),('m1',MAIN)]} for a in proposals}
    eligible = [k for k in proposals if gates[k]['passed'] and matched[k]['simple']['supported']
                and matched[k]['simple']['conservative_lower'] > 0]
    eligible.sort(key=lambda k:(-matched[k]['simple']['conservative_lower'],-systems[k]['ssim'],int(k[1:-2])))
    coverage = {a:float(mask.mean()) for a,(mask,_) in rules.items()}
    report = dict(protocol=build['protocol'], version='r12', sources=n, clips=len(ids), draws=10000, seed=42,
        systems=systems,gates=gates,guards=guards,leave_source_out=leave,coverage=coverage,paired_contrasts=contrasts,
        matched=matched,importance=interactions(systems,coverage,spec),technical=dict(passed=technical,
        mask_diagnostics=mask_diagnostics,drifts=drift,previous_r05=anchors,legacy=legacy_drift,checks=5,resamples_sha256=evidence['weights']),reverb=dict(clips=len(reverb),sources=nr,
        paired_vs_A0=rev),decision=dict(eligible=eligible if technical else [],
        proposed=eligible[0] if technical and eligible else None,status='review_required' if technical else 'technical_hold'))
    save('result.json',report)
    save('proof.json',dict(index=None,protocol=build['protocol'],build=sha('lock12.json'),role=build['role'],
         payload=sha(OUTPUT/'result.json'),weights=evidence['weights'],numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
