from pathlib import Path
import os,sys,io,json,time,zipfile,hashlib,shutil,random,math
import numpy as np,pandas as pd,soundfile as sf
from scipy import signal
SR=44100;EPS=1e-12;SEED=20261211;IR_PATH=''
def rms(x):return float(np.sqrt(np.mean(np.square(x,dtype=np.float64))))
def db(x):return 20*np.log10(max(float(x),EPS))
def ratio(a,b):return db(a)-db(b)
def frames(x,n=2048,hop=512):
 return np.lib.stride_tricks.sliding_window_view(x,n,axis=-1)[:,::hop,:]
def features(x):
 # Spectral, envelope, stereo and modulation descriptors; not a classifier.
 f,t,z=signal.stft(x,fs=SR,nperseg=2048,noverlap=1536,axis=-1,boundary=None,padded=False)
 p=np.abs(z)**2;power=p.mean(axis=(0,2));total=power.sum(); bands=[(0,80),(80,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,22051)]
 b=np.array([power[(f>=lo)&(f<hi)].sum()/max(total,EPS) for lo,hi in bands]); env=np.sqrt(p.sum(1)+EPS); ed=20*np.log10(env+EPS); onset=np.maximum(np.diff(np.log1p(1000*np.sqrt(p)),axis=-1),0).mean(axis=(0,1)); flat=np.exp(np.log(p+EPS).mean(axis=1))/(p.mean(axis=1)+EPS); mod=np.abs(np.fft.rfft(env-env.mean(-1,keepdims=True),axis=-1))**2;mf=np.fft.rfftfreq(env.shape[-1],512/SR);mb=np.array([mod[:,(mf>=lo)&(mf<hi)].sum() for lo,hi in [(0.1,1),(1,2),(2,4),(4,8),(8,16),(16,32)]]);mb/=max(mb.sum(),EPS)
 peak=float(np.max(np.abs(x))); mid=(x[0]+x[1])/2;side=(x[0]-x[1])/2
 # flat runs near either channel's peak, useful for below-full-scale clipping
 near=np.abs(x)>=.98*np.max(np.abs(x),axis=1,keepdims=True);plateau=float(np.mean(near[:,1:]&near[:,:-1]&(np.abs(np.diff(x,axis=-1))<1e-6))) if peak>EPS else 0.
 d=dict(rms=rms(x),rms_dB=db(rms(x)),peak=peak,crest_dB=ratio(peak,rms(x)),clip_fraction=float(np.mean(np.abs(x)>=.999)),plateau_fraction=plateau,side_mid_ratio=rms(side)/max(rms(mid),EPS),side_mid_dB=ratio(rms(side),rms(mid)),stereo_corr=float(np.corrcoef(x)[0,1]) if min(x.std(-1))>EPS else np.nan,env_std=float(env.std(axis=-1).mean()),env_dB_std=float(ed.std(axis=-1).mean()),env_range_dB=float(np.percentile(ed,95)-np.percentile(ed,10)),onset_mean=float(onset.mean()),flatness=float(flat.mean()),centroid_Hz=float((f*power).sum()/max(total,EPS)))
 d.update({f'band_{i}':float(v) for i,v in enumerate(b)});d.update({f'mod_{i}':float(v) for i,v in enumerate(mb)})
 return d
BANDS=[(0,80),(80,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,22051)]
EQ={'brightness':[6,7],'darkness':[6,7],'airiness':[7],'boominess':[0,1],'muddiness':[2,3],'warmth':[1,2],'vocals':[3,4,5],'clarity':[5,6,7]}
KINDS=list(EQ)+['microphone','xband','compression','punch','small_room','big_room','mixed_room','real_room','clipping','volume','destereo']
GROUP={k:('EQ' if k in EQ or k in ['microphone','xband'] else 'Dynamics' if k in ['compression','punch'] else 'Reverb' if 'room' in k else 'Amplitude' if k in ['volume','clipping'] else 'Stereo') for k in KINDS}
def errors(a,g):
 b=np.array([a[f'band_{i}'] for i in range(8)]);c=np.array([g[f'band_{i}'] for i in range(8)]);m=np.array([a[f'mod_{i}'] for i in range(6)]);n=np.array([g[f'mod_{i}'] for i in range(6)])
 e={k:abs(b[ids].sum()-c[ids].sum()) for k,ids in EQ.items()};e.update(microphone=1-float(np.clip(b@c/max(np.linalg.norm(b)*np.linalg.norm(c),EPS),-1,1)),compression=abs(a['env_std']-g['env_std']),punch=abs(a['onset_mean']-g['onset_mean']),clipping=abs(a['flatness']-g['flatness']),volume=abs(a['rms']-g['rms']),destereo=abs(a['side_mid_ratio']-g['side_mid_ratio']));e['xband']=e['microphone'];e.update({k:float(np.linalg.norm(m-n)) for k in KINDS if 'room' in k});return e

from scipy import ndimage
PROMPTS={'brightness':'Restore natural tonal balance and remove excessive brightness.','darkness':'Restore treble detail and natural brightness.','airiness':'Restore natural high-frequency air.','boominess':'Reduce excessive bass boom.','muddiness':'Reduce low-mid muddiness.','warmth':'Restore natural warmth and tonal balance.','vocals':'Restore balanced vocal frequencies.','clarity':'Restore clarity and missing high-frequency detail.','microphone':'Correct microphone coloration.','xband':'Correct the tonal imbalance and restore a natural frequency balance without changing the musical content.','compression':'Restore natural dynamics and reduce excessive compression.','punch':'Restore transient punch.','small_room':'Reduce small room reverberation.','big_room':'Reduce large room reverberation.','mixed_room':'Reduce excess reverberation.','real_room':'Remove room reverberation while preserving music.','clipping':'Repair clipping distortion.','volume':'Restore natural volume.','destereo':'Restore a natural stereo image.','clean':'Preserve this clean recording without unnecessary changes.','mixed2':'Correct tonal imbalance and restore natural dynamics.','mixed3':'Restore natural volume and stereo image and repair clipping.'}
def filt(x,kind,hz,order=3):return signal.sosfilt(signal.butter(order,hz,btype=kind,fs=SR,output='sos'),x,axis=-1).astype(np.float32)
def degrade(g,k,sev,seed):
 rng=np.random.default_rng(seed);x=g.copy();s=int(sev);params={}
 if k=='clean':return x,params
 if k=='mono':
  m=x.mean(0);return np.stack([m,m]).astype(np.float32),dict(side_scale=0.)
 if k in ['mixed2','mixed3']:
  types=['muddiness','compression'] if k=='mixed2' else ['clipping','destereo','volume']; pp=[]
  for j,v in enumerate(types):x,p=degrade(x,v,s,seed+j+1);pp.append(dict(kind=v,**p))
  return x,dict(components=pp)
 if k=='volume':
  gain=float([-6,-18,-36][s-1]+rng.uniform(-1,1));x*=10**(gain/20);params=dict(gain_dB=gain)
 elif k=='clipping':
  # Quantile-based symmetric hard clipping; no gain compensation.
  th=float(np.quantile(np.abs(x),[.995,.95,.80][s-1]));x=np.clip(x,-th,th);params=dict(threshold=th,clipped_fraction=float(np.mean(np.abs(g)>th)))
 elif k=='destereo':
  scale=[.65,.30,.12][s-1];m=x.mean(0);side=(x[0]-x[1])/2*scale;x=np.stack([m+side,m-side]);params=dict(side_scale=scale)
 elif k in ('compression','punch'):
  # smoothed envelope-dependent gain; attenuation of transient peaks for punch.
  env=np.sqrt(ndimage.uniform_filter1d(np.mean(x*x,axis=0),size=int(SR*(.025 if k=='compression' else .003))) .clip(0)+1e-12)
  slow=ndimage.uniform_filter1d(env,size=int(.08*SR));th=float(np.quantile(env,.6));rat=[2,4,10][s-1]
  gain=np.minimum(1,(np.maximum(env,EPS)/max(th,EPS))**(1/rat-1)) if k=='compression' else np.minimum(1,(np.maximum(env,EPS)/np.maximum(slow,EPS))**(-[.3,.7,1.2][s-1]))
  x*=gain;params=dict(ratio=rat,threshold=th,attack_proxy_ms=25 if k=='compression' else 3)
 elif k=='clarity':
  hz=[8000,4000,2000][s-1];x=filt(x,'lowpass',hz);params=dict(cutoff=hz)
 elif k in ('microphone','xband'):
  lo=[70,180,350][s-1];hi=[12000,6500,3200][s-1];x=filt(x,'bandpass',[lo,hi]);params=dict(low=lo,high=hi)
  if k=='xband':
   for i,(lo,hi) in enumerate([(100,300),(700,1800),(3000,7000)]):
    delta=float(rng.choice([-1,1])*[3,6,10][s-1]);x=x+(10**(delta/20)-1)*filt(x,'bandpass',[lo,hi]);params[f'band_{i}_dB']=delta
 elif k in EQ:
  specs={'brightness':('highpass',4000,1),'darkness':('highpass',4000,-1),'airiness':('highpass',9000,-1),'boominess':('lowpass',180,1),'muddiness':('bandpass',[250,700],1),'warmth':('bandpass',[100,400],-1),'vocals':('bandpass',[500,3000],-1)}
  typ,hz,sign=specs[k];delta=sign*[3,6,12][s-1];x=x+(10**(delta/20)-1)*filt(x,typ,hz);params=dict(filter=typ,frequency=hz,gain_dB=delta)
 elif 'room' in k:
  wet=[.15,.35,.65][s-1]
  if k=='real_room':
   assert IR_PATH,'real_room requires measured IR WAV';ir,fs=sf.read(IR_PATH,dtype='float32',always_2d=True);assert fs==SR and len(ir)>0;ir=ir.T;ir=np.repeat(ir,2,axis=0) if ir.shape[0]==1 else ir;assert ir.shape[0]==2 and np.isfinite(ir).all();params=dict(ir_path=IR_PATH,ir_sha256=hashlib.sha256(Path(IR_PATH).read_bytes()).hexdigest())
  else:
   rt={'small_room':.35,'big_room':1.4,'mixed_room':.8}[k]*[.65,1,1.5][s-1];tt=np.arange(int(SR*rt*1.3))/SR;ir=rng.normal(size=(2,len(tt)))*np.exp(-6.91*tt/rt);ir[:,:int(.008*SR)]=0;params=dict(rt60_proxy=rt)
  ir=ir/np.maximum(np.sqrt((ir*ir).sum(-1,keepdims=True)),EPS); rev=np.stack([signal.fftconvolve(x[c],ir[c],mode='full')[:x.shape[-1]] for c in range(2)]);x=(1-wet)*x+wet*rev;params['wet']=wet
 else:raise ValueError(k)
 # Prevent accidental hard clipping from EQ/reverb; record any necessary attenuation.
 peak=float(np.max(np.abs(x)));gain=min(1.,.999/max(peak,EPS)) if k!='clipping' else 1.;x=(x*gain).astype(np.float32);params['headroom_gain']=gain;assert x.shape==g.shape and np.isfinite(x).all();return x,params

PROMPTS['mono']=PROMPTS['destereo'];GROUP['mono']='Stereo'
