"""Independent aggregation/guard check before PQ for the frozen confirmation candidate."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
import numpy as np
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'confirmation_analysis';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    lock=read(O/'confirmation_cache/confirmation_lock.json');rows=read(A/'scores.json')
    summaries=read(A/'summary.json');guard=read(A/'target_guards.json')[0]
    ids=sorted(r['id'] for r in lock['records']);sources=sorted({r['source_id'] for r in lock['records']})
    lookup={(r['sample_id'],r['branch'],r['coefficient']):r for r in rows}
    assert len(lookup)==len(rows)==560
    metrics=['ssim','raw_ssim','kl_x1000','out_of_range_fraction','SDR_unaligned','SI_SDR_unaligned']
    differences=[]
    for stat in summaries:
        b,k=stat['branch'],stat['coefficient']
        for metric in metrics:
            x=np.array([[lookup[(sid,b,k)][metric] for sid in ids if lookup[(sid,b,k)]['source_id']==src] for src in sources])
            y=np.array([[lookup[(sid,'sonicmaster',0)][metric] for sid in ids if lookup[(sid,b,k)]['source_id']==src] for src in sources])
            assert x.shape==y.shape==(20,7)
            source_delta=np.mean(x-y,axis=1);source_mean=x.mean(axis=1)
            rng=np.random.default_rng(20261108);rep=rng.integers(0,20,size=(2000,20))
            interval=np.quantile(source_delta[rep].mean(axis=1),[.025,.975])
            assert np.allclose(interval,stat['delta_'+metric+'_CI95_source'],rtol=0,atol=1e-12)
            differences.extend([abs(float(source_mean.mean())-stat[metric]),abs(float(source_delta.mean())-stat['delta_'+metric])])
    assert max(differences)<1e-12
    deteriorations=[];failed=[];unresolved=[]
    for attr in guard['attributes']:
        if attr['n']==0 or attr['attribute']=='clip':continue
        name=attr['attribute'];selected=[sid for sid in ids if name in lookup[(sid,'blend',.1)]['target_errors']]
        assert len(selected)==attr['n'] and len({lookup[(sid,'blend',.1)]['source_id'] for sid in selected})==attr['sources']
        den=lock['validation_denominators'][name];assert attr['input_mean_error']==den
        b=float(np.mean([lookup[(sid,'sonicmaster',0)]['target_errors'][name] for sid in selected]))
        c=float(np.mean([lookup[(sid,'blend',.1)]['target_errors'][name] for sid in selected]))
        assert abs(b-attr['baseline_mean_error'])<1e-12 and abs(c-attr['candidate_mean_error'])<1e-12
        eligible=len(selected)>=10 and attr['sources']>=5;assert attr['eligible']==eligible
        if den<=1e-6:
            unresolved.append(name);assert attr['normalized_deterioration'] is None;continue
        d=max(0.,(c-b)/den);assert abs(d-attr['normalized_deterioration'])<1e-12
        deteriorations.append(d)
        if eligible and d>.05:failed.append(name)
    assert failed==guard['failed_represented_attributes'] and unresolved==guard['unresolved_attributes']
    mean=float(np.mean(deteriorations)) if not unresolved and deteriorations else None
    if mean is None:assert guard['average_nonclip_deterioration'] is None
    else:assert abs(mean-guard['average_nonclip_deterioration'])<1e-12
    stat=next(r for r in summaries if r['branch']=='blend')
    flags=dict(ssim=stat['delta_ssim']>=.01,out_of_range=stat['delta_out_of_range_fraction']<=.001,
        normalization=bool(deteriorations) and not unresolved,average_target=None if mean is None else mean<=.02,
        represented_attributes=not failed)
    assert flags==guard['flags'] and all(x is True for x in flags.values())==guard['cpu_pass']
    result=dict(status='passed',recorded_utc=datetime.now(timezone.utc).isoformat(),rows=560,samples=140,sources=20,
        all_summary_metrics_CI_recomputed=True,frozen_validation_denominators_verified=True,all_CPU_flags_recomputed=True,
        maximum_aggregation_difference=max(differences),scores_sha256=sha(A/'scores.json'),
        summary_sha256=sha(A/'summary.json'),guard_sha256=sha(A/'target_guards.json'),
        summarizer_code_sha256=sha(S/'summarize_vrg_confirmation.py'),guard_code_sha256=sha(S/'vrg_guard_rules.py'))
    (A/'independent_cpu_audit.json').write_text(json.dumps(result,indent=2))
    print('CONFIRMATION INDEPENDENT CPU AUDIT PASSED',max(differences))
if __name__=='__main__':main()
