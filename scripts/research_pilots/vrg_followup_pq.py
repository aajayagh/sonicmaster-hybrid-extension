"""Kaggle diagnostic; FOLLOWUP_LOCK and deterministic recipe are injected."""
import os,sys,time,signal,json,hashlib,subprocess,importlib.metadata
from pathlib import Path
os.environ.setdefault('VRG_FOLLOWUP_STARTED',str(time.time()))
def deadline(signum,frame):raise TimeoutError('Followup PQ time cap')
signal.signal(signal.SIGALRM,deadline)
left=int(3600-(time.time()-float(os.environ['VRG_FOLLOWUP_STARTED'])))
assert left>0
signal.alarm(left)
if os.environ.get('VRG_FOLLOWUP_READY')!='1':
    import urllib.request
    package=FOLLOWUP_LOCK['package'];wheel=Path('/tmp')/package['wheel']
    with urllib.request.urlopen(package['url'],timeout=60) as response:wheel.write_bytes(response.read())
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()==package['sha256']
    subprocess.run([sys.executable,'-m','pip','install','-q','numpy==1.26.4','scipy==1.14.1','soundfile==0.14.0',str(wheel)],check=True)
    os.environ['VRG_FOLLOWUP_READY']='1';os.execv(sys.executable,[sys.executable]+sys.argv)
# __RECIPE__
import torch
from audiobox_aesthetics.infer import initialize_predictor
from audiobox_aesthetics.model.aes import AesMultiOutput
from huggingface_hub import hf_hub_download
OUT=Path('/kaggle/working/vrg_followup_pq');OUT.mkdir(exist_ok=True)
def save(name,x):
    p=OUT/name;t=p.with_suffix('.part');t.write_text(json.dumps(x,indent=2,allow_nan=False));os.replace(t,p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save('protocol.json',FOLLOWUP_LOCK)
assert torch.cuda.is_available();torch.set_num_threads(2)
old_loader=AesMultiOutput.from_pretrained
def pinned(repo_id,*args,**kwargs):
    assert repo_id==FOLLOWUP_LOCK['model']['repo_id'];kwargs['revision']=FOLLOWUP_LOCK['model']['revision']
    return old_loader(repo_id,*args,**kwargs)
AesMultiOutput.from_pretrained=pinned;predictor=initialize_predictor();AesMultiOutput.from_pretrained=old_loader
assets={n:sha(Path(hf_hub_download(FOLLOWUP_LOCK['model']['repo_id'],n,revision=FOLLOWUP_LOCK['model']['revision']))) for n in ['config.json','model.safetensors']}
assert assets['model.safetensors']==FOLLOWUP_LOCK['model']['model_safetensors_sha256']
save('environment.json',dict(gpu=torch.cuda.get_device_name(0),model_assets_sha256=assets,
    packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','soundfile','audiobox-aesthetics']},
    model_precision=str(predictor.model.precision),model_autocast=bool(predictor.model.enable_autocast)))
cache={}
for p in Path('/kaggle/input').rglob('*.npz'):
    if p.parent.name=='float_cache' and p.stem in FOLLOWUP_LOCK['samples']:
        assert p.stem not in cache;cache[p.stem]=p
assert set(cache)==set(FOLLOWUP_LOCK['samples']) and len(cache)==140
rows=[];memo={}
try:
    for i,(sid,item) in enumerate(sorted(FOLLOWUP_LOCK['samples'].items()),1):
        assert sha(cache[sid])==item['float_sha256']
        with np.load(cache[sid]) as z:
            for branch in FOLLOWUP_LOCK['branches']:
                control=item['branches'][branch]
                original_pcm,pcm=controlled(z,branch,control['gain'])
                assert sha_bytes(original_pcm)==control['original_pcm_sha256']
                digest=sha_bytes(pcm);assert digest==control['pcm_sha256']
                if digest not in memo:
                    current=OUT/'current.wav';current.write_bytes(pcm)
                    prediction=predictor.forward([{'path':str(current)}])[0]
                    memo[digest]={k:float(v) for k,v in prediction.items()}
                assert set(memo[digest])=={'PQ','PC','CU','CE'} and all(np.isfinite(v) for v in memo[digest].values())
                rows.append(dict(sample_id=sid,source_id=item['source_id'],branch=branch,frames=item['frames'],
                    pcm_sha256=digest,original_pcm_sha256=sha_bytes(original_pcm),gain=control['gain'],scores=memo[digest]))
        save('per_sample.json',rows);save('status.json',dict(status='running',samples=i,rows=len(rows)))
        print('FOLLOWUP PQ',i,'/140',flush=True)
    assert len(rows)==280
    save('status.json',dict(status='complete',samples=140,sources=20,rows=len(rows),unique_predictions=len(memo),
        seconds=time.time()-float(os.environ['VRG_FOLLOWUP_STARTED']),retuning=False,scope='post-observation level-matched diagnostic'))
except Exception as exc:
    save('status.json',dict(status='failed',error_type=type(exc).__name__,samples=len(rows)//2,rows=len(rows)));raise
