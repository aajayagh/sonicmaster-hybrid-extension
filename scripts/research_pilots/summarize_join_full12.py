from pathlib import Path
import json,csv,datetime
import numpy as np
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';A=O/'analysis_full12';rows=json.loads((A/'matched_summary.json').read_text());timing=json.loads((A/'timeline_audit.json').read_text())
rng=np.random.default_rng(20261108);stats=[]
for branch in ['input','vae','sonicmaster']:
 for shift in [0,5]:
  group=[r for r in rows if r['branch']==branch and r['shift']==shift];assert len(group)==12
  values=np.array([r['D_song_lu'] for r in group],dtype=float);assert np.isfinite(values).all()
  boot=np.mean(values[rng.integers(0,12,(2000,12))],axis=1);ci=np.percentile(boot,[2.5,97.5])
  stats.append(dict(branch=branch,shift=shift,n_sources=12,mean_D_song_lu=float(values.mean()),ci95_low=float(ci[0]),ci95_high=float(ci[1]),positive_sources=int((values>0).sum()),mean_D_spectral_db=float(np.mean([r['D_spectral_db'] for r in group])),mean_loudness_bias_lu=float(np.mean([r['integrated_lufs']-r['clean_integrated_lufs'] for r in group])),mean_out_of_range_fraction=float(np.mean([r['out_of_range_fraction'] for r in group]))))
primary=next(r for r in stats if r['branch']=='sonicmaster' and r['shift']==0)
numeric=primary['positive_sources']>=8 and primary['mean_D_song_lu']>=.5 and primary['ci95_low']>0
decision=dict(recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),primary_schedule=0,shift5='sensitivity_only, same sources not independent',numeric_expansion_criterion_met=bool(numeric),listening='one overall smoke response: only volume differences; no per-trial confirmation',decision='review_with_listening_before_expansion' if numeric else 'do_not_expand_joins_under_locked_endpoint',allow_vrg=True,full_phase_complete=False,remaining='whole-song PQ/LRA/true-peak and detailed listening; no perceptual defect claim',reason='A negative or inconclusive pilot permits moving to VRG; secondary measurements remain explicit.')
(A/'pilot_decision.json').write_text(json.dumps(decision,indent=2))
if (A/'summary.json').exists() and not (A/'unmatched_summary.json').exists():
    old=json.loads((A/'summary.json').read_text())
    if old and 'source_id' in old[0]:(A/'unmatched_summary.json').write_text(json.dumps(old,indent=2))
(A/'summary.json').write_text(json.dumps(stats,indent=2))
with (A/'summary.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(stats[0]));w.writeheader();w.writerows(stats)
print(json.dumps(stats,indent=2));print(json.dumps(decision,indent=2))
