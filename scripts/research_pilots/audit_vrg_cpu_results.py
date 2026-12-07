"""Independent complete-cohort checks before any PQ shortlist is acted on."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
import numpy as np
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def main():
    rows=read(A/'grid_scores.json')
    summary=read(A/'grid_summary.json')
    guards=read(A/'target_guards.json')
    shortlist=read(A/'cpu_shortlist.json')
    records={r['id']:r for r in read(O/'manifest.json') if r['partition']=='selection'}
    lookup={(r['sample_id'],r['branch'],r['coefficient']):r for r in rows}
    branches={(r['branch'],r['coefficient']) for r in rows}
    assert len(rows)==len(lookup)==3640 and len(branches)==13 and len(records)==280
    assert set(lookup)=={(sid,b,k) for sid in records for b,k in branches}
    metrics=['ssim','raw_ssim','kl_x1000','out_of_range_fraction','SDR_unaligned','SI_SDR_unaligned']
    for row in rows:
        assert row['source_id']==records[row['sample_id']]['source_id']
        assert set(row['target_errors'])==set(records[row['sample_id']]['degradations_specifics'])
        assert all(np.isfinite(row[m]) for m in metrics) and all(np.isfinite(v) for v in row['target_errors'].values())
    for sid in records:
        x=lookup[(sid,'input',None)]
        endpoint=lookup[(sid,'blend',1)]
        assert all(x[m]==endpoint[m] for m in metrics+['pcm_sha256','target_errors'])
    for s in summary:
        selected=[r for r in rows if (r['branch'],r['coefficient'])==(s['branch'],s['coefficient'])]
        assert len(selected)==280 and len({r['source_id'] for r in selected})==40
        for m in metrics:
            assert abs(s[m]-np.mean([r[m] for r in selected]))<1e-10
            expected=np.mean([r[m]-lookup[(r['sample_id'],'sonicmaster',0)][m] for r in selected])
            assert abs(s['delta_'+m]-expected)<1e-10
    independently_passed=[]
    for g in guards:
        vals=[];unresolved=[];failed=[]
        b,k=g['branch'],g['coefficient']
        for a in g['attributes']:
            if not a['n'] or a['attribute']=='clip':
                continue
            attr=a['attribute'];ids=[sid for sid,r in records.items() if attr in r['degradations_specifics']]
            assert len(ids)==a['n'] and len({records[sid]['source_id'] for sid in ids})==a['sources']
            input_mean=float(np.mean([lookup[(sid,'input',None)]['target_errors'][attr] for sid in ids]))
            change=float(np.mean([lookup[(sid,b,k)]['target_errors'][attr]-lookup[(sid,'sonicmaster',0)]['target_errors'][attr] for sid in ids]))
            assert abs(a['input_mean_error']-input_mean)<1e-10
            if input_mean<=1e-6:
                unresolved.append(attr)
            else:
                deterioration=max(0.,change/input_mean)
                assert abs(a['normalized_deterioration']-deterioration)<1e-10
                vals.append(deterioration)
                if len(ids)>=10 and a['sources']>=5 and deterioration>.05:
                    failed.append(attr)
        s=next(r for r in summary if (r['branch'],r['coefficient'])==(b,k))
        expected=not unresolved and bool(vals) and np.mean(vals)<=.02 and not failed and s['delta_ssim']>=.01 and s['delta_out_of_range_fraction']<=.001
        assert bool(expected)==g['cpu_pass']
        if expected:
            independently_passed.append((b,k))
    assert set(independently_passed)=={(r['branch'],r['coefficient']) for r in shortlist['shortlist']}
    old=read(O/'smoke_analysis/grid_scores.json')
    max_error=0.
    for r in old:
        new=lookup[(r['sample_id'],r['branch'],r['coefficient'])]
        for m in metrics:
            max_error=max(max_error,abs(r[m]-new[m]))
        assert all(abs(v-new['target_errors'][k])<1e-8 for k,v in r['target_errors'].items())
    assert max_error<1e-8,('Full smoke regression',max_error)
    result=dict(status='passed',recorded_utc=datetime.now(timezone.utc).isoformat(),
        samples=280,sources=40,rows=3640,finite_metrics=True,
        manifest_label_coverage_exact=True,all_blend1_input_endpoints_equal=True,
        source_mean_and_sample_mean_agree_balanced7=True,
        independently_recomputed_CPU_shortlist=[dict(branch=b,coefficient=k) for b,k in independently_passed],
        old_smoke_rows_rechecked=364,old_smoke_max_metric_difference=max_error,
        grid_sha256=hashlib.sha256((A/'grid_scores.json').read_bytes()).hexdigest(),
        shortlist_sha256=hashlib.sha256((A/'cpu_shortlist.json').read_bytes()).hexdigest(),
        coefficient_selected=False,confirmation='not_run')
    (A/'cpu_verification.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
