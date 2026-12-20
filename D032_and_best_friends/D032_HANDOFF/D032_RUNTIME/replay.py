"""D030 matched replay, extracted from verified D029 FIX2. No test track reads."""
import os,sys,json,hashlib,math,random,io,time
from pathlib import Path
import numpy as np,pandas as pd,soundfile as sf,torch,torchaudio
import torch.nn as nn
import torch.nn.functional as F
from scipy import signal,ndimage
from scipy.fft import rfft,irfft,rfftfreq
from scipy.signal import correlate,correlation_lags
from scipy.ndimage import gaussian_filter1d,uniform_filter1d,maximum_filter1d
from skimage.metrics import structural_similarity
SR=44100;EPS=1e-12;FEATURE_NAMES=[];SEED=20261211
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def readj(p):return json.loads(Path(p).read_text())
def si(a,b,center=False):
    a=np.asarray(a,dtype=np.float64).ravel(); b=np.asarray(b,dtype=np.float64).ravel()
    if center: a=a-a.mean(); b=b-b.mean()
    if np.dot(a,a)<EPS or np.dot(b,b)<EPS: return np.nan
    p=np.dot(a,b)/np.dot(b,b)*b; e=np.dot(a-p,a-p)
    return float(10*np.log10(np.dot(p,p)/max(e,EPS))) if e>EPS else float('inf')
def rms_np(a): return np.sqrt(np.mean(np.square(a,dtype=np.float64)))
def db_ratio(a,b): return 20*np.log10(max(a,EPS)/max(b,EPS))
def stereo_ratio(a): return db_ratio(rms_np(a[0]-a[1]),rms_np(a[0]+a[1]))
def stereo_corr(a): return float(np.corrcoef(a)[0,1]) if min(a.std(axis=1))>EPS else np.nan
mel=torchaudio.functional.melscale_fbanks(1025,0.,SR/2,128,SR,norm=None,mel_scale='htk').T.contiguous()
def stft(a,n):
    return torch.stft(torch.from_numpy(np.ascontiguousarray(a,dtype=np.float32)),n,n//4,window=torch.hann_window(n,dtype=torch.float32),return_complex=True)
def calc(y,x):
    y=np.asarray(y,dtype=np.float32); x=np.asarray(x,dtype=np.float32)
    LENGTH=x.shape[-1]; starts=list(range(0,LENGTH,2*SR)); assert y.shape==x.shape and np.isfinite(y).all()
    mse=float(np.mean(np.square(y-x,dtype=np.float64))); power=float(np.mean(np.square(x,dtype=np.float64)))
    row=dict(MSE=mse,NMSE=mse/max(power,EPS),SI_SDR=si(y,x),SI_SDR_centered=si(y,x,True),SDR_dB=float(10*np.log10(power/max(mse,EPS))) if mse>EPS else float('inf'),RMS_dB=db_ratio(rms_np(y),rms_np(x)),peak=float(np.max(np.abs(y))),clip_fraction=float(np.mean(np.abs(y)>1)),stereo_side_mid_error_dB=abs(stereo_ratio(y)-stereo_ratio(x)),stereo_corr_error=abs(stereo_corr(y)-stereo_corr(x)))
    row['RMS_abs_dB']=abs(row['RMS_dB']); mr=[]; lsd=[]; mss=[]; pn=np.zeros(4); pdn=np.zeros(4)
    for n in (512,1024,2048):
        diff2=ref2=logsum=0.; count=0
        for ch in range(2):
            Y=stft(y[ch],n); X=stft(x[ch],n); A=Y.abs(); B=X.abs()
            diff2+=float((A-B).square().sum()); ref2+=float(B.square().sum()); logsum+=float((torch.log1p(A)-torch.log1p(B)).abs().sum()); count+=A.numel()
            if n==2048:
                hz=torch.arange(1025)*SR/n
                for j,(lo,hi) in enumerate([(0,250),(250,2000),(2000,8000),(8000,22051)]):
                    mask=(hz>=lo)&(hz<hi); w=B[mask].square(); pn[j]+=float(((1-torch.cos(Y[mask].angle()-X[mask].angle()))*w).sum()); pdn[j]+=float(w.sum())
                dba=20*torch.log10((A/1024).clamp_min(1e-5)); dbb=20*torch.log10((B/1024).clamp_min(1e-5)); lsd.append(float((dba-dbb).square().mean(0).sqrt().mean()))
                ma=mel@A.square(); mb=mel@B.square(); ref=mb.max().clamp_min(EPS)
                ma=((10*torch.log10((ma/ref).clamp_min(1e-8))).clamp(-80,0)+80)/80; mb=((10*torch.log10((mb/ref).clamp_min(1e-8))).clamp(-80,0)+80)/80
                mss.append(float(structural_similarity(mb.numpy(),ma.numpy(),data_range=1.,gaussian_weights=True,sigma=1.5,use_sample_covariance=False)))
                del ma,mb,dba,dbb
            del X,Y,A,B
        mr.append(np.sqrt(diff2)/(np.sqrt(ref2)+1e-8)+logsum/count)
    row.update(MR_STFT=float(np.mean(mr)),LSD_dB=float(np.mean(lsd)),Mel_SSIM=float(np.mean(mss)))
    row.update({k:float(a/max(b,EPS)) for k,a,b in zip(['phase_low','phase_mid','phase_high','phase_HF'],pn,pdn)})
    # FFT lag search restricted to ±100 ms; raw metrics remain primary.
    a=y.mean(0); b=x.mean(0); maxlag=int(.1*SR)
    if rms_np(a)>1e-8 and rms_np(b)>1e-8:
        c=correlate(a,b,mode='full',method='fft'); mid=len(b)-1; lag=int(np.argmax(c[mid-maxlag:mid+maxlag+1])-maxlag)
        ya=y[:,max(lag,0):LENGTH+min(lag,0)]; xa=x[:,max(-lag,0):LENGTH-max(lag,0)]
        row.update(lag_samples=lag,lag_ms=1000*lag/SR,aligned_SI_SDR=si(ya,xa))
    else: row.update(lag_samples=np.nan,lag_ms=np.nan,aligned_SI_SDR=np.nan)
    # Crossfade start/end boundaries; error of local derivative RMS (10 ms radius).
    rad=int(.01*SR); bs=[s for s in starts[1:] if rad<s<LENGTH-rad]
    row['boundary_derivative_RMS_MAE_dB']=float(np.mean([abs(db_ratio(rms_np(np.diff(y[:,s-rad:s+rad],axis=-1)),rms_np(np.diff(x[:,s-rad:s+rad],axis=-1)))) for s in bs])) if bs else np.nan
    return row

def targets(k):return ['clipping','destereo','volume'] if k=='mixed3' else ['destereo'] if k=='mono' else [] if k=='clean' else [k]
def additional(y,g,x,k,params):
 s=lambda a:(a[0]-a[1])/2;m=lambda a:a.mean(0)
 nm=lambda a,b:float(np.mean((a-b)**2)/max(np.mean(b*b),EPS))
 env=lambda a:np.sqrt(np.mean(a.reshape(2,-1,441)**2,axis=-1)+EPS)
 e=env(y);ref=env(g);side=s(y);gs=s(g)
 mask=np.abs(g)>params.get('threshold',np.inf) if k=='clipping' else np.zeros_like(g,dtype=bool)
 return dict(side_NMSE=nm(side,gs),mid_NMSE=nm(m(y),m(g)),envelope_NMSE=nm(e,ref),envelope_dB_MAE=float(np.mean(np.abs(20*np.log10(e)-20*np.log10(ref)))),clipped_region_NMSE=nm(y[mask],g[mask]) if mask.any() else np.nan)

LOCK = {'brightness': 'SEQUENTIAL50', 'clarity': 'COPY', 'clean': 'COPY', 'clipping': 'PARALLEL50', 'compression': 'PARALLEL50', 'darkness': 'PARALLEL50', 'destereo': 'PARALLEL25', 'mixed3': 'PARALLEL50', 'mono': 'COPY', 'muddiness': 'SEQUENTIAL50', 'punch': 'SEQUENTIAL50', 'small_room': 'DSP_PRACTICAL', 'volume': 'DSP_PRACTICAL'}
def peak_guard(y):
 peak=max(float(np.max(np.abs(y))),float(np.max(np.abs(signal.resample_poly(y,4,1,axis=-1)))))
 gain=min(1.,10**(-1/20)/max(peak,EPS));return (y*gain).astype(np.float32),gain

def mastering_features(y,g):
 yp=float(np.max(np.abs(signal.resample_poly(y,4,1,axis=-1))))
 return dict(true_peak_dBTP=20*np.log10(max(yp,EPS)),crest_error_dB=abs(db_ratio(np.max(np.abs(y)),rms_np(y))-db_ratio(np.max(np.abs(g)),rms_np(g))))

import pyloudnorm as pyln
meter=pyln.Meter(SR)
def loudness(y):
 return float(meter.integrated_loudness(y.T.astype(np.float64)))
def extra(y,g):
 a=mastering_features(y,g); u,v=loudness(y),loudness(g);a.update(LUFS=u,LUFS_error=abs(u-v) if np.isfinite(u) and np.isfinite(v) else np.nan);return a


# All candidates are task-conditioned, never use GT or severity to generate output.
def mid_side(y): return (y[0]+y[1])*.5,(y[0]-y[1])*.5
def from_ms(m,s): return np.stack([m+s,m-s]).astype(np.float32)
def match_rms(y,ref): return np.asarray(y*np.clip(rms_np(ref)/max(rms_np(y),EPS),.25,4.),np.float32)
def smooth_band(y,lo,hi):
 f=rfftfreq(y.shape[-1],1/SR)
 def ramp(c): return .5-.5*np.cos(np.pi*np.clip((f-.8*c)/(.4*c),0,1))
 mask=(ramp(lo) if lo else 1.)*(1-ramp(hi) if hi<SR/2 else 1.)
 return irfft(rfft(y,axis=-1)*mask,n=y.shape[-1],axis=-1).astype(np.float32)
from scipy.ndimage import maximum_filter1d
CEILING=-1.; TARGET_LUFS=-14. # Explicit illustrative delivery target, not inferred GT.
def tf(y):
 return signal.stft(y,fs=SR,nperseg=1024,noverlap=768,axis=-1,boundary='zeros',padded=True)[2]
def itf(z,n):
 y=signal.istft(z,fs=SR,nperseg=1024,noverlap=768,time_axis=-1,freq_axis=-2,boundary=True)[1]
 assert y.shape[-1]>=n
 return y[...,:n].astype(np.float32)
def checked(y,ref):
 y=np.asarray(y,np.float32);assert y.shape==ref.shape and np.isfinite(y).all();return y
def modulation_vec(y):
 z=signal.stft(y.mean(0),fs=SR,nperseg=1024,noverlap=512)[2];a=abs(z);v=abs(np.fft.rfft(a-a.mean(-1,keepdims=True),axis=-1))[...,:20].ravel();return v/(np.linalg.norm(v)+1e-10)
BAND22={'brightness':(6000,SR/2),'darkness':(6000,SR/2),'clarity':(4000,SR/2),'airiness':(10000,SR/2),'boominess':(20,150),'warmth':(20,400),'vocals':(350,3500),'muddiness':(200,500)}
REVERB22={'small_room','big_room','mixed_room','real_rir'}
BALANCE_EDGES=[20,60,250,500,2000,4000,6000,10000,16000,20000]
def paper_feature(y,k):
 if k in BAND22 or k in ('xband','microphone'):
  f=rfftfreq(y.shape[-1],1/SR);p=np.mean(abs(rfft(y,axis=-1))**2,axis=0)
  def en(lo,hi):return float(p[(f>=lo)&(f<hi)].sum())
  if k in BAND22:return en(*BAND22[k])/max(float(p.sum()),EPS)
  b=np.array([en(a,b) for a,b in zip(BALANCE_EDGES,BALANCE_EDGES[1:])]);return b/max(b.sum(),EPS)
 if k in REVERB22:return modulation_vec(y)
 if k in ('mono','destereo'):return rms_np((y[0]-y[1])*.5)/max(rms_np(y.mean(0)),EPS)
 if k=='volume':return rms_np(y)
 if k=='compression':
  a=np.lib.stride_tricks.sliding_window_view(y.mean(0),2048)[::1024];return float(np.std(np.sqrt(np.mean(a*a,axis=-1))))
 if k in ('punch','clipping'):
  import librosa
  a=y.mean(0)
  if k=='punch':return float(librosa.onset.onset_strength(y=a,sr=SR).mean())
  return float(librosa.feature.spectral_flatness(y=a,n_fft=2048,hop_length=512).mean())
 return None

def paper_distance(a,b,k):
 if a is None:return np.nan
 if k in ('xband','microphone'):
  na=np.linalg.norm(a);nb=np.linalg.norm(b)
  if na*nb<EPS:return 0. if na+nb<EPS else 1.
  return float(np.clip(1-np.dot(a,b)/(na*nb),0,2))
 if k in REVERB22:return float(np.linalg.norm(a-b))
 return float(abs(a-b))
def eq_curve(y,points):
 f=rfftfreq(y.shape[-1],1/SR);xp=np.log(np.maximum([p[0] for p in points],1));v=np.interp(np.log(np.maximum(f,1)),xp,[p[1] for p in points]);return irfft(rfft(y,axis=-1)*10**(v/20),n=y.shape[-1],axis=-1).astype(np.float32)
def degrade22(g,k,severity,seed):
 rng=np.random.default_rng(seed);s=int(severity);p={'extension':True,'generator':'D022_synthetic_v1','severity':s,'seed':int(seed)};db={2:10.,3:17.}[s]
 if k in ('airiness','boominess','warmth','vocals'):
  lo,hi={'airiness':(10000,SR/2),'boominess':(0,120),'warmth':(0,400),'vocals':(350,3500)}[k];y=g+(10**(-db/20)-1)*smooth_band(g,lo,hi);p.update(lo=lo,hi=hi,gain_db=-db)
 elif k=='xband':
  f=np.geomspace(30,20000,10);gain=rng.uniform(-6,6,len(f))*(.7 if s==2 else 1.);points=list(zip(f,gain));y=eq_curve(g,points);p['curve']=points
 elif k=='microphone':
  # Synthetic coloration proxy, not measured phone transfer functions.
  points=list(zip([20,100,300,1000,2500,5000,10000,22050],[-db,-db*.65,-3,0,3,1,-db*.55,-db]));y=eq_curve(g,points);p.update(proxy=True,curve=points)
 elif k in REVERB22:
  if k=='real_rir':
   path=REAL_IR[int(rng.integers(len(REAL_IR)))];a,rate=sf.read(path,dtype='float32',always_2d=True);assert rate>0 and len(a)>0 and np.isfinite(a).all();div=math.gcd(SR,rate);a=signal.resample_poly(a,SR//div,rate//div,axis=0);a=a[:4*SR];assert a.shape[1] in (1,2);ir=np.repeat(a.T,2,axis=0) if a.shape[1]==1 else a.T;p.update(ir_name=path.name,ir_sha256=hashlib.sha256(path.read_bytes()).hexdigest());assert np.max(abs(ir))>EPS
  else:
   # Controlled artificial impulse responses (not Pyroomacoustics simulations).
   rt=(.85 if k=='big_room' else .50)*(1. if s==2 else 1.5);n=int(SR*rt*1.5);t=np.arange(n)/SR;ir=rng.normal(size=(2,n))*np.exp(-6.91*t/rt);ir[:,:int(.02*SR)]=0;ir*=.6/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);ir[:,0]=1.;p.update(proxy=True,rt60_envelope=rt)
  ir=ir/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);y=np.stack([signal.fftconvolve(g[i],ir[i])[:g.shape[-1]] for i in range(2)]);y=match_rms(y,g)
 else:raise ValueError(k)
 # Preserve float overs; no hidden hard clipping.
 return checked(y,g),p

def seed23(*items):return int.from_bytes(hashlib.sha256((':'.join(map(str,items))).encode()).digest()[:4],'little')
def read30(track,start):
 a,s=sf.read(DATA/'ground_truth'/f'{track}.wav',start=int(start)*SR,frames=30*SR,dtype='float32',always_2d=True)
 assert s==SR and a.shape==(30*SR,2)
 return a.T.copy()
def gen23(g,k,sev,seed):
 if k in LOCK:return degrade(g,k,0 if k=='clean' else 3 if k=='mono' else int(sev),int(seed))
 return degrade22(g,k,int(sev),int(seed))
def load23(r):
 if r.get('audited',False):return case_audio(r)
 g=read30(r['track'],r['window']);x,p=gen23(g,r['kind'],r['severity'],r['seed']);return g,checked(x,g),p
def center(x30):return x30[:,10*SR:20*SR].copy()
def router_features(x):
 x=np.asarray(x,dtype=np.float32);assert x.ndim==2 and x.shape[0]==2 and x.shape[1]>=SR and np.isfinite(x).all()
 mid=x.mean(0);side=(x[0]-x[1])*.5;eps=1e-12;feat={}
 def log(v):return float(np.log10(max(float(v),eps)))
 def quant(a,qs):return np.quantile(a,qs)
 def add(name,vs):
  for i,v in enumerate(np.atleast_1d(vs)):feat[f'{name}_{i}']=float(v)
 power=np.mean(x*x,dtype=np.float64);peak=float(np.max(np.abs(x)))
 feat.update(log_rms=.5*log(power),log_peak=log(peak),crest=log(peak)-.5*log(power),side_ratio=log(np.mean(side*side))-log(np.mean(mid*mid)),side_fraction=float(np.mean(side*side)/max(float(np.mean(side*side+mid*mid)),eps)),stereo_corr=float(np.dot(x[0],x[1])/max(float(np.linalg.norm(x[0])*np.linalg.norm(x[1])),eps)))
 # Stereo-linked level, local dynamics, flat-top evidence and transient statistics.
 frame=441;n=x.shape[-1]//frame;env=np.sqrt(np.mean(x[:,:n*frame].reshape(2,n,frame)**2,axis=(0,2))+eps);le=np.log10(env)
 add('env_quant',quant(le,[.05,.2,.5,.8,.95,.99]));feat['env_std']=float(le.std());add('env_diff',quant(abs(np.diff(le)),[.5,.9,.99]));feat['env_cv']=float(env.std()/max(env.mean(),eps))
 rel=np.abs(x)/max(peak,eps);add('near_peak',[(rel>=t).mean() for t in (.8,.95,.99,.999,.99999)])
 feat['flat_near_peak']=float(np.mean((rel[:,1:]>.8)&(abs(np.diff(x,axis=1))<max(peak,eps)*1e-5)))
 feat['zero_fraction']=float((abs(x)<1e-8).mean())
 # PSD and short-time spectral distributions, retaining stereo energy information.
 f,_,Z=signal.stft(x,fs=SR,nperseg=1024,noverlap=512,axis=-1,boundary=None,padded=False)
 p=np.mean(abs(Z)**2,axis=0,dtype=np.float64);avg=p.mean(1);total=max(float(avg.sum()),eps);framepower=np.maximum(p.sum(0),eps)
 edges=[0,60,150,250,400,700,1200,2000,3500,4000,6000,8000,10000,14000,18000,SR/2+1]
 for j,(lo,hi) in enumerate(zip(edges,edges[1:])):
  mask=(f>=lo)&(f<hi);v=p[mask].sum(0)/framepower
  feat[f'band{j}']=log(avg[mask].sum()/total);add(f'band_q{j}',quant(np.log10(np.maximum(v,eps)),[.1,.5,.9]))
 flat=np.exp(np.mean(np.log(p+eps),axis=0))/np.maximum(p.mean(0),eps);add('flatness',quant(flat,[.1,.5,.9]));cent=(f[:,None]*p).sum(0)/framepower/(SR/2);add('centroid',quant(cent,[.1,.5,.9]))
 normp=p/framepower;flux=np.sqrt(np.sum(np.diff(normp,axis=1)**2,axis=0));add('flux',quant(flux,[.1,.5,.9,.99]))
 # Decay/modulation proxies, not an explicit RT60 estimate.
 v=le-le.mean();spec=abs(np.fft.rfft(v))**2;mf=np.fft.rfftfreq(len(v),frame/SR);ss=max(float(spec.sum()),eps)
 for j,(lo,hi) in enumerate([(0.1,1),(1,3),(3,8),(8,20),(20,50)]):feat[f'mod{j}']=log(spec[(mf>=lo)&(mf<hi)].sum()/ss)
 arr=np.asarray(list(feat.values()),dtype=np.float64);assert np.isfinite(arr).all()
 if not FEATURE_NAMES:FEATURE_NAMES.extend(feat.keys())
 assert FEATURE_NAMES==list(feat.keys())
 return arr
PAPER19=['clarity','boominess','airiness','brightness','darkness','muddiness','warmth','vocals','microphone','xband','small_room','big_room','mixed_room','real_rir','compression','punch','clipping','volume','destereo']
P19=['p19_'+k for k in PAPER19]
METRIC_CONTRACT={'name':'D025A19_ResearchBank_appendix_inspired_v1','reference':'https://arxiv.org/html/2508.03448v5#A5','official_parity':False,'bands':BAND22,'balance_edges':BALANCE_EDGES,'reverb':'inherited normalized modulation vector, 1024 STFT/512 hop, first 20 modulation bins; Euclidean','channel_policy':'inherited stereo FFT energy; mono modulation/onset/flatness/frame RMS; stereo global RMS/Side-Mid','duplicates':[['brightness','darkness'],['microphone','xband'],['small_room','big_room','mixed_room','real_rir']],'metric_direction':'lower','score_geometry':'center 10s of 30s context','baseline_information':{'DSP_ADAPTIVE':'input-only, teacher guided by Global50 (not pure DSP)','DSP_TASK_KNOWN_EXT':'task-known pure DSP, original fixed strengths + fixed extension; mic/xband bypass','HYBRID_FIXED_BLIND':'new fixed blind fusion, not legacy Hybrid Locked','HYBRID_LOCKED_KNOWN':'legacy exact cached outputs only','E0_SPECIFIC':'known task prompt; internal anchored geometry'},'note':'Final arXiv v5 Appendix A.5 uses nine spectral bands; matched formulas, channel choices explicit; not bitwise official evaluator or dataset replication. Synthetic microphone and artificial rooms labelled proxies. destereo is narrowed stereo; mono is separate control.'}
METRIC_CONTRACT['study_note']='K19 uses identical A19 numeric feature definitions; 4s matched codec OLA, 30s SM; historical R3/WRP frozen; task-known fusion is not blind.'
def profile19(y):
 f=rfftfreq(y.shape[-1],1/SR); p=np.mean(abs(rfft(y,axis=-1))**2,axis=0)
 def en(lo,hi):return float(p[(f>=lo)&(f<hi)].sum())
 q={k:en(*v)/max(float(p.sum()),EPS) for k,v in BAND22.items()}
 bal=np.array([en(lo,hi) for lo,hi in zip(BALANCE_EDGES,BALANCE_EDGES[1:])]);bal=bal/max(bal.sum(),EPS)
 q.update(microphone=bal,xband=bal)
 rv=modulation_vec(y)
 q.update({k:rv for k in REVERB22})
 for k in ('compression','punch','clipping','volume','destereo'):q[k]=paper_feature(y,k)
 assert set(q)==set(PAPER19)
 return q
def errors19(a,b):
 d={'p19_'+k:paper_distance(a[k],b[k],k) for k in PAPER19};assert all(np.isfinite(v) and v>=0 for v in d.values());return d
def mel_kl(y,g):
 # Explicit local KL convention; matched mono 128-bin STFT power distribution, no official parity claim.
 import librosa
 def prob(a):
  p=librosa.feature.melspectrogram(y=a.mean(0),sr=SR,n_fft=2048,hop_length=512,n_mels=128,power=2.0).astype(np.float64).ravel();p+=1e-12;return p/p.sum()
 a,b=prob(g),prob(y);return max(0.,float(np.sum(a*np.log(a/b))))
def new_case(r):
 g=read30(r['track'],r['window']);k=r['kind']
 if k=='real_rir':
  irrow=next(v for v in rir_groups[r['partition']] if v['sha256']==r['rir_sha256']);path=Path(irrow['path']);assert sha(path)==r['rir_sha256'];a,rate=sf.read(path,dtype='float32',always_2d=True);div=math.gcd(SR,rate);a=signal.resample_poly(a,SR//div,rate//div,axis=0);a=a[:4*SR];ir=np.repeat(a.T,2,axis=0) if a.shape[1]==1 else a.T;assert np.isfinite(ir).all() and np.max(abs(ir))>EPS;ir=ir/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);x=match_rms(np.stack([signal.fftconvolve(g[i],ir[i])[:g.shape[-1]] for i in range(2)]),g);p={'rir_sha256':r['rir_sha256']}
 else:x,p=gen23(g,k,r['severity'],r['seed'])
 return g,checked(x,g),p

def waveform_hash(a):return hashlib.sha256(np.ascontiguousarray(a,dtype=np.float32).tobytes()).hexdigest()
def validate_waveforms(r,g,x):
    h=[waveform_hash(x),waveform_hash(g)]
    assert h==EXPECTED_WAVEFORMS[r['cache_id']],('Reference or input does not match the pinned replay',r['case'],h,EXPECTED_WAVEFORMS[r['cache_id']],'Check AIR member, generator, scipy and data version. No unpaired estimates will be used.')
    return dict(input_sha256=h[0],reference_sha256=h[1])
def case_audio(r):
 g,s=sf.read(DATA/'ground_truth'/f"{r['track']}.wav",start=int(r['context_start'])*SR,frames=30*SR,dtype='float32',always_2d=True);g=g.T.copy();assert g.shape==(2,30*SR) and s==SR
 x,p=degrade(g,r['kind'],int(r['severity']),int(r['seed']));actual=hashlib.sha256(x.tobytes()).hexdigest();expected=restoration_audit.loc[r['case'],'input_sha256']
 if actual!=expected:
  idx=np.linspace(0,x.shape[-1]-1,4096,dtype=np.int64);ref=numeric_audit[r['case']];assert np.allclose(x[:,idx],ref,rtol=2e-5,atol=2e-6),f"Generator mismatch {r['case']}"
  assert np.isclose(rms(x)/max(rms(g),EPS),float(restoration_audit.loc[r['case'],'rms_ratio']),rtol=2e-5,atol=2e-6)
  print('[NUMERIC AUDIT] nonidentical SHA, sparse samples and RMS agree within tolerance',r['case'],flush=True)
 return g,x,p

NFFT=4096;EHOP=1024
def interp_weights(b):
 # Partition of unity on log-frequency grid, shared stereo gains.
 f=np.maximum(np.fft.rfftfreq(NFFT,1/SR),40.);c=np.geomspace(40,SR/2,b);w=np.stack([np.interp(np.log(f),np.log(c),np.eye(b)[j]) for j in range(b)],axis=1)
 assert np.allclose(w.sum(1),1.) and w.sum(0).min()>0
 return torch.tensor(w,dtype=torch.float32,device=DEVICE)

def getz(a):return torch.stft(a,NFFT,EHOP,window=EW,return_complex=True)

def band_db(z,w,local):
 p=z.abs().square().mean(0);b=(w.T@p)/w.sum(0)[:,None]
 if local:b=F.avg_pool1d(b[None],9,1,4,count_include_pad=False)[0].T
 else:b=b.mean(1)[None]
 return 10*torch.log10(b.clamp_min(1e-9))

def eqfeat(db):
 level=db.mean(-1,keepdim=True);return torch.cat([(db-level)/30,level/60],-1).clamp(-6,6)

class EQNet(nn.Module):
 def __init__(self,b):
  super().__init__();self.net=nn.Sequential(nn.Linear(b+1,96),nn.SiLU(),nn.Linear(96,64),nn.SiLU(),nn.Linear(64,b));nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
 def forward(self,x):return 12*torch.tanh(self.net(x))

@torch.no_grad()
def eq_predict(net,x,w,local,alpha=1.):
 z=getz(torch.from_numpy(x).to(DEVICE));db=band_db(z,w,local);gain=net(eqfeat(db))*alpha
 # Low-energy bins are not blindly boosted; limit unsupported bands by observed relative energy.
 available=((db-db.max(-1,keepdim=True).values+70)/30).clamp(0,1);gain=torch.where(gain>0,gain*available,gain)
 if local:gain=F.avg_pool1d(gain.T[None],9,1,4,count_include_pad=False)[0].T
 smooth=w@gain.T; y=torch.istft(z*10**(smooth[None]/20),NFFT,EHOP,window=EW,length=x.shape[-1]);return checked(y.cpu().numpy(),x)

class MasterNet(nn.Module):
 def __init__(self,d):
  super().__init__();self.net=nn.Sequential(nn.Linear(d,96),nn.SiLU(),nn.Linear(96,64),nn.SiLU(),nn.Linear(64,7));nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
 def forward(self,x):return torch.tanh(self.net(x))*torch.tensor([6.,.5,3.,6.,4.,4.,4.],device=x.device)

def envelope(x,win):
 # Pool stereo-linked RMS on 10ms blocks; smooth at frame rate, interpolate later.
 n=x.shape[-1];pad=(-n)%441;v=F.pad(x,(0,pad)).reshape(x.shape[0],2,-1,441).square().mean((1,3)).clamp_min(1e-10).sqrt();return F.avg_pool1d(v[:,None],win,1,win//2,count_include_pad=False)[:,0]

def dsp_controls(x,p):
 n=x.shape[-1];fast=envelope(x,3);slow=envelope(x,31);ref=slow.mean(-1,keepdim=True).clamp_min(1e-5)
 shape=(20*torch.log10(slow/ref)).clamp(-18,18)*p[:,1:2];trans=(20*torch.log10(fast/slow.clamp_min(1e-5))/12).clamp(-1,1)*p[:,2:3];gdb=(shape+trans+p[:,0:1]).clamp(-12,12)
 y=x*10**(F.interpolate(gdb[:,None],size=n,mode='linear',align_corners=False)/20)
 mid=y.mean(1);side=(y[:,0]-y[:,1])*.5*10**(p[:,3:4]/20);y=torch.stack([mid+side,mid-side],1)
 f=torch.fft.rfftfreq(n,1/SR,device=x.device);low=1-torch.sigmoid((torch.log(f.clamp_min(1))-math.log(250))/.4);high=torch.sigmoid((torch.log(f.clamp_min(1))-math.log(4000))/.4);midw=1-low-high
 db=p[:,4:5]*low+p[:,5:6]*midw+p[:,6:7]*high
 return torch.fft.irfft(torch.fft.rfft(y)*10**(db[:,None]/20),n=n)

@torch.no_grad()
def d028_eq(x,name,alpha=1.):
    net,w,local=D028_EQ[name]
    return eq_predict(net,x,w,local,alpha)

@torch.no_grad()
def d028_master(x,alpha=1.,group='ALL'):
    f=torch.as_tensor(router_features(x).astype(np.float32)[None],device=DEVICE)
    p=MASTER_NET(((f-MASTER_MU)/MASTER_SD).clamp(-8,8))*alpha
    if group=='LEVEL_DYN':p[:,3:]=0
    elif group!='ALL':raise ValueError(group)
    return checked(dsp_controls(torch.from_numpy(x[None]).to(DEVICE),p)[0].cpu().numpy(),x)

def eq_blend(x,a=1.):
    return checked(.5*d028_eq(x,'EQ32',a)+.5*d028_eq(x,'EQ_TF32',a),x)


def init(root,data,bank,rir_manifest,device):
    global DATA,BANK,ROOT,PH,protocol,manifest,meta,plan,restoration_audit,numeric_audit,SPLIT,GROUPS,EXPECTED_WAVEFORMS,rir_groups,REAL_IR,DEVICE,EW,D028_EQ,MASTER_NET,MASTER_MU,MASTER_SD,PLAN,FIT,CAL
    DATA=Path(data);BANK=Path(bank);ROOT=Path('/kaggle/input');DEVICE=device
    complete=readj(BANK/'RESEARCHBANK_COMPLETE.json');assert complete['mode']=='FULL' and complete['cases']==690 and complete['test']==0
    assert sha(BANK/'inventory.json')==complete['inventory_sha256']
    protocol=readj(BANK/'cache/protocol.json');PH=complete['protocol_hash']
    assert digest(protocol)==PH=='886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480'
    manifest=readj(DATA/'restoration64_manifest.json');assert manifest==protocol['dataset_manifest']
    src=(DATA/'degradation_generator.py').read_bytes();assert hashlib.sha256(src).hexdigest()==manifest['generator_sha256']
    gen={'__name__':'d030_degradation_generator','__file__':str(DATA/'degradation_generator.py')};exec(compile(src,'degradation_generator.py','exec'),gen)
    globals().update(degrade=gen['degrade'],rms=gen['rms'])
    meta=pd.read_csv(DATA/'metadata.csv');plan=pd.read_csv(DATA/'evaluation_cases.csv');restoration_audit=pd.read_csv(DATA/'case_audit.csv').set_index('case')
    numeric_audit=np.load(DATA/'case_numeric_audit.npz',allow_pickle=False)
    SPLIT=dict(zip(meta.track,meta.split));GROUPS={s:sorted(meta[meta.split==s].track) for s in ['train','val','test']}
    assert [len(GROUPS[s]) for s in ['train','val','test']]==[40,12,12]
    PLAN=readj(Path(root)/'full_plan.json');assert digest(PLAN)=='a33ce98f90c18d38df962a97328c0f628bfc279f11872d13ca24cded7b4c7039'
    FIT=sorted({r['track'] for r in PLAN if r['partition']=='fit'});CAL=sorted({r['track'] for r in PLAN if r['partition']=='calibration'})
    assert len(FIT)==30 and len(CAL)==10 and not set(FIT)&set(CAL) and set(FIT+CAL)==set(GROUPS['train'])
    assert set(r['track'] for r in PLAN if r['partition']=='validation')==set(GROUPS['val']) and not set(GROUPS['test'])&{r['track'] for r in PLAN}
    EXPECTED_WAVEFORMS=readj(Path(root)/'expected_waveforms.json')
    rm=readj(rir_manifest);rir_groups={p:[] for p in ('fit','calibration','validation')};REAL_IR=[]
    for row in rm['rirs']:
        path=Path(rir_manifest).parent/row['path'];assert sha(path)==row['sha256'] and row['measured']
        rir_groups[row['partition']].append(dict(row,path=str(path)))
    assert len(rm['rirs'])==12
    for p in PLAN:
        if 'rir_sha256' in p:
            q=[q for q in rir_groups[p['partition']] if q['legacy_id']==p['historical_rir_container_sha256']]
            assert len(q)==1 and q[0]['signal_sha256']==p['rir_signal_sha256'] and q[0]['sha256']==p['rir_sha256']
    # Verify only tracks actually used in this split. No test audio accessed.
    for row in meta[meta.split!='test'].to_dict('records'):
        path=DATA/'ground_truth'/f"{row['track']}.wav";assert sha(path)==row['wav_sha256'];info=sf.info(path);assert (info.samplerate,info.channels,info.frames)==(SR,2,90*SR)
    EW=torch.hann_window(NFFT,device=DEVICE)
    a=Path(root)/'weights/eq_models.pt';b=Path(root)/'weights/master_controller.pt'
    assert sha(a)=='fb8bb8b82dc542b344159419a32060196b55cb3a42cbc391890ed8aca385072b'
    assert sha(b)=='6560acc7339ae91427dbbde98822e93fc9bf328ab1c55cf48ef9cdcf4a4036c8'
    eq=torch.load(a,map_location='cpu',weights_only=True);m=torch.load(b,map_location='cpu',weights_only=True)
    assert eq['fft']==NFFT and eq['hop']==EHOP
    D028_EQ={}
    for name,bands,local in [('EQ32',32,False),('EQ_TF32',32,True)]:
        net=EQNet(bands).to(device);net.load_state_dict(eq['models'][name],strict=True);net.eval().requires_grad_(False);D028_EQ[name]=(net,interp_weights(bands),local)
    router_features(np.stack([np.sin(np.arange(SR)*.04),np.sin(np.arange(SR)*.06)]).astype(np.float32)*.1)
    assert m['feature_names']==FEATURE_NAMES and m['mu'].shape==m['sd'].shape==(99,) and torch.isfinite(m['mu']).all() and (m['sd']>0).all()
    MASTER_NET=MasterNet(99).to(device);MASTER_NET.load_state_dict(m['state'],strict=True);MASTER_NET.eval().requires_grad_(False)
    MASTER_MU=m['mu'].to(device);MASTER_SD=m['sd'].to(device)
    print('[REPLAY VERIFIED]',len(PLAN),len(FIT),len(CAL),flush=True)

def example(row):
    g,x,p=load23(row) if row['source']=='BANK' else new_case(row)
    g=checked(g,g);x=checked(x,g)
    stamp=validate_waveforms(row,g,x)
    return g,x,p,stamp
@torch.no_grad()
def anchor(x):
    # Same 645*2048 sample decoder geometry from D029, no SM inference required.
    n=645*2048;assert x.shape==(2,30*SR)
    a=d028_master(eq_blend(x[:,:n].copy()))
    a=np.pad(a,((0,0),(0,x.shape[-1]-n)),mode='edge')
    return a.astype(np.float32)
def metric(row,y,g,x,params,stamp,name):
    gf=profile19(g);inerr=errors19(profile19(x),gf);m=errors19(profile19(y),gf)
    mse=float(np.mean(np.square(y-g,dtype=np.float64)));m.update(MSE=mse,NMSE=mse/max(float(np.mean(np.square(g,dtype=np.float64))),EPS))
    k='destereo' if row['kind']=='mono' else row['kind'];m.update(paper_task_error=m.get('p19_'+k,float('nan')),paper_input_error=inerr.get('p19_'+k,float('nan')),unchanged_audio=int(np.array_equal(y,x)),sample_peak=float(np.abs(y).max()),overrange_fraction=float(np.mean(np.abs(y)>1.)),relative_residual_rms=float(rms_np(y-x)/max(rms_np(x),EPS)))
    if row['partition']=='validation':
        m.update(calc(y,g));m.update(additional(y,g,x,row['kind'],params));m['Mel_KL']=mel_kl(y,g);m.update(extra(y,g));m['delivery_lufs_error']=abs(m['LUFS']-TARGET_LUFS);m['peak_pass']=float(m['true_peak_dBTP']<=CEILING+.05)
    return dict(cache_id=row['cache_id'],case=row['case'],track=row['track'],kind=row['kind'],partition=row['partition'],source=row['source'],method=name,output_sha256=waveform_hash(y),**stamp,**m)
