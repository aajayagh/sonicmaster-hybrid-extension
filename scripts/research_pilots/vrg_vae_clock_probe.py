"""Instrumented VAE-only diagnostic; never replaces original caches."""
import os,sys,time,signal,json,hashlib,subprocess,math
from pathlib import Path
os.environ.setdefault('VAE_PROBE_STARTED',str(time.time()))
def deadline(signum,frame):raise TimeoutError('VAE-only probe20-minute cap')
signal.signal(signal.SIGALRM,deadline)
left=int(1200-(time.time()-float(os.environ['VAE_PROBE_STARTED'])));assert left>0
signal.alarm(left)
if os.environ.get('VAE_PROBE_READY')!='1':
    subprocess.run([sys.executable,'-m','pip','install','-q','diffusers==0.35.1','transformers==4.57.1','accelerate==1.11.0'],check=True)
    os.environ['VAE_PROBE_READY']='1';os.execv(sys.executable,[sys.executable]+sys.argv)
import torch,numpy as np,soundfile as sf,importlib.metadata
from diffusers import AutoencoderOobleck
OUT=Path('/kaggle/working/vrg_vae_probe');OUT.mkdir(exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def save(name,d):
    p=OUT/name;t=p.with_suffix('.part');t.write_text(json.dumps(d,indent=2));os.replace(t,p)
def compare(a,b):
    a=a.astype('float64');b=b.astype('float64');a0=a-a.mean(0);b0=b-b.mean(0)
    return dict(relative_rms_error=float(np.sqrt(np.sum((a-b)**2)/(np.sum(b*b)+1e-30))),correlation=float(np.sum(a0*b0)/(np.sqrt(np.sum(a0*a0)*np.sum(b0*b0))+1e-30)),max_abs_error=float(abs(a-b).max()))
roots=[p.parent for p in Path('/kaggle/input').rglob('vrg_cache_smoke/receipts.json')];assert len(roots)==1;D=roots[0]
receipts=json.loads((D/'receipts.json').read_text())
assets=list(Path('/kaggle/input').rglob('diffusion_pytorch_model.safetensors'));assert len(assets)==1;V=assets[0].parent
prov=json.loads((V/'provenance.json').read_text());assert prov['revision']=='f21265c1e2710b3bd2386596943f0007f55f802e'
for a in prov['assets']:assert sha(V/a['file'])==a['sha256']
assert torch.cuda.is_available();torch.set_num_threads(2)
vae=AutoencoderOobleck.from_pretrained(str(V),local_files_only=True).to('cuda').eval()
hop=math.prod(vae.config.downsampling_ratios);assert isinstance(hop,int) and 0<hop<44100
save('environment.json',dict(gpu=torch.cuda.get_device_name(0),torch=torch.__version__,packages={n:importlib.metadata.version(n) for n in ['numpy','diffusers','transformers','soundfile']},vae_revision=prov['revision'],hop_samples=hop,vae_config=dict(vae.config),amendment_sha256=AMENDMENT_SHA256))
def decode(y,tf32):
    torch.backends.cuda.matmul.allow_tf32=tf32;torch.backends.cudnn.allow_tf32=tf32
    x=torch.tensor(y.T,dtype=torch.float32,device='cuda').unsqueeze(0)
    with torch.inference_mode():return vae.decode(vae.encode(x).latent_dist.mode()).sample.cpu().squeeze(0).numpy().T.copy()
rows=[]
try:
    for sid in ['1406227_deg1','1406227_deg4','1406227_deg5','1406227_deg6']:
        rec=next(r for r in receipts if r['sample_id']==sid)
        p=D/'audio'/f'{sid}_input.wav';assert sha(p)==rec['wav_hashes']['input']
        cache=D/'float_cache'/f'{sid}.npz';assert sha(cache)==rec['float_cache_sha256']
        x,sr=sf.read(p,always_2d=True);assert sr==44100 and x.shape[1]==2
        with np.load(cache) as z:old=z['vae'].copy()
        repeat=decode(x,True);precise=decode(x,False)
        xp=np.pad(x,((hop,0),(0,0)))[:len(x)];xm=np.pad(x[hop:],((0,hop),(0,0)))
        plus=decode(xp,True);minus=decode(xm,True)
        assert repeat.shape==precise.shape==plus.shape==minus.shape==old.shape
        n=len(old);margin=44100
        row=dict(sample_id=sid,input_sha256=sha(p),cache_sha256=sha(cache),input_frames=len(x),output_frames=n,hop=hop,repeat_vs_cache=compare(repeat,old),tf32_off_vs_repeat=compare(precise,repeat),tf32_off_vs_input=compare(precise,x[:n]),repeat_vs_input=compare(repeat,x[:n]),positive_hop=compare(plus[margin+hop:n-margin],repeat[margin:n-margin-hop]),negative_hop=compare(minus[margin:n-margin-hop],repeat[margin+hop:n-margin]))
        out=OUT/f'{sid}_probe.npz';np.savez_compressed(out,repeat=repeat,tf32_off=precise,positive_hop=plus,negative_hop=minus)
        row['probe_sha256']=sha(out);rows.append(row);save('results.json',rows);print('PROBE',sid,json.dumps(row),flush=True)
    save('status.json',dict(status='complete',samples=4,decodes=16,seconds=time.time()-float(os.environ['VAE_PROBE_STARTED']),candidate_scoring='not_run',original_cache_replaced=False))
except Exception as exc:
    save('status.json',dict(status='failed',error_type=type(exc).__name__,error=str(exc),completed_samples=len(rows)));raise
