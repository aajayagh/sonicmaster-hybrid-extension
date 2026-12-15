"""R23. Evaluate arithmetic and geometric power constraints against 188 controls."""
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
from .summary21 import join_fad as previous_fad
from .worker11 import routing as old_routing
from .worker13 import routing as prior_routing
from .worker15 import routing as views_routing
from .worker16 import routing as levels_routing
from .worker17 import routing as crossed_routing
from .worker18 import routing as filter_routing
from .worker20 import routing as temporal_routing
from .worker21 import routing as scaled_routing
from .worker23 import routing
from .summary import find
from .worker10 import planned


def join_fad(build,evidence,w):
    base = load('lock21.json')
    assert base['arms']==build['old']
    out = previous_fad(base,evidence,w)
    paths = check_pack('r23-index.json', build['reduction'])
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


def run():
    start = time.monotonic()
    checks()
    spec, build, ids, src, rules, w, n, g = routing()
    prev21,lock21,ids21,src21,rules21,weights21,_,_=scaled_routing()
    assert ids==ids21 and src==src21 and np.array_equal(w,weights21) and not rules21
    assert sha('lock21.json')==build['r21_pack'] and build['old']==lock21['arms']
    prev20,lock20,ids20,src20,rules20,weights20,_,_=temporal_routing()
    assert ids==ids20 and src==src20 and np.array_equal(w,weights20) and not rules20
    assert sha('lock20.json')==lock21['r20_pack'] and lock21['old']==lock20['arms']
    prev18,lock18,ids18,src18,rules18,weights18,_,_=filter_routing()
    assert ids==ids18 and src==src18 and np.array_equal(w,weights18) and not rules18
    assert sha('lock18.json')==lock20['r18_pack'] and lock20['old']==lock18['arms']
    prev17,lock17,ids17,src17,rules17,weights17,_,_=crossed_routing()
    assert ids==ids17 and src==src17 and np.array_equal(w,weights17) and not rules17
    assert sha('lock17.json')==lock18['r17_pack'] and lock18['old']==lock17['arms']
    prev16,lock16,ids16,src16,rules16,weights16,_,_=levels_routing()
    assert ids==ids16 and src==src16 and np.array_equal(w,weights16) and not rules16
    assert sha('lock16.json')==lock17['r16_pack'] and lock17['old']==lock16['arms']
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
    packages={}
    for config,index,manifest in [(prev15,'r15-index.json',lock15),(prev16,'r16-index.json',lock16),
                                  (prev17,'r17-index.json',lock17),(prev18,'r18-index.json',lock18),
                                  (prev20,'r20-index.json',lock20),(prev21,'r21-index.json',lock21),
                                  (spec,'r23-index.json',build)]:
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
    drift = compare(load('r21_reference.json'))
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
            same=tuple(x for x in ['k05','paired','neg','g100k5','n100k5','h100k5','b100k5','e100k5','f100k5','time20','free20','balance21','frame21',*spec['renders']] if x!=arm)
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
    # Interaction of the two constraints at the same frozen raw proposal.
    interaction={}
    for metric in scores['shape23']:
        v=(scores['shape23'][metric]-scores['sum23'][metric])-(scores['log23'][metric]-scores['h100k5'][metric])
        interaction[metric]=interval(v,n,g,metric=='fad_clap')
        if metric=='fad_clap':
            interaction[metric]['paired_percentile_ci95']=np.quantile(v[1:10001],[.025,.975]).tolist()
    proposals = spec['alternatives']
    controls = envelope_grid(spec['control_names'],scores)
    assert len(proposals) == 1 and len(controls) == 188 and len(systems) == 189
    matched = {a:{label:match(a,arms,scores,order,len(proposals))
                  for label,arms in [('simple',controls),('m1',MAIN)]} for a in proposals}
    eligible = [k for k in proposals if gates[k]['passed'] and matched[k]['simple']['supported']
                and matched[k]['simple']['conservative_lower'] > 0]
    eligible.sort(key=lambda k:(-matched[k]['simple']['conservative_lower'],-systems[k]['ssim'],proposals.index(k)))
    coverage = {a:float(mask.mean()) for a,(mask,_) in rules.items()}
    report = dict(protocol=build['protocol'], version='r23', sources=n, clips=len(ids), draws=10000, seed=42,
        systems=systems,gates=gates,guards=guards,leave_source_out=leave,coverage=coverage,paired_contrasts=contrasts,
        matched=matched,importance=importance(systems,spec),interaction=interaction,technical=dict(passed=technical,
        networks=build['networks'],model_sha=build['model_sha'],drifts=drift,previous_r05=anchors,legacy=legacy_drift,checks=5,resamples_sha256=evidence['weights']),reverb=dict(clips=len(reverb),sources=nr,
        paired_vs_A0=rev),decision=dict(eligible=eligible if technical else [],
        proposed=eligible[0] if technical and eligible else None,status='review_required' if technical else 'technical_hold'))
    save('result.json',report)
    save('proof.json',dict(index=None,protocol=build['protocol'],build=sha('lock23.json'),role=build['role'],
         payload=sha(OUTPUT/'result.json'),weights=evidence['weights'],numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__ == '__main__':
    with threadpool_limits(1):
        run()
