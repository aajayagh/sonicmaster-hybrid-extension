"""CPU grid on cached smoke; diagnostic only, no coefficient selection."""
import os
os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
from pathlib import Path
import ast,json,io,csv,hashlib,importlib.util
import numpy as np,librosa,soundfile as sf
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';D=O/'download_cache_smoke/vrg_cache_smoke';A=O/'smoke_analysis';A.mkdir(exist_ok=True);(A/'score_receipts').mkdir(exist_ok=True)
initial_timing=json.loads((A/'cache_audit.json').read_text())['timing_gate_passed']
if not initial_timing:
 resolution=json.loads((A/'timing_resolution.json').read_text())
 assert resolution['allow_smoke_scoring'] and resolution['technical_clock_probe_passed']
 assert resolution['cohort']=='all28 smoke samples retained'
decision=json.loads((R/'artifacts/09_join_pilot/analysis_full12/pilot_decision.json').read_text());assert decision['allow_vrg']
spec=importlib.util.spec_from_file_location('audit_helpers',R/'artifacts/05_audit_v2/run_audit.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
ctrl=module.functions(R/'artifacts/05_audit_v2/evaluate_control_multiple_degs_mass.py');mel=module.functions(R/'artifacts/05_audit_v2/extract_kl_ssim_mass.py')
records=json.loads((D/'manifest.json').read_text());rows=[]
def pcm(y):
 f=io.BytesIO();sf.write(f,np.clip(y,-1,1),44100,format='WAV',subtype='PCM_16');f.seek(0);return sf.read(f,always_2d=True)[0]
def logmel(y):
 z=librosa.feature.melspectrogram(y=y.mean(1).astype('float32'),sr=44100,n_fft=2048,hop_length=512,n_mels=128)
 return librosa.power_to_db(z,ref=np.max)
def flat(y):
 z=abs(librosa.stft(y.mean(1),n_fft=2048,hop_length=512))**2
 return float(librosa.feature.spectral_flatness(S=z,power=1).mean())
for rec in records:
 sid=rec['id'];receipt=A/'score_receipts'/f'{sid}.json'
 if receipt.exists():rows+=json.loads(receipt.read_text());continue
 z=np.load(D/'float_cache'/f'{sid}.npz');x=z['input'];c=z['clean'];r=z['vae'];s=z['sonicmaster'];cm=logmel(c)
 assert abs(mel['compute_ssim'](cm,cm)-1)<1e-7
 variants=[('input',None,x),('vae',None,r),('sonicmaster',0,s)]
 for alpha in [.1,.25,.5,.75,1]:variants.append(('blend',alpha,(1-alpha)*s+alpha*x))
 for lam in [.1,.25,.5,.75,1]:variants.append(('residual',lam,s+lam*(x-r)))
 current=[]
 for branch,k,raw in variants:
  y=pcm(raw);ym=logmel(y);values=ctrl['evaluate_sample'](c.mean(1),x.mean(1),y.mean(1),rec['degradations_specifics'],c,x,y)
  row=dict(sample_id=sid,source_id=rec['source_id'],branch=branch,coefficient=k,ssim=float(mel['compute_ssim'](cm,ym)),kl_x1000=float(mel['compute_kl'](ym,cm)*1000),raw_ssim=float(mel['compute_ssim'](cm,logmel(raw))),raw_peak=float(abs(raw).max()),out_of_range_fraction=float(np.mean(abs(raw)>1)),common_frames=len(y),target_errors={})
  for attr,v in values.items():
   key='cosine_abs_error_after' if attr in ['mic','xband'] else 'msd_abs_error_after' if attr in ['small','big','mix','real'] else 'abs_error_after'
   row['target_errors'][attr]=float(v[key])*(1000 if attr=='clip' else 1)
  if 'clip' in rec['degradations_specifics']:row['clip_power1_x1000']=abs(flat(y)-flat(c))*1000
  row['SDR_unaligned']=float(10*np.log10((np.sum(c.astype('float64')**2)+1e-20)/(np.sum((c-y)**2)+1e-20)))
  cz=c-c.mean(0);yz=y-y.mean(0);factor=np.sum(cz*yz)/(np.sum(cz*cz)+1e-20);target=factor*cz
  row['SI_SDR_unaligned']=float(10*np.log10((np.sum(target*target)+1e-20)/(np.sum((yz-target)**2)+1e-20)))
  assert all(np.isfinite(row[q]) for q in ['ssim','kl_x1000','raw_ssim','SDR_unaligned','SI_SDR_unaligned'])
  assert all(np.isfinite(v) for v in row['target_errors'].values())
  current.append(row)
 receipt.write_text(json.dumps(current,indent=2));rows+=current;print('GRID',sid,len(rows),flush=True)
(A/'grid_scores.json').write_text(json.dumps(rows,indent=2))
summary=[]
for branch,k in [('input',None),('vae',None),('sonicmaster',0)]+[(b,k) for b in ['blend','residual'] for k in [.1,.25,.5,.75,1]]:
 sub=[q for q in rows if q['branch']==branch and q['coefficient']==k]
 row=dict(branch=branch,coefficient=k,n=len(sub),sources=len({q['source_id'] for q in sub}))
 for metric in ['ssim','raw_ssim','kl_x1000','out_of_range_fraction','SDR_unaligned','SI_SDR_unaligned']:row[metric]=float(np.mean([q[metric] for q in sub]))
 summary.append(row)
baseline=next(r for r in summary if r['branch']=='sonicmaster')
for row in summary:
 row['delta_ssim']=row['ssim']-baseline['ssim'];row['delta_out_of_range_fraction']=row['out_of_range_fraction']-baseline['out_of_range_fraction']
(A/'grid_summary.json').write_text(json.dumps(summary,indent=2))
with (A/'grid_summary.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
(A/'grid_status.json').write_text(json.dumps(dict(status='complete',samples=28,sources=4,rows=len(rows),coefficient_selected=False,PQ='not_run',confirmation='not_run',purpose='smoke_diagnostic_only',original_correlation_gate_passed=initial_timing,timing_resolution='timing_resolution.json; AMENDMENT_03 clock probe, original caches unchanged',low_correlation_subgroup=['1406227_deg5','1406227_deg6']),indent=2))
print('GRID COMPLETE diagnostic only',flush=True)
