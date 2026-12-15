"""A diagnostic on the locked R11 panel. No route learning or candidate selection."""
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS
from scripts.v37.paired import guard, interval
from .feasible14 import checks as lp_checks, constraints, on_kaggle
from .method07 import route as historical
from .worker import OUTPUT, load, save, sha
from .worker07 import matrix_hash
from .worker08 import inputs
from .summary import FIELDS, checks, find, flags, score_inputs, treatment
from .summary11 import join_fad
from .worker11 import routing
from .worker10 import planned


def reconstruct():
    """Read the exact same measured arms, versioned bootstrap blocks and guard inputs."""
    spec, build, ids, src, rules, w, n, g = routing()
    prev10,lock10,ids10,src10,rules10,weights10,_,_=planned()
    assert ids==ids10 and src==src10 and np.array_equal(w,weights10)
    assert sha('lock10.json')==spec['inputs']['r10_pack'] and build['old']==lock10['arms']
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
    for arm in spec['renders']:
        folder=find('wave11-'+arm+'/pq.json').parent
        hashes=build['scores'][arm]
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
    treatment(values, rules)
    # Decisions were formed using a label-free module. Tags appear only after assignment.
    tags = load('tags_for_scoring_only.json')
    assert sorted(tags) == ids
    order = np.unique(src).tolist()

    assert (n,g,len(ids),w.shape)==(80,20,560,(10101,560))
    assert matrix_hash(w)==evidence['weights']
    return build,ids,src,values,tags,order,w,fad


def run():
    on_kaggle()
    start=time.monotonic()
    info=load('r14-build.json')
    spec=load('r14.json')
    assert spec['run_id']=='r14' and info['protocol']==sha('r14.json')
    assert all(sha(k)==v for k,v in info['files'].items())
    assert sha('lock11.json')==spec['inputs']['r11_pack']
    assert sha('spec11.json')==spec['inputs']['r11_protocol']
    assert sha('reference14.json')==spec['inputs']['reference']
    reference=load('reference14.json')
    checks()
    tests=lp_checks()
    build,ids,src,values,tags,order,w,fad=reconstruct()
    assert matrix_hash(w)==spec['inputs']['resamples']
    assert build['arms']==spec['controls'] and len(set(build['arms']))==114
    denom=w.sum(1)
    scores,points={},{}
    for arm in build['arms']:
        v=values[arm]
        scores[arm]={f:w@v[f]/denom for f in FIELDS}
        scores[arm]['fad_clap']=fad[arm]
        points[arm]={k:float(z[0]) for k,z in scores[arm].items()}
    assert set(points)==set(reference['systems'])
    drifts={key:max(abs(points[a][key]-reference['systems'][a][key]) for a in points)
            for key in (*FIELDS,'fad_clap')}
    assert all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in drifts.items())
    real=['A0','M0','k05',*spec['operating_points']]
    guards,gates,leave,contrasts={},{},{},{}
    for arm in real:
        table={}
        for tag in GUARDS:
            idx=[i for i,s in enumerate(ids) if tag in tags[s]]
            cols=[[values[key]['err'][j][tag] for j in idx] for key in ('X','A0',arm)]
            table[tag]=guard([src[j] for j in idx],*cols)
            assert abs(table[tag]['guard']-reference['guards'][arm][tag])<=1e-7
        guards[arm]=table
        gates[arm]=flags(arm,scores,table)
        leave[arm]={s:flags(arm,scores,table,i,s) for i,s in enumerate(order,10001)}
        assert gates[arm]==reference['gates'][arm]
        for base in ('A0','M0','k05'):
            if base==arm:
                continue
            paired={k:interval(v-scores[base][k],80,20,k=='fad_clap') for k,v in scores[arm].items()}
            diff=scores[arm]['fad_clap']-scores[base]['fad_clap']
            paired['fad_clap']['paired_percentile_ci95']=np.quantile(diff[1:10001],[.025,.975]).tolist()
            contrasts[arm+'_minus_'+base]=paired
    analysis=constraints(dict(spec,control_guards=reference['guards']),values,scores,order,
                         [tags[k] for k in ids],w,GUARDS)
    for name,row in analysis['anchors'].items():
        for key in ('upper','pq','ssim'):
            actual={'upper':row['upper'],'pq':row['target'],'ssim':points[name]['ssim']}[key]
            assert abs(actual-reference['r09'][name][key])<=1e-7
        assert row['control']>=reference['r09'][name]['control']-1e-7
        assert row['point_status']=='both' and gates[name]['passed']
    margins=[v['contrasts']['against_full'] for v in analysis['anchors'].values()]
    cutoff=spec['direction_screen']['materiality']
    assert cutoff==.005
    if any(x['conservative_low']>cutoff and x['supported_draws']>=9500 and
           all(v is not None and v>cutoff for v in x['leave_source_out'].values()) for x in margins):
        flag='robust_headroom'
    elif all(x['conservative_high']<cutoff for x in margins):
        flag='limited_headroom'
    else:
        flag='indeterminate'
    save('result.json',dict(version='r14',protocol=info['protocol'],sources=80,clips=len(ids),
        draws=10000,seed=42,systems=points,guards=guards,gates=gates,leave_source_out=leave,
        paired_contrasts=contrasts,geometry=analysis,
        technical=dict(passed=True,tests=tests,drift=drifts,weights=matrix_hash(w)),
        decision=dict(eligible=[],proposed=None,status='diagnostic_only',screen=flag)))
    save('proof.json',dict(role='diagnostic',protocol=info['protocol'],revision=info['revision'],
         build=sha('r14-build.json'),payload=sha(OUTPUT/'result.json'),weights=matrix_hash(w),
         numpy=np.__version__,scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
