"""Whole-song coverage PQ on fixed30s windows; separate from paper full-song recipe."""
import os,sys,time,signal,json,hashlib,subprocess,importlib.metadata
from pathlib import Path
os.environ.setdefault('JOIN_PQ_STARTED',str(time.time()))
def timeout(signum,frame):raise TimeoutError('Whole-song PQ one-hour script budget')
signal.signal(signal.SIGALRM,timeout);left=int(3600-(time.time()-float(os.environ['JOIN_PQ_STARTED'])));assert left>0;signal.alarm(left)
if os.environ.get('JOIN_PQ_READY')!='1':
 subprocess.run([sys.executable,'-m','pip','install','-q','numpy==1.26.4','scipy==1.14.1','audiobox-aesthetics==0.0.4'],check=True)
 os.environ['JOIN_PQ_READY']='1';os.execv(sys.executable,[sys.executable]+sys.argv)
import numpy as np,soundfile as sf,torch
from audiobox_aesthetics.infer import initialize_predictor
OUT=Path('/kaggle/working/join_full12_pq');OUT.mkdir(exist_ok=True)
def save(name,d):
 p=OUT/name;t=p.with_suffix('.part');t.write_text(json.dumps(d,indent=2));os.replace(t,p)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
roots=[p.parent for p in Path('/kaggle/input').rglob('join_smoke/chunk_map.json')];assert len(roots)==2
maps=[];lookup={}
for root in roots:
 assert json.loads((root/'status.json').read_text())['status']=='complete'
 maps+=json.loads((root/'chunk_map.json').read_text())
 for p in list(root.glob('*.npz'))+list((root/'audio').glob('*.wav')):
  assert p.name not in lookup;lookup[p.name]=p
for name,h in EXPECTED_HASHES.items():assert sha(lookup[name])==h,name
sids=sorted({m['source_id'] for m in maps});assert len(sids)==12 and len(maps)==300
assert torch.cuda.is_available();predictor=initialize_predictor();torch.set_num_threads(2);SR=44100
save('protocol.json',dict(sources=sids,window_seconds=30,tail='zero_pad_to30s; valid_duration_weighted_within_song',input_timeline='anchored WOLA, same as local diagnostics',export='clamp then PCM16, raw peak and clip fraction logged',comparison='extension protocol, not direct paper full-song PQ',hashes_verified=len(EXPECTED_HASHES),package=importlib.metadata.version('audiobox-aesthetics'),gpu=torch.cuda.get_device_name(0)))
records=[];fullstats=[]
def score(sid,branch,shift,y):
 fullstats.append(dict(source_id=sid,branch=branch,shift=shift,frames=len(y),raw_peak=float(abs(y).max()),raw_out_of_range_fraction=float(np.mean(abs(y)>1))))
 for st in range(0,len(y),30*SR):
  raw=y[st:st+30*SR];valid=len(raw);p=OUT/'current_window.wav'
  padded=np.pad(raw,((0,30*SR-valid),(0,0)));sf.write(p,np.clip(padded,-1,1),SR,subtype='PCM_16')
  values=predictor.forward([{'path':str(p)}]);assert len(values)==1
  values={k:float(v) for k,v in values[0].items()};assert 'PQ' in values and all(np.isfinite(v) for v in values.values())
  records.append(dict(source_id=sid,branch=branch,shift=shift,start_seconds=st/SR,valid_seconds=valid/SR,padded_seconds=30-valid/SR,pcm_window_sha256=sha(p),scores=values))
  save('window_scores.json',records)
 save('fullsong_export_diagnostics.json',fullstats);print('PQ',sid,branch,shift,'windows',len(records),flush=True)
for sid in sids:
 c,sr=sf.read(lookup[f'{sid}_clean.wav'],always_2d=True);x,rate=sf.read(lookup[f'{sid}_input.wav'],always_2d=True);assert sr==rate==SR and c.shape==x.shape
 score(sid,'clean',None,c);score(sid,'input',None,x)
 for shift in [0,5]:
  ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==shift],key=lambda m:m['index']);n=len(c)+shift*SR;ys={b:np.zeros((n,2)) for b in ['vae','sonicmaster']};weight=np.zeros(n)
  for j,m in enumerate(ms):
   z=np.load(lookup[f'{sid}_shift{shift}_chunk{m["index"]}.npz']);st=m['input_start'];ln=min(m['decoded_frames'],n-st);w=np.ones(ln)
   if j>0:w[:min(10*SR,ln)]=np.linspace(0,1,min(10*SR,ln))
   if j<len(ms)-1:w[-min(10*SR,ln):]*=np.linspace(1,0,min(10*SR,ln))
   for b in ys:ys[b][st:st+ln]+=z[b][:ln]*w[:,None]
   weight[st:st+ln]+=w
  assert (weight[shift*SR:]>1e-8).all()
  for b,y in ys.items():score(sid,b,shift,(y/np.maximum(weight[:,None],1e-8))[shift*SR:])
summary=[]
for sid in sids:
 for branch,shift in [('clean',None),('input',None),('vae',0),('sonicmaster',0),('vae',5),('sonicmaster',5)]:
  rs=[r for r in records if r['source_id']==sid and r['branch']==branch and r['shift']==shift];den=sum(r['valid_seconds'] for r in rs)
  summary.append(dict(source_id=sid,branch=branch,shift=shift,windows=len(rs),valid_seconds=den,scores={k:sum(r['scores'][k]*r['valid_seconds'] for r in rs)/den for k in rs[0]['scores']}))
save('per_song.json',summary);save('status.json',dict(status='complete',sources=12,streams=len(summary),windows=len(records),whole_song_coverage=True,seconds=time.time()-float(os.environ['JOIN_PQ_STARTED']),listening='not_measured'))
