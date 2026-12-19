"""Dependency checks before dataset verification, model loads or GPU work."""
from pathlib import Path
import importlib
import importlib.metadata as md
import io
import json
import os
import re
import site
import subprocess
import sys
import tempfile
from common import heartbeat, runtime_versions

CPU={'numpy':'numpy','scipy':'scipy','pandas':'pandas','soundfile':'soundfile',
     'scikit-learn':'sklearn','huggingface_hub':'huggingface_hub','threadpoolctl':'threadpoolctl'}
GPU={**CPU,'torch':'torch','torchaudio':'torchaudio','diffusers==0.42.0':'diffusers',
     'transformers==5.20.2':'transformers','accelerate':'accelerate','safetensors':'safetensors',
     'pyyaml':'yaml','scikit-image':'skimage','datasets':'datasets','sentencepiece':'sentencepiece',
     'protobuf':'google.protobuf','pyloudnorm':'pyloudnorm','librosa':'librosa','tqdm':'tqdm'}

def installed(spec):
    name,_,pin=spec.partition('==')
    try:
        version=md.version(name)
        return not pin or version==pin
    except md.PackageNotFoundError:return False

def import_failures(deps):
    code='''import importlib,json,sys
result={}
for m in json.loads(sys.argv[1]):
 try: importlib.import_module(m); result[m]=None
 except Exception as e: result[m]=type(e).__name__+": "+str(e)
print("A2P_IMPORTS="+json.dumps(result))
'''
    r=subprocess.run([sys.executable,'-c',code,json.dumps(list(deps.values()))],
                     capture_output=True,text=True,timeout=420)
    lines=[l for l in r.stdout.splitlines() if l.startswith('A2P_IMPORTS=')]
    if r.returncode or not lines:raise RuntimeError('Dependency import child failed: '+r.stderr[-2000:])
    found=json.loads(lines[-1].split('=',1)[1])
    return {s:found[m] for s,m in deps.items() if found[m] is not None}

def dependency_preflight(kind,config):
    for key,value in [('OMP_NUM_THREADS','2'),('OPENBLAS_NUM_THREADS','2'),('MKL_NUM_THREADS','2'),
                      ('TOKENIZERS_PARALLELISM','false'),('HF_HUB_DISABLE_XET','1'),('PIP_NO_CACHE_DIR','1')]:
        os.environ.setdefault(key,value)
    deps=dict(GPU if kind=='GPU' else CPU)
    root=Path(config.get('INPUT_ROOT','/kaggle/input'))
    roots=([Path(config['BANK_OVERRIDE'])] if config.get('BANK_OVERRIDE') else
           sorted({p.parent for p in root.rglob('RESEARCHBANK_COMPLETE.json')}))
    bank=roots[0] if len(roots)==1 else None
    # Only dependency declarations are read here; dataset validation follows imports.
    if kind=='GPU' and bank and (bank/'cache/protocol.json').is_file():
        versions=json.loads((bank/'cache/protocol.json').read_text()).get('versions',{})
        for package in ('numpy','scikit-image'):
            version=versions.get(package)
            if version and re.fullmatch(r'[0-9][A-Za-z0-9.+_-]*',str(version)):
                module=deps.pop(package);deps[package+'=='+version]=module
    before={}
    if kind=='GPU':
        for name in ('torch','torchaudio'):
            try:before[name]=md.version(name)
            except md.PackageNotFoundError:raise RuntimeError('Use a Kaggle GPU image with its original Torch stack.')
    def refresh():
        importlib.invalidate_caches()
        for p in [*site.getsitepackages(),site.getusersitepackages()]:
            if Path(p).is_dir() and p not in sys.path:site.addsitedir(p)
    def install(specs,repair=False):
        if not specs:return
        if any(s.partition('==')[0] in ('torch','torchaudio') for s in specs):
            raise RuntimeError('Torch/torchaudio import failed. Select a compatible Kaggle GPU image; stack is not replaced.')
        wheel=bank/'runtime/wheels' if bank else None
        if wheel and wheel.is_dir():
            cmd=[sys.executable,'-m','pip','install','--no-index','--no-deps','--find-links',str(wheel)]
            if repair:cmd.append('--force-reinstall')
            r=subprocess.run(cmd+specs,timeout=600);refresh()
            if r.returncode==0:return
        pins=[name+'=='+v for name,v in before.items()]
        if kind=='GPU':pins+=['diffusers==0.42.0','transformers==5.20.2']
        with tempfile.TemporaryDirectory() as temp:
            constraint=Path(temp)/'constraints.txt';constraint.write_text('\n'.join(pins)+'\n')
            cmd=[sys.executable,'-m','pip','install','--disable-pip-version-check','--retries','2','--timeout','30','-c',str(constraint)]
            if repair:cmd+=['--force-reinstall','--no-deps']
            subprocess.run(cmd+specs,check=True,timeout=900)
        refresh()
    with heartbeat('00 Dependencies: imports and actual APIs'):
        install([s for s in deps if not installed(s)])
        failed=import_failures(deps)
        if failed:
            print('[REPAIR IMPORTS]',failed,flush=True);install(list(failed),repair=True)
        failed=import_failures(deps)
        if failed:raise RuntimeError('Dependency preflight blocked: '+str(failed))
        for spec,module in deps.items():
            if not installed(spec):raise RuntimeError('Dependency version still differs: '+spec)
            imported=importlib.import_module(module)
            _,separator,pin=spec.partition('==')
            loaded=getattr(imported,'__version__',None)
            if separator and loaded is not None and str(loaded)!=pin:
                raise RuntimeError('Kernel has an old imported '+module+'. Restart session and Run All with the same notebook.')
        if any(md.version(k)!=v for k,v in before.items()):raise RuntimeError('Torch stack unexpectedly changed')
        import numpy as np
        import soundfile as sf
        wave=np.zeros((4410,2),np.float32);buf=io.BytesIO()
        sf.write(buf,wave,44100,format='WAV',subtype='FLOAT');buf.seek(0)
        read,rate=sf.read(buf,dtype='float32',always_2d=True)
        if rate!=44100 or not np.array_equal(read,wave):raise RuntimeError('FLOAT WAV API self-test failed')
        if kind=='GPU':
            import torch,torchaudio,pyloudnorm as pyln
            t=np.arange(44100)/44100;tone=.1*np.sin(2*np.pi*440*t)
            value=float(pyln.Meter(44100).integrated_loudness(np.column_stack((tone,tone))))
            if not np.isfinite(value) or not -35<value<-10:raise RuntimeError('LUFS API self-test failed')
            if not torch.cuda.is_available():raise RuntimeError('Enable a Kaggle GPU accelerator')
            if tuple(torchaudio.functional.melscale_fbanks(1025,0.,22050.,128,44100).shape)!=(1025,128):
                raise RuntimeError('Torchaudio filterbank API mismatch')
            print('[LUFS PREFLIGHT PASS]',round(value,4),flush=True)
        print('[DEPENDENCY PREFLIGHT PASS]',runtime_versions(),flush=True)
    return True
