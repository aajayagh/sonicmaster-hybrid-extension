"""Kaggle evaluator; FAD_LOCK is injected before this script. No coefficient search."""
import os,sys,time,signal,json,hashlib,subprocess,io,importlib.metadata
from pathlib import Path
os.environ.setdefault('VRG_FAD_STARTED',str(time.time()))
def timeout(signum,frame):raise TimeoutError('Locked FAD wall-clock cap')
signal.signal(signal.SIGALRM,timeout)
left=int(FAD_LOCK['cap_seconds']-(time.time()-float(os.environ['VRG_FAD_STARTED'])))
assert left>0
signal.alarm(left)
if os.environ.get('VRG_FAD_READY')!='1':
    import urllib.request
    wheel=Path('/tmp')/FAD_LOCK['package']['wheel']
    with urllib.request.urlopen(FAD_LOCK['package']['url'],timeout=60) as r:wheel.write_bytes(r.read())
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()==FAD_LOCK['package']['sha256']
    subprocess.run([sys.executable,'-m','pip','install','-q','numpy==1.26.4','scipy==1.14.1','soundfile==0.14.0','librosa==0.11.0',str(wheel)],check=True)
    os.environ['VRG_FAD_READY']='1'
    os.execv(sys.executable,[sys.executable]+sys.argv)
import numpy as np,soundfile as sf,torch
from scipy.linalg import sqrtm
from huggingface_hub import hf_hub_download
from laion_clap import CLAP_Module
import laion_clap.hook as hook
OUT=Path('/kaggle/working')/FAD_LOCK['output_name'];OUT.mkdir(exist_ok=True)
def save(name,x):
    p=OUT/name;t=p.with_suffix('.part');t.write_text(json.dumps(x,indent=2,allow_nan=False));os.replace(t,p)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def encoded(y):
    f=io.BytesIO();sf.write(f,np.clip(y,-1,1),44100,format='WAV',subtype='PCM_16');return f.getvalue()
save('protocol.json',FAD_LOCK)
assert torch.cuda.is_available()
torch.set_num_threads(2)
torch.manual_seed(20261108)
model=FAD_LOCK['model']
weights=Path(hf_hub_download(model['repo_id'],model['file'],revision=model['revision']))
assert sha(weights)==model['sha256']
clap=CLAP_Module(enable_fusion=False)
clap.load_ckpt(str(weights),verbose=False);clap.eval()
save('environment.json',dict(gpu=torch.cuda.get_device_name(0),model_weights_sha256=sha(weights),
    packages={p:importlib.metadata.version(p) for p in ['numpy','scipy','soundfile','librosa','laion-clap','torch']},
    audio_config=clap.model_cfg['audio_cfg']))
cache={}
for p in Path('/kaggle/input').rglob('*.npz'):
    if p.parent.name=='float_cache' and p.stem in FAD_LOCK['samples']:
        assert p.stem not in cache;cache[p.stem]=p
assert set(cache)==set(FAD_LOCK['samples'])
requests=[];rows=[];memo={};source_clean={}
temp=Path('/tmp/vrg_fad_audio');temp.mkdir(exist_ok=True)
for sid,item in sorted(FAD_LOCK['samples'].items()):
    assert sha(cache[sid])==item['float_sha256']
    with np.load(cache[sid]) as z:
        assert all(z[k].shape==(item['common_frames'],2) for k in ['clean','input','vae','sonicmaster'])
        for branch,k in FAD_LOCK['branches']:
            raw=z[branch] if branch!='blend' else (1-k)*z['sonicmaster']+k*z['input']
            pcm=encoded(raw);digest=hashlib.sha256(pcm).hexdigest()
            key=branch+':'+str(k)
            assert digest==item['expected_pcm'][key],(sid,key)
            seed=int(hashlib.sha256(('vrg-fad-20261108:'+item['source_id']).encode()).hexdigest()[:8],16)
            memo_key=(digest,seed)
            if memo_key not in memo:
                embed_key=str(len(requests))
                p=temp/(embed_key+'.wav');p.write_bytes(pcm)
                requests.append(dict(key=embed_key,path=str(p),seed=seed,source_id=item['source_id']))
                memo[memo_key]=embed_key
            rows.append(dict(sample_id=sid,source_id=item['source_id'],branch=branch,coefficient=k,
                pcm_sha256=digest,frames=item['common_frames'],seed=seed,embedding_key=memo[memo_key]))
    print('FAD PCM',len(rows),flush=True)
save('export_receipts.json',rows)
# Same released feature routine; only its RNG seed is set identically across a source.
# Assert the returned 10s crop equals the predeclared offset, and record that offset.
original_features=hook.get_audio_features
pending=[];crop_receipts=[]
def seeded_features(sample,audio_data,max_len,data_truncating,data_filling,audio_cfg,require_grad=False):
    item=pending.pop(0)
    assert data_truncating=='rand_trunc' and max_len==480000
    np.random.seed(item['seed'])
    offset=int(np.random.RandomState(item['seed']).randint(0,len(audio_data)-max_len+1)) if len(audio_data)>max_len else 0
    result=original_features(sample,audio_data,max_len,data_truncating,data_filling,audio_cfg,require_grad)
    assert len(audio_data)>=max_len and torch.equal(result['waveform'],audio_data[offset:offset+max_len])
    crop_receipts.append(dict(embedding_key=item['key'],source_id=item['source_id'],seed=item['seed'],
        resampled_frames=len(audio_data),crop_start_48k=offset,crop_frames_48k=max_len))
    return result
hook.get_audio_features=seeded_features
emb={}
try:
    for start in range(0,len(requests),16):
        batch=requests[start:start+16];pending[:]=batch
        with torch.no_grad():values=clap.get_audio_embedding_from_filelist([r['path'] for r in batch],use_tensor=False)
        assert not pending and values.shape==(len(batch),512) and np.isfinite(values).all()
        for r,v in zip(batch,values):emb[r['key']]=v.astype('float64')
        np.savez_compressed(OUT/'embeddings.npz',**emb)
        save('crop_receipts.json',crop_receipts)
        save('status.json',dict(status='running',embeddings=len(emb),expected=len(requests)))
        print('FAD EMBEDDINGS',len(emb),'/',len(requests),flush=True)
finally:hook.get_audio_features=original_features
lookup={(r['sample_id'],r['branch'],r['coefficient']):emb[r['embedding_key']] for r in rows}
def fad(a,b):
    m1=a.mean(0);m2=b.mean(0);s1=np.cov(a,rowvar=False);s2=np.cov(b,rowvar=False)
    cm=sqrtm(s1@s2);imag=float(np.max(np.abs(cm.imag))) if np.iscomplexobj(cm) else 0.
    primary=float((m1-m2)@(m1-m2)+np.trace(s1+s2-2*cm.real))
    # Stable independent Gaussian-distance identity for rank-deficient small cohorts.
    aa=(a-m1)/np.sqrt(len(a)-1);bb=(b-m2)/np.sqrt(len(b)-1)
    stable=float((m1-m2)@(m1-m2)+np.sum(aa*aa)+np.sum(bb*bb)-2*np.linalg.svd(aa@bb.T,compute_uv=False).sum())
    assert np.isfinite(primary) and np.isfinite(stable) and abs(primary-stable)<1e-5
    return dict(fad_clap=primary,stable_crosscheck=stable,max_imag_sqrtm=imag)
groups={'single':[sid for sid,r in FAD_LOCK['samples'].items() if r['num_degradations']==1],
    'double_triple':[sid for sid,r in FAD_LOCK['samples'].items() if r['num_degradations'] in [2,3]],
    'all':list(FAD_LOCK['samples'])}
results=[]
for group,ids in groups.items():
    ref=np.stack([lookup[(sid,'clean',None)] for sid in ids])
    for branch,k in FAD_LOCK['branches']:
        if branch=='clean':continue
        pred=np.stack([lookup[(sid,branch,k)] for sid in ids])
        results.append(dict(group=group,branch=branch,coefficient=k,samples=len(ids),
            sources=len({FAD_LOCK['samples'][sid]['source_id'] for sid in ids}),**fad(ref,pred)))
save('fad_summary.json',results)
save('status.json',dict(status='complete',rows=len(rows),embeddings=len(emb),samples=len(FAD_LOCK['samples']),
    sources=len({r['source_id'] for r in rows}),seconds=time.time()-float(os.environ['VRG_FAD_STARTED']),
    limitation='paired deterministic 10s CLAP crop within common support; NOT whole-song/full-support FAD; small-cohort descriptive'))
print('FAD COMPLETE',flush=True)
