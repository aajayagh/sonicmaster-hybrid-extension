from pathlib import Path
import base64,hashlib,zipfile,io,json,nbformat
R=Path(__file__).parent;rt=R/'runtime';files=[p for p in sorted(rt.iterdir()) if p.suffix in ('.py','.csv','.json')];buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:z.writestr(p.name,p.read_bytes())
payload=buf.getvalue();code=hashlib.sha256(payload).hexdigest();blob=base64.b64encode(payload).decode();cfg=dict(MODE='PILOT',WORK_ROOT='/kaggle/working/TRACE_K3',INPUT_ROOT='/kaggle/input',DATA_OVERRIDE='',BANK_OVERRIDE='',AUTO_RESUME=True,ENABLE_HF_BACKUP='AUTO',HF_REPO='',RESTORE_BUNDLE='',RESTORE_GPU0='',RESTORE_GPU1='',CHECKPOINT_INTERVAL_SEC=300,CPU_THREADS=1,CODE_ID=code)
md='''# TRACE-K3 — Pretrained SonicMaster Ambiguous-Information Audit

**Inputs:** Restoration64 + original ResearchBank v1 Final. K01/K2/C1R historical metric subsets are authenticated inside this notebook; do not attach their reports again.

GPU T4 ×2, Internet ON, Run All. Inference only. 240 exact C1R cases with 4s context/2s scoring; fixed 48-case native 30s context ablation (same scored samples). Both GPU workers run the same pinned pretrained model on disjoint sets of tracks. Generic prompt is primary; task-informed prompt and true operator projections are privileged diagnostics, not blind restoration. No model training, no per-case output selection. All results validation-only.

Default local resume. Configure `HF_REPO` for optional verified immutable private remote snapshots (Kaggle Secret `HF_CHECKPOINT_TOKEN`); without an off-session backup, losing the working directory may lose progress. See README for recovery. Outputs MERGED reports + snapshots. CPU synthetic mode is QA only.
'''
c1='''# Locked pilot settings. Adjust only paths and backup configuration, not scientific protocol.
import os, json
from pathlib import Path
CFG = %s
# Explicit test override: synthetic CPU mock only, never a real-model benchmark.
if os.environ.get('TRACE_K3_SYNTHETIC_QA') == '1':
    CFG.update(MODE='SYNTHETIC', WORK_ROOT=os.environ['TRACE_K3_QA_ROOT'], INPUT_ROOT=os.environ['TRACE_K3_QA_ROOT'], ENABLE_HF_BACKUP=False, RESTORE_BUNDLE=os.environ.get('TRACE_K3_QA_RESTORE',''))
print(CFG)
'''%repr(cfg)
c2='''# Authenticate and materialize the self-contained runtime and historical references.
import base64, hashlib, zipfile, io
RUNTIME = Path(CFG['WORK_ROOT']) / ('_runtime_' + CFG['CODE_ID'][:12])
RUNTIME.mkdir(parents=True, exist_ok=True)
raw = base64.b64decode(%r)
assert hashlib.sha256(raw).hexdigest() == CFG['CODE_ID'], 'Embedded runtime checksum failure'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    for item in z.infolist():
        assert Path(item.filename).name == item.filename
        dest = RUNTIME / item.filename
        dest.write_bytes(z.read(item.filename))
print('Runtime and historical metrics verified', RUNTIME)
'''%blob
c3='''# Fresh interpreter: dependency/API preflight, verified assets, two GPU workers, automatic CPU MERGE.
import sys, subprocess
config_path=RUNTIME/'config_K3.json'
config_path.write_text(json.dumps(CFG))
subprocess.run([sys.executable,'-u',str(RUNTIME/'launch_k3.py'),str(config_path)],check=True,cwd=RUNTIME)
'''
nb=nbformat.v4.new_notebook(cells=[nbformat.v4.new_markdown_cell(md),nbformat.v4.new_code_cell(c1),nbformat.v4.new_code_cell(c2),nbformat.v4.new_code_cell(c3)],metadata={'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'},'language_info':{'name':'python'},'accelerator':'GPU','kaggle':{'accelerator':'gpu','isInternetEnabled':True}});nbformat.validate(nb);nbformat.write(nb,R/'01_TRACE_K3_PRETRAINED_AMBIGUOUS_DUAL_GPU.ipynb');(R/'BUILD.json').write_text(json.dumps({'code_id':code,'members':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}},indent=2));print('CODE_ID',code,'embedded bytes',len(payload))
