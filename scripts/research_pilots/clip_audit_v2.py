import os
os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
from pathlib import Path
import json,csv,hashlib,time,concurrent.futures
import numpy as np,librosa,soundfile as sf
R=Path(r'D:\SonicMaster_Reproducing'); B=R/'artifacts/07_run1400'; O=R/'artifacts/08_clip_audit_v2';(O/'receipts').mkdir(exist_ok=True)
rows=[r for r in csv.DictReader((B/'evaluation/paired_changes.csv').open(encoding='utf-8-sig')) if r['metric']=='clip']
meta={r['sample_id']:r for r in csv.DictReader((B/'manifest1400.csv').open(encoding='utf-8-sig'))}
smoke=[]
for group in ['Single','Double','Triple']:
 pool=[r for r in rows if r['group']==group];smoke+=sorted(pool,key=lambda r:hashlib.sha256(('clip-audit-20261108'+r['sample_id']).encode()).hexdigest())[:4]
smoke={r['sample_id'] for r in smoke}
(O/'protocol.json').write_text(json.dumps(dict(status='running',n=211,smoke=sorted(smoke),sr=44100,fft=2048,hop=512,mono='channel_mean',floor=1e-10,alignment='none',sdr='stereo_joint_no_demean',sisdr='stereo_joint_zero_mean',silence_mask='clean frame RMS > -60dBFS; diagnostic only',primary='unchanged upstream'),indent=2))
def load(sid,b):
 for base in [B/'evaluation/clipping211/audio',B/'evaluation/listening_audio']:
  p=base/f'{sid}_{b}.wav'
  if p.exists():
   proof=json.loads((B/f'evaluation/clipping211/{sid}.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==proof['hashes'][b]
   y,sr=sf.read(p,always_2d=True);assert sr==44100 and y.shape[1]==2;return y
 raise FileNotFoundError(sid+b)
def flat(m,power=1,amin=1e-10):return librosa.feature.spectral_flatness(S=m,power=power,amin=amin).ravel()
def process(r):
 sid=r['sample_id'];dest=O/'receipts'/f'{sid}.json'
 if dest.exists():return json.loads(dest.read_text())
 audio={b:load(sid,b) for b in ['clean','input','vae','sonicmaster']};cur={};diagn={};means={}
 for b,y in audio.items():
  z=y.mean(1);mag=np.abs(librosa.stft(z,n_fft=2048,hop_length=512));P=mag**2
  cur[b]={'U':flat(P,2),'P':flat(P,1)}
  means[b]={k:float(v.mean()) for k,v in cur[b].items()}
  if sid in smoke:
   eq=float(np.max(np.abs(flat(mag,2)-cur[b]['P'])));assert eq<1e-10
   diagn[b]={'M_P_max_error':eq,'floor_means':{str(a):float(flat(P,1,a).mean()) for a in [1e-10,1e-8,1e-6]},'stereo_channel_mean_P':float(np.mean([flat(abs(librosa.stft(y[:,ch],n_fft=2048,hop_length=512))**2,1).mean() for ch in [0,1]]))}
 clean=audio['clean'];mask=librosa.feature.rms(y=clean.mean(1),frame_length=2048,hop_length=512).ravel()>1e-3
 rec={'sample_id':sid,'group':r['group'],'source_id':r['source_id'],'frames':{b:len(y) for b,y in audio.items()},'means':means,'smoke':diagn,'scores':{}}
 for b in ['input','vae','sonicmaster']:
  y=audio[b];n=min(len(clean),len(y));c=clean[:n];y=y[:n];sc={}
  for k in ['U','P']:
   a=cur['clean'][k];v=cur[b][k];t=min(len(a),len(v));sc[k+'_global_x1000']=float(abs(a.mean()-v.mean())*1000);sc[k+'_frame_MAE_x1000']=float(abs(a[:t]-v[:t]).mean()*1000)
   valid=mask[:t];sc[k+'_nonsilent_global_x1000']=float(abs(a[:t][valid].mean()-v[:t][valid].mean())*1000) if valid.any() else None
  assert np.isclose(sc['U_global_x1000'],float(r[b]),rtol=1e-6,atol=1e-9)
  sc['SDR']=float(10*np.log10((np.sum(c*c)+1e-20)/(np.sum((c-y)**2)+1e-20)))
  cz=c-c.mean(0);yz=y-y.mean(0);a=np.sum(cz*yz)/(np.sum(cz*cz)+1e-20);tar=a*cz;sc['SI_SDR']=float(10*np.log10((np.sum(tar*tar)+1e-20)/(np.sum((yz-tar)**2)+1e-20)))
  sc['common_frames']=n;sc['waveform_interpretation']='raw common-prefix diagnostic; lag not yet verified';rec['scores'][b]=sc
 dest.write_text(json.dumps(rec,indent=2));return rec
# Numerically meaningful identity and silence tests
z=np.zeros(44100);p=abs(librosa.stft(z))**2;assert np.isfinite(flat(p,1)).all();assert np.max(abs(flat(np.sqrt(p),2)-flat(p,1)))<1e-10
ordered=sorted(rows,key=lambda r:r['sample_id'] not in smoke)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
 results=[]
 for x in ex.map(process,ordered):
  results.append(x)
  if len(results)%12==0:print('DONE',len(results),'/211',flush=True)
summary={}
for group in ['All','Single','Double','Triple']:
 sub=[x for x in results if group=='All' or x['group']==group];summary[group]={'n':len(sub),'branches':{}}
 for b in ['input','vae','sonicmaster']:
  keys=[k for k,v in sub[0]['scores'][b].items() if isinstance(v,(int,float))] if sub else []
  summary[group]['branches'][b]={k:float(np.mean([x['scores'][b][k] for x in sub if x['scores'][b][k] is not None])) for k in keys}
(O/'summary.json').write_text(json.dumps(summary,indent=2));(O/'status.json').write_text(json.dumps({'status':'complete','n':len(results),'upstream_verified':True,'smoke':len(smoke),'waveform_metrics':'diagnostic, lag not verified'}));print('COMPLETE',json.dumps(summary['All']),flush=True)
