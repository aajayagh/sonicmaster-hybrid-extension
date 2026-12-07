"""Input/VAE diagnostics only; no clean scoring, candidate coefficients or gate changes."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
import numpy as np
from scipy.signal import correlate,correlation_lags,welch,coherence,csd
O=Path(r'D:\SonicMaster_Reproducing\artifacts\10_vrg_pilot')
D=O/'download_cache_smoke/vrg_cache_smoke';A=O/'smoke_analysis';F=A/'waveform_forensics';F.mkdir(exist_ok=True)
records=json.loads((D/'manifest.json').read_text());rows=[];SR=44100
def corr(u,v):
    u=u-u.mean();v=v-v.mean()
    return float(np.sum(u*v)/(np.sqrt(np.sum(u*u)*np.sum(v*v))+1e-30))
def lag(u,v):
    u=u-u.mean();v=v-v.mean()
    cc=correlate(v,u,method='fft');ls=correlation_lags(len(v),len(u));ix=np.flatnonzero(abs(ls)<=4410);k=ix[np.argmax(cc[ix])]
    return dict(lag_samples=int(ls[k]),peak_correlation=float(cc[k]/(np.sqrt(np.sum(u*u)*np.sum(v*v))+1e-30)))
for rec in records:
    sid=rec['id']
    with np.load(D/'float_cache'/f'{sid}.npz') as z:x=z['input'].astype('float64');v=z['vae'].astype('float64')
    row=dict(sample_id=sid,source_id=rec['source_id'],attributes=rec['degradations_specifics'],frames=len(x),input_peak=float(abs(x).max()),vae_peak=float(abs(v).max()),input_rms=float(np.sqrt(np.mean(x*x))),vae_rms=float(np.sqrt(np.mean(v*v))),residual_to_input_energy_ratio=float(np.sum((x-v)**2)/(np.sum(x*x)+1e-30)),zero_lag_channel_correlation=[[corr(x[:,a],v[:,b]) for b in range(2)] for a in range(2)],input_LR_correlation=corr(x[:,0],x[:,1]),vae_LR_correlation=corr(v[:,0],v[:,1]))
    row['input_mid_energy_fraction']=float(np.sum(x.mean(1)**2)/(np.sum(np.mean(x*x,axis=1))+1e-30))
    row['vae_mid_energy_fraction']=float(np.sum(v.mean(1)**2)/(np.sum(np.mean(v*v,axis=1))+1e-30))
    row['window_diagnostics']=[]
    for offset in [2,12,22]:
        sl=slice(offset*SR,(offset+3)*SR)
        for ch in [0,1]:
            u=x[sl,ch];w=v[sl,ch];diag=dict(offset_seconds=offset,channel=ch,**lag(u,w))
            # 10ms RMS envelopes diagnose gross event timing, not phase alignment.
            frame=441;n=(len(u)//frame)*frame
            eu=np.sqrt(np.mean(u[:n].reshape(-1,frame)**2,axis=1));ev=np.sqrt(np.mean(w[:n].reshape(-1,frame)**2,axis=1))
            diag['rms_envelope_corr_10ms']=corr(eu,ev)
            f,px=welch(u,fs=SR,nperseg=4096,noverlap=2048)
            _,pv=welch(w,fs=SR,nperseg=4096,noverlap=2048)
            _,coh=coherence(u,w,fs=SR,nperseg=4096,noverlap=2048)
            _,cross=csd(u,w,fs=SR,nperseg=4096,noverlap=2048)
            bands=[]
            for lo,hi in [(20,80),(80,1000),(1000,8000),(8000,20000)]:
                mask=(f>=lo)&(f<hi);weights=px[mask];den=weights.sum()+1e-30
                bands.append(dict(hz=[lo,hi],input_power_fraction=float(px[mask].sum()/(px.sum()+1e-30)),vae_to_input_power_db=float(10*np.log10((pv[mask].sum()+1e-30)/den)),input_power_weighted_coherence=float(np.sum(coh[mask]*weights)/den),cross_spectrum_real_fraction=float(np.real(cross[mask]).sum()/(abs(cross[mask]).sum()+1e-30))))
            diag['bands']=bands;row['window_diagnostics'].append(diag)
    rows.append(row);(F/f'{sid}.json').write_text(json.dumps(row,indent=2));print('FORENSIC',sid,'corr',row['zero_lag_channel_correlation'][0][0],row['zero_lag_channel_correlation'][1][1],flush=True)
(F/'summary.json').write_text(json.dumps(dict(recorded_utc=datetime.now(timezone.utc).isoformat(),samples=len(rows),rows=rows,gate_unchanged=True,candidate_scoring='not_run',limitations='Coherence and envelope similarity do not prove sample-exact alignment or clean detail; diagnostic after low-correlation observation.'),indent=2))
print('FORENSICS COMPLETE',len(rows))
