from pathlib import Path
import hashlib, json, nbformat as nb
R=Path(__file__).resolve().parent
source=(R/'trace_b.py').read_text();merge=(R/'merge_b.py').read_text();contract=json.loads((R/'reference_contract.json').read_text())

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def dependencies(names):
    return '''# Dependency preflight: no model or dataset is opened yet.
import importlib, importlib.util, subprocess, sys
for pkg in %r:
    if importlib.util.find_spec(pkg) is None:
        if pkg == 'torch' or not AUTO_INSTALL_MISSING:
            raise RuntimeError('Required dependency unavailable: '+pkg)
        subprocess.check_call([sys.executable,'-m','pip','install','--disable-pip-version-check',pkg])
    try:
        m=importlib.import_module(pkg)
        print('[IMPORT PASS]',pkg,getattr(m,'__version__','available'))
    except Exception as e:
        raise RuntimeError('Import failed: '+pkg+'; repair environment before running data/model code') from e
''' % names

def embed(mod,src):
    return f'''# Self-contained, SHA256-verified runtime. No extra files need uploading.
from pathlib import Path
import hashlib, importlib.util
runtime_dir=Path(WORK_ROOT)/'_trace_b_runtime'
runtime_dir.mkdir(parents=True,exist_ok=True)
_source={src!r}
_expected={sha(src)!r}
assert hashlib.sha256(_source.encode()).hexdigest()==_expected
_runtime=runtime_dir/{(mod+'.py')!r}
_runtime.write_bytes(_source.encode())
assert hashlib.sha256(_runtime.read_bytes()).hexdigest()==_expected
_spec=importlib.util.spec_from_file_location({mod!r},_runtime)
_impl=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_impl)
print('[RUNTIME SHA PASS]',_expected)
'''

def save(name,cells):
    n=nb.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}})
    for c in cells:
        if c.cell_type=='code':compile(c.source,name,'exec')
    nb.validate(n);nb.write(n,R/name)

for j,desc in enumerate(['All operator families / seed 31','All operator families / seed 59','All operator families / seed 83','Hold out all echo operations / seed 31','Hold out all clipping and dynamics operations / seed 31']):
    config=f'''# Run independently on ONE GPU session. Change nothing unless needed.
MODE='FULL'  # SMOKE: 3 updates/variant, 12 development cases. FULL: 1500 updates/variant, 444 cases.
JOB_ID={j}
FULL_UPDATES=1500
CPU_THREADS=2
INPUT_ROOT='/kaggle/input'
DATA_OVERRIDE=''  # only if auto-discovery fails; must point to extracted Restoration64
WORK_ROOT='/kaggle/working'
AUTO_INSTALL_MISSING=True
CHECKPOINT_INTERVAL_SEC=300
ENABLE_HF_BACKUP=False  # optional, private repo, asynchronous; no final upload barrier
HF_REPO=''
RESTORE_ZIP=''  # explicit verified local snapshot only; no automatic resume
CONFIG={{k:globals()[k] for k in ('MODE','JOB_ID','FULL_UPDATES','CPU_THREADS','INPUT_ROOT','DATA_OVERRIDE','WORK_ROOT','CHECKPOINT_INTERVAL_SEC','ENABLE_HF_BACKUP','HF_REPO','RESTORE_ZIP')}}
'''
    intro=f'''# D027-TRACE-B | GPU {j+1}/5\n\n**{desc}.** Unified blind restoration feasibility; not a SonicMaster fine-tune.\n\n- Attach **Restoration64** (extracted). No A2P, ResearchBank, A1 archive, or specialist checkpoint needed. Exact TRACE-A dataset fingerprint and split are embedded.\n- Use one GPU per notebook; each job runs DIRECT, SELF_AUX and TRANSFER with the same updates and same restoration inputs, plus COPY evaluation.\n- No task names, operator parameters, clean references, or donor signal enter restoration inference. Donor/target are used only in the separate forward-transfer diagnostic.\n- FULL is exploratory development validation, not independent test. All 12 reserved test tracks are excluded.\n- Local checkpoint every 300 s at training-update boundaries and variant completion. Optional HF worker does not block training.\n- Keep `*_reports.zip` and `*_models.zip`. Do not average weights across jobs.\n'''
    save(f'{j+1:02d}_TRACE_B_GPU{j+1}.ipynb',[nb.v4.new_markdown_cell(intro),nb.v4.new_code_cell(config),nb.v4.new_code_cell(dependencies(['torch','numpy','pandas','scipy','soundfile'])),nb.v4.new_code_cell(embed('trace_b',source)),nb.v4.new_code_cell(f'REFERENCE_CONTRACT={contract!r}\nreport_path=_impl.run(CONFIG,REFERENCE_CONTRACT)\nprint(report_path)')])
config='''MODE='SYNTHETIC'
JOB_ID=0  # change to 1..4 only if reproducing all five local synthetic QA jobs
CPU_THREADS=2
WORK_ROOT='/kaggle/working'
AUTO_INSTALL_MISSING=True
CHECKPOINT_INTERVAL_SEC=300
ENABLE_HF_BACKUP=False
HF_REPO=''
RESTORE_ZIP=''
CONFIG={k:globals()[k] for k in ('MODE','JOB_ID','CPU_THREADS','WORK_ROOT','CHECKPOINT_INTERVAL_SEC','ENABLE_HF_BACKUP','HF_REPO','RESTORE_ZIP')}
'''
save('00_TRACE_B0_SYNTHETIC_CPU.ipynb',[nb.v4.new_markdown_cell('# TRACE-B0 | Synthetic CPU pilot\n\nOptional reproduction only. 24 artificial stereo signals, 4 kHz, 100 updates per model. No real music or SonicMaster. 78 development cases (72 degraded). Results from all 5 QA jobs are already included; do not treat them as evidence of full-scale generalization.'),nb.v4.new_code_cell(config),nb.v4.new_code_cell(dependencies(['torch','numpy','pandas','scipy','soundfile'])),nb.v4.new_code_cell(embed('trace_b',source)),nb.v4.new_code_cell(f'REFERENCE_CONTRACT={contract!r}\nreport_path=_impl.run(CONFIG,REFERENCE_CONTRACT)\nprint(report_path)')])
config='''EXPECTED_MODE='FULL'
INPUT_ROOT='/kaggle/input'
WORK_ROOT='/kaggle/working'
AUTO_INSTALL_MISSING=True
REPORT_PATHS=[]  # optional: five explicit report ZIP paths or extracted directories
'''
save('06_TRACE_B_MERGE_CPU.ipynb',[nb.v4.new_markdown_cell('# TRACE-B | MERGE CPU\n\nAttach exactly the five report ZIPs or their extracted output directories. Model weights are separate and not merged. Duplicate/incorrect jobs, incompatible plans, missing cases, hash mismatches and COPY parity failures are rejected. Three main seeds are averaged per case before paired track bootstrap; held-out jobs are analyzed separately.'),nb.v4.new_code_cell(config),nb.v4.new_code_cell(dependencies(['numpy','pandas'])),nb.v4.new_code_cell(embed('merge_b',merge)),nb.v4.new_code_cell('''from pathlib import Path
paths=REPORT_PATHS or _impl.discover(INPUT_ROOT)
print('[DISCOVERED]',len(paths),[str(p) for p in paths])
assert len(paths)==5, 'Attach the five distinct TRACE-B job reports or set REPORT_PATHS'
report=_impl.merge(paths,Path(WORK_ROOT)/('TRACE_B_'+EXPECTED_MODE+'_MERGED'),EXPECTED_MODE)
print(report)
''')])
print('Created and validated',len(list(R.glob('*.ipynb'))),'notebooks')
