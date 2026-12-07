"""Report the single frozen confirmation candidate without re-selection."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
import json,hashlib
import numpy as np
from summarize_vrg_selection import paired_ci,ATTRS,METRICS
from vrg_guard_rules import cpu_guards
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'confirmation_analysis';C=O/'confirmation_cache'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):(A/name).write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def main():
    lock=read(C/'confirmation_lock.json');rows=read(A/'scores.json');records={r['id']:r for r in lock['records']}
    keys={(sid,b,k) for sid in records for b,k in lock['branches']}
    assert len(rows)==len(keys)==560 and {(r['sample_id'],r['branch'],r['coefficient']) for r in rows}==keys
    assert read(A/'status.json')['completed_samples']==140
    groups=defaultdict(dict)
    for r in rows:
        assert r['source_id']==records[r['sample_id']]['source_id']
        assert set(r['target_errors'])==set(records[r['sample_id']]['degradations_specifics'])
        assert all(np.isfinite(r[m]) for m in METRICS) and all(np.isfinite(v) for v in r['target_errors'].values())
        groups[(r['branch'],r['coefficient'])][r['sample_id']]=r
    baseline=groups[('sonicmaster',0)];inputs=groups[('input',None)]
    sources=sorted({r['source_id'] for r in records.values()});summary=[];source_rows=[];guards=[]
    for (b,k),sub in groups.items():
        sr=[]
        for source in sources:
            chosen=[r for r in sub.values() if r['source_id']==source];assert len(chosen)==7
            row=dict(branch=b,coefficient=k,source_id=source,n=7)
            for metric in METRICS:
                row[metric]=float(np.mean([r[metric] for r in chosen]))
                row['delta_'+metric]=float(np.mean([r[metric]-baseline[r['sample_id']][metric] for r in chosen]))
            sr.append(row)
        source_rows.extend(sr)
        stat=dict(branch=b,coefficient=k,samples=140,sources=20)
        for metric in METRICS:
            stat[metric]=float(np.mean([r[metric] for r in sr]))
            values=[r['delta_'+metric] for r in sr]
            stat['delta_'+metric]=float(np.mean(values))
            stat['delta_'+metric+'_CI95_source']=paired_ci(values)
        summary.append(stat)
        if b!='blend':continue
        attrs=[]
        for attr in ATTRS:
            chosen=[r for r in sub.values() if attr in r['target_errors']]
            if not chosen:
                attrs.append(dict(attribute=attr,n=0,sources=0,status='absent_in_confirmation'));continue
            bysource=defaultdict(list)
            for r in chosen:bysource[r['source_id']].append(r['target_errors'][attr]-baseline[r['sample_id']]['target_errors'][attr])
            values=[float(np.mean(v)) for v in bysource.values()]
            attrs.append(dict(attribute=attr,n=len(chosen),sources=len(bysource),
                input_mean_error=lock['validation_denominators'][attr],
                denominator_origin='locked validation mean input error',
                confirmation_input_mean_error_diagnostic=float(np.mean([inputs[r['sample_id']]['target_errors'][attr] for r in chosen])),
                baseline_mean_error=float(np.mean([baseline[r['sample_id']]['target_errors'][attr] for r in chosen])),
                candidate_mean_error=float(np.mean([r['target_errors'][attr] for r in chosen])),
                equal_source_delta_diagnostic=float(np.mean(values)),equal_source_delta_CI95=paired_ci(values)))
        guards.append(dict(branch=b,coefficient=k,**cpu_guards(stat['delta_ssim'],stat['delta_out_of_range_fraction'],attrs)))
    save('summary.json',summary);save('per_source_scores.json',source_rows);save('target_guards.json',guards)
    low=read(A/'cache_audit.json')['uncovered_samples'];subgroup=[]
    for (b,k),sub in groups.items():
        subgroup.append(dict(branch=b,coefficient=k,sample_ids=low,
            per_sample=[dict(sample_id=sid,ssim=sub[sid]['ssim'],delta_ssim=sub[sid]['ssim']-baseline[sid]['ssim']) for sid in low],
            interpretation='timing diagnostic; retained in full cohort; no exclusions or retuning'))
    save('timing_subgroup_scores.json',subgroup)
    save('cpu_verification.json',dict(status='passed',recorded_utc=datetime.now(timezone.utc).isoformat(),
        samples=140,sources=20,rows=560,finite_and_full_coverage=True,
        source_level_aggregation=True,validation_denominators_preserved=True,
        scores_sha256=sha(A/'scores.json'),summary_sha256=sha(A/'summary.json'),
        guard_sha256=sha(A/'target_guards.json'),confirmation_lock_sha256=sha(C/'confirmation_lock.json'),
        candidate_selection='none; use prior frozen blend0.1 regardless of confirmation scores'))
    print('CONFIRMATION CPU VERIFIED')
    for r in summary:print(r['branch'],r['coefficient'],'SSIM',r['ssim'],'delta',r['delta_ssim'])
    print('CONFIRMATION POINT GUARDS',guards[0]['flags'],'PQ still required')
if __name__=='__main__':main()
