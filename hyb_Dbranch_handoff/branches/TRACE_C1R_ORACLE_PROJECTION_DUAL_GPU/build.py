import json,base64,zlib,hashlib
from pathlib import Path
import nbformat as nb
root=Path(__file__).resolve().parent;src={p.name:p.read_bytes() for p in sorted((root/'runtime').iterdir()) if p.is_file() and p.suffix in ('.py','.json')};hashes={k:hashlib.sha256(v).hexdigest() for k,v in src.items()};code=hashlib.sha256(json.dumps(hashes,sort_keys=True,separators=(',',':')).encode()).hexdigest();blob={k:base64.b64encode(zlib.compress(v,9)).decode() for k,v in src.items()}
for name,mode,desc in [('01_TRACE_C1R_A_CPU.ipynb','CPU_R64','CPU only, real Restoration64 validation, optional MATH mode without dataset. Restricted operator projection audit; no training.'),('02_TRACE_C1R_B_DUAL_GPU.ipynb','PILOT','One Kaggle T4 x2 session. Matched independent oracle workers, no ResearchBank or checkpoints. Auto-merge reports and models. CPU math canaries included.')]:
 cfg={'MODE':mode,'SEED':83,'PILOT_UPDATES':300,'SYNTH_UPDATES':2,'WORK_ROOT':'/kaggle/working','INPUT_ROOT':'/kaggle/input','DATA_OVERRIDE':'','CPU_THREADS':2,'AUTO_INSTALL_MISSING':True,'AUTO_RESUME':True,'ALLOW_SINGLE_GPU':False,'CHECKPOINT_INTERVAL_SEC':300,'RESTORE_A':'','RESTORE_B':'','RESTORE_CPU':'','ENABLE_HF_BACKUP':False,'HF_REPO':'','CODE_ID':code}
 c1='\n'.join(f'{k} = {v!r}' for k,v in cfg.items())+'\nCONFIG = {k: globals()[k] for k in '+repr(list(cfg))+'}\nprint(CONFIG)'
 c2='''from pathlib import Path
import base64,zlib,hashlib,json,sys,os,subprocess
RUNTIME=Path(WORK_ROOT)/('_trace_c1r_runtime_'+CODE_ID[:12]);RUNTIME.mkdir(parents=True,exist_ok=True)
'''+f'RUNTIME_HASHES={hashes!r}\nRUNTIME_BLOB={blob!r}\n'+'''assert hashlib.sha256(json.dumps(RUNTIME_HASHES,sort_keys=True,separators=(',',':')).encode()).hexdigest()==CODE_ID
for k,v in RUNTIME_BLOB.items():
    data=zlib.decompress(base64.b64decode(v));assert hashlib.sha256(data).hexdigest()==RUNTIME_HASHES[k]
    p=RUNTIME/k
    if not p.exists() or p.read_bytes()!=data:
        tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_bytes(data);os.replace(tmp,p)
print('[RUNTIME VERIFIED]',CODE_ID)
'''
 c3='''from pathlib import Path
import os,sys,subprocess,json
config=RUNTIME/('config_'+MODE+'.json');config.write_text(json.dumps(CONFIG,sort_keys=True))
env=dict(os.environ,OMP_NUM_THREADS=str(CPU_THREADS),OPENBLAS_NUM_THREADS=str(CPU_THREADS),MKL_NUM_THREADS=str(CPU_THREADS),PYTHONUNBUFFERED='1')
proc=subprocess.Popen([sys.executable,'-u',str(RUNTIME/'launch.py'),str(config)],cwd=RUNTIME,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
try:
    for line in proc.stdout:print(line,end='',flush=True)
    rc=proc.wait()
except BaseException:
    proc.terminate();raise
if rc:raise RuntimeError(f'C1R failed: exit {rc}. Inspect first worker exception and retain checkpoints.')
'''
 n=nb.v4.new_notebook(cells=[nb.v4.new_markdown_cell('# TRACE-C1R / Oracle value and structured projection\n'+desc+'\n\nPILOT is privileged, not blind inference. No scientific performance guarantee. MODE=SYNTHETIC is technical QA only. Read README_VI.md. Do not use legacy test tracks.'),nb.v4.new_code_cell(c1),nb.v4.new_markdown_cell('## SHA256 verified embedded runtime'),nb.v4.new_code_cell(c2),nb.v4.new_markdown_cell('## Run, verify, resume and export'),nb.v4.new_code_cell(c3)],metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}});nb.write(n,root/name)
print('CODE_ID',code)
