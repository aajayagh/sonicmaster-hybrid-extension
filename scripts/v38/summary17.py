"""R17. Crossed mid and side interventions against all 164 historical systems."""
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
from .summary16 import join_fad as previous_fad
from .worker11 import routing as old_routing
from .worker13 import routing as prior_routing
from .worker15 import routing as views_routing
from .worker16 import routing as levels_routing
from .worker17 import routing
from .summary import find
from .worker10 import planned


def join_fad(build,evidence,w):
    base = load('lock16.json')
    assert base['arms']==build['old']
    out = previous_fad(base,evidence,w)
    paths = check_pack('r17-index.json', build['reduction'])
    assert set(paths)=={f'part{i}.bin' for i in range(8)}|{
        a+'-'+title+'.bin' for a in build['scores'] for title in ('pq','spectral')}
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


def importance(points,spec):
    effects = spec['importance']['effects']
    return {k:dict(arms=[a,b],difference={f:points[a][f]-points[b][f] for f in (*FIELDS,'fad_clap')})
            for k,(a,b) in effects.items()}


def spatial_summary(src, ids, tags, diagnostics, values):
    # Only summaries leave the private reducer. The ratio below is a signed
    # measurement of width, separate from the prespecified official guard.
    result={}
    measures={}
    assert len(diagnostics)==5
    shared=diagnostics['reverse17']
    for title in ('mid_loss','side_loss','excess_loss','raw_p','raw_f','teacher_signed','teacher_covariance'):
        measures[title]=np.asarray([r[title] for r in shared],float)
    measures['raw_f_minus_p']=measures['raw_f']-measures['raw_p']
    for arm, data in diagnostics.items():
        for title in ('covariance','signed','absolute'):
            measures[arm+'_'+title]=np.asarray([r[title] for r in data],float)
        measures[arm+'_cov_vs_A0']=measures[arm+'_covariance']-measures['teacher_covariance']
    for a,b in (('e100k5','b100k5'),('e100k5','power17'),('b100k5','teacher17')):
        for field in ('covariance','signed','absolute'):
            measures[a+'_minus_'+b+'_'+field]=measures[a+'_'+field]-measures[b+'_'+field]
    for name, ix in [('all',list(range(len(ids)))),('stereo',[i for i,k in enumerate(ids) if 'stereo' in tags[k]])]:
        roster=[src[i] for i in ix]
        weights, n, groups = draw_weights(roster)
        assert (len(ix), n)==((560,80) if name=='all' else (81,47))
        subset={k:col[ix] for k,col in measures.items()}
        if name=='stereo':
            def err(k):
                return np.asarray([values[k]['err'][i]['stereo'] for i in ix],float)
            for k in ('b100k5','e100k5','reverse17','power17','teacher17'):
                subset[k+'_error_vs_g']=err(k)-err('g100k5')
            subset['side_at_p']=err('neg')-err('reverse17')
            subset['side_at_f']=err('b100k5')-err('g100k5')
            subset['side_at_power']=err('e100k5')-err('power17')
            subset['cross_interaction']=subset['side_at_f']-subset['side_at_p']
        means=(weights@np.column_stack(list(subset.values())))/weights.sum(1,keepdims=True)
        assert np.isfinite(means).all()
        out={}
        for key,col in zip(subset,means.T,strict=True):
            row=interval(col,n,groups,False)
            jack=col[10001:10001+n]
            row.update(omit_min=float(jack.min()),omit_max=float(jack.max()),omissions=len(jack))
            out[key]=row
        result[name]=dict(sources=n,clips=len(ix),summaries=out)
    return result


def factorial(scores,n,g):
    # Estimated change from replacing the side component, with two different
    # mid components. Each term includes the full downstream chain.
    out={}
    for field in (*FIELDS,'fad_clap'):
        def effect(a,b):
            return scores[a][field]-scores[b][field]
        d=effect('b100k5','g100k5')-effect('neg','reverse17')
        iv=interval(d,n,g,field=='fad_clap')
        if field=='fad_clap':
            iv['paired_percentile_ci95']=np.quantile(d[1:10001],[.025,.975]).tolist()
        out[field]=iv
    return out


def run():
    start = time.monotonic()
    checks()
    spec, build, ids, src, rules, w, n, g = routing()
    prev16,lock16,ids16,src16,rules16,weights16,_,_=levels_routing()
    assert ids==ids16 and src==src16 and np.array_equal(w,weights16) and not rules16
    assert sha('lock16.json')==build['r16_pack'] and build['old']==lock16['arms']
    prev15,lock15,ids15,src15,rules15,weights15,_,_=views_routing()
    assert ids==ids15 and src==src15 and np.array_equal(w,weights15)
    assert sha('lock15.json')==lock16['r15_pack'] and lock16['old']==lock15['arms']
    assert not rules
    rules.update(rules15)
    prev13,lock13,ids13,src13,rules13,weights13,_,_=prior_routing()
    assert ids==ids13 and src==src13 and np.array_equal(w,weights13)
    assert sha('lock13.json')==spec['inputs']['r13_pack'] and lock15['old']==lock13['arms']
    assert set(rules).isdisjoint(rules13)
    rules.update(rules13)
    prev11,lock11,ids11,src11,rules11,weights11,_,_=old_routing()
    assert ids==ids11 and src==src11 and np.array_equal(w,weights11)
    assert sha('lock11.json')==spec['inputs']['r11_pack'] and lock13['old']==lock11['arms']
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
    diagnostics={}
    packages={}
    for config,index,manifest in [(prev15,'r15-index.json',lock15),(prev16,'r16-index.json',lock16),
                                  (spec,'r17-index.json',build)]:
        files=check_pack(index,manifest['reduction'])
        for arm in config['renders']:
            assert arm not in packages
            packages[arm]=(files,manifest)
    for arm in [*prev11['renders'],*prev13['renders'],*packages]:
        if arm in packages:
            files,manifest=packages[arm]
            qp,sp=files[arm+'-pq.bin'],files[arm+'-spectral.bin']
            hashes=manifest['scores'][arm]
        else:
            label,manifest=('wave13-',lock13) if arm in prev13['renders'] else ('wave11-',lock11)
            folder=find(label+arm+'/pq.json').parent
            qp,sp=folder/'pq.json',folder/'spectral.json'
            hashes=manifest['scores'][arm]
        assert sha(qp)==hashes['pq.json'] and sha(sp)==hashes['spectral.json']
        pq,spectral=load(qp),load(sp)
        assert pq['ids']==ids==sorted(spectral) and list(pq['scores'])==[arm]
        row={'pq':np.asarray(pq['scores'][arm],float)}
        for metric in FIELDS[1:]:
            row[metric]=np.asarray([spectral[s][arm][metric] for s in ids],float)
        assert all(v.shape==(560,) and np.isfinite(v).all() for v in row.values())
        row['err']=[spectral[s][arm]['guard_errors'] for s in ids]
        if arm in spec['renders']:
            diagnostics[arm]=[spectral[s][arm]['spatial17'] for s in ids]
        assert arm not in values
        values[arm]=row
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
    drift = compare(load('r16_reference.json'))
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
        same=()
        if arm in spec['renders']:
            same=tuple(x for x in ['k05','paired','neg','g100k5','n100k5','h100k5',*spec['renders']] if x!=arm)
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
    assert len(proposals) == 2 and len(controls) == 167 and len(systems) == 169
    matched = {a:{label:match(a,arms,scores,order,len(proposals))
                  for label,arms in [('simple',controls),('m1',MAIN)]} for a in proposals}
    eligible = [k for k in proposals if gates[k]['passed'] and matched[k]['simple']['supported']
                and matched[k]['simple']['conservative_lower'] > 0]
    eligible.sort(key=lambda k:(-matched[k]['simple']['conservative_lower'],-systems[k]['ssim'],proposals.index(k)))
    coverage = {a:float(mask.mean()) for a,(mask,_) in rules.items()}
    report = dict(protocol=build['protocol'], version='r17', sources=n, clips=len(ids), draws=10000, seed=42,
        systems=systems,gates=gates,guards=guards,leave_source_out=leave,coverage=coverage,paired_contrasts=contrasts,
        matched=matched,spatial=spatial_summary(src,ids,tags,diagnostics,values),
        interaction=factorial(scores,n,g),importance=importance(systems,spec),technical=dict(passed=technical,
        views_sha=build['views_sha'],model_sha=build['model_sha'],drifts=drift,previous_r05=anchors,legacy=legacy_drift,checks=5,resamples_sha256=evidence['weights']),reverb=dict(clips=len(reverb),sources=nr,
        paired_vs_A0=rev),decision=dict(eligible=eligible if technical else [],
        proposed=eligible[0] if technical and eligible else None,status='review_required' if technical else 'technical_hold'))
    save('result.json',report)
    save('proof.json',dict(index=None,protocol=build['protocol'],build=sha('lock17.json'),role=build['role'],
         payload=sha(OUTPUT/'result.json'),weights=evidence['weights'],numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
