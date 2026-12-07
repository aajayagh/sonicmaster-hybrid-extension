import os
from pathlib import Path
import json,csv,math
import numpy as np,soundfile as sf,pyloudnorm as pyln
from scipy.signal import correlate,correlation_lags,resample_poly
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';D=Path(os.environ.get('SONIC_JOIN_DATA',str(O/'download/join_smoke')));A=Path(os.environ.get('SONIC_JOIN_ANALYSIS',str(O/'analysis')));A.mkdir(exist_ok=True)
if not D.exists():raise RuntimeError('Download committed join_smoke artifacts first')
maps=json.loads((D/'chunk_map.json').read_text());SR=44100;meter=pyln.Meter(SR)
def loud(y,win=3,hop=.1):
 z=y.copy()
 for stage in meter._filters.values():
  for ch in range(2):z[:,ch]=stage.apply_filter(z[:,ch])
 energy=np.sum(z*z,axis=1);cs=np.r_[0,np.cumsum(energy)];n=int(win*SR);step=int(hop*SR);starts=np.arange(0,max(0,len(y)-n+1),step)
 p=(cs[starts+n]-cs[starts])/n;return starts/SR+win/2,-.691+10*np.log10(np.maximum(p,1e-20))
def lag(c,y):
 c=resample_poly(c.mean(1),1,10);y=resample_poly(y.mean(1),1,10);c-=c.mean();y-=y.mean();xc=correlate(y,c,method='fft');ls=correlation_lags(len(y),len(c));ok=abs(ls)<=441;ix=np.flatnonzero(ok)[np.argmax(xc[ok])];return dict(lag_seconds=float(ls[ix]/4410),peak_correlation=float(xc[ix]/(np.linalg.norm(c)*np.linalg.norm(y)+1e-12)))
summary=[];windows=[]
for sid in sorted({m['source_id'] for m in maps}):
 c,_=sf.read(D/'audio'/f'{sid}_clean.wav',always_2d=True);inp,_=sf.read(D/'audio'/f'{sid}_input.wav',always_2d=True);t,lc=loud(c)
 for shift in [0,5]:
  ms=[m for m in maps if m['source_id']==sid and m['shift']==shift];n=len(c)+shift*SR;ys={b:np.zeros((n,2),dtype=np.float64) for b in ['sonicmaster','vae']};weight=np.zeros(n);lags=[]
  for j,m in enumerate(ms):
   z=np.load(D/f'{sid}_shift{shift}_chunk{m["index"]}.npz');st=m['input_start'];ln=min(m['decoded_frames'],n-st);w=np.ones(ln)
   if j>0:w[:min(10*SR,ln)]=np.linspace(0,1,min(10*SR,ln))
   if j<len(ms)-1:w[-min(10*SR,ln):]*=np.linspace(1,0,min(10*SR,ln))
   for b in ys:ys[b][st:st+ln]+=z[b][:ln]*w[:,None]
   weight[st:st+ln]+=w
   start_original=st-shift*SR
   if start_original>=0 and start_original+5*SR<len(inp):lags.append(lag(inp[start_original:start_original+5*SR],z['vae'][:5*SR]))
  valid=weight>1e-8;assert valid[shift*SR:].all(),'uncovered samples'
  for b,y in ys.items():
   y=y/np.maximum(weight[:,None],1e-8);y=y[shift*SR:];sf.write(A/f'{sid}_shift{shift}_{b}_anchored.wav',y,SR,subtype='FLOAT')
   _,ly=loud(y);err=ly-lc;mask=lc>-60;overlap=np.zeros(len(t),bool)
   for m in ms[1:]:
    st=m['input_start']/SR-shift;en=(ms[m['index']-1]['input_start']+ms[m['index']-1]['decoded_frames'])/SR-shift;overlap|=(t>=st)&(t<=en)
   # First diagnostic uses all outside-overlap windows; not a matched-control primary endpoint.
   a=mask&overlap;other=mask&~overlap
   result=dict(source_id=sid,shift=shift,branch=b,method='input_timeline_anchored_weighted_overlap_add',normalization='crossfade weight normalization only, no gain normalization',input_frames=len(c),output_frames=len(y),integrated_loudness=float(meter.integrated_loudness(y)),clean_integrated_loudness=float(meter.integrated_loudness(c)),mean_absolute_loudness_error=float(abs(err[mask]).mean()),overlap_mae=float(abs(err[a]).mean()),outside_mae=float(abs(err[other]).mean()),control='unmatched exploratory; not preregistered D_song',vae_chunk_lag_diagnostics=lags)
   summary.append(result)
   for ti,li,lo,er,ov,va in zip(t,lc,ly,err,overlap,mask):windows.append(dict(source_id=sid,shift=shift,branch=b,time=float(ti),clean_lufs=float(li),output_lufs=float(lo),error_lu=float(er),overlap=bool(ov),valid=bool(va)))
(A/'summary.json').write_text(json.dumps(summary,indent=2));
with (A/'window_scores.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(windows[0]));w.writeheader();w.writerows(windows)
print(json.dumps(summary,indent=2))
