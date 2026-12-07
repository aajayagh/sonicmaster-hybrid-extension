"""Frozen synthetic masks, common-support and I/O checks on the locked smoke12."""
import os
os.environ['NUMBA_NUM_THREADS']='1'
from pathlib import Path
import json,csv,hashlib,io,platform,importlib.metadata
import numpy as np,librosa,soundfile as sf
from scipy.signal import correlate,correlation_lags
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/08_clip_audit_v2';B=R/'artifacts/07_run1400/evaluation/clipping211'
smoke=json.loads((O/'protocol.json').read_text())['smoke'];out=O/'supplement';out.mkdir(exist_ok=True)
def flat(y,power=1,amin=1e-10):
    mag=abs(librosa.stft(y,n_fft=2048,hop_length=512))
    return librosa.feature.spectral_flatness(S=mag**2,power=power,amin=amin).ravel()
def load(sid,b):
    p=B/'audio'/f'{sid}_{b}.wav'
    if not p.exists():p=R/'artifacts/07_run1400/evaluation/listening_audio'/p.name
    proof=json.loads((B/f'{sid}.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==proof['hashes'][b]
    y,sr=sf.read(p,always_2d=True);assert sr==44100;return y
def lag(c,y):
    c=c.mean(1);y=y.mean(1);c-=c.mean();y-=y.mean()
    r=correlate(y,c,method='fft');ls=correlation_lags(len(y),len(c));keep=np.flatnonzero(abs(ls)<=4410);j=keep[np.argmax(r[keep])]
    return int(ls[j]),float(r[j]/(np.linalg.norm(c)*np.linalg.norm(y)+1e-20))
def roundtrip(y):
    b=io.BytesIO();sf.write(b,y,44100,format='WAV',subtype='PCM_16');b.seek(0);z,_=sf.read(b,always_2d=True)
    return float(abs(z-y).max()),float(np.mean(abs(y)>1))
sensitivity=[];synth=[];lags=[];frame_data={}
for sid in smoke:
    audio={b:load(sid,b) for b in ['clean','input','vae','sonicmaster']};n=min(map(len,audio.values()));full={b:flat(y.mean(1)) for b,y in audio.items()};common={b:flat(y[:n].mean(1)) for b,y in audio.items()}
    for b in audio:frame_data[sid+'__'+b+'__power1']=full[b]
    for b in ['input','vae','sonicmaster']:
        c=audio['clean'][:n];y=audio[b][:n]
        rec=dict(sample_id=sid,branch=b,common_frames=n,full_support_power1_x1000=float(abs(full[b].mean()-full['clean'].mean())*1000),all_branches_common_support_power1_x1000=float(abs(common[b].mean()-common['clean'].mean())*1000),SDR_common=float(10*np.log10((np.sum(c*c)+1e-20)/(np.sum((c-y)**2)+1e-20))),waveform_interpretation='unaligned diagnostic; no shifting or gain fitting')
        cz=c-c.mean(0);yz=y-y.mean(0);alpha=np.sum(cz*yz)/(np.sum(cz*cz)+1e-20);target=alpha*cz
        rec['SI_SDR_common']=float(10*np.log10((np.sum(target*target)+1e-20)/(np.sum((yz-target)**2)+1e-20)))
        rec['PCM16_roundtrip_max_error'],rec['original_out_of_range_fraction']=roundtrip(audio[b])
        sensitivity.append(rec)
        for offset in [2,12,22]:
            if (offset+3)*44100>n:continue
            sl=slice(offset*44100,(offset+3)*44100);k,corr=lag(c[sl],y[sl]);lags.append(dict(sample_id=sid,branch=b,offset_seconds=offset,lag_samples=k,correlation=corr))
    # Known masks refer only to these synthetic signals, never to the original benchmark inputs.
    c=audio['clean'];peak=abs(c).max();z=c/peak if peak else c
    ref=flat(z.mean(1))
    for threshold in [.25,.5,.75]:
        mask=abs(z)>threshold;y=np.clip(z,-threshold,threshold);err=(y-z)**2
        synth.append(dict(sample_id=sid,threshold=threshold,mask_fraction=float(mask.mean()),clipped_region_mse=float(err[mask].mean()) if mask.any() else None,reliable_region_mse=float(err[~mask].mean()),power1_x1000=float(abs(flat(y.mean(1)).mean()-ref.mean())*1000),purpose='metric response fixture, no SonicMaster inference'))
    print('SUPPLEMENT',sid,flush=True)
def csvout(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
csvout('common_support.csv',sensitivity);csvout('synthetic_mask_scores.csv',synth);csvout('lag_windows.csv',lags);np.savez_compressed(out/'frame_diagnostics_smoke12.npz',**frame_data)
assert all(r['reliable_region_mse']==0 for r in synth)
fixtures={}
t=np.arange(44100)/44100
for name,y in [('silence',np.zeros_like(t)),('sine',.8*np.sin(2*np.pi*440*t)),('clipped_sine',np.clip(.8*np.sin(2*np.pi*440*t),-.3,.3))]:
    p=abs(librosa.stft(y,n_fft=2048,hop_length=512));a=librosa.feature.spectral_flatness(S=p,power=2);b=librosa.feature.spectral_flatness(S=p*p,power=1)
    assert np.isfinite(a).all() and np.max(abs(a-b))<1e-10
    fixtures[name]=dict(mean_flatness=float(b.mean()),self_error=0,M_P_max_error=float(abs(a-b).max()))
environment=dict(python=platform.python_version(),platform=platform.platform(),packages={p:importlib.metadata.version(p) for p in ['numpy','scipy','librosa','soundfile']})
(out/'environment.json').write_text(json.dumps(environment,indent=2));(out/'fixtures.json').write_text(json.dumps(fixtures,indent=2));(out/'status.json').write_text(json.dumps(dict(status='complete',smoke=12,synthetic_pairs=36,lag_windows=len(lags),original_211_scores_unchanged=True)))
print('COMPLETE supplement smoke12; waveform numbers remain diagnostic')
