"""Fresh interpreter entry point. Preflight all imports, pin M19 data ABI and SM dependencies."""
import os, sys, json, subprocess, importlib, importlib.metadata as md, tempfile
from pathlib import Path
os.environ.setdefault('OMP_NUM_THREADS','2');os.environ.setdefault('OPENBLAS_NUM_THREADS','2');os.environ.setdefault('MKL_NUM_THREADS','2');os.environ.setdefault('TOKENIZERS_PARALLELISM','false');os.environ.setdefault('HF_HUB_DISABLE_XET','1')

def preflight(cfg):
    if cfg['STUDY']=='MERGE':
        for name in ('numpy','pandas'):importlib.import_module(name)
        return
    deps={'numpy':'numpy','scipy':'scipy','soundfile':'soundfile','pandas':'pandas','torch':'torch','librosa':'librosa','scikit-image':'skimage','pyloudnorm':'pyloudnorm'}
    pins={'numpy':'2.1.3','scipy':'1.16.3','soundfile':'0.14.0','librosa':'0.11.0','scikit-image':'0.25.2'} if cfg['MODE']=='FULL' else {}
    if cfg['STUDY']=='C0' and cfg['MODE']=='FULL':
        pins.update(diffusers='0.42.0',transformers='5.20.2')
        if cfg.get('RUN_PERCEPTUAL'):
            deps['audiobox-aesthetics']='audiobox_aesthetics.infer';pins['audiobox-aesthetics']='0.0.4'
    fixed={}
    for p in ('torch','torchaudio','torchvision'):
        try:fixed[p]=md.version(p)
        except md.PackageNotFoundError:
            if p=='torch' or (p=='torchaudio' and cfg['STUDY']=='C0' and cfg['MODE']=='FULL'):raise RuntimeError('Missing Kaggle Torch stack; select GPU image')
    missing=[]
    for pkg,mod in deps.items():
        try:v=md.version(pkg);ok=not (pkg in pins and v!=pins[pkg])
        except md.PackageNotFoundError:ok=False
        if not ok:missing.append(pkg+('=='+pins[pkg] if pkg in pins else ''))
    if missing:
        if not cfg.get('AUTO_INSTALL_MISSING',True):raise RuntimeError('Missing/mismatched dependencies '+str(missing))
        print('[DEPENDENCY INSTALL]',missing,flush=True)
        with tempfile.TemporaryDirectory() as t:
            c=Path(t)/'constraints.txt';c.write_text('\n'.join(k+'=='+v for k,v in {**fixed,**pins}.items())+'\n');subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--retries','2','--timeout','30','-c',str(c),*missing],check=True,timeout=900)
        importlib.invalidate_caches()
    if any(md.version(k)!=v for k,v in fixed.items()):raise RuntimeError('Torch stack unexpectedly changed')
    if cfg['STUDY']=='C0' and cfg['MODE']=='FULL':
        from bootstrap import dependency_preflight
        dependency_preflight('GPU',cfg)
    for pkg,mod in deps.items():
        q=importlib.import_module(mod)
        if pkg in pins and md.version(pkg)!=pins[pkg]:raise RuntimeError('M19 dependency pin mismatch '+pkg)
        print('[IMPORT PASS]',mod,md.version(pkg),flush=True)
    import numpy as np,pyloudnorm as pyln
    import post
    x=np.random.default_rng(7).normal(size=(2,8192)).astype(np.float32)*.03
    assert np.isfinite(post.metric_row(x,x,44100)['KL_mel'])
    t=np.arange(44100)/44100;y=.1*np.sin(2*np.pi*440*t);assert np.isfinite(pyln.Meter(44100).integrated_loudness(np.stack([y,y],1)))
    print('[METRIC PREFLIGHT PASS]',flush=True)

if __name__=='__main__':
    cfg=json.loads(Path(sys.argv[1]).read_text());assert cfg['MODE'] in ('FULL','SYNTHETIC');preflight(cfg)
    if cfg['STUDY']=='MERGE':import merge_next as stage
    elif cfg['STUDY']=='C0':import c0 as stage
    elif cfg['STUDY']=='B3':import b3 as stage
    else:raise RuntimeError('Unknown study')
    print(stage.run(cfg),flush=True)
