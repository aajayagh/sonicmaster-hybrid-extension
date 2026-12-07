import os
"""Exploratory matched overlap/control diagnostics; no signal fitting."""
from pathlib import Path
import json,csv
import numpy as np,soundfile as sf,pyloudnorm as pyln
from scipy.signal import stft,find_peaks
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';D=Path(os.environ.get('SONIC_JOIN_DATA',str(O/'download/join_smoke')));A=Path(os.environ.get('SONIC_JOIN_ANALYSIS',str(O/'analysis')));SR=44100
meter=pyln.Meter(SR);maps=json.loads((D/'chunk_map.json').read_text())
def loud(y):
    z=y.copy()
    for stage in meter._filters.values():
        for ch in range(2):z[:,ch]=stage.apply_filter(z[:,ch])
    cs=np.r_[0,np.cumsum(np.sum(z*z,axis=1))];starts=np.arange(0,len(y)-3*SR+1,4410);power=(cs[starts+3*SR]-cs[starts])/(3*SR)
    return starts/SR+1.5,-.691+10*np.log10(np.maximum(power,1e-20))
def spec(y):
    _,t,z=stft(y.astype('float32'),fs=SR,nperseg=2048,noverlap=1536,window='hann',boundary='zeros',padded=True)
    return t,abs(z)*1024
def local_average(t,v,centers):
    cs=np.r_[0,np.cumsum(v,dtype='float64')];a=np.searchsorted(t,centers-1.5);b=np.searchsorted(t,centers+1.5)
    return (cs[b]-cs[a])/np.maximum(b-a,1)
def write_csv(path,rows):
    if not rows:return
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
scores=[];pairs=[];windows=[];match_stats=[]
for sid in sorted({m['source_id'] for m in maps}):
    c,sr=sf.read(D/'audio'/f'{sid}_clean.wav',always_2d=True);assert sr==SR
    x,_=sf.read(D/'audio'/f'{sid}_input.wav',always_2d=True);t,lc=loud(c);duration=len(c)/SR
    ts,mag=spec(c.mean(1));flux=np.r_[0,np.mean(np.maximum(np.diff(mag,axis=1),0),axis=0)];del mag
    threshold=np.median(flux)+2*np.median(abs(flux-np.median(flux)))
    peaks,_=find_peaks(flux,height=threshold,distance=int(np.ceil(.1*SR/512)));onsets=ts[peaks]
    onset_count=np.searchsorted(onsets,t+1.5)-np.searchsorted(onsets,t-1.5)
    clean_logs=[]
    for ch in range(2):
        ts,mag=spec(c[:,ch]);clean_logs.append(20*np.log10(np.maximum(mag,1e-7)))
    for shift in [0,5]:
        ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==shift],key=lambda m:m['index'])
        overlap=np.zeros(len(t),bool);touches=np.zeros(len(t),bool)
        for prev,m in zip(ms[:-1],ms[1:]):
            start=m['input_start']/SR-shift;end=(prev['input_start']+prev['decoded_frames'])/SR-shift
            overlap|=(t-1.5>=start)&(t+1.5<=end)
            touches|=(t+1.5>start)&(t-1.5<end)
        valid=(lc>-60)&(t-1.5>=35)&(t+1.5<=duration-35)
        target=np.flatnonzero(valid&overlap);available=set(np.flatnonzero(valid&~touches).tolist());matched=[]
        for i in target:
            choices=np.array(sorted(available),dtype=int)
            if not len(choices):break
            dl=abs(lc[choices]-lc[i]);dn=abs(onset_count[choices]-onset_count[i]);ok=(dl<=2)&(dn<=2)
            if not ok.any():continue
            ids=choices[ok];dist=(dl[ok]/2)**2+(dn[ok]/2)**2;j=int(ids[np.argmin(dist)]);available.remove(j);matched.append((int(i),j))
        ii=np.array([a for a,b in matched],int);jj=np.array([b for a,b in matched],int)
        match_stats.append(dict(source_id=sid,shift=shift,target_windows=len(target),matched_windows=len(matched),coverage=len(matched)/max(len(target),1),mean_abs_clean_loudness_difference=float(np.mean(abs(lc[ii]-lc[jj]))) if len(ii) else None,mean_abs_onset_count_difference=float(np.mean(abs(onset_count[ii]-onset_count[jj]))) if len(ii) else None))
        for i,j in matched:pairs.append(dict(source_id=sid,shift=shift,overlap_center_seconds=float(t[i]),control_center_seconds=float(t[j]),clean_loudness_difference=float(lc[i]-lc[j]),clean_onset_count_difference=int(onset_count[i]-onset_count[j])))
        for branch in ['input','vae','sonicmaster']:
            y=x if branch=='input' else sf.read(A/f'{sid}_shift{shift}_{branch}_anchored.wav',always_2d=True)[0]
            assert y.shape==c.shape
            _,ly=loud(y);e=ly-lc;frame_error=np.zeros(len(ts))
            for ch in range(2):
                _,mag=spec(y[:,ch]);frame_error+=np.mean(abs(20*np.log10(np.maximum(mag,1e-7))-clean_logs[ch]),axis=0)/2
            se=local_average(ts,frame_error,t);keep=valid
            row=dict(source_id=sid,shift=shift,branch=branch,method='input_timeline_anchored_weighted_overlap_add' if branch!='input' else 'unchanged_input',matched_n=len(ii),overlap_loudness_mae=float(abs(e[ii]).mean()) if len(ii) else None,control_loudness_mae=float(abs(e[jj]).mean()) if len(ii) else None,D_song_lu=float(np.mean(abs(e[ii])-abs(e[jj]))) if len(ii) else None,D_spectral_db=float(np.mean(se[ii]-se[jj])) if len(ii) else None,p95_internal_loudness_error_lu=float(np.percentile(abs(e[keep]),95)),internal_spectral_mae_db=float(se[keep].mean()),integrated_lufs=float(meter.integrated_loudness(y)),clean_integrated_lufs=float(meter.integrated_loudness(c)),sample_peak=float(abs(y).max()),out_of_range_fraction=float(np.mean(abs(y)>1)),listening='pending',waveform_alignment='VAE local lag checked; no sample-exact SonicMaster alignment claim')
            scores.append(row)
            for k in np.flatnonzero(valid):windows.append(dict(source_id=sid,shift=shift,branch=branch,time_seconds=float(t[k]),clean_lufs=float(lc[k]),loudness_error_lu=float(e[k]),spectral_error_db=float(se[k]),overlap=bool(overlap[k]),control_eligible=bool(not touches[k])))
            print(sid,shift,branch,'D',row['D_song_lu'],'matches',len(ii),flush=True)
write_csv(A/'boundary_vs_control.csv',scores);write_csv(A/'matched_pairs.csv',pairs);write_csv(A/'matched_window_scores.csv',windows)
(A/'matching_coverage.json').write_text(json.dumps(match_stats,indent=2));(A/'matched_summary.json').write_text(json.dumps(scores,indent=2))
print('COMPLETE exploratory smoke matched diagnostics',flush=True)
