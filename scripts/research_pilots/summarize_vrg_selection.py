"""Complete-cohort, source-paired summaries and frozen CPU shortlist; never acceptance."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import json
import hashlib
import numpy as np
from vrg_guard_rules import cpu_guards, THRESHOLDS

R = Path(r'D:\\SonicMaster_Reproducing')
O = R/'artifacts/10_vrg_pilot'
A = O/'selection_analysis'
ATTRS = ['clarity','boom','airy','bright','dark','mud','warm','vocal','mic','xband','comp','punch','small','big','mix','real','clip','volume','stereo']
METRICS = ['ssim','raw_ssim','kl_x1000','out_of_range_fraction','SDR_unaligned','SI_SDR_unaligned']

def save(name, data):
    (A/name).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')

def paired_ci(values):
    values = np.asarray(values,dtype=float)
    ix = np.random.default_rng(20261108).integers(0,len(values),size=(2000,len(values)))
    return np.quantile(values[ix].mean(1),[.025,.975]).tolist()

def main():
    preflight=json.loads((O/'scoring_preflight/verification.json').read_text())
    assert preflight['status']=='passed'
    assert preflight['guard_code_sha256']==hashlib.sha256((Path(__file__).parent/'vrg_guard_rules.py').read_bytes()).hexdigest()
    status = json.loads((A/'grid_status.json').read_text())
    assert status['status'] == 'complete' and status['rows'] == 3640
    rows = json.loads((A/'grid_scores.json').read_text())
    records = [r for r in json.loads((O/'manifest.json').read_text(encoding='utf-8')) if r['partition']=='selection']
    sources = sorted({r['source_id'] for r in records})
    ids = {r['id'] for r in records}
    assert len(sources)==40 and len(ids)==280
    bybranch = defaultdict(dict)
    for row in rows:
        key = (row['branch'],row['coefficient'])
        assert row['sample_id'] not in bybranch[key]
        bybranch[key][row['sample_id']] = row
    assert len(bybranch)==13
    assert all(set(v)==ids for v in bybranch.values())
    baseline = bybranch[('sonicmaster',0)]
    inputs = bybranch[('input',None)]
    source_rows, summary, guards = [], [], []
    for (branch,k), sub in bybranch.items():
        sr = []
        for source in sources:
            selected = [v for v in sub.values() if v['source_id']==source]
            assert len(selected)==7
            out = dict(source_id=source,branch=branch,coefficient=k,n=7)
            for metric in METRICS:
                out[metric] = float(np.mean([v[metric] for v in selected]))
                out['delta_'+metric] = float(np.mean([v[metric]-baseline[v['sample_id']][metric] for v in selected]))
            sr.append(out)
        source_rows.extend(sr)
        row = dict(branch=branch,coefficient=k,n=280,sources=40)
        for metric in METRICS:
            row[metric] = float(np.mean([r[metric] for r in sr]))
            delta = [r['delta_'+metric] for r in sr]
            row['delta_'+metric] = float(np.mean(delta))
            row['delta_'+metric+'_CI95_source'] = paired_ci(delta)
        summary.append(row)
        if branch not in ['blend','residual']:
            continue
        attributes = []
        for attr in ATTRS:
            selected = [v for v in sub.values() if attr in v['target_errors']]
            if not selected:
                attributes.append(dict(attribute=attr,n=0,sources=0,status='absent_in_cohort'))
                continue
            group = defaultdict(list)
            for v in selected:
                assert attr in baseline[v['sample_id']]['target_errors'] and attr in inputs[v['sample_id']]['target_errors']
                group[v['source_id']].append(v['target_errors'][attr]-baseline[v['sample_id']]['target_errors'][attr])
            source_delta = [float(np.mean(v)) for v in group.values()]
            attributes.append(dict(attribute=attr,n=len(selected),sources=len(group),
                input_mean_error=float(np.mean([inputs[v['sample_id']]['target_errors'][attr] for v in selected])),
                baseline_mean_error=float(np.mean([baseline[v['sample_id']]['target_errors'][attr] for v in selected])),
                candidate_mean_error=float(np.mean([v['target_errors'][attr] for v in selected])),
                equal_source_delta_diagnostic=float(np.mean(source_delta)),
                equal_source_delta_CI95=paired_ci(source_delta)))
        guard = cpu_guards(row['delta_ssim'],row['delta_out_of_range_fraction'],attributes)
        guards.append(dict(branch=branch,coefficient=k,**guard))
    shortlist = [dict(branch=g['branch'],coefficient=g['coefficient']) for g in guards if g['cpu_pass']]
    save('per_source_scores.json',source_rows)
    save('grid_summary.json',summary)
    save('target_guards.json',guards)
    resolution=json.loads((A/'timing_resolution.json').read_text())
    low_ids=set(resolution['low_correlation_subgroup'])
    subgroup=[]
    for (branch,k),sub in bybranch.items():
        chosen=[sub[sid] for sid in sorted(low_ids)]
        subgroup.append(dict(branch=branch,coefficient=k,n=len(chosen),
            sources=len({r['source_id'] for r in chosen}),
            sample_ids=sorted(low_ids),
            mean_ssim=float(np.mean([r['ssim'] for r in chosen])),
            mean_delta_ssim=float(np.mean([r['ssim']-baseline[r['sample_id']]['ssim'] for r in chosen])),
            per_sample=[dict(sample_id=r['sample_id'],ssim=r['ssim'],
                delta_ssim=r['ssim']-baseline[r['sample_id']]['ssim']) for r in chosen],
            purpose='descriptive timing subgroup only; retained in full cohort; no subgroup coefficient selection'))
    save('timing_subgroup_scores.json',subgroup)
    decision = dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        status='pq_required' if shortlist else 'no_cpu_candidate',
        shortlist=shortlist, thresholds=THRESHOLDS, coefficient_selected=False, accepted=False,
        PQ='not_run',confirmation='not_run',sources=40,samples=280,
        absent_attributes=[attr for attr in ATTRS if not any(attr in v['target_errors'] for v in inputs.values())],
        aggregation='source means for global metrics; sample-weighted labeled attribute means for guards',
        scoring_sha256=hashlib.sha256((A/'grid_scores.json').read_bytes()).hexdigest(),
        guard_code_sha256=hashlib.sha256((Path(__file__).parent/'vrg_guard_rules.py').read_bytes()).hexdigest(),
        aggregation_code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limitations='source bootstrap descriptive; small subgroups visible; original correlation-gate failures retained; confirmation exposure independence provisional')
    save('cpu_shortlist.json',decision)
    print(json.dumps(decision,indent=2))
    for row in summary:
        g = next((g for g in guards if g['branch']==row['branch'] and g['coefficient']==row['coefficient']),{})
        print(row['branch'],row['coefficient'],'SSIM',round(row['ssim'],6),'delta',round(row['delta_ssim'],6),
              'target',g.get('average_nonclip_deterioration'),'CPU',g.get('cpu_pass'))

if __name__=='__main__':
    main()
