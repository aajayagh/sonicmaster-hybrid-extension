import os
"""Audit chunk clocks without aligning outputs to the clean reference."""
from pathlib import Path
import json,hashlib
import numpy as np,soundfile as sf
from scipy.signal import correlate,correlation_lags
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';D=Path(os.environ.get('SONIC_JOIN_DATA',str(O/'download/join_smoke')));A=Path(os.environ.get('SONIC_JOIN_ANALYSIS',str(O/'analysis')));A.mkdir(exist_ok=True)
maps=json.loads((D/'chunk_map.json').read_text());sr=44100;rows=[];lengths=[]
for sid in sorted({m['source_id'] for m in maps}):
    x,rate=sf.read(D/'audio'/f'{sid}_input.wav',always_2d=True);assert rate==sr
    for shift in [0,5]:
        ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==shift],key=lambda m:m['index'])
        for m in ms:
            z=np.load(D/f'{sid}_shift{shift}_chunk{m["index"]}.npz')
            assert z['vae'].shape==z['sonicmaster'].shape==(m['decoded_frames'],2)
            for offset in [2,12,22]:
                start=m['input_start']-shift*sr+offset*sr;n=3*sr
                if start<0 or start+n>len(x) or (offset+3)*sr>m['decoded_frames']:continue
                c=x[start:start+n].mean(1);y=z['vae'][offset*sr:(offset+3)*sr].mean(1)
                c=c-c.mean();y=y-y.mean();xc=correlate(y,c,method='fft');ls=correlation_lags(n,n);ok=np.flatnonzero(abs(ls)<=4410);k=ok[np.argmax(xc[ok])]
                rows.append(dict(source_id=sid,shift=shift,chunk=m['index'],offset_seconds=offset,lag_samples=int(ls[k]),correlation=float(xc[k]/(np.linalg.norm(c)*np.linalg.norm(y)+1e-15)),input_rms=float(np.sqrt(np.mean(c*c)))))
        for branch in ['vae','sonicmaster']:
            info=sf.info(D/'audio'/f'{sid}_shift{shift}_{branch}_raw.wav');expected=sum(m['decoded_frames'] for m in ms)-(len(ms)-1)*10*sr;assert info.frames==expected
            lengths.append(dict(source_id=sid,shift=shift,branch=branch,input_seconds=len(x)/sr,raw_seconds=info.duration,excess_after_prefix_removal_seconds=(info.frames-shift*sr-len(x))/sr,decoded_frames=sorted({m['decoded_frames'] for m in ms}),max_chunk_start_drift_seconds=max(abs(m['output_start']-m['input_start']) for m in ms)/sr,chunks=len(ms)))
reliable=[r for r in rows if r['correlation']>=.5 and r['input_rms']>1e-4]
out=dict(lengths=lengths,lag_windows=rows,lag_rule='Diagnostic only: VAE versus input, +/-100ms search, unshifted scoring; reliable means correlation>=0.5 and input RMS>1e-4',reliable_lag_count=len(reliable),total_lag_count=len(rows),reliable_lag_range_samples=[min(r['lag_samples'] for r in reliable),max(r['lag_samples'] for r in reliable)] if reliable else None,paired_waveform_metrics_approved=False)
(A/'timeline_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='lag_windows'},indent=2))
