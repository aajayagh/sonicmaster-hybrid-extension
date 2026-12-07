"""Diagnostic features, not listening verdicts. All times refer to the output WAV."""
import hashlib
import io
import json
import os
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):
    os.environ[k] = '1'
import numpy as np
import soundfile as sf
from scipy import signal, ndimage

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'artifacts/15_audio_triage_20261111'
VERSION = 'triage-v1.0'
CONFIG = {
    'version':VERSION, 'sample_rate':44100, 'frame_ms':10,
    'near_full_scale':0.999, 'clipped_run_min_samples':4,
    'gap_dbfs':-85, 'gap_min_ms':10, 'gap_max_ms':500,
    'gap_context_dbfs':-45, 'level_window_s':0.5,
    'pair_window_s':1.0, 'pair_hop_s':0.5,
    'spectral_fft':2048, 'spectral_hop':441, 'spectral_bands':48,
    'spectral_floor_db':-80, 'spectral_flag_db':8,
    'essentia_click_db':35, 'essentia_frame':1024, 'essentia_hop':512,
    'max_alignment_ms':200, 'alignment_min_corr':0.6,
    'alignment_min_gain':0.05, 'max_events_per_type':20,
    'note':'Frozen engineering thresholds, not calibrated probabilities or perceptual ground truth.'}

def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    temp.replace(path)

def load_audio(asset):
    raw=(ROOT/asset['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=asset['sha256']:
        raise ValueError('Audio SHA256 mismatch: '+asset['path'])
    y,sr=sf.read(io.BytesIO(raw),dtype='float32',always_2d=True)
    if sr!=44100 or y.shape[1]!=2 or not np.isfinite(y).all():
        raise ValueError('Unexpected WAV format or nonfinite data')
    return y,sr

def runs(mask):
    transitions=np.diff(np.r_[False,mask,False].astype(np.int8))
    return list(zip(np.flatnonzero(transitions==1),np.flatnonzero(transitions==-1)))

def db(x, floor=-120):
    return np.maximum(20*np.log10(np.maximum(x,1e-12)),floor)

def rms(y):
    return float(np.sqrt(np.mean(np.square(y,dtype=np.float64))))

def frames(y, sr=44100, ms=10):
    size=round(sr*ms/1000); n=len(y)//size
    return y[:n*size].reshape(n,size,y.shape[1])

def envelope(y, sr=44100):
    f=frames(y,sr)
    return np.sqrt(np.mean(f*f,axis=(1,2))+1e-16)

def event(kind,start,end,value,channel=None,details=None):
    return {'kind':kind,'start':round(float(start),6),'end':round(float(end),6),
            'value':round(float(value),5),'channel':channel,'details':details or {}}

def merge_events(events,gap=0.03):
    result=[]
    for e in sorted(events,key=lambda e:(e['kind'],str(e['channel']),e['start'])):
        if result and result[-1]['kind']==e['kind'] and result[-1]['channel']==e['channel'] and e['start']<=result[-1]['end']+gap:
            result[-1]['end']=max(result[-1]['end'],e['end']); result[-1]['value']=max(result[-1]['value'],e['value'])
        else:
            result.append(dict(e))
    return result

def technical(y,sr=44100,with_essentia=False):
    events=[]; f=frames(y,sr); energy=np.sqrt(np.mean(f*f,axis=1)+1e-20)
    t=(np.arange(len(f))+.5)*.01
    peak=float(np.max(np.abs(y))); duration=len(y)/sr
    clipped_count=0; gap_count=0
    for ch in range(y.shape[1]):
        x=y[:,ch]
        for a,b in runs(np.abs(x)>=CONFIG['near_full_scale']):
            if b-a>=CONFIG['clipped_run_min_samples']:
                clipped_count+=1; events.append(event('clip_plateau',a/sr,b/sr,(b-a)/sr*1000,ch))
        # Exact/near silence bounded on both sides by audible audio; natural pauses remain a confound.
        for a,b in runs(db(energy[:,ch])<CONFIG['gap_dbfs']):
            if a<5 or b+5>=len(f) or not 1<=b-a<=50:
                continue
            context=min(float(db(np.median(energy[a-5:a,ch]))),float(db(np.median(energy[b:b+5,ch]))))
            if context>CONFIG['gap_context_dbfs']:
                gap_count+=1; events.append(event('gap_candidate',a*.01,b*.01,context-CONFIG['gap_dbfs'],ch))
    # Stereo metrics are kept separate from mono perceptual metrics.
    l,r=f[:,:,0],f[:,:,1]
    product=np.mean(l*r,axis=1)
    corr=np.clip(product/(np.sqrt(np.mean(l*l,axis=1)*np.mean(r*r,axis=1))+1e-12),-1,1)
    active=db(np.sqrt(np.mean(f*f,axis=(1,2))+1e-20))>-50
    for a,b in runs((corr<-.75)&active):
        if b-a>=20:
            events.append(event('negative_stereo_correlation',a*.01,b*.01,float(-np.mean(corr[a:b]))))
    levels=db(np.sqrt(np.mean(f*f,axis=(1,2))+1e-20))
    smooth=ndimage.uniform_filter1d(levels,size=50,mode='nearest')
    delta=smooth[50:]-smooth[:-50]
    for a,b in runs((np.abs(delta)>12)&(smooth[50:]>-50)&(smooth[:-50]>-50)):
        k=a+int(np.argmax(np.abs(delta[a:b])))
        events.append(event('level_change_candidate',k*.01,(k+50)*.01,abs(delta[k]),details={'signed_db':float(delta[k])}))
    ess_count=0
    if with_essentia:
        import essentia.standard as es
        # Both channels analyzed independently; no anti-phase cancellation through downmix.
        for ch in range(2):
            click=es.ClickDetector(frameSize=1024,hopSize=512,sampleRate=sr,detectionThreshold=35)
            for frame in es.FrameGenerator(np.ascontiguousarray(y[:,ch]),frameSize=1024,hopSize=512,startFromZero=True):
                starts,ends=click(frame)
                for a,b in zip(starts,ends):
                    ess_count+=1
                    events.append(event('essentia_click',a,b,max(float(b-a)*1000,0.01),ch))
    events=merge_events(events)
    counts={k:sum(e['kind']==k for e in events) for k in sorted({e['kind'] for e in events})}
    # Avoid an unbounded review report while preserving total detector counts.
    kept=[]
    for k in counts:
        kept += sorted([e for e in events if e['kind']==k],key=lambda e:e['value'],reverse=True)[:CONFIG['max_events_per_type']]
    summary={'duration':duration,'sample_peak':peak,'rms_dbfs':float(db(rms(y))),
        'near_full_scale_fraction':float(np.mean(np.abs(y)>=.999)),
        'clip_runs':clipped_count,'gap_runs':gap_count,'essentia_raw_clicks':ess_count,
        'event_counts':counts,'dc_offset':np.mean(y,axis=0).astype(float).tolist()}
    return summary,kept,{'time':t,'rms_db':levels,'correlation':corr}

def spectral(y,sr=44100):
    # Average channel POWER, never waveform downmix: stereo anti-phase remains visible.
    power=[]
    for ch in range(2):
        f,t,z=signal.stft(y[:,ch],fs=sr,window='hann',nperseg=2048,noverlap=2048-441,boundary=None,padded=False)
        power.append(np.abs(z)**2)
    p=(power[0]+power[1])*.5
    edges=np.geomspace(43,20000,49)
    bands=[]
    for lo,hi in zip(edges[:-1],edges[1:]):
        ix=(f>=lo)&(f<hi)
        if not ix.any(): ix[np.argmin(np.abs(f-np.sqrt(lo*hi)))]=True
        bands.append(np.mean(p[ix],axis=0))
    band=np.maximum(10*np.log10(np.maximum(np.array(bands),1e-12)),-120)
    return t,band,np.sqrt(edges[:-1]*edges[1:])

def alignment(ref,out):
    a,b=envelope(ref),envelope(out)
    n=min(len(a),len(b)); a=np.log(np.maximum(a[:n],1e-6));b=np.log(np.maximum(b[:n],1e-6))
    a=a-a.mean();b=b-b.mean()
    def similarity(lag):
        x,z=(a[:n-lag],b[lag:]) if lag>=0 else (a[-lag:],b[:n+lag])
        return float(np.dot(x,z)/(np.linalg.norm(x)*np.linalg.norm(z)+1e-12))
    scores=[similarity(k) for k in range(-20,21)]; best=int(np.argmax(scores))-20
    return {'estimated_lag_ms':best*10,'correlation':scores[best+20],
            'zero_lag_correlation':scores[20],'confident':scores[best+20]>=.6 and scores[best+20]-scores[20]>=.05,
            'applied':False,'note':'Envelope diagnostic only; displayed audio and features retain original timing.'}

def compare(clean,inp,out,sr=44100):
    n=min(map(len,[clean,inp,out])); c,i,o=clean[:n],inp[:n],out[:n]
    ts,sc,freq=spectral(c,sr); _,si,_=spectral(i,sr); _,so,_=spectral(o,sr)
    # One fixed whole-clip gain per branch for timbre diagnostics. Raw data also retained.
    gi=float(db(rms(c))-db(rms(i)));go=float(db(rms(c))-db(rms(o)))
    di=si+gi-sc; do=so+go-sc; mask=sc>-80
    def error(d):
        return np.sum(np.abs(d)*mask,axis=0)/np.maximum(mask.sum(axis=0),1)
    ei,eo=error(di),error(do)
    env={k:db(envelope(y)) for k,y in [('clean',c),('input',i),('sonicmaster',o)]}
    events=[]; windows=[]
    for start in np.arange(0,max(n/sr-1,0)+1e-6,.5):
        ix=(ts>=start)&(ts<start+1)
        if not ix.any(): continue
        ec=float(np.mean(eo[ix])); ic=float(np.mean(ei[ix])); worsening=ec-ic
        # Gate silence; otherwise noise-floor bins dominate pairwise distances.
        active=float(np.mean(mask[:,ix]))>.15
        windows.append({'start':round(float(start),3),'end':round(float(start+1),3),
                        'spectral_out_db':ec,'spectral_input_db':ic,'spectral_worsening_db':worsening,'active':active})
        if active and ec>8 and worsening>2:
            events.append(event('spectral_regression',start,start+1,worsening,details={'out_error_db':ec,'input_error_db':ic}))
    eclean=env['clean']; eout=env['sonicmaster']+go
    peaks,_=signal.find_peaks(eclean,prominence=5,distance=20)
    for k in peaks:
        if k<5 or k+20>=len(eclean) or eclean[k]<-45: continue
        # Max near the onset tolerates small frame offsets. This is a level-normalized envelope cue.
        attack=float(np.max(eout[k-2:k+3])-np.max(eclean[k-2:k+3]))
        if attack<-4:
            events.append(event('transient_attenuation',max(0,k*.01-.05),k*.01+.15,-attack))
        # Only assess tails when the reference is actually decaying.
        decay=float(eclean[k]-np.median(eclean[k+5:k+20]))
        excess=float(np.median(eout[k+5:k+20]-eclean[k+5:k+20]))
        if decay>8 and excess>5:
            events.append(event('excess_decay_energy',k*.01+.05,k*.01+.2,excess))
    events=merge_events(events)
    kept=[]
    for kind in sorted({e['kind'] for e in events}):
        kept+=sorted([e for e in events if e['kind']==kind],key=lambda e:e['value'],reverse=True)[:20]
    return {'common_duration':n/sr,'omitted_tail_seconds':{'clean':(len(clean)-n)/sr,'input':(len(inp)-n)/sr,'sonicmaster':(len(out)-n)/sr},
            'diagnostic_gain_db':{'input':gi,'sonicmaster':go},'alignment':alignment(c,o),
            'spectral_mean_db':{'input':float(np.mean(ei)),'sonicmaster':float(np.mean(eo))},
            'windows':windows,'events':kept}, {'time':ts,'freq':freq,'clean':sc,'input':si,'sonicmaster':so,
                                          'delta_output_matched':do,'delta_input_matched':di}

def scan_one(row):
    import time
    started=time.time()
    y,sr=load_audio(row['assets']['sonicmaster'])
    tech,events,timeline=technical(y,sr,with_essentia=True)
    result={'version':VERSION,'sample_id':row['sample_id'],'source_id':row['source_id'],
            'hashes':{k:a['sha256'] for k,a in row['assets'].items()},'technical':tech,'events':events}
    refs={k:load_audio(row['assets'][k])[0] for k in ['clean','input']}
    result['reference_technical']={k:technical(v,sr)[0] for k,v in refs.items()}
    comparison,spectra=compare(refs['clean'],refs['input'],y,sr)
    result['comparison']=comparison
    # Existing defects in clean/input must not be attributed to processing automatically.
    for e in events:
        if e['kind']=='clip_plateau':
            e['details']['reference_clip_runs']={k:v['clip_runs'] for k,v in result['reference_technical'].items()}
        if e['kind']=='gap_candidate':
            e['details']['reference_gap_runs']={k:v['gap_runs'] for k,v in result['reference_technical'].items()}
    result['elapsed_seconds']=time.time()-started
    save(OUT/'samples'/f"{row['sample_id']}.json",result)
    return {'sample_id':row['sample_id'],'seconds':result['elapsed_seconds'],'events':len(events)+len(comparison['events'])}
