"""Kaggle-only evaluator. The prep script inserts a frozen PQ_LOCK before this source."""
import os, sys, time, signal, json, hashlib, subprocess, importlib.metadata, io
from pathlib import Path
os.environ.setdefault('VRG_PQ_STARTED',str(time.time()))

def deadline(signum,frame):
    raise TimeoutError('VRG selection PQ reached the frozen wall-clock budget')

signal.signal(signal.SIGALRM,deadline)
left=int(PQ_LOCK['script_cap_seconds']-(time.time()-float(os.environ['VRG_PQ_STARTED'])))
assert left>0
signal.alarm(left)
if os.environ.get('VRG_PQ_READY')!='1':
    import urllib.request
    wheel=Path('/tmp')/PQ_LOCK['package']['wheel']
    with urllib.request.urlopen(PQ_LOCK['package']['url'],timeout=60) as response:
        wheel.write_bytes(response.read())
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()==PQ_LOCK['package']['sha256']
    subprocess.run([sys.executable,'-m','pip','install','-q','numpy==1.26.4',
                    'scipy==1.14.1','soundfile==0.14.0',str(wheel)],check=True)
    os.environ['VRG_PQ_READY']='1'
    os.execv(sys.executable,[sys.executable]+sys.argv)

import numpy as np, soundfile as sf, torch
from audiobox_aesthetics.infer import initialize_predictor
from audiobox_aesthetics.model.aes import AesMultiOutput
from huggingface_hub import hf_hub_download
OUT=Path('/kaggle/working/vrg_selection_pq')
OUT.mkdir(exist_ok=True)

def save(name,value):
    path=OUT/name
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False))
    os.replace(tmp,path)

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def encoded(raw):
    f=io.BytesIO()
    sf.write(f,np.clip(raw,-1,1),44100,format='WAV',subtype='PCM_16')
    return f.getvalue()

def audio(z,branch,k):
    if branch in ['input','clean','vae','sonicmaster']:
        return z[branch]
    if branch=='blend':
        return (1-k)*z['sonicmaster']+k*z['input']
    assert branch=='residual'
    return z['sonicmaster']+k*(z['input']-z['vae'])

cache={}
for p in Path('/kaggle/input').rglob('*.npz'):
    if p.parent.name=='float_cache' and p.stem in PQ_LOCK['samples']:
        assert p.stem not in cache, 'Duplicate cache source '+p.stem
        cache[p.stem]=p
assert set(cache)==set(PQ_LOCK['samples']) and len(cache)==280
assert torch.cuda.is_available()
torch.set_num_threads(2)
original_loader=AesMultiOutput.from_pretrained
def pinned_loader(repo_id,*args,**kwargs):
    assert repo_id==PQ_LOCK['model']['repo_id']
    kwargs['revision']=PQ_LOCK['model']['revision']
    return original_loader(repo_id,*args,**kwargs)
AesMultiOutput.from_pretrained=pinned_loader
predictor=initialize_predictor()
AesMultiOutput.from_pretrained=original_loader
assets={name:sha(Path(hf_hub_download(repo_id=PQ_LOCK['model']['repo_id'],
            filename=name,revision=PQ_LOCK['model']['revision']))) for name in ['config.json','model.safetensors']}
assert assets['model.safetensors']==PQ_LOCK['model']['model_safetensors_sha256']
save('protocol.json',PQ_LOCK)
save('environment.json',dict(gpu=torch.cuda.get_device_name(0),torch=torch.__version__,
    packages={name:importlib.metadata.version(name) for name in ['numpy','scipy','soundfile','audiobox-aesthetics']},
    model_assets_sha256=assets,model_precision=str(predictor.model.precision),
    model_autocast=bool(predictor.model.enable_autocast),
    predictor_recipe='released forward: mono/resample16k, nonoverlapping10s windows, tail mask+duration weighting; no external padding or gain'))
save('status.json',dict(status='running',samples=280,branches=PQ_LOCK['branches'],
                       confirmation='not_run',new_sonicmaster_inference=False))
rows=[]
memo={}
verified=0
try:
    for sid,item in sorted(PQ_LOCK['samples'].items()):
        path=cache[sid]
        assert sha(path)==item['float_sha256'],sid
        verified+=1
        with np.load(path) as archive:
            z={key:archive[key] for key in ['clean','input','vae','sonicmaster']}
        assert all(y.shape==(item['common_frames'],2) and y.dtype==np.float32 and np.isfinite(y).all() for y in z.values())
        for branch,k in PQ_LOCK['branches']:
            raw=audio(z,branch,k)
            data=encoded(raw)
            digest=hashlib.sha256(data).hexdigest()
            key=branch+':'+str(k)
            if branch!='clean':
                assert digest==item['expected_pcm'][key],(sid,branch,k,'local/remote PCM mismatch')
            cached=digest in memo
            if not cached:
                current=OUT/'current.wav'
                current.write_bytes(data)
                result=predictor.forward([{'path':str(current)}])
                assert len(result)==1
                memo[digest]={key:float(value) for key,value in result[0].items()}
                assert set(memo[digest])=={'CE','CU','PC','PQ'}
                assert all(np.isfinite(v) for v in memo[digest].values())
            rows.append(dict(sample_id=sid,source_id=item['source_id'],branch=branch,coefficient=k,
                frames=len(raw),seconds=len(raw)/44100,pcm_sha256=digest,scores=memo[digest],reused_identical_pcm=cached))
        save('per_sample.json',rows)
        save('status.json',dict(status='running',samples_complete=verified,rows=len(rows),
                unique_predictions=len(memo),confirmation='not_run'))
        print('VRG PQ',verified,'/280',sid,'rows',len(rows),flush=True)
    assert len(rows)==280*len(PQ_LOCK['branches'])
    save('status.json',dict(status='complete',samples=280,sources=40,rows=len(rows),
        unique_predictions=len(memo),float_hashes_verified=verified,
        pcm_hashes_matched=(len(PQ_LOCK['branches'])-1)*280,
        seconds=time.time()-float(os.environ['VRG_PQ_STARTED']),
        coefficient_selected=False,confirmation='not_run',listening='not_rated'))
except Exception as exc:
    save('status.json',dict(status='failed',error_type=type(exc).__name__,error=str(exc),
                           samples_complete=verified,rows=len(rows),confirmation='not_run'))
    raise
