"""R09 measurement. Evaluation only. Never serialize diagnostic masks, inputs, or per-clip results."""
import time
import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS
from scripts.v37.paired import guard, interval
from scripts.v37.frozen_stats import PooledFAD
from .geometry09 import geometry
from .method07 import route as earlier
from .worker import ROOT, OUTPUT, M0, load, save, sha
from .worker07 import matrix_hash, positions
from .worker08 import inputs
from .summary import FIELDS, MAIN, checks, flags, match, score_inputs, treatment


def mounted(index, digest):
    f,=[f for f in ROOT.rglob(index) if sha(f)==digest]
    paths={k:f.parent/k for k in load(f)['files']}
    assert all(sha(p)==load(f)['files'][k] for k,p in paths.items())
    return paths


def restore_old(build, evidence, w):
    base=build['r07']
    assert matrix_hash(w)==evidence['weights'] and np.__version__==evidence['numpy']
    batches=[('r06',base['old_fad'],evidence['parts'],set(base['old'])),
             ('r07',base['reduction'],base['parts'],set(base['arms'])-set(base['old'])),
             ('r08',build['reduction'],build['parts'],set(build['arms'])-set(build['old']))]
    results={}
    for run,digest,parts,labels in batches:
        paths=mounted(run+'-index.json',digest)
        assert not labels.intersection(results)
        assert set(paths)=={f'part{i}.bin' for i in range(8)}
        out={a:np.full(len(w),np.nan) for a in labels}
        for i in range(8):
            p=paths[f'part{i}.bin']
            assert sha(p)==parts[i]
            with np.load(p,allow_pickle=False) as pkg:
                idx=pkg['indices']
                assert idx.tolist()==positions(i) and set(pkg.files)==labels|{'indices'}
                for a in labels:
                    out[a][idx]=pkg[a]
        assert all(np.isfinite(v).all() for v in out.values())
        results.update(out)
    assert set(results)==set(build['arms'])
    return results


def measure():
    start=time.monotonic()
    spec=load('r09.json')
    info=load('r09-build.json')
    assert spec['run_id']=='r09' and sha('r09.json')==info['protocol']
    assert all(sha(k)==v for k,v in info['files'].items())
    assert spec['inputs']['r08_pack']==sha('build.json')
    prev,build,ids,src,rules,w,n,g=inputs()
    assert sha('protocol.json')==spec['inputs']['r08_protocol'] and build['arms']==spec['controls']
    old_ids,u,d=load('historical_routing.json')
    assert old_ids==ids and u==load('routing.json')[1]
    rules.update(earlier(np.asarray(u),np.asarray(d),load('historical_spec.json')))
    evidence=load('receipts.json')
    arrays=restore_old(build,evidence,w)
    values=score_inputs(ids,prev,evidence)
    treatment(values,rules)
    order=np.unique(src).tolist()
    assert len(order)==n==80 and len(ids)==560 and len(arrays)==73 and len(w)==10101
    checks()
    chosen={}
    files=mounted('r06-index.json',spec['inputs']['original_embeddings'])
    embeddings={}
    for fname,names in [('a0.bin',{'A0':'A0','clean':'clean'}),('p0.bin',{'M0':M0}),('p2.bin',{'k05':'k05'})]:
        with np.load(files[fname],allow_pickle=False) as assets:
            assert list(assets['ids'])==ids
            for key,column in names.items():
                embeddings[key]=assets[column]
                assert embeddings[key].shape==(560,512) and np.isfinite(embeddings[key]).all()
    for name,(ref,alt) in spec['diagnostic_arms'].items():
        assert ref=='A0' and alt in ('M0','k05')
        mask=values[alt]['ssim']>values[ref]['ssim']
        chosen[name]=(mask,alt)
        actual=np.where(mask[:,None],embeddings[alt],embeddings[ref])
        f=PooledFAD(embeddings['clean'],actual)
        arrays[name]=np.asarray([f(row) for row in w])
        assert np.isfinite(arrays[name]).all()
        print('Evaluated reference diagnostic',name,flush=True)
    treatment(values,chosen)
    metrics={}
    scores={}
    den=w.sum(1)
    for name,fad in arrays.items():
        scores[name]={k:w@values[name][k]/den for k in FIELDS}
        scores[name]['fad_clap']=fad
        metrics[name]={k:float(v[0]) for k,v in scores[name].items()}
    old=load('points08.json')
    assert set(old)==set(spec['controls'])
    error={k:max(abs(metrics[a][k]-old[a][k]) for a in old) for k in (*FIELDS,'fad_clap')}
    assert all(z<=spec['technical'][k] for k,z in error.items())
    result=geometry(spec,scores,values,w,order)
    tags=load('tags_for_scoring_only.json')
    assert sorted(tags)==ids
    guards,gates,leave,contrasts={},{},{},{}
    refs=['A0','M0','k05']+spec['operating_points']
    for name in [*refs,*chosen]:
        table={}
        for t in GUARDS:
            idx=[i for i,s in enumerate(ids) if t in tags[s]]
            cols=[[values[k]['err'][i][t] for i in idx] for k in ('X','A0',name)]
            table[t]=guard([src[i] for i in idx],*cols)
        guards[name]=table
        gates[name]=flags(name,scores,table)
        leave[name]={v:flags(name,scores,table,j,v) for j,v in enumerate(order,10001)}
        for base in ('A0','M0'):
            if name!=base:
                contrasts[name+'_minus_'+base]={k:interval(a-scores[base][k],n,g,k=='fad_clap')
                                                 for k,a in scores[name].items()}
    matched={k:{label:match(k,controls,scores,order,len(chosen)) for label,controls in
                [('simple',spec['controls']),('m1',MAIN)]} for k in chosen}
    save('result.json',dict(version='r09',protocol=info['protocol'],sources=n,clips=len(ids),draws=10000,
        seed=42,systems=metrics,technical=dict(passed=True,drift=error,weights=evidence['weights']),
        matched=matched,paired_contrasts=contrasts,guards=guards,gates=gates,leave_source_out=leave,
        coverage={k:float(mask.mean()) for k,(mask,_) in chosen.items()},geometry=result,
        decision=dict(eligible=[],proposed=None,status='diagnostic_only')))
    save('proof.json',dict(protocol=info['protocol'],build=sha('r09-build.json'),revision=info['revision'],
        payload=sha(OUTPUT/'result.json'),weights=evidence['weights'],numpy=np.__version__,
        scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        measure()
