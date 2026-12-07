"""Additional time-domain diagnostics for low fullband VAE/input correlation."""
from pathlib import Path
import json,csv
import numpy as np
from scipy.signal import butter,sosfiltfilt,correlate,correlation_lags
O=Path(r'D:\SonicMaster_Reproducing/artifacts/10_vrg_pilot');D=O/'download_cache_smoke/vrg_cache_smoke';A=O/'smoke_analysis'
original=list(csv.DictReader((A/'vae_input_lag_windows.csv').open()));ids=sorted({r['sample_id'] for r in original})
unresolved=[sid for sid in ids if not any(float(r['correlation'])>=.5 and float(r['input_rms'])>1e-4 for r in original if r['sample_id']==sid)]
rows=[]
for sid in unresolved:
 z=np.load(D/'float_cache'/f'{sid}.npz')
 for low,high in [(80,1000),(1000,8000)]:
  sos=butter(4,[low,high],btype='bandpass',fs=44100,output='sos')
  x=sosfiltfilt(sos,z['input'].astype('float64'),axis=0);y=sosfiltfilt(sos,z['vae'].astype('float64'),axis=0)
  for offset in [2,12,22]:
   sl=slice(offset*44100,(offset+3)*44100)
   for ch in [0,1]:
    c=x[sl,ch];v=y[sl,ch];c=c-c.mean();v=v-v.mean();corr=correlate(v,c,method='fft');ls=correlation_lags(len(v),len(c));ok=np.flatnonzero(abs(ls)<=4410);i=ok[np.argmax(corr[ok])]
    rows.append(dict(sample_id=sid,band=[low,high],offset_seconds=offset,channel=ch,lag_samples=int(ls[i]),correlation=float(corr[i]/(np.linalg.norm(c)*np.linalg.norm(v)+1e-20))))
(A/'additional_band_lag_diagnostics.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
