from pathlib import Path
import base64,hashlib,zipfile,io,json,nbformat
R=Path(__file__).parent;rt=R/'runtime';files=sorted(p for p in rt.iterdir() if p.is_file() and p.suffix in ('.py','.csv','.json'));buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files:
        item=zipfile.ZipInfo(p.name,(2026,12,15,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;z.writestr(item,p.read_bytes())
payload=buf.getvalue();code=hashlib.sha256(payload).hexdigest();blob=base64.b64encode(payload).decode()
cfg=dict(MODE='PILOT',WORK_ROOT='/kaggle/working/TRACE_C2A',INPUT_ROOT='/kaggle/input',DATA_OVERRIDE='',BANK_OVERRIDE='',RESTORE_ROOT='',ALLOW_SINGLE_GPU=False,AUTO_INSTALL_MISSING=True,AUTO_RESUME=True,ENABLE_HF_BACKUP=False,HF_REPO='',ALLOW_PINNED_CODEC_DOWNLOAD=True,CODE_ID=code,CPU_THREADS=2,SEED=83,TRAIN_CACHE=120,UPDATES=240,BATCH=2,WIDTH=48,PACK=64,LR=.0003,NOISE_STD=.35,ENDPOINT_WEIGHT=.25,FLOW_STEPS=8,SYNTH_CACHE=12,SYNTH_UPDATES=3,CHECKPOINT_STEPS=50,CHECKPOINT_INTERVAL_SEC=300)
md='''# TRACE-C2A — Constrained Conditional Distribution Pilot

**Kaggle inputs:** Restoration64 + original ResearchBank v1 Final. GPU T4 x2, Internet ON. Run All. No previous results dataset required: K2 reference rows and pinned asset identities are embedded.

One shared frozen KVAE encoder, full-band waveform free-space transport (NOT native KVAE latent flow). Four matched training arms: DIRECT_CONSTR, DET_FLOW_CONSTR, STOCH_POST, STOCH_CONSTR. Each 240 optimizer updates, same seed 83 and 120 base training pairs, stereo-symmetric augmentation on exact mono. Both GPUs encode disjoint feature shards and share an authenticated cache. Each GPU trains one point-estimate and one stochastic arm. No SonicMaster training/inference. No best-of-N.

240 matched C1R cases (4 s context, 2 s scoring). True operator is supplied to ALL models and physics. Oracle-only mechanism screening, not blind restoration. Wrong-gain diagnostics are restricted mismatch probes. Four prespecified stochastic draws, energy score, mean/sample waveform risk, stereo collision stress-test, and paired track bootstrap. The mono collision law is artificially defined, not the natural music posterior. Pilot single-seed, validation only. Not mastering, not independent test, not a novelty or publication-success claim.

Default verified local resume; to restore after session loss set RESTORE_ROOT to a merged snapshots ZIP or directory containing extracted worker snapshots, in a fresh WORK_ROOT. Optional private HF backup: set HF_REPO and ENABLE_HF_BACKUP=True with Kaggle secret HF_CHECKPOINT_TOKEN. Without a verified off-session backup, loss of the Kaggle working directory can lose progress. See README.
'''
c1='''# Only paths, backup and explicit recovery settings are intended to be edited.
import os, json
from pathlib import Path
CFG = %s
if CFG['HF_REPO']:
    CFG['ENABLE_HF_BACKUP'] = True
# Developer-only synthetic CPU QA; NEVER use this as a real-model benchmark.
if os.environ.get('TRACE_C2A_SYNTHETIC_QA') == '1':
    CFG.update(MODE='SYNTHETIC', WORK_ROOT=os.environ['TRACE_C2A_QA_ROOT'], INPUT_ROOT=os.environ['TRACE_C2A_QA_ROOT'], AUTO_INSTALL_MISSING=False, ENABLE_HF_BACKUP=False, RESTORE_ROOT=os.environ.get('TRACE_C2A_QA_RESTORE',''))
print(CFG)
'''%repr(cfg)
c2='''# Check embedded runtime and materialize exact sources, including authenticated K2 references.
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
print('Runtime verified', RUNTIME)
'''%blob
c3='''# Fresh subprocess: dependency preflight, pinned asset verification, isolated two-GPU workers, automatic MERGE.
import sys, subprocess
config_path = RUNTIME / 'config_C2A.json'
config_path.write_text(json.dumps(CFG))
subprocess.run([sys.executable,'-u',str(RUNTIME/'launch_c2.py'),str(config_path)],check=True,cwd=RUNTIME)
'''
nb=nbformat.v4.new_notebook(cells=[nbformat.v4.new_markdown_cell(md),nbformat.v4.new_code_cell(c1),nbformat.v4.new_code_cell(c2),nbformat.v4.new_code_cell(c3)],metadata={'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'},'language_info':{'name':'python'},'accelerator':'GPU','kaggle':{'accelerator':'gpu','isInternetEnabled':True}});nbformat.validate(nb);nbformat.write(nb,R/'01_TRACE_C2A_CONSTRAINED_DISTRIBUTION_DUAL_GPU.ipynb');(R/'BUILD.json').write_text(json.dumps({'code_id':code,'members':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}},indent=2));print('CODE_ID',code,'embedded bytes',len(payload))
