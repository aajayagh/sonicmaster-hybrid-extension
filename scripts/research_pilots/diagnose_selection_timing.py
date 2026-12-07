"""Investigate input/VAE timing anomalies without clean-dependent alignment or scoring."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[name]='1'
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,hashlib
import numpy as np
from scipy.signal import correlate,correlation_lags,welch,coherence
O=Path(r'D:\\SonicMaster_Reproducing/artifacts/10_vrg_pilot')
A=O/'selection_analysis'

def corr(x,y):
    x=x-x.mean();y=y-y.mean()
    return float(np.sum(x*y)/(np.sqrt(np.sum(x*x)*np.sum(y*y))+1e-30))

def peak_lag(x,y):
    x=x-x.mean();y=y-y.mean()
    c=correlate(y,x,method='fft');lags=correlation_lags(len(y),len(x))
    ix=np.flatnonzero(abs(lags)<=4410);k=ix[np.argmax(c[ix])]
    return dict(lag_samples=int(lags[k]),peak_correlation=float(c[k]/(np.sqrt(np.sum(x*x)*np.sum(y*y))+1e-30)))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--available',action='store_true');args=parser.parse_args()
    suffix='_partial' if args.available else ''
    audit=json.loads((A/f'cache_audit{suffix}.json').read_text())
    index=json.loads((A/f'cache_index{suffix}.json').read_text())
    ids=sorted(set(audit['uncovered_samples'])|{r['sample_id'] for r in audit['offclock_reliable_windows']})
    controls=[]
    for source in sorted({index[sid]['source_id'] for sid in ids}):
        options=sorted(sid for sid,v in index.items() if v['source_id']==source and sid not in ids)
        if options:
            controls.append(options[0])
    rows=[]
    for sid in ids+controls:
        with np.load(index[sid]['cache_path']) as z:
            x=z['input'].astype('float64');v=z['vae'].astype('float64')
        diagnostics=[]
        for offset in [2,12,22]:
            for channel in [0,1]:
                u=x[offset*44100:(offset+3)*44100,channel]
                w=v[offset*44100:(offset+3)*44100,channel]
                eu=np.sqrt(np.mean(u.reshape(-1,441)**2,axis=1))
                ev=np.sqrt(np.mean(w.reshape(-1,441)**2,axis=1))
                frequencies,power=welch(u,fs=44100,nperseg=4096,noverlap=2048)
                _,coh=coherence(u,w,fs=44100,nperseg=4096,noverlap=2048)
                bands=[]
                for lo,hi in [(20,80),(80,1000),(1000,8000),(8000,20000)]:
                    mask=(frequencies>=lo)&(frequencies<hi);weights=power[mask]
                    bands.append(dict(hz=[lo,hi],input_power_fraction=float(weights.sum()/(power.sum()+1e-30)),
                        input_power_weighted_coherence=float(np.sum(coh[mask]*weights)/(weights.sum()+1e-30))))
                diagnostics.append(dict(offset_seconds=offset,channel=channel,**peak_lag(u,w),
                    envelope_correlation_10ms=corr(eu,ev),bands=bands))
        rows.append(dict(sample_id=sid,source_id=index[sid]['source_id'],role='timing_anomaly' if sid in ids else 'same_source_control',
            float_sha256=index[sid]['float_sha256'],
            channel_zero_lag_correlation=[[corr(x[:,a],v[:,b]) for b in [0,1]] for a in [0,1]],
            residual_to_input_energy_ratio=float(np.sum((x-v)**2)/(np.sum(x*x)+1e-30)),
            mean_envelope_correlation_10ms=float(np.mean([r['envelope_correlation_10ms'] for r in diagnostics])),
            windows=diagnostics))
        print('TIMING DIAGNOSTIC',sid,'envelope',rows[-1]['mean_envelope_correlation_10ms'],flush=True)
    result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),audit_sha256=hashlib.sha256((A/f'cache_audit{suffix}.json').read_bytes()).hexdigest(),
        coverage_samples=audit['samples'],anomaly_ids=ids,control_ids=controls,rows=rows,
        clean_used=False,alignment_applied=False,candidate_scoring=False,gate_unchanged=True,
        limitations='Envelope similarity/coherence diagnose waveform change, not absolute latency or phase identity; no candidate exclusion or tuning')
    (A/f'timing_forensics{suffix}.json').write_text(json.dumps(result,indent=2))
    print('FORENSICS COMPLETE',len(rows),'samples')

if __name__=='__main__':
    main()
