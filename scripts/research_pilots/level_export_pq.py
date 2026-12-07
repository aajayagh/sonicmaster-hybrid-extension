"""Kaggle PQ controls; gains and recipes are frozen before scores."""
import os,sys,time,signal,json,hashlib,subprocess,importlib.metadata
from pathlib import Path
os.environ.setdefault('LEVEL_PQ_STARTED',str(time.time()))
def deadline(signum,frame):raise TimeoutError('Level/export controls one-hour cap')
signal.signal(signal.SIGALRM,deadline)
left=int(3600-(time.time()-float(os.environ['LEVEL_PQ_STARTED'])))
assert left>0
signal.alarm(left)
if os.environ.get('LEVEL_PQ_READY')!='1':
    subprocess.run([sys.executable,'-m','pip','install','-q','numpy==1.26.4','scipy==1.14.1','audiobox-aesthetics==0.0.4'],check=True)
    os.environ['LEVEL_PQ_READY']='1'
    os.execv(sys.executable,[sys.executable]+sys.argv)
# SHARED_RECIPE
import torch
from audiobox_aesthetics.infer import initialize_predictor
OUT=Path('/kaggle/working/level_export_controls');OUT.mkdir(exist_ok=True)
def save(name,value):
    p=OUT/name;q=p.with_suffix('.part');q.write_text(json.dumps(value,indent=2));os.replace(q,p)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
roots=[p.parent for p in Path('/kaggle/input').rglob('join_smoke/chunk_map.json')]
assert len(roots)==2
maps=[];lookup={}
for root in roots:
    assert json.loads((root/'status.json').read_text())['status']=='complete'
    maps+=json.loads((root/'chunk_map.json').read_text())
    for p in list(root.glob('*.npz'))+list((root/'audio').glob('*.wav')):
        assert p.name not in lookup;lookup[p.name]=p
for name,h in EXPECTED_HASHES.items():assert sha(lookup[name])==h,name
sids=sorted(GAIN_LOCK['gains']);assert len(sids)==12
assert torch.cuda.is_available()
torch.set_num_threads(2);predictor=initialize_predictor()
save('protocol.json',GAIN_LOCK)
save('environment.json',dict(gpu=torch.cuda.get_device_name(0),torch=torch.__version__,packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','soundfile','audiobox-aesthetics']},source_hashes_verified=len(EXPECTED_HASHES),shared_recipe_sha256=RECIPE_SHA256))
save('status.json',dict(status='running',purpose='PQ only; no SonicMaster or VAE inference'))
rows=[];exports=[];summary=[]
try:
    for sid in sids:
        audio=load_control_song(sid,lookup,maps)
        for arm,y in iter_controls(sid,audio,GAIN_LOCK['gains']):
            assert y.shape[1]==2 and abs(y).max()<=.980001
            exports.append(dict(source_id=sid,arm=arm,frames=len(y),sample_peak=float(abs(y).max()),out_of_range_fraction=float(np.mean(abs(y)>1))))
            for st in range(0,len(y),30*SR):
                raw=y[st:st+30*SR];pcm=pcm_window(raw)
                p=OUT/'current_window.wav';p.write_bytes(pcm)
                result=predictor.forward([{'path':str(p)}]);assert len(result)==1
                scores={k:float(v) for k,v in result[0].items()}
                assert all(np.isfinite(v) for v in scores.values())
                rows.append(dict(source_id=sid,arm=arm,start_seconds=st/SR,valid_seconds=len(raw)/SR,padded_seconds=30-len(raw)/SR,pcm_window_sha256=hashlib.sha256(pcm).hexdigest(),scores=scores))
                save('window_scores.json',rows)
            rs=[r for r in rows if r['source_id']==sid and r['arm']==arm]
            den=sum(r['valid_seconds'] for r in rs)
            summary.append(dict(source_id=sid,arm=arm,windows=len(rs),valid_seconds=den,scores={k:sum(r['valid_seconds']*r['scores'][k] for r in rs)/den for k in rs[0]['scores']}))
            save('per_song.json',summary);save('export_diagnostics.json',exports)
            print('LEVEL PQ',sid,arm,len(rows),flush=True)
    assert len(rows)==816 and len(summary)==96
    save('status.json',dict(status='complete',sources=12,streams=96,windows=816,seconds=time.time()-float(os.environ['LEVEL_PQ_STARTED']),new_inference=False,protocol='diagnostic controls; not paper benchmark',listening='not_measured'))
except Exception as exc:
    save('status.json',dict(status='failed',error_type=type(exc).__name__,error=str(exc),completed_windows=len(rows),completed_streams=len(summary)))
    raise
