import os
WORKER=int(os.environ['A19_WORKER']);NWORKERS=int(os.environ['A19_NWORKERS']);cfg=__import__('json').loads(os.environ['A19_CONFIG'])
BENCH='B20'
EXP='D028F';STUDY=EXP+'_W'+str(WORKER);MODE='FULL'
LEGACY_CODE_SHA='923f28b475fe9cf0e61b83b1b7a4b7d18bc1f3922bf81496853f90e0268d4315';CANDIDATE_SHA='c3a258259671afbe37201e1c525956fffe9faf5d7acb94c677389b52155b0f5e'
CODE_SHA=os.environ['A19_CODE_SHA']
BANK_OVERRIDE=cfg['BANK_OVERRIDE'];DATA_OVERRIDE=cfg['DATA_OVERRIDE'];CHECKPOINTS_OVERRIDE=cfg['CHECKPOINTS_OVERRIDE'];WRP_CHECKPOINT_OVERRIDE=cfg['WRP_CHECKPOINT_OVERRIDE'];RIR_OVERRIDE='';RIR_MANIFEST=cfg['RIR_MANIFEST'];REQUIRE_REAL_RIR=cfg['REQUIRE_REAL_RIR'];RESUME_EXISTING=True
RUN_PQ=True;RUN_FAD=True;EXTRA_WINDOWS=True;RESUME_FROM=''
BACKUP_EVERY_CASES=15;BACKUP_EVERY_SCORES=40;BACKUP_MAX_SECONDS=600


from pathlib import Path
import os, sys, json, hashlib, shutil, tempfile, time, zipfile, io, gc, math
ROOT=Path('/kaggle/input'); WORK=Path('/kaggle/working'); OUT=WORK/(STUDY+'_'+MODE+'_LOCAL_RESUME_'+cfg['run_tag']); OUT.mkdir(parents=True,exist_ok=True)
SEED=20261211; SR=44100; EPS=1e-12
os.environ['PYDEVD_DISABLE_FILE_VALIDATION']='1';os.environ['PIP_NO_CACHE_DIR']='1';os.environ['HF_HUB_DISABLE_XET']='1'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,default=str,separators=(',',':')).encode()).hexdigest()
def readj(p):return json.loads(Path(p).read_text())
def js(name,obj):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);q=p.with_suffix('.tmp');q.write_text(json.dumps(obj,indent=2,default=str));os.replace(q,p)
def unique_files(name,root=ROOT):
 paths=sorted(root.rglob(name));by={sha(p):p for p in paths if p.is_file()};return list(by.values())
def locate_one(name,root=ROOT):
 q=unique_files(name,root)
 if len(q)!=1:raise RuntimeError(f'Expected one {name}, found {q}. Attach exact dataset or set override.')
 return q[0]


# Targeted filter only: keep all unrelated warnings/errors. Plain-text heartbeat for Kaggle saved runs.
import logging, warnings, threading, contextlib, time
class RepeatedIDs(logging.Filter):
    def filter(self, record):
        msg=record.getMessage().lower()
        return not (('txt_ids' in msg or 'img_ids' in msg) and 'deprecated' in msg and ('3d' in msg or 'batch dimension' in msg))
for handler in logging.getLogger().handlers: handler.addFilter(RepeatedIDs())
for name in ('diffusers','diffusers.models.transformers.transformer_flux','diffusers.models.embeddings'):
    logger=logging.getLogger(name); logger.addFilter(RepeatedIDs())
    for handler in logger.handlers: handler.addFilter(RepeatedIDs())
warnings.filterwarnings('ignore',message=r'(?is).*?(txt_ids|img_ids).*?3d.*?deprecated.*')
@contextlib.contextmanager
def heartbeat(label, seconds=20):
    stop=threading.Event(); tick=time.monotonic()
    def pulse():
        while not stop.wait(seconds): print(f'[RUNNING] {label} | {time.monotonic()-tick:.0f}s',flush=True)
    thread=threading.Thread(target=pulse,daemon=True); thread.start()
    try: yield
    finally: stop.set(); thread.join(); print(f'[END] {label} | {time.monotonic()-tick:.1f}s',flush=True)


import fcntl
with open("/tmp/d025_hybrid_dependency.lock","w") as _lock:
 fcntl.flock(_lock,fcntl.LOCK_EX)
 # Locate the bank only to make its wheelhouse available; no inventory/model verification yet.
 BANK=Path(BANK_OVERRIDE) if BANK_OVERRIDE else locate_one('RESEARCHBANK_COMPLETE.json').parent
 # Mandatory dependency preflight v2: verify actual imports, not just dist-info.
 # Keep Kaggle's installed torch/torchaudio stack and pinned model libraries.
 import sys, subprocess, socket, importlib, importlib.metadata as md, site, os, tempfile
 from pathlib import Path
 DEPS = {
  'torch':'torch', 'torchaudio':'torchaudio', 'diffusers==0.42.0':'diffusers', 'transformers==5.20.2':'transformers',
  'accelerate':'accelerate', 'huggingface_hub':'huggingface_hub',
  'soundfile':'soundfile', 'scipy':'scipy', 'pandas':'pandas', 'numpy':'numpy',
  'safetensors':'safetensors', 'pyyaml':'yaml', 'scikit-image':'skimage',
  'datasets':'datasets', 'sentencepiece':'sentencepiece', 'protobuf':'google.protobuf',
  'pyloudnorm':'pyloudnorm', 'librosa':'librosa', 'threadpoolctl':'threadpoolctl',
  'scikit-learn':'sklearn', 'joblib':'joblib', 'tqdm':'tqdm',
 }
 if RUN_PQ: DEPS['audiobox-aesthetics==0.0.4']='audiobox_aesthetics.infer'

 def version_ok(spec):
     name,_,pin=spec.partition('==')
     try: installed=md.version(name)
     except md.PackageNotFoundError: return False
     return not pin or installed==pin

 def check_imports(specs):
     # One isolated interpreter; report every failure including transitive import failures.
     script = """import importlib, json, sys
result = {}
for name in json.loads(sys.argv[1]):
    try:
        importlib.import_module(name)
        result[name] = None
    except Exception as e:
        result[name] = repr(e)
print('SM_IMPORT_AUDIT='+json.dumps(result))

"""
     import json
     mods=[DEPS[s] for s in specs]
     p=subprocess.run([sys.executable,'-c',script,json.dumps(mods)],capture_output=True,text=True,timeout=300)
     rows=[line for line in p.stdout.splitlines() if line.startswith('SM_IMPORT_AUDIT=')]
     if p.returncode or not rows:
         raise RuntimeError('Dependency import subprocess failed: '+p.stderr[-4000:])
     return {s:json.loads(rows[-1].split('=',1)[1])[DEPS[s]] for s in specs}

 def refresh_paths():
     importlib.invalidate_caches()
     for path in [*site.getsitepackages(),site.getusersitepackages()]:
         if path and os.path.isdir(path) and path not in sys.path: site.addsitedir(path)
     importlib.invalidate_caches()

 def pip_install(specs, *, repair=False):
     if not specs: return
     if any(s in ('torch','torchaudio') for s in specs):raise RuntimeError('Kaggle Torch stack invalid; use compatible image; will not reinstall GPU stack.')
     # Repair from bank wheelhouse first; fall back to constrained online installation.
     wheel_dir=BANK/'runtime/wheels'
     if wheel_dir.is_dir():
         cmd=[sys.executable,'-m','pip','install','--no-index','--no-deps','--find-links',str(wheel_dir)]
         if repair:cmd+=['--force-reinstall']
         proc=subprocess.run(cmd+list(specs),timeout=600)
         refresh_paths()
         if proc.returncode==0:return
     try: socket.getaddrinfo('pypi.org',443)
     except OSError as e: raise RuntimeError('Cannot resolve PyPI. Enable Kaggle Internet or attach a verified offline wheelhouse. Missing/broken: '+str(specs)) from e
     # Pin the existing torch stack and model-library versions during dependency resolution.
     pins=[]
     for name in ('torch','torchaudio','torchvision'):
         try: pins.append(name+'=='+md.version(name))
         except md.PackageNotFoundError: pass
     pins += ['diffusers==0.42.0','transformers==5.20.2']
     with tempfile.TemporaryDirectory() as temp:
         constraint=Path(temp)/'constraints.txt';constraint.write_text('\n'.join(pins)+'\n')
         cmd=[sys.executable,'-m','pip','install','--disable-pip-version-check','--retries','2','--timeout','30','-c',str(constraint)]
         if repair: cmd += ['--force-reinstall','--no-deps','--no-cache-dir']
         print('[DEPENDENCY REPAIR]' if repair else '[DEPENDENCY INSTALL]',specs,flush=True)
         subprocess.run(cmd+list(specs),check=True)
     refresh_paths()

 with heartbeat('verified worker dependencies'):
     torch_versions={name:md.version(name) for name in ('torch','torchaudio')}
     for spec,mod in DEPS.items():
         if not version_ok(spec): raise RuntimeError('Dependency version mismatch: '+spec)
         try: importlib.import_module(mod)
         except Exception as e: raise RuntimeError('Current kernel cannot import '+mod+'; restart the Kaggle kernel and rerun preflight. '+repr(e)) from e
     if any(md.version(name)!=ver for name,ver in torch_versions.items()):
         raise RuntimeError('Torch stack changed; restart with original Kaggle environment.')
     import numpy as np, pyloudnorm as pyln
     _t=np.arange(44100,dtype=np.float64)/44100
     _tone=.1*np.sin(2*np.pi*440*_t)
     _lufs=float(pyln.Meter(44100).integrated_loudness(np.column_stack((_tone,_tone))))
     if not np.isfinite(_lufs) or not -35 < _lufs < -10:
         raise RuntimeError('pyloudnorm LUFS smoke test failed: '+str(_lufs))
     print('[LUFS PREFLIGHT OK]',pyln.__file__, 'LUFS=',round(_lufs,4),flush=True)
     print('[DEPENDENCIES OK] verified versions, subprocess imports, kernel imports and LUFS API',flush=True)


# Local checkpoint helpers; no uploads.
import re, uuid
from pathlib import PurePosixPath
from huggingface_hub import HfApi, hf_hub_download

def atomic_bytes(path, data):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def durable_path(name):
 p=PurePosixPath(name)
 if p.is_absolute() or '..' in p.parts or str(p)!=name or not p.parts:raise ValueError('Unsafe checkpoint path: '+name)
 if not (name.startswith(('units/','score_audio/','score_parts/','listening/')) or name in ('final_candidatebank.zip','objective_candidatebank.zip','run_identity.json')):raise ValueError('Unexpected checkpoint path: '+name)
 return name

# Local-only checkpoint registry: no HF API, no remote restore, no upload.
class LocalBackup:
 def __init__(self,api,repo,token,root,identity_token):
  self.root=Path(root);self.identity=identity_token;self.seen={};self.pending=set()
 def restore(self):
  print('[LOCAL RESUME ONLY] Existing case files are validated before reuse. No remote backup.',flush=True)
 def add(self,names,limit):
  for n in names:
   durable_path(n);h=sha(self.root/n)
   if n in self.seen and self.seen[n]!=h:raise RuntimeError('Local checkpoint changed during run: '+n)
   self.seen[n]=h
 def flush(self):
  pass

BACKUP_API=BACKUP_REPO=BACKUP_TOKEN=None
print('[CLOUD CHECKPOINT OFF] No Hugging Face checkpoint commits or read-back waits.',flush=True)

# All subsequent JSON checkpoints are fsynced before atomic replacement.
def js(name,obj):
 atomic_bytes(OUT/name,json.dumps(obj,indent=2,default=str).encode())


# Extracted dataset is preferred; do not unpack a 18 GB archive into working storage.
if BANK_OVERRIDE: BANK=Path(BANK_OVERRIDE)
else: BANK=locate_one('RESEARCHBANK_COMPLETE.json').parent
complete=readj(BANK/'RESEARCHBANK_COMPLETE.json');assert complete['mode']=='FULL' and complete['cases']==690 and complete['test']==0,complete
assert sha(BANK/'inventory.json')==complete['inventory_sha256'],'Bank inventory hash mismatch'
INV=readj(BANK/'inventory.json'); protocol=readj(BANK/'cache/protocol.json');PH=complete['protocol_hash']
assert digest(protocol)==PH,'Bank protocol mismatch'
def bank_file(rel):
 p=BANK/rel;v=INV.get(rel);assert v and p.is_file() and p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],f'Invalid bank file: {rel}'
 return p
for rel in ['cache/index.json','cache/case_plan.json','runtime/environment.json','runtime/requirements.lock']:bank_file(rel)
# Resolve verified inventory paths independent of the Hugging Face cache layout.
# If snapshot filenames were lost but blobs survived, retrieve ONLY pinned revision
# metadata and reconstruct a read-only symlink view. Never download model weights.
from pathlib import PurePosixPath
import re, urllib.request, urllib.parse
ASSETS={}
ASSET_STAGE=Path(tempfile.mkdtemp(prefix=STUDY+'_verified_assets_'))
T5_OBSERVED_REV='0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a' # exact revision seen in successful A1 loading log

def asset_metadata(repo,rev):
    token=os.getenv('HF_TOKEN')
    if not token:
        try:
            from kaggle_secrets import UserSecretsClient
            token=UserSecretsClient().get_secret('HF_TOKEN')
        except Exception: pass
    url='https://huggingface.co/api/models/'+urllib.parse.quote(repo,safe='/')+'/revision/'+urllib.parse.quote(rev,safe='')+'?blobs=true'
    headers={'User-Agent':'SonicMaster-ResearchBank-asset-audit/1'}
    if token:headers['Authorization']='Bearer '+token
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=35) as response:
        data=json.load(response)
    if data.get('sha')!=rev:raise RuntimeError(f'[METADATA REVISION MISMATCH] {repo}@{rev}: {data.get("sha")}')
    if not isinstance(data.get('siblings'),list):raise RuntimeError(f'[METADATA FILE LIST MISSING] {repo}@{rev}')
    return data['siblings']

def resolve_snapshot(repo_id,revision=None,subfolder='',required=(),weight_prefix=None,optional=False):
    repo_key='models--'+repo_id.replace('/','--')
    # Accept arbitrary parents, not arbitrary repositories/revisions.
    repo_files=[];snapshots={};refs=[]
    for rel in INV:
        parts=PurePosixPath(rel).parts
        if not parts or parts[0]!='models':continue
        matches=[i for i,p in enumerate(parts) if p.casefold()==repo_key.casefold()]
        if len(matches)!=1:continue
        i=matches[0];tail=parts[i+1:];repo_files.append(rel)
        if tail==('refs','main'):refs.append(rel)
        if len(tail)>=3 and tail[0]=='snapshots':r=tail[1];name='/'.join(tail[2:]);root='/'.join(parts[:i+3])
        elif len(tail)>=2 and re.fullmatch(r'[a-f0-9]{40}',tail[0]):r=tail[0];name='/'.join(tail[1:]);root='/'.join(parts[:i+2])
        else:continue
        snapshots.setdefault(r,{}).setdefault(root,{})[name]=rel
    ref_values={bank_file(p).read_text().strip() for p in refs}
    if len(ref_values)>1:raise RuntimeError(f'[MODEL REF AMBIGUOUS] {repo_id}: {ref_values}')
    if revision is None:
        if ref_values:revision=next(iter(ref_values))
        elif len(snapshots)==1:revision=next(iter(snapshots))
        elif repo_id=='google/flan-t5-large':revision=T5_OBSERVED_REV
        elif optional:return None
        else:raise RuntimeError(f'[MODEL REVISION UNKNOWN] {repo_id}: {sorted(snapshots)}')
    if not re.fullmatch(r'[a-f0-9]{40}',revision):raise RuntimeError(f'[INVALID REVISION] {repo_id}: {revision}')
    sub=subfolder.strip('/');base=sub+'/' if sub else ''
    def has_weights(mapping):
        return weight_prefix is None or any(PurePosixPath(n).name.startswith(weight_prefix) and n.endswith(('.safetensors','.bin')) for n in mapping)
    def valid(mapping):
        return all(n in mapping for n in required) and has_weights(mapping) and (repo_id!='google/flan-t5-large' or bool({'tokenizer.json','spiece.model'}.intersection(mapping)))
    def finish(mapping,method):
        # All local paths are inventory-backed; symlink stage is deliberately tiny.
        if not valid(mapping):raise RuntimeError(f'[MODEL FILE SET INCOMPLETE] {repo_id}@{revision}: {sorted(mapping)}')
        if repo_id=='google/flan-t5-large' and not {'tokenizer.json','spiece.model'}.intersection(mapping):raise RuntimeError('[T5 TOKENIZER MISSING]')
        stage=ASSET_STAGE/repo_key/revision/(sub or '')
        stage.mkdir(parents=True,exist_ok=True)
        for name,rel in mapping.items():
            namepath=PurePosixPath(name)
            if namepath.is_absolute() or '..' in namepath.parts:raise RuntimeError('Unsafe snapshot member '+name)
            src=BANK/rel;meta=INV[rel]
            if not src.is_file() or src.stat().st_size!=meta['bytes']:raise RuntimeError('[MODEL ASSET INVALID] '+rel)
            dst=stage/name;dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.is_symlink():
                if dst.resolve()!=src.resolve():raise RuntimeError('Conflicting staged asset '+name)
            else:dst.symlink_to(src.resolve())
        # Validate sharded index references before loading.
        for name in mapping:
            if name.endswith('.index.json'):
                obj=readj(bank_file(mapping[name]));needed=set(obj.get('weight_map',{}).values())
                if not needed.issubset(mapping):raise RuntimeError(f'[MODEL SHARD MISSING] {repo_id}: {sorted(needed-set(mapping))}')
        ASSETS[repo_id]=dict(revision=revision,root=str(stage),files=sorted(set(mapping.values())),mapping=mapping,resolution=method)
        print('[MODEL PATH FOUND]',repo_id,revision,method,stage,flush=True)
        return stage
    direct=[]
    for root,entries in snapshots.get(revision,{}).items():
        m={n[len(base):]:rel for n,rel in entries.items() if n.startswith(base) and (BANK/rel).is_file() and (BANK/rel).stat().st_size==INV[rel]['bytes']}
        if valid(m):direct.append(m)
    if direct:
        fingerprints=[{n:INV[p]['sha256'] for n,p in m.items()} for m in direct]
        if any(f!=fingerprints[0] for f in fingerprints[1:]):raise RuntimeError(f'[MODEL SNAPSHOT AMBIGUOUS] {repo_id}@{revision}')
        return finish(direct[0],'inventory_snapshot')
    if optional and not repo_files:return None
    # Missing names: use exact revision metadata to identify surviving verified blobs.
    print('[MODEL SNAPSHOT RECONSTRUCT]',repo_id,revision,'repo_files',len(repo_files),'snapshot_revisions',sorted(snapshots),flush=True)
    try:siblings=asset_metadata(repo_id,revision)
    except Exception as exc:
        if optional:return None
        raise RuntimeError(f'[MODEL METADATA REQUIRED] {repo_id}@{revision}; enable Internet, HF_TOKEN if gated. No weights downloaded. Inventory repo files={len(repo_files)}; snapshots={sorted(snapshots)}') from exc
    # SHA-256 lookup is content-addressed; unrelated files cannot match by name alone.
    model_files=[p for p in INV if p.startswith('models/') and (BANK/p).is_file() and (BANK/p).stat().st_size==INV[p]['bytes']]
    by_sha={}
    for p in model_files:by_sha.setdefault(INV[p]['sha256'],[]).append(p)
    def pick(s):
        lfs=s.get('lfs') or {};h=lfs.get('sha256') or lfs.get('oid');size=s.get('size');oid=s.get('blobId') or s.get('blob_id')
        if h:
            candidates=by_sha.get(h,[])
            if size is not None:candidates=[p for p in candidates if INV[p]['bytes']==size]
            if candidates:return sorted(candidates,key=lambda p:(p not in repo_files,p))[0]
            return None
        if not oid:return None
        # Small Git files are verified using the Git blob hash, not a filename guess.
        possible=[p for p in model_files if PurePosixPath(p).name==oid or ((p in repo_files or (size is not None and INV[p]['bytes']==size)) and (size is None or INV[p]['bytes']==size))]
        for p in sorted(possible,key=lambda p:(PurePosixPath(p).name!=oid,p)):
            if size is not None and INV[p]['bytes']!=size:continue
            if INV[p]['bytes']>32*1024*1024:continue
            b=bank_file(p).read_bytes()
            if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==oid:return p
        return None
    mapping={};missing=[]
    for s in siblings:
        name=s.get('rfilename','')
        if not name.startswith(base):continue
        name=name[len(base):]
        if not name or '/' in name:continue
        if repo_id in ('amaai-lab/SonicMaster','facebook/audiobox-aesthetics') and name not in required:continue
        if not (name in required or name.endswith(('.json','.safetensors','.bin','.model','.txt','.vocab','.tiktoken'))):continue
        if name in ('README.md','LICENSE','LICENSE.txt'):continue
        rel=pick(s)
        if rel:mapping[name]=rel
        else:missing.append(name)
    # An index without its shards must not override a complete alternative weight format.
    for name in list(mapping):
        if name.endswith('.index.json'):
            needed=set(readj(bank_file(mapping[name])).get('weight_map',{}).values())
            if not needed.issubset(mapping):del mapping[name]
    if not valid(mapping):
        if optional:return None
        raise RuntimeError(f'[MODEL ASSET MISSING AFTER RECONSTRUCTION] {repo_id}@{revision}; matched={sorted(mapping)}; missing={missing}. Exact bank weights absent or metadata unavailable. Attach repaired asset bank; no alternate revision accepted.')
    return finish(mapping,'pinned_metadata_verified_blobs')
FULL_FLOW=True # Both new studies require flow weights; worker suffix must not disable model resolution.
O_LOCAL=resolve_snapshot('stabilityai/stable-audio-open-1.0',protocol['o_revision'],'vae',('config.json',),'diffusion_pytorch_model')
K_LOCAL=resolve_snapshot('kandinskylab/KVAE-Audio-Stereo',protocol['k_revision'],'diffusers',('config.json',),'diffusion_pytorch_model')
if FULL_FLOW:
    SM_LOCAL=resolve_snapshot('amaai-lab/SonicMaster',protocol['sm_revision'],required=('model.safetensors',))
    T5_LOCAL=resolve_snapshot('google/flan-t5-large',required=('config.json',),weight_prefix=('model','pytorch_model'))
    # The mapping KEYS are the logical filenames; its values/files are physical blob paths.
    t5_names=ASSETS['google/flan-t5-large']['mapping']
    t5_tokenizers=sorted(n for n in ('tokenizer.json','spiece.model') if n in t5_names and (T5_LOCAL/n).is_file() and (T5_LOCAL/n).resolve()==(BANK/t5_names[n]).resolve())
    if not t5_tokenizers:raise RuntimeError(f'[T5 TOKENIZER MISSING] staged names={sorted(t5_names)}')
    print('[T5 TOKENIZER PATH VERIFIED]',t5_tokenizers,flush=True)
    ckpt=SM_LOCAL/'model.safetensors'
if RUN_FAD:
    CLAP_LOCAL=resolve_snapshot('laion/clap-htsat-unfused','8fa0f1c6d0433df6e97c127f64b2a1d6c0dcda8a',required=('config.json','preprocessor_config.json'),weight_prefix=('model','pytorch_model'))
PQ_LOCAL=None
if RUN_PQ:
    pq_root=resolve_snapshot('facebook/audiobox-aesthetics',required=('checkpoint.pt',),optional=True)
    if pq_root is not None:PQ_LOCAL=pq_root/'checkpoint.pt'
    else:print('[PQ ASSET NOT IN BANK] will resolve exact revision and download to writable cache before training/inference',flush=True)
# No model assets copied. Explicit local paths work even if HF was already imported.
# Writable HF cache is only for the optional AudioBox download.
hub=Path('/tmp')/(STUDY+'_hf_'+PH[:12]);hub.mkdir(exist_ok=True)
os.environ['HF_HOME']=str(hub.parent/(hub.name+'_home'));os.environ['HF_HUB_CACHE']=str(hub);os.environ['TORCH_HOME']=str(Path('/tmp')/(STUDY+'_torch'))
print('[BANK VERIFIED]',BANK,PH,flush=True)

with heartbeat('verify inventory-backed model files'):
    for repo_id,asset in ASSETS.items():
        for rel in asset['files']:bank_file(rel)
        print('[MODEL SHA256 VERIFIED]',repo_id,asset['revision'],len(asset['files']),flush=True)
js('model_assets_audit.json',{'bank':PH,'models':{k:{**v,'sha256':{r:INV[r]['sha256'] for r in v['files']}} for k,v in ASSETS.items()},'pq_source':'bank' if PQ_LOCAL is not None else 'pending' if RUN_PQ else 'disabled'})
print('[ASSET AUDIT PASS]', {k:dict(revision=v['revision'],resolution=v['resolution']) for k,v in ASSETS.items()},flush=True)


from pathlib import Path
import os,sys,io,json,time,zipfile,hashlib,shutil,random,math
import numpy as np,pandas as pd,soundfile as sf
from scipy import signal
SR=44100;EPS=1e-12;SEED=20261211;IR_PATH=''
ROOT=Path('/kaggle/input'); candidates=sorted({p.parent for p in ROOT.rglob('restoration64_manifest.json')});DATA=Path(DATA_OVERRIDE) if DATA_OVERRIDE else (candidates[0] if len(candidates)==1 else None);assert DATA is not None,f'Attach Restoration64 or set DATA_OVERRIDE: {candidates}'
# use study-local OUT
_old_run_manifest=json.loads((OUT/'manifest.json').read_text()) if RESUME_EXISTING and (OUT/'manifest.json').exists() else None
manifest=json.loads((DATA/'restoration64_manifest.json').read_text());src=(DATA/'degradation_generator.py').read_bytes();assert hashlib.sha256(src).hexdigest()==manifest['generator_sha256'];exec(compile(src,'degradation_generator.py','exec'),globals())
meta=pd.read_csv(DATA/'metadata.csv');plan=pd.read_csv(DATA/'evaluation_cases.csv');restoration_audit=pd.read_csv(DATA/'case_audit.csv').set_index('case');assert meta.track.nunique()==64 and plan.case.nunique()==384 and len(restoration_audit)==384
numeric_audit=np.load(DATA/'case_numeric_audit.npz',allow_pickle=False)
assert plan.case.is_unique and restoration_audit.index.is_unique and set(restoration_audit.index)==set(plan.case) and set(numeric_audit.files)==set(plan.case)
SPLIT=dict(zip(meta.track,meta.split));GROUPS={s:sorted(meta[meta.split==s].track) for s in ['train','val','test']};assert [len(GROUPS[s]) for s in ('train','val','test')]==[40,12,12]
for r in meta[meta.split!='test'].to_dict('records'):
 p=DATA/'ground_truth'/f"{r['track']}.wav";info=sf.info(p);assert (info.samplerate,info.channels,info.frames)==(SR,2,90*SR);assert hashlib.sha256(p.read_bytes()).hexdigest()==r['wav_sha256']
print('[DATA VERIFIED]',len(meta),len(plan),flush=True)
def table(name,rows):
 p=OUT/name;tmp=p.with_suffix('.tmp');df=pd.DataFrame(rows);df.to_csv(tmp,index=False);tmp.replace(p);return df

def export_report():
 return None # bank files are the durable reports; no duplicate ZIP inside output
def case_audio(r):
 g,s=sf.read(DATA/'ground_truth'/f"{r['track']}.wav",start=int(r['context_start'])*SR,frames=30*SR,dtype='float32',always_2d=True);g=g.T.copy();assert g.shape==(2,30*SR) and s==SR
 x,p=degrade(g,r['kind'],int(r['severity']),int(r['seed']));actual=hashlib.sha256(x.tobytes()).hexdigest();expected=restoration_audit.loc[r['case'],'input_sha256']
 if actual!=expected:
  idx=np.linspace(0,x.shape[-1]-1,4096,dtype=np.int64);ref=numeric_audit[r['case']];assert np.allclose(x[:,idx],ref,rtol=2e-5,atol=2e-6),f"Generator mismatch {r['case']}"
  assert np.isclose(rms(x)/max(rms(g),EPS),float(restoration_audit.loc[r['case'],'rms_ratio']),rtol=2e-5,atol=2e-6)
  print('[NUMERIC AUDIT] nonidentical SHA, sparse samples and RMS agree within tolerance',r['case'],flush=True)
 return g,x,p

# Cheap integrated CPU preflight: deterministic generator and geometry across all task/severity combinations.
_t=np.arange(4*SR,dtype=np.float32)/SR;_probe=np.stack([.2*np.sin(2*np.pi*220*_t)+.03*np.sin(2*np.pi*5000*_t),.2*np.sin(2*np.pi*330*_t)]).astype(np.float32)
for _k,_s in plan[['kind','severity']].drop_duplicates().itertuples(index=False,name=None):
 _a,_p=degrade(_probe,_k,int(_s),123);_b,_=degrade(_probe,_k,int(_s),123);assert _a.shape==_probe.shape and np.isfinite(_a).all() and np.array_equal(_a,_b),(_k,_s)
print('[SELFTEST] generator deterministic for all 24 combinations',flush=True)
# Verify a real case before any model download.
case_audio(plan[plan.split=='val'].iloc[0].to_dict())

# ResearchBank v1 compatibility: identity['case'] overwrote original case in index.json.
# Join on cache_id, never on row order or approximate audio identity.
def normalize_bank_index(raw_index, canonical_plan, cohort_hash, original_plan, audit_ids, numeric_ids, expected_count=690):
    if digest(canonical_plan)!=cohort_hash: raise RuntimeError('[CASE PLAN] cohort hash mismatch')
    if len(raw_index)!=expected_count or len(canonical_plan)!=expected_count: raise RuntimeError('[CASE PLAN] wrong number of cases')
    def unique(rows,label,key):
        out={}
        for r in rows:
            k=r[key]
            if k in out: raise RuntimeError(f'[CASE PLAN] duplicate {label}: {k}')
            out[k]=r
        return out
    by_id=unique(canonical_plan,'plan cache_id','cache_id'); raw_by_id=unique(raw_index,'index cache_id','cache_id')
    orig=unique(original_plan,'Restoration64 case','case')
    if set(by_id)!=set(raw_by_id): raise RuntimeError('[CASE PLAN] index/plan cache ID mismatch')
    if set(orig)!=set(audit_ids) or set(orig)!=set(numeric_ids): raise RuntimeError('[CASE PLAN] Restoration64 audit ID sets mismatch')
    keys=('track','kind','severity','seed','window','cohort','case')
    fixed=[]; restored=0; audited=[]
    for raw in raw_index:
        cid=raw['cache_id']; src=by_id[cid]; sid=src['case']
        if digest({k:src[k] for k in keys})[:32]!=cid: raise RuntimeError(f'[CASE PLAN] invalid cache ID: {cid}')
        if raw.get('case') not in (sid,cid): raise RuntimeError(f'[CASE PLAN] unexpected index case: {cid}')
        for k,v in src.items():
            if k!='case' and (k not in raw or raw[k]!=v): raise RuntimeError(f'[CASE PLAN] index metadata mismatch: {cid} {k}')
        if src['split'] not in ('train','val'): raise RuntimeError(f'[CASE PLAN] reserved split: {cid}')
        if src['audited']:
            if sid not in orig: raise RuntimeError(f'[CASE PLAN] missing original audit case: {sid}')
            ref=orig[sid]
            for k in ('track','kind','severity','seed','split','context_start'):
                if src[k]!=ref[k]: raise RuntimeError(f'[CASE PLAN] original metadata mismatch: {cid} {k}')
            if src['window']!=ref['context_start']: raise RuntimeError(f'[CASE PLAN] audited window mismatch: {cid}')
            audited.append(sid)
        restored+=int(raw['case']!=sid)
        fixed.append({**raw,'case':sid,'source_case':sid})
    expected_audited={r['case'] for r in original_plan if r['split'] in ('train','val')}
    if len(audited)!=len(expected_audited) or set(audited)!=expected_audited: raise RuntimeError('[CASE PLAN] audited cohort mismatch')
    return fixed,dict(total=len(fixed),restored_case_ids=restored,audited=len(audited),extended=len(fixed)-len(audited),test=0)

# Run before any GPU model loading. Leave the read-only ResearchBank untouched.
assert manifest==protocol['dataset_manifest'], 'Wrong Restoration64 version'
with heartbeat('ResearchBank case identity preflight'):
    BANK_CASES,case_map_report=normalize_bank_index(
        readj(bank_file('cache/index.json')),readj(bank_file('cache/case_plan.json')),
        protocol['cohort_hash'],plan.to_dict('records'),restoration_audit.index,numeric_audit.files)
    assert all(SPLIT[r['track']]==r['split'] for r in BANK_CASES), 'Case/track split mismatch'
    assert all(r['protocol']==PH and r['prompt']==protocol['prompts'][r['kind']] for r in BANK_CASES), 'Index protocol/prompt mismatch'
    assert all(isinstance(r.get(k),str) and len(r[k])==64 and all(c in '0123456789abcdef' for c in r[k]) for r in BANK_CASES for k in ('input_sha256','reference_sha256')), 'Invalid waveform hashes'
    # Confirm actual failing lookup now uses original IDs; verify a real audited case per split.
    for part in ('fit','calibration','validation'):
        r=next(r for r in BANK_CASES if r['partition']==part and r['audited'])
        g,x,_=case_audio(r)
        h=lambda a:hashlib.sha256(np.ascontiguousarray(a,dtype=np.float32).tobytes()).hexdigest()
        assert h(g)==r['reference_sha256'], f'[CASE PREFLIGHT] reference mismatch: {r["cache_id"]}'
        if h(x)!=r['input_sha256']:print('[SPARSE AUDIT PREFLIGHT; FRESH INFERENCE REQUIRED]',r['cache_id'],flush=True)
        del g,x
    js('case_mapping_audit.json',case_map_report)
print('[CASE ID PREFLIGHT PASS]',case_map_report,flush=True)


import numpy as np,pandas as pd, soundfile as sf, torch,torchaudio, yaml, random
import torch.nn as nn
import torch.nn.functional as F
from scipy import signal,ndimage
from scipy.fft import rfft,irfft,rfftfreq
from scipy.signal import correlate,correlation_lags
from skimage.metrics import structural_similarity
from diffusers import AutoencoderOobleck,AutoencoderKLKVAEAudio
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
DEVICE='cuda:0'; assert torch.cuda.is_available() and torch.cuda.device_count()==1,'Worker requires exactly one visible GPU';torch.cuda.set_device(0);print('[GPU WORKER]',WORKER,torch.cuda.get_device_name(0),flush=True)
SM_COMMIT=protocol['sm_commit'];SM_REV=protocol['sm_revision'];O_REV=protocol['o_revision'];K_REV=protocol['k_revision']
assert SM_COMMIT=='ab32b2d456e461b6bbc188d666caf2eabefa2f31' and SM_REV=='93c7fa73c4dd446c9e656af34524b5f6a416afda'
SM_ID='amaai-lab/SonicMaster';O_ID='stabilityai/stable-audio-open-1.0';K_ID='kandinskylab/KVAE-Audio-Stereo';PROMPT='Master this track for me, please.';FLOW_STEPS=10; KS=48000;N=4*SR
TOKEN=os.getenv('HF_TOKEN')
try:
 from kaggle_secrets import UserSecretsClient
 TOKEN=TOKEN or UserSecretsClient().get_secret('HF_TOKEN')
except Exception:pass


# AudioBox may be absent in ResearchBank Final; verify/download once, before heavy work.
if RUN_PQ and PQ_LOCAL is None:
    from huggingface_hub import HfApi
    with heartbeat('AudioBox checkpoint preflight'):
        try:
            pq_repo='facebook/audiobox-aesthetics'
            pq_rev=HfApi().model_info(pq_repo,token=TOKEN).sha
            if not pq_rev:raise RuntimeError('No exact AudioBox commit returned')
            PQ_LOCAL=Path(hf_hub_download(pq_repo,'checkpoint.pt',revision=pq_rev,token=TOKEN,cache_dir=str(hub),local_files_only=False))
            if not PQ_LOCAL.is_file() or PQ_LOCAL.stat().st_size==0:raise RuntimeError('Empty/missing AudioBox checkpoint')
            asset_audit=readj(OUT/'model_assets_audit.json');asset_audit.update(pq_source='downloaded',pq_revision=pq_rev,pq_sha256=sha(PQ_LOCAL));js('model_assets_audit.json',asset_audit)
        except Exception as exc:
            raise RuntimeError('[PQ PREFLIGHT FAILED] AudioBox checkpoint absent from bank and could not be downloaded. Enable Internet or attach a complete ResearchBank including AudioBox; set RUN_PQ=False only for an explicit objective-only run.') from exc
    print('[PQ ASSET READY]',PQ_LOCAL,flush=True)


# Actual scoring API preflight before long candidate sweep, independent of the candidate pool.
assert sha(PQ_LOCAL)=='a4931a7a01c3e6733352e9d85371835f03bf9135f8b31e1583c23538811d4a32','AudioBox model hash differs from the K19 measurement'
with heartbeat('perceptual scoring preflight'):
 if RUN_PQ or RUN_FAD:
  with tempfile.TemporaryDirectory() as _d:
   _t=np.arange(10*SR,dtype=np.float32)/SR
   _tone=(.08*np.sin(2*np.pi*220*_t)+.04*np.sin(2*np.pi*330*_t)).astype(np.float32)
   _wav=Path(_d)/'score_preflight.wav';sf.write(_wav,_tone,SR,subtype='FLOAT')
   if RUN_FAD:
    from transformers import ClapModel,AutoProcessor
    _proc=AutoProcessor.from_pretrained(str(CLAP_LOCAL),local_files_only=True)
    _clap=ClapModel.from_pretrained(str(CLAP_LOCAL),local_files_only=True).to(DEVICE).eval()
    np.random.seed(SEED);torch.manual_seed(SEED)
    with torch.inference_mode():
     _q=_proc(audio=signal.resample_poly(_tone,160,147),sampling_rate=48000,return_tensors='pt')
     _v=_clap.get_audio_features(**{k:v.to(DEVICE) for k,v in _q.items()});_v=_v if torch.is_tensor(_v) else _v.pooler_output
    assert _v.ndim==2 and _v.shape[0]==1 and torch.isfinite(_v).all()
    del _proc,_clap,_q,_v;gc.collect();torch.cuda.empty_cache()
   if RUN_PQ:
    from audiobox_aesthetics.infer import initialize_predictor
    _pred=initialize_predictor(str(PQ_LOCAL));_v=_pred.forward([{'path':str(_wav)}])[0]
    assert all(np.isfinite(float(_v[k])) for k in ('PQ','CE','PC','CU'))
    del _pred,_v;gc.collect();torch.cuda.empty_cache()
   del _t,_tone
 print('[PERCEPTUAL PREFLIGHT PASS]',flush=True)


EPS=1e-12
# CPU metrics one channel at a time to limit GPU and host RAM.
torch.set_num_threads(min(2,os.cpu_count() or 1))
def si(a,b,center=False):
    a=np.asarray(a,dtype=np.float64).ravel(); b=np.asarray(b,dtype=np.float64).ravel()
    if center: a=a-a.mean(); b=b-b.mean()
    if np.dot(a,a)<EPS or np.dot(b,b)<EPS: return np.nan
    p=np.dot(a,b)/np.dot(b,b)*b; e=np.dot(a-p,a-p)
    return float(10*np.log10(np.dot(p,p)/max(e,EPS))) if e>EPS else float('inf')
def rms_np(a): return np.sqrt(np.mean(np.square(a,dtype=np.float64)))
def db_ratio(a,b): return 20*np.log10(max(a,EPS)/max(b,EPS))
def stereo_ratio(a): return db_ratio(rms_np(a[0]-a[1]),rms_np(a[0]+a[1]))
def stereo_corr(a): return float(np.corrcoef(a)[0,1]) if min(a.std(axis=1))>EPS else np.nan
mel=torchaudio.functional.melscale_fbanks(1025,0.,SR/2,128,SR,norm=None,mel_scale='htk').T.contiguous()
def stft(a,n):
    return torch.stft(torch.from_numpy(np.ascontiguousarray(a,dtype=np.float32)),n,n//4,window=torch.hann_window(n,dtype=torch.float32),return_complex=True)
def calc(y,x):
    y=np.asarray(y,dtype=np.float32); x=np.asarray(x,dtype=np.float32)
    LENGTH=x.shape[-1]; starts=list(range(0,LENGTH,2*SR)); assert y.shape==x.shape and np.isfinite(y).all()
    mse=float(np.mean(np.square(y-x,dtype=np.float64))); power=float(np.mean(np.square(x,dtype=np.float64)))
    row=dict(MSE=mse,NMSE=mse/max(power,EPS),SI_SDR=si(y,x),SI_SDR_centered=si(y,x,True),SDR_dB=float(10*np.log10(power/max(mse,EPS))) if mse>EPS else float('inf'),RMS_dB=db_ratio(rms_np(y),rms_np(x)),peak=float(np.max(np.abs(y))),clip_fraction=float(np.mean(np.abs(y)>1)),stereo_side_mid_error_dB=abs(stereo_ratio(y)-stereo_ratio(x)),stereo_corr_error=abs(stereo_corr(y)-stereo_corr(x)))
    row['RMS_abs_dB']=abs(row['RMS_dB']); mr=[]; lsd=[]; mss=[]; pn=np.zeros(4); pdn=np.zeros(4)
    for n in (512,1024,2048):
        diff2=ref2=logsum=0.; count=0
        for ch in range(2):
            Y=stft(y[ch],n); X=stft(x[ch],n); A=Y.abs(); B=X.abs()
            diff2+=float((A-B).square().sum()); ref2+=float(B.square().sum()); logsum+=float((torch.log1p(A)-torch.log1p(B)).abs().sum()); count+=A.numel()
            if n==2048:
                hz=torch.arange(1025)*SR/n
                for j,(lo,hi) in enumerate([(0,250),(250,2000),(2000,8000),(8000,22051)]):
                    mask=(hz>=lo)&(hz<hi); w=B[mask].square(); pn[j]+=float(((1-torch.cos(Y[mask].angle()-X[mask].angle()))*w).sum()); pdn[j]+=float(w.sum())
                dba=20*torch.log10((A/1024).clamp_min(1e-5)); dbb=20*torch.log10((B/1024).clamp_min(1e-5)); lsd.append(float((dba-dbb).square().mean(0).sqrt().mean()))
                ma=mel@A.square(); mb=mel@B.square(); ref=mb.max().clamp_min(EPS)
                ma=((10*torch.log10((ma/ref).clamp_min(1e-8))).clamp(-80,0)+80)/80; mb=((10*torch.log10((mb/ref).clamp_min(1e-8))).clamp(-80,0)+80)/80
                mss.append(float(structural_similarity(mb.numpy(),ma.numpy(),data_range=1.,gaussian_weights=True,sigma=1.5,use_sample_covariance=False)))
                del ma,mb,dba,dbb
            del X,Y,A,B
        mr.append(np.sqrt(diff2)/(np.sqrt(ref2)+1e-8)+logsum/count)
    row.update(MR_STFT=float(np.mean(mr)),LSD_dB=float(np.mean(lsd)),Mel_SSIM=float(np.mean(mss)))
    row.update({k:float(a/max(b,EPS)) for k,a,b in zip(['phase_low','phase_mid','phase_high','phase_HF'],pn,pdn)})
    # FFT lag search restricted to ±100 ms; raw metrics remain primary.
    a=y.mean(0); b=x.mean(0); maxlag=int(.1*SR)
    if rms_np(a)>1e-8 and rms_np(b)>1e-8:
        c=correlate(a,b,mode='full',method='fft'); mid=len(b)-1; lag=int(np.argmax(c[mid-maxlag:mid+maxlag+1])-maxlag)
        ya=y[:,max(lag,0):LENGTH+min(lag,0)]; xa=x[:,max(-lag,0):LENGTH-max(lag,0)]
        row.update(lag_samples=lag,lag_ms=1000*lag/SR,aligned_SI_SDR=si(ya,xa))
    else: row.update(lag_samples=np.nan,lag_ms=np.nan,aligned_SI_SDR=np.nan)
    # Crossfade start/end boundaries; error of local derivative RMS (10 ms radius).
    rad=int(.01*SR); bs=[s for s in starts[1:] if rad<s<LENGTH-rad]
    row['boundary_derivative_RMS_MAE_dB']=float(np.mean([abs(db_ratio(rms_np(np.diff(y[:,s-rad:s+rad],axis=-1)),rms_np(np.diff(x[:,s-rad:s+rad],axis=-1)))) for s in bs])) if bs else np.nan
    return row

def targets(k):return ['clipping','destereo','volume'] if k=='mixed3' else ['destereo'] if k=='mono' else [] if k=='clean' else [k]
def additional(y,g,x,k,params):
 s=lambda a:(a[0]-a[1])/2;m=lambda a:a.mean(0)
 nm=lambda a,b:float(np.mean((a-b)**2)/max(np.mean(b*b),EPS))
 env=lambda a:np.sqrt(np.mean(a.reshape(2,-1,441)**2,axis=-1)+EPS)
 e=env(y);ref=env(g);side=s(y);gs=s(g)
 mask=np.abs(g)>params.get('threshold',np.inf) if k=='clipping' else np.zeros_like(g,dtype=bool)
 return dict(side_NMSE=nm(side,gs),mid_NMSE=nm(m(y),m(g)),envelope_NMSE=nm(e,ref),envelope_dB_MAE=float(np.mean(np.abs(20*np.log10(e)-20*np.log10(ref)))),clipped_region_NMSE=nm(y[mask],g[mask]) if mask.any() else np.nan)

LOCK = {'brightness': 'SEQUENTIAL50', 'clarity': 'COPY', 'clean': 'COPY', 'clipping': 'PARALLEL50', 'compression': 'PARALLEL50', 'darkness': 'PARALLEL50', 'destereo': 'PARALLEL25', 'mixed3': 'PARALLEL50', 'mono': 'COPY', 'muddiness': 'SEQUENTIAL50', 'punch': 'SEQUENTIAL50', 'small_room': 'DSP_PRACTICAL', 'volume': 'DSP_PRACTICAL'}
def peak_guard(y):
 peak=max(float(np.max(np.abs(y))),float(np.max(np.abs(signal.resample_poly(y,4,1,axis=-1)))))
 gain=min(1.,10**(-1/20)/max(peak,EPS));return (y*gain).astype(np.float32),gain

def mastering_features(y,g):
 yp=float(np.max(np.abs(signal.resample_poly(y,4,1,axis=-1))))
 return dict(true_peak_dBTP=20*np.log10(max(yp,EPS)),crest_error_dB=abs(db_ratio(np.max(np.abs(y)),rms_np(y))-db_ratio(np.max(np.abs(g)),rms_np(g))))

import pyloudnorm as pyln
meter=pyln.Meter(SR)
def loudness(y):
 return float(meter.integrated_loudness(y.T.astype(np.float64)))
def extra(y,g):
 a=mastering_features(y,g); u,v=loudness(y),loudness(g);a.update(LUFS=u,LUFS_error=abs(u-v) if np.isfinite(u) and np.isfinite(v) else np.nan);return a


# All candidates are task-conditioned, never use GT or severity to generate output.
def mid_side(y): return (y[0]+y[1])*.5,(y[0]-y[1])*.5
def from_ms(m,s): return np.stack([m+s,m-s]).astype(np.float32)
def match_rms(y,ref): return np.asarray(y*np.clip(rms_np(ref)/max(rms_np(y),EPS),.25,4.),np.float32)
def smooth_band(y,lo,hi):
 f=rfftfreq(y.shape[-1],1/SR)
 def ramp(c): return .5-.5*np.cos(np.pi*np.clip((f-.8*c)/(.4*c),0,1))
 mask=(ramp(lo) if lo else 1.)*(1-ramp(hi) if hi<SR/2 else 1.)
 return irfft(rfft(y,axis=-1)*mask,n=y.shape[-1],axis=-1).astype(np.float32)
def extra20(y,g):
 a=extra(y,g); ym,ys=mid_side(y); gm,gs=mid_side(g)
 a.update(side_fraction=float(rms_np(ys)**2/max(rms_np(ys)**2+rms_np(ym)**2,EPS)),side_fraction_error=abs(rms_np(ys)**2/max(rms_np(ys)**2+rms_np(ym)**2,EPS)-rms_np(gs)**2/max(rms_np(gs)**2+rms_np(gm)**2,EPS)))
 return a

# Offline stereo-linked lookahead limiter, 4x oversampling, shared gain.
from scipy.ndimage import maximum_filter1d
CEILING=-1.; TARGET_LUFS=-14. # Explicit illustrative delivery target, not inferred GT.
def limiter(y,release_ms=80):
 u=signal.resample_poly(y,4,1,axis=-1); cap=10**((CEILING-.02)/20)
 peak=np.max(np.abs(u),axis=0); look=int(.005*SR*4)
 need=np.minimum(1.,cap/np.maximum(maximum_filter1d(peak,size=2*look+1,mode='nearest'),EPS))
 # Conservative release envelope via block interpolation and per-sample constraint.
 step= max(1,int(.001*SR*4)); pads=(-len(need))%step
 v=np.pad(need,(0,pads),mode='edge').reshape(-1,step).min(1); a=np.exp(-1/release_ms)
 for i in range(1,len(v)):v[i]=min(v[i],1-a*(1-v[i-1]))
 gain=np.minimum(need,np.repeat(v,step)[:len(need)])
 z=signal.resample_poly(u*gain,1,4,axis=-1)[...,:y.shape[-1]].astype(np.float32)
 # Verify final reconstructed peak; small safety trim if necessary.
 p=float(np.max(np.abs(signal.resample_poly(z,4,1,axis=-1)))); z*=min(1.,cap/max(p,EPS));return z



def extra21(y,g,k):
 a=extra20(y,g); a['side_mid_nonmono_error']=abs(stereo_ratio(y)-stereo_ratio(g)) if k!='mono' else np.nan
 a['delivery_target_error']=abs(a['LUFS']-TARGET_LUFS)
 # Short-term loudness range proxy, not EBU LRA: 3s windows, 1s hop.
 def spread(v):
  q=[loudness(v[:,i:i+3*SR]) for i in range(0,v.shape[-1]-3*SR+1,SR)];q=np.asarray(q);q=q[np.isfinite(q)]
  return float(np.percentile(q,95)-np.percentile(q,10)) if len(q)>1 else np.nan
 a['shortterm_range_error']=abs(spread(y)-spread(g));return a

# D022: input/output only, no reference in candidates. All filters preserve sample count.
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy import signal
import numpy as np

def tf(y):
 return signal.stft(y,fs=SR,nperseg=1024,noverlap=768,axis=-1,boundary='zeros',padded=True)[2]
def itf(z,n):
 y=signal.istft(z,fs=SR,nperseg=1024,noverlap=768,time_axis=-1,freq_axis=-2,boundary=True)[1]
 assert y.shape[-1]>=n
 return y[...,:n].astype(np.float32)
def checked(y,ref):
 y=np.asarray(y,np.float32);assert y.shape==ref.shape and np.isfinite(y).all();return y

def spectral_transfer(h,e,lo=0,hi=22050,strength=.7,cap_db=9):
 # Linked-channel smooth spectral envelope gain; no copying of donor phase.
 e=match_rms(e,h); H=tf(h); E=tf(e); f=np.linspace(0,SR/2,H.shape[-2]);
 a=gaussian_filter1d(np.mean(abs(H)**2,axis=(0,2)),2);b=gaussian_filter1d(np.mean(abs(E)**2,axis=(0,2)),2)
 floor=max(float(a.max())*1e-6,EPS);db=10*np.log10((b+floor)/(a+floor));db=np.clip(db,-cap_db,cap_db)
 def ramp(c):return np.clip((f-.8*c)/max(.4*c,1),0,1)
 mask=(ramp(lo) if lo else np.ones_like(f))*(1-ramp(hi) if hi<SR/2 else 1)
 return checked(itf(H*10**(strength*db[None,:,None]*mask[None,:,None]/20),h.shape[-1]),h)

def side_transfer(h,e,k,alpha=.75):
 # Keep mid exactly; borrow donor magnitude with existing phase when side is reliable.
 m,s=mid_side(h); em,es=mid_side(match_rms(e,h)); S=tf(s); E=tf(es); M=tf(m); EM=tf(em)
 # Correct donor side common phase relative to the mid, only in coherent bins.
 cross=M*np.conj(EM); phase=cross/(abs(cross)+EPS)
 donor=E*phase
 coh=abs(gaussian_filter1d(cross,3,axis=-1))/(np.sqrt(gaussian_filter1d(abs(M)**2,3,axis=-1)*gaussian_filter1d(abs(EM)**2,3,axis=-1))+EPS)
 coh=np.clip(coh,0,1); weight=alpha*coh
 if k=='mono':
  # No original side phase to preserve; use phase-corrected donor with confidence weighting.
  Z=donor*weight
 else:
  a=abs(S);b=abs(donor);floor=max(float(a.max())*1e-4,EPS)
  mag=a+weight*(np.clip(b,0,4*(a+floor))-a)
  Z=mag*S/(a+EPS)
 side=itf(Z,h.shape[-1]); return checked(from_ms(m,side),h)

def linked_tf_gain(h,e,strength=.35,protect=True):
 # Frame-local magnitude transfer, retain stereo phase and transient envelope.
 H=tf(h); E=tf(match_rms(e,h)); a=np.mean(abs(H)**2,axis=0);b=np.mean(abs(E)**2,axis=0)
 floor=max(float(a.max())*1e-6,EPS);db=np.clip(10*np.log10((b+floor)/(a+floor)),-6,6)
 db=gaussian_filter1d(gaussian_filter1d(db,2,axis=0),3,axis=1)
 if protect:
  env=np.sqrt(a.sum(0)+EPS);slow=uniform_filter1d(env,21,mode='nearest');w=np.clip(slow/(env+EPS),.15,1);db*=w[None,:]
 return checked(match_rms(itf(H*10**(strength*db[None]/20),h.shape[-1]),h),h)

from threadpoolctl import threadpool_limits
def wpe_stereo(x,taps=5,delay=3,iterations=2):
 with threadpool_limits(limits=1,user_api="blas"):
  return _wpe_stereo(x,taps,delay,iterations)

def _wpe_stereo(x,taps=5,delay=3,iterations=2):
 # Regularized multichannel delayed linear prediction, independent per frequency.
 # No IR, severity or reference available. Conservative late-reverb subtraction.
 Z=tf(x); R=Z.copy(); start=delay+taps-1; T=Z.shape[-1]
 if T<=start+2*taps:return x.copy()
 for f in range(Z.shape[1]):
  Y=Z[:,f,start:].T.astype(np.complex128)
  X=np.concatenate([Z[:,f,start-delay-j:T-delay-j].T for j in range(taps)],axis=1).astype(np.complex128)
  cur=Y.copy()
  for _ in range(iterations):
   p=np.mean(abs(cur)**2,axis=1);floor=max(float(np.mean(p))*1e-3,1e-12);w=1/np.maximum(p,floor)
   A=X.conj().T@(w[:,None]*X);B=X.conj().T@(w[:,None]*Y)
   reg=max(float(np.trace(A).real)/len(A)*1e-3,1e-10)
   try: pred=X@np.linalg.solve(A+reg*np.eye(len(A)),B)
   except np.linalg.LinAlgError:break
   cur=Y-pred
  R[:,f,start:]=cur.T
 return checked(itf(R,x.shape[-1]),x)

def modulation_vec(y):
 z=signal.stft(y.mean(0),fs=SR,nperseg=1024,noverlap=512)[2];a=abs(z);v=abs(np.fft.rfft(a-a.mean(-1,keepdims=True),axis=-1))[...,:20].ravel();return v/(np.linalg.norm(v)+1e-10)
BAND22={'brightness':(6000,SR/2),'darkness':(6000,SR/2),'clarity':(4000,SR/2),'airiness':(10000,SR/2),'boominess':(20,150),'warmth':(20,400),'vocals':(350,3500),'muddiness':(200,500)}
REVERB22={'small_room','big_room','mixed_room','real_rir'}
BALANCE_EDGES=[20,60,250,500,2000,4000,6000,10000,16000,20000]
def paper_feature(y,k):
 if k in BAND22 or k in ('xband','microphone'):
  f=rfftfreq(y.shape[-1],1/SR);p=np.mean(abs(rfft(y,axis=-1))**2,axis=0)
  def en(lo,hi):return float(p[(f>=lo)&(f<hi)].sum())
  if k in BAND22:return en(*BAND22[k])/max(float(p.sum()),EPS)
  b=np.array([en(a,b) for a,b in zip(BALANCE_EDGES,BALANCE_EDGES[1:])]);return b/max(b.sum(),EPS)
 if k in REVERB22:return modulation_vec(y)
 if k in ('mono','destereo'):return rms_np((y[0]-y[1])*.5)/max(rms_np(y.mean(0)),EPS)
 if k=='volume':return rms_np(y)
 if k=='compression':
  a=np.lib.stride_tricks.sliding_window_view(y.mean(0),2048)[::1024];return float(np.std(np.sqrt(np.mean(a*a,axis=-1))))
 if k in ('punch','clipping'):
  import librosa
  a=y.mean(0)
  if k=='punch':return float(librosa.onset.onset_strength(y=a,sr=SR).mean())
  return float(librosa.feature.spectral_flatness(y=a,n_fft=2048,hop_length=512).mean())
 return None

def paper_distance(a,b,k):
 if a is None:return np.nan
 if k in ('xband','microphone'):
  na=np.linalg.norm(a);nb=np.linalg.norm(b)
  if na*nb<EPS:return 0. if na+nb<EPS else 1.
  return float(np.clip(1-np.dot(a,b)/(na*nb),0,2))
 if k in REVERB22:return float(np.linalg.norm(a-b))
 return float(abs(a-b))

# Original Restoration64 generator is unchanged. Real RIR is optional and never simulated under that label.
NEW22=['airiness','boominess','warmth','vocals','xband','microphone','big_room','mixed_room']
REAL_ROOT=Path(RIR_OVERRIDE) if RIR_OVERRIDE else ROOT/'d022-real-rir'
REAL_IR=sorted(REAL_ROOT.rglob('*.wav')) if REAL_ROOT.is_dir() else []
if REAL_IR:NEW22.append('real_rir')
PROMPTS.update({'airiness':'Restore high frequency air and openness.','boominess':'Restore low bass fullness.','warmth':'Restore low frequency warmth.','vocals':'Restore the vocal frequency range.','xband':'Restore a natural and balanced frequency response.','microphone':'Remove microphone coloration.','big_room':'Reduce excessive room reverberation.','mixed_room':'Reduce excessive room reverberation.','real_rir':'Reduce excessive room reverberation.'})
def eq_curve(y,points):
 f=rfftfreq(y.shape[-1],1/SR);xp=np.log(np.maximum([p[0] for p in points],1));v=np.interp(np.log(np.maximum(f,1)),xp,[p[1] for p in points]);return irfft(rfft(y,axis=-1)*10**(v/20),n=y.shape[-1],axis=-1).astype(np.float32)
def degrade22(g,k,severity,seed):
 rng=np.random.default_rng(seed);s=int(severity);p={'extension':True,'generator':'D022_synthetic_v1','severity':s,'seed':int(seed)};db={2:10.,3:17.}[s]
 if k in ('airiness','boominess','warmth','vocals'):
  lo,hi={'airiness':(10000,SR/2),'boominess':(0,120),'warmth':(0,400),'vocals':(350,3500)}[k];y=g+(10**(-db/20)-1)*smooth_band(g,lo,hi);p.update(lo=lo,hi=hi,gain_db=-db)
 elif k=='xband':
  f=np.geomspace(30,20000,10);gain=rng.uniform(-6,6,len(f))*(.7 if s==2 else 1.);points=list(zip(f,gain));y=eq_curve(g,points);p['curve']=points
 elif k=='microphone':
  # Synthetic coloration proxy, not measured phone transfer functions.
  points=list(zip([20,100,300,1000,2500,5000,10000,22050],[-db,-db*.65,-3,0,3,1,-db*.55,-db]));y=eq_curve(g,points);p.update(proxy=True,curve=points)
 elif k in REVERB22:
  if k=='real_rir':
   path=REAL_IR[int(rng.integers(len(REAL_IR)))];a,rate=sf.read(path,dtype='float32',always_2d=True);assert rate>0 and len(a)>0 and np.isfinite(a).all();div=math.gcd(SR,rate);a=signal.resample_poly(a,SR//div,rate//div,axis=0);a=a[:4*SR];assert a.shape[1] in (1,2);ir=np.repeat(a.T,2,axis=0) if a.shape[1]==1 else a.T;p.update(ir_name=path.name,ir_sha256=hashlib.sha256(path.read_bytes()).hexdigest());assert np.max(abs(ir))>EPS
  else:
   # Controlled artificial impulse responses (not Pyroomacoustics simulations).
   rt=(.85 if k=='big_room' else .50)*(1. if s==2 else 1.5);n=int(SR*rt*1.5);t=np.arange(n)/SR;ir=rng.normal(size=(2,n))*np.exp(-6.91*t/rt);ir[:,:int(.02*SR)]=0;ir*=.6/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);ir[:,0]=1.;p.update(proxy=True,rt60_envelope=rt)
  ir=ir/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);y=np.stack([signal.fftconvolve(g[i],ir[i])[:g.shape[-1]] for i in range(2)]);y=match_rms(y,g)
 else:raise ValueError(k)
 # Preserve float overs; no hidden hard clipping.
 return checked(y,g),p

def seed23(*items):return int.from_bytes(hashlib.sha256((':'.join(map(str,items))).encode()).digest()[:4],'little')
def read30(track,start):
 a,s=sf.read(DATA/'ground_truth'/f'{track}.wav',start=int(start)*SR,frames=30*SR,dtype='float32',always_2d=True)
 assert s==SR and a.shape==(30*SR,2)
 return a.T.copy()
def gen23(g,k,sev,seed):
 if k in LOCK:return degrade(g,k,0 if k=='clean' else 3 if k=='mono' else int(sev),int(seed))
 return degrade22(g,k,int(sev),int(seed))
def load23(r):
 if r.get('audited',False):return case_audio(r)
 g=read30(r['track'],r['window']);x,p=gen23(g,r['kind'],r['severity'],r['seed']);return g,checked(x,g),p
@torch.no_grad()
def encode_native(x30):
 z=eo(torch.from_numpy(x30.copy())[None].to(DEVICE),pad=False);assert z.shape==(1,64,645);return z
@torch.no_grad()
def center_decode(z):
 return do(z)[0,:,10*SR:20*SR].cpu().numpy()
def center(x30):return x30[:,10*SR:20*SR].copy()


# Instrument the pinned upstream inference rather than reimplement its conditioning or solver.
import inspect, contextlib
@torch.no_grad()
def traced_flow(z,prompt,steps=10,modifier=None,observer=None,solver='Euler'):
 records=[]; count=0
 def hook(module,args,kwargs,out):
  nonlocal count
  assert isinstance(out,tuple) and len(out)==1 and torch.is_tensor(out[0]),type(out)
  h=kwargs['hidden_states'];v=out[0];assert h.shape==v.shape==(1,645,64)
  t=float(kwargs['timestep'].flatten()[0]);count+=1
  if observer is not None:observer(count,t,h,v,kwargs)
  w=v if modifier is None else modifier(count,t,h,v)
  assert w.shape==v.shape and torch.isfinite(w).all()
  records.append((t,h.detach().cpu().clone(),w.detach().cpu().clone()))
  return (w,)
 handle=M.transformer.register_forward_hook(hook,with_kwargs=True)
 try:
  q=M.inference_flow(z.transpose(1,2).contiguous(),prompt,audiocond_latents=None,num_inference_steps=steps,timesteps=None,guidance_scale=1.,duration=30,seed=0,disable_progress=True,num_samples_per_prompt=1,callback_on_step_end=None,solver=solver)
 finally:handle.remove()
 assert count==steps*(4 if solver=='rk4' else 1),(count,steps,solver)
 return q.transpose(1,2).contiguous(),records

def render_latent(z,clip=True):
 y=center_decode(z).astype(np.float32);assert y.shape==(2,10*SR) and np.isfinite(y).all()
 return np.clip(y,-1,1) if clip else y

def trajectory_states(final,records):
 return [h.transpose(1,2).contiguous() for _,h,_ in records]+[final.detach().cpu()]

def relnorm(a,b):return float((a.float()-b.float()).norm()/b.float().norm().clamp_min(1e-12))

def norm(a):return float(a.float().norm())

def verify_parity(z,p):
 f=flow(z,duration=30,prompt=p,native=True);q,rec=traced_flow(z,p)
 err=relnorm(q,f);assert err<1e-5,err
 # Euler reconstruction check uses actual state transitions, not guessed scheduler sign.
 dt=float(torch.linspace(1.,0.,11)[0]-torch.linspace(1.,0.,11)[1]);states=trajectory_states(q,rec)
 errs=[relnorm(states[i+1],states[i]+dt*rec[i][2].transpose(1,2)) for i in range(10)]
 assert max(errs)<1e-5,errs
 js('hook_parity.json',dict(relative_error=err,euler_reconstruction_max=max(errs),frames=645,steps=10))
 print('[HOOK PARITY]',err,max(errs),flush=True)


# Only waveform features; no filename, case label, GT, generator parameters or prompt.
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,confusion_matrix,classification_report
import sklearn,joblib
FEATURE_NAMES=[]
def router_features(x):
 x=np.asarray(x,dtype=np.float32);assert x.ndim==2 and x.shape[0]==2 and x.shape[1]>=SR and np.isfinite(x).all()
 mid=x.mean(0);side=(x[0]-x[1])*.5;eps=1e-12;feat={}
 def log(v):return float(np.log10(max(float(v),eps)))
 def quant(a,qs):return np.quantile(a,qs)
 def add(name,vs):
  for i,v in enumerate(np.atleast_1d(vs)):feat[f'{name}_{i}']=float(v)
 power=np.mean(x*x,dtype=np.float64);peak=float(np.max(np.abs(x)))
 feat.update(log_rms=.5*log(power),log_peak=log(peak),crest=log(peak)-.5*log(power),side_ratio=log(np.mean(side*side))-log(np.mean(mid*mid)),side_fraction=float(np.mean(side*side)/max(float(np.mean(side*side+mid*mid)),eps)),stereo_corr=float(np.dot(x[0],x[1])/max(float(np.linalg.norm(x[0])*np.linalg.norm(x[1])),eps)))
 # Stereo-linked level, local dynamics, flat-top evidence and transient statistics.
 frame=441;n=x.shape[-1]//frame;env=np.sqrt(np.mean(x[:,:n*frame].reshape(2,n,frame)**2,axis=(0,2))+eps);le=np.log10(env)
 add('env_quant',quant(le,[.05,.2,.5,.8,.95,.99]));feat['env_std']=float(le.std());add('env_diff',quant(abs(np.diff(le)),[.5,.9,.99]));feat['env_cv']=float(env.std()/max(env.mean(),eps))
 rel=np.abs(x)/max(peak,eps);add('near_peak',[(rel>=t).mean() for t in (.8,.95,.99,.999,.99999)])
 feat['flat_near_peak']=float(np.mean((rel[:,1:]>.8)&(abs(np.diff(x,axis=1))<max(peak,eps)*1e-5)))
 feat['zero_fraction']=float((abs(x)<1e-8).mean())
 # PSD and short-time spectral distributions, retaining stereo energy information.
 f,_,Z=signal.stft(x,fs=SR,nperseg=1024,noverlap=512,axis=-1,boundary=None,padded=False)
 p=np.mean(abs(Z)**2,axis=0,dtype=np.float64);avg=p.mean(1);total=max(float(avg.sum()),eps);framepower=np.maximum(p.sum(0),eps)
 edges=[0,60,150,250,400,700,1200,2000,3500,4000,6000,8000,10000,14000,18000,SR/2+1]
 for j,(lo,hi) in enumerate(zip(edges,edges[1:])):
  mask=(f>=lo)&(f<hi);v=p[mask].sum(0)/framepower
  feat[f'band{j}']=log(avg[mask].sum()/total);add(f'band_q{j}',quant(np.log10(np.maximum(v,eps)),[.1,.5,.9]))
 flat=np.exp(np.mean(np.log(p+eps),axis=0))/np.maximum(p.mean(0),eps);add('flatness',quant(flat,[.1,.5,.9]));cent=(f[:,None]*p).sum(0)/framepower/(SR/2);add('centroid',quant(cent,[.1,.5,.9]))
 normp=p/framepower;flux=np.sqrt(np.sum(np.diff(normp,axis=1)**2,axis=0));add('flux',quant(flux,[.1,.5,.9,.99]))
 # Decay/modulation proxies, not an explicit RT60 estimate.
 v=le-le.mean();spec=abs(np.fft.rfft(v))**2;mf=np.fft.rfftfreq(len(v),frame/SR);ss=max(float(spec.sum()),eps)
 for j,(lo,hi) in enumerate([(0.1,1),(1,3),(3,8),(8,20),(20,50)]):feat[f'mod{j}']=log(spec[(mf>=lo)&(mf<hi)].sum()/ss)
 arr=np.asarray(list(feat.values()),dtype=np.float64);assert np.isfinite(arr).all()
 if not FEATURE_NAMES:FEATURE_NAMES.extend(feat.keys())
 assert FEATURE_NAMES==list(feat.keys())
 return arr



def clip_mask(x):
 # Input-only, global hard plateau detector. No GT or true threshold enters the expert.
 a=np.asarray(x);peak=float(np.max(np.abs(a)))
 if peak<1e-7:return np.zeros_like(a,dtype=bool)
 near=np.abs(np.abs(a)-peak)<=max(2e-7,peak*2e-6)
 eq=(np.abs(np.diff(a,axis=-1))<=max(2e-7,peak*2e-6))&near[:,:-1]&near[:,1:]
 return near & (np.pad(eq,((0,0),(1,0)))|np.pad(eq,((0,0),(0,1))))
def project_clip(y,x,mask):
 t=float(np.max(np.abs(x)));return np.where(mask,np.sign(x)*np.maximum(np.abs(x),np.sign(x)*y),x).astype(np.float32)
def interpolate_clip(x,mask,cubic=True):
 y=x.copy()
 for c in range(2):
  bad=np.flatnonzero(mask[c]);good=np.flatnonzero(~mask[c]);
  if not len(bad) or len(good)<4:continue
  if cubic:
   # Cubic Hermite across each masked interval using slopes at intact boundary samples.
   j=np.searchsorted(good,bad);valid=(j>=2)&(j<len(good)-1);z=x[c,bad].copy();ii=np.flatnonzero(valid);q=j[ii];l=good[q-1];r=good[q];L=(r-l).astype(np.float32);t=(bad[ii]-l)/L
   vl=x[c,l];vr=x[c,r];sl=(vl-x[c,good[q-2]])/(l-good[q-2]);sr=(x[c,good[q+1]]-vr)/(good[q+1]-r)
   z[ii]=(2*t**3-3*t**2+1)*vl+(t**3-2*t**2+t)*L*sl+(-2*t**3+3*t**2)*vr+(t**3-t**2)*L*sr
  else:z=np.interp(bad,good,x[c,good])
  # Input-dependent bound prevents extreme overshoots. Not a GT-derived bound.
  y[c,bad]=np.clip(z,-2.5*np.max(abs(x)),2.5*np.max(abs(x)))
 return project_clip(y,x,mask)
def spectral_clip(x,mask,iters=8):
 # Heuristic alternating STFT soft-threshold + consistency projection, not A-SPADE.
 if not mask.any():return x.copy()
 y=interpolate_clip(x,mask,False)
 for i in range(iters):
  _,_,Z=signal.stft(y,fs=SR,nperseg=1024,noverlap=768,axis=-1)
  a=np.abs(Z);thr=np.quantile(a,.85,axis=-2,keepdims=True)*(.18*(1-i/iters)+.025)
  Z*=np.maximum(0,1-thr/np.maximum(a,1e-9))
  _,z=signal.istft(Z,fs=SR,nperseg=1024,noverlap=768,input_onesided=True,time_axis=-1,freq_axis=-2)
  y=project_clip(np.clip(z[:,:x.shape[-1]],-2.5*np.max(abs(x)),2.5*np.max(abs(x))),x,mask)
 return y
class ClipExpert(nn.Module):
 def __init__(self):
  super().__init__();self.inp=nn.Conv1d(4,24,5,padding=2);self.blocks=nn.ModuleList([nn.Conv1d(24,24,3,padding=d,dilation=d) for d in [1,2,4,8,16,32,64,128,256,512]]);self.head=nn.Conv1d(24,2,1);nn.init.zeros_(self.head.weight);nn.init.zeros_(self.head.bias)
 def forward(self,x,mask):
  scale=x.abs().amax((1,2),keepdim=True).clamp_min(.005);u=torch.cat((x/scale,mask.float()),1);h=F.silu(self.inp(u))
  for b in self.blocks:h=h+.25*F.silu(b(h))
  return x+mask.float()*x.sign()*scale*1.5*torch.relu(torch.tanh(self.head(h)+.05))
@torch.no_grad()
def clip_predict(model,x):
 mask=clip_mask(x);out=x.copy();step=32768;pad=2048;peak=max(float(np.max(abs(x))),.005)
 for s in range(0,x.shape[-1],step):
  a=max(0,s-pad);b=min(x.shape[-1],s+step+pad);end=min(s+step,x.shape[-1]);xx=x[:,a:b].copy();mm=mask[:,a:b];
  # Consistent full-context peak across chunks; model uses local max, so clipping plateau retains exact global peak in edited chunks.
  if not mm.any():continue
  v=model(torch.from_numpy(xx)[None].to(DEVICE),torch.from_numpy(mm)[None].to(DEVICE))[0].cpu().numpy();out[:,s:end]=v[:,s-a:end-a]
 return project_clip(out,x,mask)


FFT=1024;HOP=256;WIN=torch.hann_window(FFT,device=DEVICE)
def spec(x):
 b,c,n=x.shape;return torch.stft(x.reshape(b*c,n),FFT,HOP,window=WIN,return_complex=True).reshape(b,c,FFT//2+1,-1)
def inv(z,n):
 b,c,f,t=z.shape;return torch.istft(z.reshape(b*c,f,t),FFT,HOP,window=WIN,length=n).reshape(b,c,n)
class RoomExpert(nn.Module):
 def __init__(self):
  super().__init__();self.inp=nn.Conv2d(8,16,3,padding=1);self.layers=nn.ModuleList([nn.Conv2d(16,16,3,padding=(1,d),dilation=(1,d)) for d in (1,2,4,8,16,32)]);self.head=nn.Conv2d(16,4,1);nn.init.zeros_(self.head.weight);nn.init.zeros_(self.head.bias)
 def forward(self,x,mask=None):
  z=spec(x.float());scale=z.abs().square().mean((1,2,3),keepdim=True).sqrt().clamp_min(1e-5);u=z/scale;mag=u.abs();past=F.avg_pool2d(F.pad(mag,(32,0,0,0),mode='replicate'),(1,32),stride=1)[...,:mag.shape[-1]];delay=F.pad(mag,(8,0,0,0),mode='replicate')[...,:mag.shape[-1]];h=F.silu(self.inp(torch.cat([u.real,u.imag,torch.log1p(past),torch.log1p(delay)],1).clamp(-20,20)))
  for layer in self.layers:h=h+.25*F.silu(layer(h))
  p=torch.tanh(self.head(h).float());tail=scale*torch.complex(p[:,:2],p[:,2:]);return inv(z-tail,x.shape[-1])
@torch.no_grad()
def room_predict(model,x):
 W=4*SR;H=2*SR;n=x.shape[-1];assert n>=W;starts=list(range(0,n-W+1,H));
 if starts[-1]!=n-W:starts.append(n-W)
 out=np.zeros_like(x);den=np.zeros(n,np.float32)
 for j,s in enumerate(starts):
  y=model(torch.from_numpy(x[:,s:s+W].copy())[None].to(DEVICE))[0].cpu().numpy();w=np.ones(W,np.float32)
  if j:ol=starts[j-1]+W-s;w[:ol]*=.5-.5*np.cos(np.linspace(0,np.pi,ol))
  if j+1<len(starts):ol=s+W-starts[j+1];w[-ol:]*=.5+.5*np.cos(np.linspace(0,np.pi,ol))
  out[:,s:s+W]+=y*w;den[s:s+W]+=w
 assert np.all(den>0);return checked(out/den,x)


# Kaggle automatically extracts archives. BOTH exports use identical basename; group by manifest, not glob order.
def checkpoint_bundle(study):
 root=Path(CHECKPOINTS_OVERRIDE) if CHECKPOINTS_OVERRIDE else ROOT
 entries=[]
 for p in root.rglob('training_protocol.json'):
  d=readj(p)
  if d.get('architecture')==study:
   names=('expert_weights.pt','expert_lock.json','training_protocol.json','split_protocol.json','data_identity.json')
   if all((p.parent/n).is_file() for n in names):entries.append((str(p.parent),{n:(p.parent/n).read_bytes() for n in names}))
 # archive fallback only for exact named study; avoid reading huge bank ZIP.
 for p in ([root] if root.is_file() and root.name.startswith(study) else root.rglob(study+'*_Checkpoints.zip')):
  with zipfile.ZipFile(p) as z:
   names=('expert_weights.pt','expert_lock.json','training_protocol.json','split_protocol.json','data_identity.json'); hits={n:[m for m in z.namelist() if Path(m).name==n] for n in names}
   if all(len(v)==1 for v in hits.values()):entries.append((str(p),{n:z.read(v[0]) for n,v in hits.items()}))
 unique={digest({n:hashlib.sha256(v).hexdigest() for n,v in b.items()}):(p,b) for p,b in entries}
 assert len(unique)==1,f'{study}: expected exactly one complete expert bundle, got {list(unique)}. Preserve D025CL1 and D025R1 subfolders in Checkpoints_2; do not flatten identical names.'
 h,(p,b)=next(iter(unique.items()));tr=json.loads(b['training_protocol.json']);sp=json.loads(b['split_protocol.json']);di=json.loads(b['data_identity.json']);lk=json.loads(b['expert_lock.json'])
 assert tr['architecture']==study and tr['steps']>=1200 and di['dataset']==manifest and di['metadata']==sha(DATA/'metadata.csv') and di['plan']==sha(DATA/'evaluation_cases.csv')
 assert set(tr['fit_tracks'])==set(sp['fit']) and len(sp['fit'])==30 and len(sp['calibration'])==10 and set(sp['fit']+sp['calibration'])==set(GROUPS['train']) and not(set(sp['fit'])&set(sp['calibration']))
 assert set(sp['validation'])==set(GROUPS['val']) and set(sp['test_reserved'])==set(GROUPS['test'])
 assert lk['alpha'] in (.25,.5,1.) and lk['candidate'] in ({'COPY','LINEAR','HERMITE','SPECTRAL_PROJECTED','MASKED_TCN','HYBRID_50'} if study=='D025CL1' else {'COPY','WPE_SHORT','WPE_LONG','WPE_BLEND25','TAIL_NET','HYBRID_50'})
 state=torch.load(io.BytesIO(b['expert_weights.pt']),map_location='cpu',weights_only=True)
 net=(ClipExpert() if study=='D025CL1' else RoomExpert());net.load_state_dict(state,strict=True);assert all(torch.isfinite(v).all() for v in net.state_dict().values());net=net.to(DEVICE).eval().requires_grad_(False)
 print('[CHECKPOINT VERIFIED]',study,p,h,lk,flush=True);return net,lk,sp,h
CL,CL_LOCK,CL_SPLIT,CL_HASH=checkpoint_bundle('D025CL1');RN,RN_LOCK,RN_SPLIT,RN_HASH=checkpoint_bundle('D025R1')
assert set(CL_SPLIT['fit'])==set(RN_SPLIT['fit']) and set(CL_SPLIT['calibration'])==set(RN_SPLIT['calibration'])
FIT=set(CL_SPLIT['fit']);CAL=set(CL_SPLIT['calibration'])

# CPU/GPU functional expert test, no measured-performance claim.
_t=np.arange(4*SR,dtype=np.float32)/SR;_a=np.stack([.2*np.sin(2*np.pi*110*_t),.2*np.sin(2*np.pi*170*_t)]).astype(np.float32);_c=np.clip(_a,-.1,.1);_m=clip_mask(_c);_y=clip_predict(CL,_c);assert np.isfinite(_y).all() and np.array_equal(_y[~_m],_c[~_m]);_r=room_predict(RN,_a);assert _r.shape==_a.shape and np.isfinite(_r).all();del _a,_c,_m,_y,_r,_t
print('[EXPERT FUNCTIONAL PREFLIGHT PASS]',flush=True)



PAPER19=['clarity','boominess','airiness','brightness','darkness','muddiness','warmth','vocals','microphone','xband','small_room','big_room','mixed_room','real_rir','compression','punch','clipping','volume','destereo']
P19=['p19_'+k for k in PAPER19]
METRIC_CONTRACT={'name':'D025A19_ResearchBank_appendix_inspired_v1','reference':'https://arxiv.org/html/2508.03448v5#A5','official_parity':False,'bands':BAND22,'balance_edges':BALANCE_EDGES,'reverb':'inherited normalized modulation vector, 1024 STFT/512 hop, first 20 modulation bins; Euclidean','channel_policy':'inherited stereo FFT energy; mono modulation/onset/flatness/frame RMS; stereo global RMS/Side-Mid','duplicates':[['brightness','darkness'],['microphone','xband'],['small_room','big_room','mixed_room','real_rir']],'metric_direction':'lower','score_geometry':'center 10s of 30s context','baseline_information':{'DSP_ADAPTIVE':'input-only, teacher guided by Global50 (not pure DSP)','DSP_TASK_KNOWN_EXT':'task-known pure DSP, original fixed strengths + fixed extension; mic/xband bypass','HYBRID_FIXED_BLIND':'new fixed blind fusion, not legacy Hybrid Locked','HYBRID_LOCKED_KNOWN':'legacy exact cached outputs only','E0_SPECIFIC':'known task prompt; internal anchored geometry'},'note':'Final arXiv v5 Appendix A.5 uses nine spectral bands; matched formulas, channel choices explicit; not bitwise official evaluator or dataset replication. Synthetic microphone and artificial rooms labelled proxies. destereo is narrowed stereo; mono is separate control.'}
METRIC_CONTRACT['study_note']='K19 uses identical A19 numeric feature definitions; 4s matched codec OLA, 30s SM; historical R3/WRP frozen; task-known fusion is not blind.'
def profile19(y):
 f=rfftfreq(y.shape[-1],1/SR); p=np.mean(abs(rfft(y,axis=-1))**2,axis=0)
 def en(lo,hi):return float(p[(f>=lo)&(f<hi)].sum())
 q={k:en(*v)/max(float(p.sum()),EPS) for k,v in BAND22.items()}
 bal=np.array([en(lo,hi) for lo,hi in zip(BALANCE_EDGES,BALANCE_EDGES[1:])]);bal=bal/max(bal.sum(),EPS)
 q.update(microphone=bal,xband=bal)
 rv=modulation_vec(y)
 q.update({k:rv for k in REVERB22})
 for k in ('compression','punch','clipping','volume','destereo'):q[k]=paper_feature(y,k)
 assert set(q)==set(PAPER19)
 return q
def errors19(a,b):
 d={'p19_'+k:paper_distance(a[k],b[k],k) for k in PAPER19};assert all(np.isfinite(v) and v>=0 for v in d.values());return d
def mel_kl(y,g):
 # Explicit local KL convention; matched mono 128-bin STFT power distribution, no official parity claim.
 import librosa
 def prob(a):
  p=librosa.feature.melspectrogram(y=a.mean(0),sr=SR,n_fft=2048,hop_length=512,n_mels=128,power=2.0).astype(np.float64).ravel();p+=1e-12;return p/p.sum()
 a,b=prob(g),prob(y);return max(0.,float(np.sum(a*np.log(a/b))))
_t=np.arange(2*SR,dtype=np.float32)/SR;_g=np.stack([.1*np.sin(2*np.pi*220*_t),.08*np.sin(2*np.pi*330*_t)]);_p=profile19(_g);assert max(errors19(_p,_p).values())<1e-7;assert errors19(profile19(_g*.5),_p)['p19_volume']>0
print('[PAPER19 METRIC CANARY PASS]',len(P19),flush=True)




# Numeric inference only. A feature row does not contain filenames, labels, a prompt or a reference.
import numpy as np
DSP='DSP_ADAPTIVE'
A_LIST=[DSP,'SAFE_GLOBAL50_GENERIC','SAFE_RESIDUAL25','SAFE_PARALLEL','SAFE_SEQUENTIAL','SAFE_ROOM_LOCKED','SAFE_FREQ_SELECTIVE','HYBRID_FIXED_BLIND']
K_LIST=['SAFE_WRP_ADAPT','SAFE_WRP_FREQ','HYBRID_WRP_BLIND25','KVAE_NATIVE4']
FUSION=['B19','MIX25','MIX50','HYBRID_WRP_BLIND25']
ALPHAS=[0.,.25,.5,1.]
def predict_numeric(obj, X):
    x=np.asarray(X,np.float64)
    assert x.ndim==2 and x.shape[1]==99 and np.isfinite(x).all()
    if obj['type']=='Ridge':
        y=((x-obj['mean'])/obj['scale'])@np.asarray(obj['coef']).T+obj['intercept']
    else:
        assert obj['type']=='ExtraTrees'
        xx=x.astype(np.float32)
        y=np.zeros((len(x),obj['outputs']),np.float64)
        # Vectorized traversal over rows. The model is plain data, no pickle deserialization.
        for l,r,f,t,v in obj['trees']:
            if len(xx)==1:
                n=0
                while l[n]!=-1:
                    n=l[n] if float(xx[0,f[n]])<=t[n] else r[n]
                y[0]+=v[n]
            else:
                l,r,f,t,v=map(np.asarray,(l,r,f,t,v))
                n=np.zeros(len(xx),int)
                for _ in range(14):
                    i=np.flatnonzero(l[n]>=0)
                    if not len(i):break
                    u=n[i]
                    n[i]=np.where(xx[i,f[u]].astype(float)<=t[u],l[u],r[u])
                assert (l[n]==-1).all()
                y+=v[n]
        y/=len(obj['trees'])
    assert np.isfinite(y).all()
    return y

def choose_numeric(pred, tuning, mask=None):
    benefit,risk=np.split(pred,2,axis=1)
    risk=np.clip(risk,0.,1.)
    u=benefit-tuning['penalty']*risk
    u[:,0]=0.
    if mask is not None:u[:,~np.asarray(mask,bool)]=-np.inf
    idx=u.argmax(1)
    idx[u[np.arange(len(idx)),idx]<=tuning['margin']]=0
    if tuning.get('hold',False):idx[:]=0
    return idx,benefit[np.arange(len(idx)),idx],risk[np.arange(len(idx)),idx]

def infer_numeric(policy,X,mask=None):
    parts=[np.split(predict_numeric(m,X),2,axis=1) for m in policy['heads']]
    y=np.concatenate([a for a,b in parts]+[b for a,b in parts],axis=1)
    assert y.shape[1]==2*len(policy['names'])
    return choose_numeric(y,policy['tuning'],mask)
import base64,zlib
def unpack_table(encoded):
    return json.loads(zlib.decompress(base64.b64decode(encoded)))
EXTENSIONS=unpack_table((
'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'
'RGjiQEtfrpWH//3//v8DW2Dq'
))
EXPECTED_WAVEFORMS=unpack_table((
'eNqsnVuW7ThuROdS3/4gRYoPT8XLH3xIk/DkvTeVPYI67uXuqnszz5FIIBABAuD//RNSuvJeNeZZZ+1PCGvNPOfedY9+9X/++3/+2b0u/nO3ddf9rHLH'
'9LadrnqF+oz1XGnPNJ88Y1ytv+/9vH2+797h2ul56j//9U9uV75KuK84Q9u5pDvnJ9VSn3q1fre4Wws1l/as/Vz3U9YM+S5vi+9abxv//O9//ZPumEcP'
'644hzbLvzkOVHp/rTW3Fa/io4U7X+8a168i79dL7k+u685VDnv16VrtTuS5+peQSd0i5lZ14sNR7TX3yqO8zV3jrs+tKMae3BL4/r7sNXvgt9U07B/45'
'1b5W6m8p+Y4rpLLjfK68fNSyR+bR7jXr2Hnnm5VNa7Ecq14rRh/1zn2N8vb9Xqznm1vbDx/S4kgs3dv5uXSxzKutsa6e60idb1+u1LODq9rPu+x+vfl5'
'wv3EO9Y++96839VHru1a5VrszFVbfcq1Yypx3oM3nrM9Pmrt714lXOO+R73yiCHzf5NtTbGP9/VRc3r2ut7xpHu6syzaYM/fu7fYc2pX4ZFSizPzXPxO'
'4UFX6HWyt+W6Lx71njxrbb0217HGUEsPlWV5ynx2qpuHuta8An/AOrIdrGBwRS52aBwDeEOO4155NjaSrYg7Xte8+aY3dkzyrOrN67lS49r3zYu1mDDu'
'Eut6WJkr1bx8gft90nuHNne99xo59jewShpAxBhqmHWNJ8c5sObBO4WWZsTS80pPLDvjG7xN6L2Vhy+93jr5VBYz+6hh9NhqCqX2Oz8hvXHzSGOP+fAn'
'V/FReYlSJuaNN+ydE+/1PgVbK/z0MyPPxCO9/Ph9PZEtTQFrbhGbaYOt5VH3M+YOfObqd5kjX9j74qF2YIMWtnC1e7Fiq2ccqvHk7F5r7Xnnu9szj1s9'
'603sPUaRw+yhs03xiflOz1VWzmdVy5Ou+OQ+0njuVjNYsMcV8QRsPLcXcMCAHp49vzXnfvfCTt4t4PWj3D9CgJ5mGGtPDCSG0nYLJT9t+Awrjn77qCkA'
'YfNNY5SU8ba+S+CzH6wBK4gRmHvvrCvxC60UzPB+Z413fjGE+xEBVnlc851SGnFj6PPpEwCcbwtXv/ZKOTYWCShspQa83i3GOepefI+PCiAt4KGFGWK5'
'eZye+8z9zZhZvepZVawBY3zqLixYvEJ+Rplh8tkPdjYTALDivFLCt9/74gNj5dex6LFmO7baMdtxTZ4yjxtzrHds+1ruEs8S5v222TFQLBaovtuNkY3w'
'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'
))
assert sha(Path(cfg['POLICY_FILE']))==cfg['POLICY_SHA']
policy_wrapper=readj(cfg['POLICY_FILE'])
frozen=policy_wrapper['payload']
assert policy_wrapper['sha256']==digest(frozen) and frozen['schema']==('D025B19-1' if BENCH=='B20' else 'D025B20-1')
router=frozen['router']
assert sha(Path(cfg['B20_FILE']))==cfg['B20_SHA']
b20wrap=readj(cfg['B20_FILE']); b20=b20wrap['payload']
assert b20wrap['sha256']==digest(b20) and b20['schema']=='D025B20-1'
assert b20['b19_file_sha256']==cfg['POLICY_SHA'] and b20['router']==router and b20['split']==frozen['split'] and b20['assets']==frozen['assets']
assert b20['fusion']['names']==FUSION and b20['alphas']==ALPHAS

assert router['names']==A_LIST+K_LIST
assert frozen['assets']==dict(bank=PH,clip=CL_HASH,room=RN_HASH,pq_sha256=sha(PQ_LOCAL))
parts={'fit':sorted(FIT),'calibration':sorted(CAL),'validation':sorted(GROUPS['val'])}
assert {**parts,'test_reserved':sorted(GROUPS['test'])}==frozen['split']
assert set(parts['validation']).isdisjoint(set(parts['fit'])|set(parts['calibration']))
if BENCH=='C1':
    fusion=frozen['fusion']
    assert fusion['names']==FUSION and fusion['features']==router['features']
rm=readj(RIR_MANIFEST)
rir_groups={p:[] for p in parts}
irkeys=set()
for irrow in rm['rirs']:
    irpath=(Path(RIR_MANIFEST).parent/irrow['path']).resolve()
    assert irpath.is_relative_to(Path(RIR_MANIFEST).parent.resolve()) and sha(irpath)==irrow['sha256'] and irrow['measured']
    assert irrow['signal_sha256'] not in irkeys and sf.info(irpath).samplerate>=44100
    irkeys.add(irrow['signal_sha256'])
    rir_groups[irrow['partition']].append(dict(irrow,path=str(irpath)))
assert len(irkeys)==(12 if BENCH=='B20' else 3)
if BENCH=='B20':
    planrows=[]
    for v in BANK_CASES:
        p=dict(v)
        p.update(partition='fit' if p['track'] in FIT else 'calibration' if p['track'] in CAL else 'validation',source='BANK')
        planrows.append(p)
    planrows.extend(EXTENSIONS)
    assert len(planrows)==1062
else:
    planrows=EXTENSIONS
    assert len(planrows)==74
assert len(planrows)==len(EXPECTED_WAVEFORMS)==len({r['cache_id'] for r in planrows})
for p in planrows:
    assert p['track'] in parts[p['partition']] and p['track'] not in GROUPS['test']
    assert p['cache_id'] in EXPECTED_WAVEFORMS
    if 'rir_sha256' in p:
        rr=[t for t in rir_groups[p['partition']] if t['legacy_id']==p['rir_sha256']]
        assert len(rr)==1 and p['rir_source'].endswith(rr[0]['source'])
        p['historical_rir_container_sha256']=p['rir_sha256']
        p['rir_sha256']=rr[0]['sha256']
        p['rir_signal_sha256']=rr[0]['signal_sha256']
coverage={k:sorted({r['kind'] for r in planrows if r['partition']==k}) for k in (parts if BENCH=='B20' else ['validation'])}
assert all(set(PAPER19)<=set(v) for v in coverage.values())
js('coverage_audit.json',dict(coverage=coverage,test_access=False,matched_to='K19' if BENCH=='B20' else 'C0',rir_identity='named measured AIR MATLAB record plus exact rendered waveform hash',rir_room_disjoint=False))
all_rows=[]
for _,group in __import__('itertools').groupby(sorted(planrows,key=lambda t:(t['partition'],t['kind'],t['cache_id'])),key=lambda t:(t['partition'],t['kind'])):
    for j,r in enumerate(group):
        r['worker']=j%2
        all_rows.append(r)
# Reproduce the former 2-worker perceptual cohort, then assign it separately from the remaining cases.
OLD_SCORE=set()
for old_worker in range(2):
    OLD_SCORE |= set(pd.DataFrame([r for r in all_rows if r['worker']==old_worker and r['partition']=='validation']).sort_values('cache_id').drop_duplicates(['kind','track']).groupby('kind').head(2).cache_id)
assert OLD_SCORE==set(['000968caef5ea57b97c8aa3c0a0c3fd4', '00339dac29de8c16235ac55c07ddce6c', '017680eb360371a5c05f507aa72fbc0e', '0196fe80bcaab920ec4412f44cd123db', '02ae392ef7cedaf7a72683d23d857b0d', '038eee864a45a8d6eefd1eea5c1dd7e8', '03fb62e43047b8e2e858542b42e55488', '04dc9c321495e4aa183e92550b897e07', '04e5fac9ac2ed654a0c708e654e71b19', '0534bce0696ddd0f3bbf8e5d5b9a7353', '05dce4618fb588129e1100af80c40d4b', '067f420753e7afab5e9139679ebf99c1', '0746ce6c833cd876802478b0c751104f', '080740e54ee5d7f9c5a5eb0b512cf091', '09219add1f140a16f46e52ffa0eb04e0', '09cca4387e575a458a895d661ce91c5b', '09cf5e2f641abd75b72562fd21a88826', '0a8e62163cb9d0ea16c1c39fe644fcea', '0b94f8c88ad288bb75e1c590a632106c', '0bf21322605f1286f8e8bffde3c3f19e', '0c5659edecbe6902d889b4c40cdf2af6', '0dff2ac7b5fcd1fe59ca10d5158734e7', '0e82fcde500187e0839126dcf5a11d05', '0efab1a26960188d7c07bea32a5fc4be', '11248eeefd550f0441fd94820d022aef', '11ffd05fb6d5a28b44d09e7c37fde588', '130b71a3039f260dab62484eecf83334', '1361515014d6930ac79dada8b9a06c37', '1386870544601ded6fae2b61435515b8', '15577474238fbac9803ddd2dc41cbda1', '176ef9dde5b0954f4e20ad126e0ad1b1', '17cc9585bf0a0b809c02971f17a4de58', '17df1014e6ee1e62eea02336089e3570', '17e7ef43153c96fc2e7b2efd7ba89b73', '1817d7ffebd687780efcaa6c2f8740a4', '1839d33eebfaec78549f77668abbb525', '1866eda14923d00a705094e20fe14588', '1966e1bc7b0cba1df54e92e0d429c04b', '196f58780be96d7f3f9d5294391d3ff5', '19c30df885ec56bc644ee0cc7bd7a55b', '19da64e85586c2463b2250cde9add742', '1a63cec5499318d013d5edda7f2ae440', '1a927dc07c3ca76d5db6fe674155a47b', '1bf8e4e759ff971df794078df3cd7b66', '1c34de7a95c5302d83ed07ab6481b946', '1c3c88339f47cda9501530ad08161b95', '1c5d1bf6fa6fa3c9cee1fa88d1af73e7', '1d0e6a3f36e20a6a3e1541be410ed33c', '1dafa583825692d94221bbbe645c92b9', '1dedd9aa992030eb4d869bc7327f836a', '1e00aad64a5ca79ec0a06645d3a825fa', '1ede5e33f645fb7be981a48bf9a506e2', '1f09bfe269cb9f16d851c1e858cd6a75', '1f8fdabee1e0447c25f539c563229cef', '1fde6e879e4c799da0bf1fe9ac61ae28', '201913f8f89b33e7657806d75a524ac3', '23678a704e4574244e48b6c08b77c91d', '24078224c66880d73eea2f24577b1b96', '2567bc8c851a15ce16b352410bacc674', '274585db443c1d6911a62a706806b25d', '28cf0bd7c8b9d6e9cd0c18837d8ccea7', '2916a98a50ae76fa0eb7176a827c222f', '2aa3cb3f730168c6e7a54164da2701ac', '2c82d21b29b986c2c8553c3bc17a0a97', '2c8807af3ebbb75f3afd057817ab8bfb', '2cb33550c27e41221d140d7a0cf24c6d', '2d7ef58f89b4572b87e151e97c651cb1', '2e49a8827e7bc023a43acae6aa060495', '2e78306aaecc4aa0a7b617a67a084dd1', '3140a732ac082e31f272c0402d8cfd95', '34493506feecac19a650d8ceaaa6825f', '3694a92cec2accae43a35532554740ae', '3bb392f3208c72aa236d805fdf31a72e', '3c9ca91125ba89f288e408960235124c', '3d3f532c6f22fd0681ecf9b0c7ab4c37', '40685e55472ce065e7718feb8d7e86d2', '4594c7ad579b4c1919ec4e6ada5ee852', '47233db1766a8fe5c35f82c09a8124ed', '4a52e9b82aec358d41d745887be1e90c', '4a71a797b8182e0d62bb3daf2c676905', '505f0cf1b461f2443b86b79d87d3d6bf', '58a6f7fc4dd89b0a2bfe4a824c1c9f2e', '6251c9d5c763ee11d2d7cc9bf940d6aa', '63f0b06c9bb7dae3b2b933b70811cda8', '73d6ed3f9a3a6ddd7c6e17b0e8d66693', '83d6fecc8c8ef24dff109acd78d49f39', '890a3096ebb781ca76694937d437f462', '9ccd6626f9b7c9136d5e07932bf25bb7']) and len(OLD_SCORE)==88
sequence=[0,2,4,6,8,1,3,5,7,9]
for j,r in enumerate([r for r in all_rows if r['cache_id'] in OLD_SCORE]+[r for r in all_rows if r['cache_id'] not in OLD_SCORE]):
    r['worker']=sequence[j%10]
assert digest(all_rows)=='a33ce98f90c18d38df962a97328c0f628bfc279f11872d13ca24cded7b4c7039','Pinned global plan mismatch; verify source datasets and AIR.'
ORIGINAL_ROWS=all_rows
all_rows=[{'audited': False, 'cache_id': '00339dac29de8c16235ac55c07ddce6c', 'case': 'song_030_airiness_0', 'cohort': 'eq_extension', 'input_sha256': '2df46a6ff091feb3d36c21171f4a2482889afe8df54b185b46687d7f74229de6', 'kind': 'airiness', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore high frequency air and openness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '12e2e97e4df712f9f6c4febb979051e94b798daefe12d60480228a92b75a1a48', 'seed': 1509954844, 'severity': 3, 'source': 'BANK', 'source_case': 'song_030_airiness_0', 'split': 'val', 'track': 'song_030', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '0c5659edecbe6902d889b4c40cdf2af6', 'case': 'song_009_airiness_30', 'cohort': 'eq_extension', 'input_sha256': '5eb407a3c239af2ee85997c28d7577e18da7079e36f81eef55a17dbb181e137a', 'kind': 'airiness', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore high frequency air and openness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '43e36da0fa478f792682a45a448a6822bc813fc3075bd30ba8f2d6e8f0d2d2b5', 'seed': 2522632293, 'severity': 2, 'source': 'BANK', 'source_case': 'song_009_airiness_30', 'split': 'val', 'track': 'song_009', 'waveforms': [], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '1c34de7a95c5302d83ed07ab6481b946', 'case': 'song_001_airiness_0', 'cohort': 'eq_extension', 'input_sha256': '9177b9b6f2960237525d21cd604f1c79eebf4f99e1c70073055932a04f7d26d8', 'kind': 'airiness', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore high frequency air and openness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'e0be041db0f5e8766e9fe769a0c15cfcd3cb1650cb9a4226d33278c510cd655b', 'seed': 2187164169, 'severity': 3, 'source': 'BANK', 'source_case': 'song_001_airiness_0', 'split': 'val', 'track': 'song_001', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '1c5d1bf6fa6fa3c9cee1fa88d1af73e7', 'case': 'song_025_airiness_30', 'cohort': 'eq_extension', 'input_sha256': '00ad163c389a104c81b9575a5ed7bae5182365e0ffcdcc161a42b70a32f13ac2', 'kind': 'airiness', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore high frequency air and openness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7ddfe87abf7e6d25e0fc87155072849a7903860adcd5f51a3beca9b10d6f1db2', 'seed': 2735672275, 'severity': 3, 'source': 'BANK', 'source_case': 'song_025_airiness_30', 'split': 'val', 'track': 'song_025', 'waveforms': [], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '1361515014d6930ac79dada8b9a06c37', 'case': 'song_055_big_room_30', 'cohort': 'room_extension', 'input_sha256': '9013528c3327385dafd0d8bf2528ab9a37b09dcc2905bc7fe4fffedc348afd74', 'kind': 'big_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '773c46112a287171fdecca67c73073e2173a8d14ed15d3059cc1f4a5a3a7d6c8', 'seed': 2227935300, 'severity': 3, 'source': 'BANK', 'source_case': 'song_055_big_room_30', 'split': 'val', 'track': 'song_055', 'waveforms': [], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '1a927dc07c3ca76d5db6fe674155a47b', 'case': 'song_061_big_room_0', 'cohort': 'room_extension', 'input_sha256': 'da855cc67681aa51ea799da7a71445b48fa7200b1dea8fa4a2aabbf7bd9b7f75', 'kind': 'big_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0452766d57e0ab582395ad26a08b9a2331c6573ac93c6938dd241db598e8a037', 'seed': 367634695, 'severity': 2, 'source': 'BANK', 'source_case': 'song_061_big_room_0', 'split': 'val', 'track': 'song_061', 'waveforms': [], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '1dafa583825692d94221bbbe645c92b9', 'case': 'song_040_big_room_0', 'cohort': 'room_extension', 'input_sha256': 'd44a1936feb7fe38455f570b8fa61b3309edbcf7ed6e27e78f367a32ce7f68fc', 'kind': 'big_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '91df76ee11f7740738ed17569ca2f90b5ae8b23c3fafdbecd3520b3b07905b7a', 'seed': 1298700865, 'severity': 3, 'source': 'BANK', 'source_case': 'song_040_big_room_0', 'split': 'val', 'track': 'song_040', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '23678a704e4574244e48b6c08b77c91d', 'case': 'song_025_big_room_60', 'cohort': 'room_extension', 'input_sha256': '44a92a00e135bbf786d5ceaee3e3efc1e5588a009a85dd61de2be50db0570a2d', 'kind': 'big_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0927c0febee901312d4da50b2d04a30468905e2a66118f3597b24af9476a8cbd', 'seed': 646622984, 'severity': 3, 'source': 'BANK', 'source_case': 'song_025_big_room_60', 'split': 'val', 'track': 'song_025', 'waveforms': [], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '09cf5e2f641abd75b72562fd21a88826', 'case': 'song_064_boominess_30', 'cohort': 'eq_extension', 'input_sha256': 'f38625c80b7ad4bd85b72411109aae82c9aba12126292b94020cab6290002081', 'kind': 'boominess', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low bass fullness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'c510d42bdfea2d529ba417dfc24b103bc382eaecbc4df246f8631aee77aaf500', 'seed': 2872083823, 'severity': 2, 'source': 'BANK', 'source_case': 'song_064_boominess_30', 'split': 'val', 'track': 'song_064', 'waveforms': [], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '2e78306aaecc4aa0a7b617a67a084dd1', 'case': 'song_015_boominess_0', 'cohort': 'eq_extension', 'input_sha256': 'b85aebf90663250bb899ddcab70aa2c7282b364e085ac20c8ce1e7f592b86b1c', 'kind': 'boominess', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low bass fullness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '85cca38dc2d569da614553fc03b08e618f82c95cf030c2f241bd467cdf00bdc9', 'seed': 1547670460, 'severity': 3, 'source': 'BANK', 'source_case': 'song_015_boominess_0', 'split': 'val', 'track': 'song_015', 'waveforms': [], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '3bb392f3208c72aa236d805fdf31a72e', 'case': 'song_055_boominess_0', 'cohort': 'eq_extension', 'input_sha256': 'a4f6d841b753f28c57099b5b7a5e097a509c78293ed5c7707c9998ed022fd3e9', 'kind': 'boominess', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low bass fullness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8649f725951d2d7e769931b875d389113f2b238c3e49551928f99c490706a2bc', 'seed': 1934781306, 'severity': 3, 'source': 'BANK', 'source_case': 'song_055_boominess_0', 'split': 'val', 'track': 'song_055', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '63f0b06c9bb7dae3b2b933b70811cda8', 'case': 'song_025_boominess_30', 'cohort': 'eq_extension', 'input_sha256': 'a7727671e14fc5aa78e25fdb95aaa57499818c793c26d18fb6f5f414f7c25c60', 'kind': 'boominess', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low bass fullness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7ddfe87abf7e6d25e0fc87155072849a7903860adcd5f51a3beca9b10d6f1db2', 'seed': 862688442, 'severity': 3, 'source': 'BANK', 'source_case': 'song_025_boominess_30', 'split': 'val', 'track': 'song_025', 'waveforms': [], 'window': 30, 'worker': 1}, {'audited': True, 'cache_id': '017680eb360371a5c05f507aa72fbc0e', 'case': 'song_055_brightness_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'c5c181a19b7feac8425db4499b2762c0e6817b671ac056de1062f997dfe04f3b', 'kind': 'brightness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural tonal balance and remove excessive brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '773c46112a287171fdecca67c73073e2173a8d14ed15d3059cc1f4a5a3a7d6c8', 'seed': 3378921030, 'severity': 2, 'source': 'BANK', 'source_case': 'song_055_brightness_2', 'split': 'val', 'track': 'song_055', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '1f09bfe269cb9f16d851c1e858cd6a75', 'case': 'song_001_brightness_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'ec25f90bc735215d68f1d7694af7419fe6eae52b3ec8580d77e7fa65b28eb761', 'kind': 'brightness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural tonal balance and remove excessive brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0e2fcb2aac79093e2d98a0b9dd8f65b30651e82e653b45c542077a2f86906bc0', 'seed': 3191907885, 'severity': 3, 'source': 'BANK', 'source_case': 'song_001_brightness_3_w60', 'split': 'val', 'track': 'song_001', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': True, 'cache_id': '2916a98a50ae76fa0eb7176a827c222f', 'case': 'song_024_brightness_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '1e4ba0614cdef8313f2bd5c161791dc5adca490dd4894538340309e57773c327', 'kind': 'brightness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural tonal balance and remove excessive brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '1594100daebde6c8f59adebdcba0c13b97ffb3e23c77f104bee02eef18c78745', 'seed': 399108662, 'severity': 3, 'source': 'BANK', 'source_case': 'song_024_brightness_3', 'split': 'val', 'track': 'song_024', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '34493506feecac19a650d8ceaaa6825f', 'case': 'song_024_brightness_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '9b8246412301421005d1e80d71a534ff1d9484e8e7bb6610df7e9a1a7b96888c', 'kind': 'brightness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural tonal balance and remove excessive brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '5e4410ebb7c579c7b0cc2b0130a1505bcccc1ead2245f143d1bdcd3fdc2d229a', 'seed': 399108662, 'severity': 3, 'source': 'BANK', 'source_case': 'song_024_brightness_3_w60', 'split': 'val', 'track': 'song_024', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': True, 'cache_id': '24078224c66880d73eea2f24577b1b96', 'case': 'song_009_clarity_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'ad7ded1f00334414b2e40607d362892cb749f0d127cab637b01a4a9ba4105502', 'kind': 'clarity', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore clarity and missing high-frequency detail.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '43e36da0fa478f792682a45a448a6822bc813fc3075bd30ba8f2d6e8f0d2d2b5', 'seed': 1126982139, 'severity': 2, 'source': 'BANK', 'source_case': 'song_009_clarity_2', 'split': 'val', 'track': 'song_009', 'waveforms': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'window': 30, 'worker': 0}, {'audited': True, 'cache_id': '28cf0bd7c8b9d6e9cd0c18837d8ccea7', 'case': 'song_061_clarity_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'a5ff8d5286b7dc00cebe49e2463dc42069405d9c88e781782516eb6d29922d51', 'kind': 'clarity', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore clarity and missing high-frequency detail.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'ea010d528dd06e72d34b8ed901ac7a07591157af974cff4b802b5456506ebd51', 'seed': 3523770415, 'severity': 3, 'source': 'BANK', 'source_case': 'song_061_clarity_3', 'split': 'val', 'track': 'song_061', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '3c9ca91125ba89f288e408960235124c', 'case': 'song_030_clarity_2_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'c118b14ddfac810d79efc7cc88d22ea6d27dfe6b9cfbb4023ff1e00a97559ad8', 'kind': 'clarity', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore clarity and missing high-frequency detail.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '12e2e97e4df712f9f6c4febb979051e94b798daefe12d60480228a92b75a1a48', 'seed': 3500558800, 'severity': 2, 'source': 'BANK', 'source_case': 'song_030_clarity_2_w0', 'split': 'val', 'track': 'song_030', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '40685e55472ce065e7718feb8d7e86d2', 'case': 'song_030_clarity_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'a8887b9994672fcbda73e0e03e40120ef4427df78d509308a62a5bf6996982c4', 'kind': 'clarity', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore clarity and missing high-frequency detail.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'd5fca2f1577e3d0122682d2d287b21ecbad83d2026439e64643a06801ae8e9a3', 'seed': 1572483767, 'severity': 3, 'source': 'BANK', 'source_case': 'song_030_clarity_3_w60', 'split': 'val', 'track': 'song_030', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '15577474238fbac9803ddd2dc41cbda1', 'case': 'song_055_clipping_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '6a5ae4dfb4775f06a7038424a74928dddfa4149ed136774c76a2f864f7a0aa5e', 'kind': 'clipping', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Repair clipping distortion.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7fa9bb85fe44ac82a0db07c853bd2d8edd222fc9b6aacecc627cfe22338df8e2', 'seed': 1405397199, 'severity': 3, 'source': 'BANK', 'source_case': 'song_055_clipping_3_w60', 'split': 'val', 'track': 'song_055', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 0}, {'audited': False, 'cache_id': '19c30df885ec56bc644ee0cc7bd7a55b', 'case': 'song_055_clipping_2_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '19164036179498e81ce21572f77386d15a660a8128966ddc2c57284f80c09084', 'kind': 'clipping', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Repair clipping distortion.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7fa9bb85fe44ac82a0db07c853bd2d8edd222fc9b6aacecc627cfe22338df8e2', 'seed': 4239529844, 'severity': 2, 'source': 'BANK', 'source_case': 'song_055_clipping_2_w60', 'split': 'val', 'track': 'song_055', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '1dedd9aa992030eb4d869bc7327f836a', 'case': 'song_006_clipping_3_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '13c0e3e0462029daf74e5cfc04f1f24e2d36a76f3d838579141fa7fe6c715da8', 'kind': 'clipping', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Repair clipping distortion.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '716afcb2e9c9c66cd64db9f9c414135d0b8fafdddfb27a57e868faf45011bc2a', 'seed': 3050309634, 'severity': 3, 'source': 'BANK', 'source_case': 'song_006_clipping_3_w0', 'split': 'val', 'track': 'song_006', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': True, 'cache_id': '2c8807af3ebbb75f3afd057817ab8bfb', 'case': 'song_006_clipping_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'f000eaaace408f2e8fb821a21432332f9eccf224d1714e52715aaad83f29b69e', 'kind': 'clipping', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Repair clipping distortion.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '04eee5c4df80a990ff3b9e6b9bced87f40c473c2f403a2cb9f657be8765eef8d', 'seed': 3050309634, 'severity': 3, 'source': 'BANK', 'source_case': 'song_006_clipping_3', 'split': 'val', 'track': 'song_006', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '1bf8e4e759ff971df794078df3cd7b66', 'case': 'song_030_compression_2_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'edad7ead352929b46774f94d6e51aef3d5d4cf4fc9a6e6a6dd5872b0ec44a5a3', 'kind': 'compression', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural dynamics and reduce excessive compression.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '12e2e97e4df712f9f6c4febb979051e94b798daefe12d60480228a92b75a1a48', 'seed': 4099561286, 'severity': 2, 'source': 'BANK', 'source_case': 'song_030_compression_2_w0', 'split': 'val', 'track': 'song_030', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': True, 'cache_id': '201913f8f89b33e7657806d75a524ac3', 'case': 'song_054_compression_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'd77589c61f390ab7021acb6870a0089cf98a3119922aa34d2e6b90061db9ff1b', 'kind': 'compression', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural dynamics and reduce excessive compression.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'df07e79b6519485ebb2ebdb9fe57b5e530daf0f0997b8b2824b30a2baead8abc', 'seed': 2077118278, 'severity': 3, 'source': 'BANK', 'source_case': 'song_054_compression_3', 'split': 'val', 'track': 'song_054', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': True, 'cache_id': '3694a92cec2accae43a35532554740ae', 'case': 'song_001_compression_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'db52da792e8e79e6aa3939aceb6e6f2e4f2eed134b27660c4390db67e2d0cfba', 'kind': 'compression', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural dynamics and reduce excessive compression.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7967cdde18e67b2712dc6b3c9506e167336d24e518a32cd1009403d670e8ee50', 'seed': 1675370042, 'severity': 3, 'source': 'BANK', 'source_case': 'song_001_compression_3', 'split': 'val', 'track': 'song_001', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '3d3f532c6f22fd0681ecf9b0c7ab4c37', 'case': 'song_001_compression_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '9bfc121c161c8dab57f700c73bb072737371080f29d6252bea210451274806b7', 'kind': 'compression', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural dynamics and reduce excessive compression.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0e2fcb2aac79093e2d98a0b9dd8f65b30651e82e653b45c542077a2f86906bc0', 'seed': 1675370042, 'severity': 3, 'source': 'BANK', 'source_case': 'song_001_compression_3_w60', 'split': 'val', 'track': 'song_001', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '11248eeefd550f0441fd94820d022aef', 'case': 'song_015_darkness_3_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'f679ee8b615c6d3237fff75559d52f86155b9dd55e2330d7f3099fffb26b14ad', 'kind': 'darkness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore treble detail and natural brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '85cca38dc2d569da614553fc03b08e618f82c95cf030c2f241bd467cdf00bdc9', 'seed': 3964377715, 'severity': 3, 'source': 'BANK', 'source_case': 'song_015_darkness_3_w0', 'split': 'val', 'track': 'song_015', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '1a63cec5499318d013d5edda7f2ae440', 'case': 'song_064_darkness_3_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '02000edb6a09c2bd9b70efbb98f6342f7c14d5e729cdd870d1fc22f56eb57fbc', 'kind': 'darkness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore treble detail and natural brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '2ea06807324eeb321de99962a09d9d2c7ffbc646c4a6d8a9a973c58eb4b516bb', 'seed': 2004546336, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_darkness_3_w0', 'split': 'val', 'track': 'song_064', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 1}, {'audited': True, 'cache_id': '1e00aad64a5ca79ec0a06645d3a825fa', 'case': 'song_040_darkness_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '72da3cd4624f4da367988ea1d9d7113efef300cf8d6a0d336f2cea68a476fe1a', 'kind': 'darkness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore treble detail and natural brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8dd5e056e758c4b1290833e698292655f4414b9ab5b6f1d8a28adfd78c741f38', 'seed': 6291228, 'severity': 2, 'source': 'BANK', 'source_case': 'song_040_darkness_2', 'split': 'val', 'track': 'song_040', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 0}, {'audited': True, 'cache_id': '83d6fecc8c8ef24dff109acd78d49f39', 'case': 'song_015_darkness_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '1c442b173066b821a08ab8ccbfa18e06fc7d3529551ff94e7842452dd48d7100', 'kind': 'darkness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore treble detail and natural brightness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'bae2f133a652075f1a5952dc950c31677580718d9cb3a3b05fe883d336034bf5', 'seed': 1354024152, 'severity': 2, 'source': 'BANK', 'source_case': 'song_015_darkness_2', 'split': 'val', 'track': 'song_015', 'waveforms': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '1866eda14923d00a705094e20fe14588', 'case': 'song_064_destereo_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'fb9e3339b58245e919ca3e3290266a27cbf21000d7bca5f1a40504bef2e37acf', 'kind': 'destereo', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural stereo image.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0469f6bad9f2715a01ab6696e4213d39d513865c0e1168066bc71b4b73a616bb', 'seed': 1585496036, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_destereo_3_w60', 'split': 'val', 'track': 'song_064', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 0}, {'audited': True, 'cache_id': '1c3c88339f47cda9501530ad08161b95', 'case': 'song_040_destereo_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'e855fa55c9acb250c85fd3647422f9e4e1723652cb187684827fa528cd299e1e', 'kind': 'destereo', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural stereo image.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8dd5e056e758c4b1290833e698292655f4414b9ab5b6f1d8a28adfd78c741f38', 'seed': 1082104737, 'severity': 2, 'source': 'BANK', 'source_case': 'song_040_destereo_2', 'split': 'val', 'track': 'song_040', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '2567bc8c851a15ce16b352410bacc674', 'case': 'song_015_destereo_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '79394fa78950ecbcf1b72aa36b99e1197a677720b534da44ee5bfe4575b7a24b', 'kind': 'destereo', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural stereo image.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '6a63c94fb62c2e79117376d9eb92710e9cbed60e408da2a6c095c776dd56e040', 'seed': 525653495, 'severity': 3, 'source': 'BANK', 'source_case': 'song_015_destereo_3_w60', 'split': 'val', 'track': 'song_015', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 0}, {'audited': True, 'cache_id': '890a3096ebb781ca76694937d437f462', 'case': 'song_064_destereo_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '801d1fea48b8ed48feb45fcfac19f8fb87ca1725fab52ad0c6feb5eb4ab00269', 'kind': 'destereo', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural stereo image.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'c510d42bdfea2d529ba417dfc24b103bc382eaecbc4df246f8631aee77aaf500', 'seed': 1585496036, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_destereo_3', 'split': 'val', 'track': 'song_064', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '0b94f8c88ad288bb75e1c590a632106c', 'case': 'song_015_microphone_0', 'cohort': 'eq_extension', 'input_sha256': '01ea9b604a41fe85beff80b1fe3a601612b42c2b7a344f373908a70f5b8d8c4f', 'kind': 'microphone', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Remove microphone coloration.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '85cca38dc2d569da614553fc03b08e618f82c95cf030c2f241bd467cdf00bdc9', 'seed': 2069774401, 'severity': 2, 'source': 'BANK', 'source_case': 'song_015_microphone_0', 'split': 'val', 'track': 'song_015', 'waveforms': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '196f58780be96d7f3f9d5294391d3ff5', 'case': 'song_054_microphone_0', 'cohort': 'eq_extension', 'input_sha256': 'd6660416984b9cbd230949b85d0a2887e1b970541c8887abc847009769a3bf24', 'kind': 'microphone', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Remove microphone coloration.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'd34827508c2b6e6928efa4969b84fbe3a01b102e8455a55e40dde9baeea3f5da', 'seed': 900498963, 'severity': 3, 'source': 'BANK', 'source_case': 'song_054_microphone_0', 'split': 'val', 'track': 'song_054', 'waveforms': [], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '19da64e85586c2463b2250cde9add742', 'case': 'song_030_microphone_0', 'cohort': 'eq_extension', 'input_sha256': '085133b1573582f6173172268d4e24a6ddf9d86283261a5e06807e27381b5d70', 'kind': 'microphone', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Remove microphone coloration.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '12e2e97e4df712f9f6c4febb979051e94b798daefe12d60480228a92b75a1a48', 'seed': 3294862883, 'severity': 2, 'source': 'BANK', 'source_case': 'song_030_microphone_0', 'split': 'val', 'track': 'song_030', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '1fde6e879e4c799da0bf1fe9ac61ae28', 'case': 'song_030_microphone_30', 'cohort': 'eq_extension', 'input_sha256': '8f059a34034206fe077a8b005843d5beb8aca3bec5707340b6a773f68bf5e675', 'kind': 'microphone', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Remove microphone coloration.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'b0a5693d539fea74705b0c612a4154a1a8746cae0f2b9f52861eb5951840c1dd', 'seed': 2514775158, 'severity': 2, 'source': 'BANK', 'source_case': 'song_030_microphone_30', 'split': 'val', 'track': 'song_030', 'waveforms': [], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '03fb62e43047b8e2e858542b42e55488', 'case': 'song_064_mixed_room_0', 'cohort': 'room_extension', 'input_sha256': 'd5a6892af07aefb4cf826537f6871631691f82404dea3cf9194272c3df909acc', 'kind': 'mixed_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '2ea06807324eeb321de99962a09d9d2c7ffbc646c4a6d8a9a973c58eb4b516bb', 'seed': 4284116530, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_mixed_room_0', 'split': 'val', 'track': 'song_064', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '0e82fcde500187e0839126dcf5a11d05', 'case': 'song_015_mixed_room_0', 'cohort': 'room_extension', 'input_sha256': '7fd8636d0f78f9c1e52cd5442be0ec90600b51bb4ad0c00c1dd64c9fa38ed8c9', 'kind': 'mixed_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '85cca38dc2d569da614553fc03b08e618f82c95cf030c2f241bd467cdf00bdc9', 'seed': 1268792915, 'severity': 3, 'source': 'BANK', 'source_case': 'song_015_mixed_room_0', 'split': 'val', 'track': 'song_015', 'waveforms': [], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '1386870544601ded6fae2b61435515b8', 'case': 'song_025_mixed_room_0', 'cohort': 'room_extension', 'input_sha256': 'a35793bce71bdbe5ee7677ce5bba2d05cfb99359bb6bb57ad14e40b79d4ca6ba', 'kind': 'mixed_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '9d38d81197969652b1de88186ccc0ce251f414e4ae29bda1784c745d05b7dd16', 'seed': 680342898, 'severity': 3, 'source': 'BANK', 'source_case': 'song_025_mixed_room_0', 'split': 'val', 'track': 'song_025', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '1ede5e33f645fb7be981a48bf9a506e2', 'case': 'song_025_mixed_room_60', 'cohort': 'room_extension', 'input_sha256': 'c23d9aa447fc4a8063fd795f33a50da693e74d3e1ee97cd4d4a481d59c9d49c5', 'kind': 'mixed_room', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce excessive room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0927c0febee901312d4da50b2d04a30468905e2a66118f3597b24af9476a8cbd', 'seed': 2533905035, 'severity': 3, 'source': 'BANK', 'source_case': 'song_025_mixed_room_60', 'split': 'val', 'track': 'song_025', 'waveforms': [], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '1966e1bc7b0cba1df54e92e0d429c04b', 'case': 'song_006_muddiness_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'b1e8a763e52459aedcb67311afc58993c9d1a5bea6e43ede7ffdd4d431355304', 'kind': 'muddiness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce low-mid muddiness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '489b1d3752f46660a9383daed5c6629ed01ed13ca8138137bd64e274d827a401', 'seed': 2175311911, 'severity': 3, 'source': 'BANK', 'source_case': 'song_006_muddiness_3_w60', 'split': 'val', 'track': 'song_006', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 0}, {'audited': True, 'cache_id': '4594c7ad579b4c1919ec4e6ada5ee852', 'case': 'song_024_muddiness_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '822b433c498d17a2eec27dab6e647d20c04be651ccf21e84a98cbe0568c6ce26', 'kind': 'muddiness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce low-mid muddiness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '1594100daebde6c8f59adebdcba0c13b97ffb3e23c77f104bee02eef18c78745', 'seed': 559866837, 'severity': 2, 'source': 'BANK', 'source_case': 'song_024_muddiness_2', 'split': 'val', 'track': 'song_024', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '4a52e9b82aec358d41d745887be1e90c', 'case': 'song_055_muddiness_3_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '8cfed98e4faf9172c8d5bcd248c9cfcba3574dbd21d65574c925ec4c0a28ad36', 'kind': 'muddiness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce low-mid muddiness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8649f725951d2d7e769931b875d389113f2b238c3e49551928f99c490706a2bc', 'seed': 3488704121, 'severity': 3, 'source': 'BANK', 'source_case': 'song_055_muddiness_3_w0', 'split': 'val', 'track': 'song_055', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '6251c9d5c763ee11d2d7cc9bf940d6aa', 'case': 'song_001_muddiness_2_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '6729daa0460d95b9e1ae0720f47e3a8ef05f24b635cb6fdf226e2cf96b50860e', 'kind': 'muddiness', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce low-mid muddiness.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0e2fcb2aac79093e2d98a0b9dd8f65b30651e82e653b45c542077a2f86906bc0', 'seed': 3382773041, 'severity': 2, 'source': 'BANK', 'source_case': 'song_001_muddiness_2_w60', 'split': 'val', 'track': 'song_001', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': True, 'cache_id': '067f420753e7afab5e9139679ebf99c1', 'case': 'song_009_punch_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '83150fd85184261e8674d9c798131985c70a17689232b67603c641c2f6b78e90', 'kind': 'punch', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore transient punch.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '43e36da0fa478f792682a45a448a6822bc813fc3075bd30ba8f2d6e8f0d2d2b5', 'seed': 64932161, 'severity': 2, 'source': 'BANK', 'source_case': 'song_009_punch_2', 'split': 'val', 'track': 'song_009', 'waveforms': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'window': 30, 'worker': 0}, {'audited': True, 'cache_id': '0746ce6c833cd876802478b0c751104f', 'case': 'song_024_punch_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'b173d93760759cace40c8de505649773ec1ad73dece7f972fc31b6d05bc2049d', 'kind': 'punch', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore transient punch.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '1594100daebde6c8f59adebdcba0c13b97ffb3e23c77f104bee02eef18c78745', 'seed': 1626014398, 'severity': 3, 'source': 'BANK', 'source_case': 'song_024_punch_3', 'split': 'val', 'track': 'song_024', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '17df1014e6ee1e62eea02336089e3570', 'case': 'song_024_punch_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '160048136a0957eff9176c096eaa0cd6db449c1eb066525f1944ddd345431796', 'kind': 'punch', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore transient punch.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '5e4410ebb7c579c7b0cc2b0130a1505bcccc1ead2245f143d1bdcd3fdc2d229a', 'seed': 1626014398, 'severity': 3, 'source': 'BANK', 'source_case': 'song_024_punch_3_w60', 'split': 'val', 'track': 'song_024', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 0}, {'audited': True, 'cache_id': '505f0cf1b461f2443b86b79d87d3d6bf', 'case': 'song_030_punch_2', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'f1e55ba8efad3a91fee2b09d580d0112461056fa4e19dfcc9d105d8fb3161983', 'kind': 'punch', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore transient punch.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'b0a5693d539fea74705b0c612a4154a1a8746cae0f2b9f52861eb5951840c1dd', 'seed': 1216179996, 'severity': 2, 'source': 'BANK', 'source_case': 'song_030_punch_2', 'split': 'val', 'track': 'song_030', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '2cb33550c27e41221d140d7a0cf24c6d', 'case': 'a19_validation_real_rir_song_025', 'historical_rir_container_sha256': '1f6dc521a571ef1e2bed824b26db4425e5530a155ffa81e9afd49641aaf29c05', 'kind': 'real_rir', 'partition': 'validation', 'rir_license': 'MIT (AIR project license)', 'rir_sha256': '2de49d0ceeed855e5f5045dd285ea762e60da20f16504de7736f1a04e703c4c3', 'rir_signal_sha256': '0e2a48a6624acd50931ec26316921a18f3a0610a1b89f9f1475e76608d64dd3e', 'rir_source': 'Aachen AIR v1.4; https://www.openslr.org/20/ ; AIR_1_4/air_binaural_meeting_1_0_1.mat', 'seed': 1456846741, 'severity': 3, 'source': 'NEW_MEASURED_RIR', 'track': 'song_025', 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '2d7ef58f89b4572b87e151e97c651cb1', 'case': 'a19_validation_real_rir_song_001', 'historical_rir_container_sha256': '1d1270bf547e96c537c1561301e2d7ec80522d003e75b48545b72011938b1b75', 'kind': 'real_rir', 'partition': 'validation', 'rir_license': 'MIT (AIR project license)', 'rir_sha256': 'ee6f993beace9afd111a19226446fae09669d26f0c2ea07164db2a029da5a980', 'rir_signal_sha256': '092e42d4f2f8b27d9691b0ef2a75072d0ea7a4e6db578102a2251e875d0afef0', 'rir_source': 'Aachen AIR v1.4; https://www.openslr.org/20/ ; AIR_1_4/air_binaural_stairway_0_1_2_45.mat', 'seed': 1679693613, 'severity': 2, 'source': 'NEW_MEASURED_RIR', 'track': 'song_001', 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '47233db1766a8fe5c35f82c09a8124ed', 'case': 'a19_validation_real_rir_song_009', 'historical_rir_container_sha256': '205ea02722021356c9b3b4fcecfb7aaf8b5ff1acccea3348f62acbf0e440ed4a', 'kind': 'real_rir', 'partition': 'validation', 'rir_license': 'MIT (AIR project license)', 'rir_sha256': 'c235b7a86cb1c21b6ce0c15717f54c6781a72a07dc7489d20c6aff8cc097f941', 'rir_signal_sha256': '3ad6fc12981264d1aabc4ce1736df8b4760337a241ad88ddb056c34eb569b469', 'rir_source': 'Aachen AIR v1.4; https://www.openslr.org/20/ ; AIR_1_4/air_binaural_aula_carolina_1_1_7_90_3.mat', 'seed': 2251488287, 'severity': 2, 'source': 'NEW_MEASURED_RIR', 'track': 'song_009', 'window': 60, 'worker': 0}, {'audited': False, 'cache_id': '4a71a797b8182e0d62bb3daf2c676905', 'case': 'a19_validation_real_rir_song_064', 'historical_rir_container_sha256': '1f6dc521a571ef1e2bed824b26db4425e5530a155ffa81e9afd49641aaf29c05', 'kind': 'real_rir', 'partition': 'validation', 'rir_license': 'MIT (AIR project license)', 'rir_sha256': '2de49d0ceeed855e5f5045dd285ea762e60da20f16504de7736f1a04e703c4c3', 'rir_signal_sha256': '0e2a48a6624acd50931ec26316921a18f3a0610a1b89f9f1475e76608d64dd3e', 'rir_source': 'Aachen AIR v1.4; https://www.openslr.org/20/ ; AIR_1_4/air_binaural_meeting_1_0_1.mat', 'seed': 2996600200, 'severity': 3, 'source': 'NEW_MEASURED_RIR', 'track': 'song_064', 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '02ae392ef7cedaf7a72683d23d857b0d', 'case': 'song_009_small_room_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': 'f7a47d9eb9147cfcf13c4fa25db0c3ae873ed5aa382d9ab0a4a9208e422f2522', 'kind': 'small_room', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce small room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8adffaa1ffad5d6c0b635b195857296734aede04f9736dfe863fe8efd51ed670', 'seed': 3401555420, 'severity': 3, 'source': 'BANK', 'source_case': 'song_009_small_room_3_w60', 'split': 'val', 'track': 'song_009', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 0}, {'audited': False, 'cache_id': '04dc9c321495e4aa183e92550b897e07', 'case': 'song_024_small_room_30', 'cohort': 'room_extension', 'input_sha256': 'f52e1ae1944e9c9ecf92571b14770f2b825cca9b3f000fa748fc2b4ba9d96d6e', 'kind': 'small_room', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce small room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '1594100daebde6c8f59adebdcba0c13b97ffb3e23c77f104bee02eef18c78745', 'seed': 749772010, 'severity': 2, 'source': 'BANK', 'source_case': 'song_024_small_room_30', 'split': 'val', 'track': 'song_024', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '0534bce0696ddd0f3bbf8e5d5b9a7353', 'case': 'song_054_small_room_0', 'cohort': 'room_extension', 'input_sha256': 'ff3fe1a3ece6fb2c9a6ed4097077183686db6d9887feb4348c785143e4f87c3a', 'kind': 'small_room', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce small room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'd34827508c2b6e6928efa4969b84fbe3a01b102e8455a55e40dde9baeea3f5da', 'seed': 3078963339, 'severity': 2, 'source': 'BANK', 'source_case': 'song_054_small_room_0', 'split': 'val', 'track': 'song_054', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '0a8e62163cb9d0ea16c1c39fe644fcea', 'case': 'song_061_small_room_3_w60', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '4870b6fce9ab0ddb7c3ed16b9eaaa52ef3c5a7f59f9737a867621def4ec01294', 'kind': 'small_room', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Reduce small room reverberation.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '4ac1ab33fc7ab26cb33a074358083313a524c112c38ece6402e2db4763a3a03a', 'seed': 90567075, 'severity': 3, 'source': 'BANK', 'source_case': 'song_061_small_room_3_w60', 'split': 'val', 'track': 'song_061', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '080740e54ee5d7f9c5a5eb0b512cf091', 'case': 'song_009_vocals_0', 'cohort': 'eq_extension', 'input_sha256': 'b82fb9ae6139f30f33aa3c349dc2107e6880e45634cc77098ce12d499c64e9ee', 'kind': 'vocals', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore the vocal frequency range.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '74023acef8993be93fd4cb160e516bcb71291a0d46341adafd4d18b0e539a2cb', 'seed': 3212364406, 'severity': 3, 'source': 'BANK', 'source_case': 'song_009_vocals_0', 'split': 'val', 'track': 'song_009', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '09cca4387e575a458a895d661ce91c5b', 'case': 'song_025_vocals_0', 'cohort': 'eq_extension', 'input_sha256': '673227fd2ae708cd81b350fd8f56d57741fd6475ef20c944d142781564267bb3', 'kind': 'vocals', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore the vocal frequency range.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '9d38d81197969652b1de88186ccc0ce251f414e4ae29bda1784c745d05b7dd16', 'seed': 2039813422, 'severity': 2, 'source': 'BANK', 'source_case': 'song_025_vocals_0', 'split': 'val', 'track': 'song_025', 'waveforms': [], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '130b71a3039f260dab62484eecf83334', 'case': 'song_055_vocals_30', 'cohort': 'eq_extension', 'input_sha256': '14d74ff191392a4c91cd77791f24358a588fbe6287398a715297daa66c5754e0', 'kind': 'vocals', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore the vocal frequency range.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '773c46112a287171fdecca67c73073e2173a8d14ed15d3059cc1f4a5a3a7d6c8', 'seed': 2064505805, 'severity': 2, 'source': 'BANK', 'source_case': 'song_055_vocals_30', 'split': 'val', 'track': 'song_055', 'waveforms': [], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '2e49a8827e7bc023a43acae6aa060495', 'case': 'song_040_vocals_30', 'cohort': 'eq_extension', 'input_sha256': '7a8743cf6922e56a8f0dbf6dcc58f7b73c5df6d76ce249b1fd3a7e1d809b4ff4', 'kind': 'vocals', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore the vocal frequency range.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8dd5e056e758c4b1290833e698292655f4414b9ab5b6f1d8a28adfd78c741f38', 'seed': 4117958275, 'severity': 3, 'source': 'BANK', 'source_case': 'song_040_vocals_30', 'split': 'val', 'track': 'song_040', 'waveforms': [], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '11ffd05fb6d5a28b44d09e7c37fde588', 'case': 'song_006_volume_2_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '9f39fa449ffb8685ffae5dd282c8c0723660a569231eb385eebe20f9ea1e8d2d', 'kind': 'volume', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural volume.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '716afcb2e9c9c66cd64db9f9c414135d0b8fafdddfb27a57e868faf45011bc2a', 'seed': 1092133977, 'severity': 2, 'source': 'BANK', 'source_case': 'song_006_volume_2_w0', 'split': 'val', 'track': 'song_006', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 0}, {'audited': True, 'cache_id': '1f8fdabee1e0447c25f539c563229cef', 'case': 'song_006_volume_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '65ad59aed0293df469b340ac9d57b68407684c231e46d3a8d058a127a9c03453', 'kind': 'volume', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural volume.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '04eee5c4df80a990ff3b9e6b9bced87f40c473c2f403a2cb9f657be8765eef8d', 'seed': 2496458230, 'severity': 3, 'source': 'BANK', 'source_case': 'song_006_volume_3', 'split': 'val', 'track': 'song_006', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 1}, {'audited': True, 'cache_id': '274585db443c1d6911a62a706806b25d', 'case': 'song_055_volume_3', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '75a4072cd79b838542eda8322bb8508d8840a632aeda4db8dd017ac9f54c2313', 'kind': 'volume', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'STEP_01', 'STEP_02', 'STEP_03', 'STEP_04', 'STEP_05', 'STEP_06', 'STEP_07', 'STEP_08', 'STEP_09', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural volume.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '773c46112a287171fdecca67c73073e2173a8d14ed15d3059cc1f4a5a3a7d6c8', 'seed': 1326691598, 'severity': 3, 'source': 'BANK', 'source_case': 'song_055_volume_3', 'split': 'val', 'track': 'song_055', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '9ccd6626f9b7c9136d5e07932bf25bb7', 'case': 'song_055_volume_3_w0', 'cohort': 'original_val', 'context_seconds': 30, 'context_start': 30, 'eval_seconds': 10, 'eval_start': 10, 'input_sha256': '6c871e9b4c58916e1d0c8ff42871d370ef85e0c4a94b197b6f0ae736a5d655af', 'kind': 'volume', 'methods': ['COPY', 'DSP_PRACTICAL_KNOWN', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore natural volume.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '8649f725951d2d7e769931b875d389113f2b238c3e49551928f99c490706a2bc', 'seed': 1326691598, 'severity': 3, 'source': 'BANK', 'source_case': 'song_055_volume_3_w0', 'split': 'val', 'track': 'song_055', 'waveforms': ['DSP_PRACTICAL_KNOWN', 'HYBRID_LOCKED_KNOWN', 'NEURAL_KNOWN', 'ORACLE_CORE_KNOWN'], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '04e5fac9ac2ed654a0c708e654e71b19', 'case': 'song_064_warmth_30', 'cohort': 'eq_extension', 'input_sha256': 'c46c68e935b0985e998b3ab46c04878edb25500cebd3f170df1acee5f7920716', 'kind': 'warmth', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low frequency warmth.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': 'c510d42bdfea2d529ba417dfc24b103bc382eaecbc4df246f8631aee77aaf500', 'seed': 3654669707, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_warmth_30', 'split': 'val', 'track': 'song_064', 'waveforms': [], 'window': 30, 'worker': 0}, {'audited': False, 'cache_id': '05dce4618fb588129e1100af80c40d4b', 'case': 'song_064_warmth_0', 'cohort': 'eq_extension', 'input_sha256': '51d746386544144d8b0dd2162f855d4f8eee9a50ef824d7ddd0b985d9754d652', 'kind': 'warmth', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low frequency warmth.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '2ea06807324eeb321de99962a09d9d2c7ffbc646c4a6d8a9a973c58eb4b516bb', 'seed': 250446869, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_warmth_0', 'split': 'val', 'track': 'song_064', 'waveforms': [], 'window': 0, 'worker': 1}, {'audited': False, 'cache_id': '09219add1f140a16f46e52ffa0eb04e0', 'case': 'song_024_warmth_60', 'cohort': 'eq_extension', 'input_sha256': 'f489019b0e5f1bf9568d37da7eb8649b8cbdac4c1bc8d526a219aa15be7edfe4', 'kind': 'warmth', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low frequency warmth.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '5e4410ebb7c579c7b0cc2b0130a1505bcccc1ead2245f143d1bdcd3fdc2d229a', 'seed': 115679671, 'severity': 2, 'source': 'BANK', 'source_case': 'song_024_warmth_60', 'split': 'val', 'track': 'song_024', 'waveforms': [], 'window': 60, 'worker': 0}, {'audited': False, 'cache_id': '17cc9585bf0a0b809c02971f17a4de58', 'case': 'song_001_warmth_60', 'cohort': 'eq_extension', 'input_sha256': 'aea1d59dcd1bda1d8eae2476fb072dc9b02e56976c9a7b39b5a7a0bbdeaff45f', 'kind': 'warmth', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore low frequency warmth.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0e2fcb2aac79093e2d98a0b9dd8f65b30651e82e653b45c542077a2f86906bc0', 'seed': 3334473951, 'severity': 3, 'source': 'BANK', 'source_case': 'song_001_warmth_60', 'split': 'val', 'track': 'song_001', 'waveforms': [], 'window': 60, 'worker': 1}, {'audited': False, 'cache_id': '000968caef5ea57b97c8aa3c0a0c3fd4', 'case': 'song_055_xband_60', 'cohort': 'eq_extension', 'input_sha256': 'f564acd14edf846a4567dc1561fd7c76a7c6b454c573a4a4b35e99e4c10f3034', 'kind': 'xband', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural and balanced frequency response.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7fa9bb85fe44ac82a0db07c853bd2d8edd222fc9b6aacecc627cfe22338df8e2', 'seed': 476142723, 'severity': 2, 'source': 'BANK', 'source_case': 'song_055_xband_60', 'split': 'val', 'track': 'song_055', 'waveforms': [], 'window': 60, 'worker': 0}, {'audited': False, 'cache_id': '0bf21322605f1286f8e8bffde3c3f19e', 'case': 'song_024_xband_30', 'cohort': 'eq_extension', 'input_sha256': '5a1779f6a03f81f76f61d51883dc1a73fa6ed232a3fb897cb90dc0bc73812b70', 'kind': 'xband', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural and balanced frequency response.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '1594100daebde6c8f59adebdcba0c13b97ffb3e23c77f104bee02eef18c78745', 'seed': 3257049983, 'severity': 2, 'source': 'BANK', 'source_case': 'song_024_xband_30', 'split': 'val', 'track': 'song_024', 'waveforms': [], 'window': 30, 'worker': 1}, {'audited': False, 'cache_id': '0dff2ac7b5fcd1fe59ca10d5158734e7', 'case': 'song_024_xband_0', 'cohort': 'eq_extension', 'input_sha256': 'e28bab97935b8c4baa8564c5c1d040c31ef8702d38c2ba2a8edea5b49713a1fa', 'kind': 'xband', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural and balanced frequency response.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '7b4b01177cd8e396623de2ee88e580630885c1acf860ba22bce7d39ed47b91f0', 'seed': 2769062887, 'severity': 2, 'source': 'BANK', 'source_case': 'song_024_xband_0', 'split': 'val', 'track': 'song_024', 'waveforms': [], 'window': 0, 'worker': 0}, {'audited': False, 'cache_id': '1d0e6a3f36e20a6a3e1541be410ed33c', 'case': 'song_064_xband_60', 'cohort': 'eq_extension', 'input_sha256': '811bda1b92ce32428adeb774ba68fc8aa3419f8625a10409505a8a6ba02e31c7', 'kind': 'xband', 'methods': ['COPY', 'E0_EMPTY', 'E0_GENERIC', 'E0_SPECIFIC', 'GT', 'VAE_RECON'], 'partition': 'validation', 'prompt': 'Restore a natural and balanced frequency response.', 'protocol': '886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480', 'reference_sha256': '0469f6bad9f2715a01ab6696e4213d39d513865c0e1168066bc71b4b73a616bb', 'seed': 1334070784, 'severity': 3, 'source': 'BANK', 'source_case': 'song_064_xband_60', 'split': 'val', 'track': 'song_064', 'waveforms': [], 'window': 60, 'worker': 1}]
assert digest(all_rows)=='5b2126189ce01b84e2f9de810c1a56d50d5364211e9f2af0ff61a4aecd7445de'
assert NWORKERS==2 and 0<=WORKER<2 and MODE=='FULL'
rows=[r for r in all_rows if r['worker']==WORKER]
score_ids=({'cache_id'} and {r['cache_id'] for r in rows if r['cache_id'] in OLD_SCORE or EXP=='D028E'})
demo_ids=set(score_ids) if EXP in ('D028E','D028F') else {r['cache_id'] for r in rows if r['cache_id'] in OLD_SCORE and int(r['cache_id'][:5],16)%4==0}
OUTPUTS=['COPY', 'GT', 'E0_GENERIC', 'D028_EQ_M2', 'D028_EQ_M2_HALF', 'E0_EMPTY', 'E0_CORRECT', 'E0_WRONG']
RAW=OUTPUTS
METRIC_CONTRACT['study_note']=EXP+' new predeclared fixed integration benchmark; matched inherited validation except E new 90s mixed cases; test reserved untouched. Prompt conditions only in F.'
if EXP=='D028E':METRIC_CONTRACT['score_geometry']='90s continuous stereo; 19 attributes over full waveform; spectral measures mean nine 10s chunks; perceptual central 10s'
js('case_plan.json',rows);js('global_plan.json',all_rows);js('split.json',frozen['split']);js('air_audit.json',rm)
print('[PLAN]',BENCH,len(all_rows),WORKER,len(rows),'PQ/CLAP',len(score_ids),flush=True)

repo=BANK/'runtime/SonicMaster'; assert (repo/'model.py').is_file()
for p in repo.rglob('*'):
 if p.is_file():bank_file(str(p.relative_to(BANK)))
for _n,_v in protocol['versions'].items():
 assert md.version(_n)==_v,f'Bank ABI/version mismatch: {_n} {md.version(_n)} vs {_v}'
assert ckpt.is_file(), ckpt  # verified direct ResearchBank path
def finite(x,c):
 assert x.ndim==3 and x.shape[1]==c and torch.isfinite(x).all(),(x.shape,c)
 return x
random.seed(SEED);np.random.seed(SEED);torch.manual_seed(SEED)


NEED_WRP=True
CP_NAMES=['R3_WAVE.pt','KVAE_ONLY_ADAPTER.pt']
if NEED_WRP:
 import io
 EXPECTED_HASH={'RESIDUAL_FLOW.pt': '0258937480ebb26264e28327741572e32f517ce6c10b4ea8cdd3fcd5ee7b0b34', 'KVAE_ONLY_ADAPTER.pt': 'e91087036206aba1506495c30aaee122b5b29c2342e21a44669cfd8cd59d219c', 'R3_WAVE.pt': '3f3d303e71f007035e957c965bca680ecd5a17514aa2dcede23287beb9f656c4', 'R9_ONLY_MULTI.pt': 'cff2f36ce18cf9fc451bac7f7c6c7854f99d0fc98f494c3734018a881a6d9740'}
 def locate_bytes(name,expected):
     root=Path(WRP_CHECKPOINT_OVERRIDE) if WRP_CHECKPOINT_OVERRIDE else ROOT
     paths=[root] if root.is_file() else sorted(root.rglob(name))+sorted(root.rglob('*.zip'),key=lambda p:('d013' not in p.name.lower(),str(p)))
     for p in paths:
         if p.name==name:
             b=p.read_bytes()
             if hashlib.sha256(b).hexdigest()==expected: return b
         elif p.suffix=='.zip' and zipfile.is_zipfile(p):
             with zipfile.ZipFile(p) as z:
                 for member in z.namelist():
                     if Path(member).name==name:
                         b=z.read(member)
                         if hashlib.sha256(b).hexdigest()==expected: return b
     raise FileNotFoundError(f'Missing correct checkpoint {name}; expected SHA256 {expected}')
 CP={}
 with torch.serialization.safe_globals([np._core.multiarray.scalar,np.dtype,type(np.dtype('float64'))]):
     for name in CP_NAMES:
         CP[name[:-3]]=torch.load(io.BytesIO(locate_bytes(name,EXPECTED_HASH[name])),map_location='cpu',weights_only=True)
 for name,c in CP.items():
     assert c['scale'].shape==(1,128,1) and c['delta_scale'].shape==(1,64,1)
     assert all(torch.isfinite(c[key]).all() and (c[key]>0).all() for key in ('scale','delta_scale'))
     assert (c['sm_commit'],c['sm_revision'],c['o_revision'],c['k_revision'],c['prompt'])==(SM_COMMIT,SM_REV,O_REV,K_REV,PROMPT),name
     assert 0<=float(c['alpha'])<=1
 print('[CHECKPOINT] verified SHA256 and model revisions',list(CP),flush=True)


with heartbeat('Oobleck and Transformer'):
 O=AutoencoderOobleck.from_pretrained(str(O_LOCAL),local_files_only=True).to(DEVICE).float().eval().requires_grad_(False)
 O_HOP=math.prod(O.config.downsampling_ratios); assert O_HOP==2048

 def eo(x,pad=True):
     return finite(O.encode(F.pad(x,(0,(-x.shape[-1])%O_HOP)) if pad else x).latent_dist.mode(),64)
 def do(z,length=None):
     y=finite(O.decode(z).sample,2)
     if length is not None:
         assert y.shape[-1]>=length,(y.shape,length)
         y=y[...,:length]
     return y
 sys.path.insert(0,str(repo)); from model import TangoFlux
 model_config=yaml.safe_load((repo/'configs/tangoflux_config.yaml').read_text())
 assert model_config['model'].get('text_encoder_name','google/flan-t5-large')=='google/flan-t5-large'
 M=TangoFlux(config=model_config['model'],text_encoder_dir=str(T5_LOCAL)); inc=M.load_state_dict(load_file(ckpt),strict=False)
 allowed={'text_encoder.encoder.embed_tokens.weight'}
 assert set(inc.missing_keys)<=allowed and not inc.unexpected_keys,inc
 M=M.to(DEVICE).eval().requires_grad_(False)
 emb=M.text_encoder.get_input_embeddings().weight
 shared=M.text_encoder.shared.weight
 encoder_emb=M.text_encoder.encoder.embed_tokens.weight
 assert torch.isfinite(emb).all()
 tied=encoder_emb.data_ptr()==shared.data_ptr()
 assert tied or torch.equal(encoder_emb,shared), 'T5 embeddings differ; investigate before continuing'
 with torch.no_grad():
     a,_=M.encode_text([PROMPT]); b,_=M.encode_text(['Restore natural frequency balance.'])
     prompt_delta=float((a.mean(1)-b.mean(1)).abs().mean()); assert prompt_delta>0
 js('weights_audit.json',dict(missing=inc.missing_keys,unexpected=inc.unexpected_keys,t5_tied=tied,prompt_embedding_mean_abs_difference=prompt_delta,native_frames=M.audio_seq_len))
 NATIVE_FRAMES=M.audio_seq_len
 @torch.no_grad()
 def flow(o,duration=4,steps=10,prompt=PROMPT,carry=None,native=False):
     inp=o.transpose(1,2).contiguous(); original=M.audio_seq_len
     if native: assert inp.shape[1]==NATIVE_FRAMES,(inp.shape,NATIVE_FRAMES)
     else: M.audio_seq_len=inp.shape[1]
     try:
         z=M.inference_flow(inp,prompt,audiocond_latents=carry,num_inference_steps=steps,timesteps=None,guidance_scale=1.,duration=duration,seed=0,disable_progress=True,num_samples_per_prompt=1,callback_on_step_end=None,solver='Euler')
         z=finite(z.transpose(1,2).contiguous(),64); assert z.shape==o.shape,(z.shape,o.shape); return z
     finally: M.audio_seq_len=original

 for name,logger in logging.Logger.manager.loggerDict.items():
     if name.startswith('diffusers') and isinstance(logger,logging.Logger):
         logger.addFilter(RepeatedIDs())
         for handler in logger.handlers: handler.addFilter(RepeatedIDs())


if NEED_WRP:
 with heartbeat('KVAE'):
  K=AutoencoderKLKVAEAudio.from_pretrained(str(K_LOCAL),local_files_only=True).to(DEVICE).float().eval().requires_grad_(False)
  def rs(x,a,b): return torchaudio.functional.resample(x,a,b) if a!=b else x
  def ek(x): return finite(K.encode(F.pad(rs(x,SR,KS),(0,4800))).latent_dist.mode(),128)
  def dk(z):
      y=rs(finite(K.decode(z).sample,2),KS,SR); assert y.shape[-1]>=N,(y.shape,N); return y[...,:N]
 with heartbeat('Adapter checkpoint loading'):
  class Adapter(nn.Module):
      def __init__(self):
          super().__init__(); self.inp=nn.Conv1d(192,128,1); self.blocks=nn.ModuleList([nn.Conv1d(128,128,3,padding=d,dilation=d) for d in [1,2,4]]); self.out=nn.Conv1d(128,128,1); nn.init.zeros_(self.out.weight); nn.init.zeros_(self.out.bias)
      def forward(self,k,d):
          d=F.interpolate(d,size=k.shape[-1],mode='linear',align_corners=False); h=self.inp(torch.cat([k,d],1))
          for layer in self.blocks: h=h+F.gelu(layer(h))
          return self.out(h)


  NETS={}
  for name,c in CP.items():
      net=Adapter().to(DEVICE); net.load_state_dict(c['state'],strict=True); net.eval().requires_grad_(False)
      NETS[name]=(net,c['scale'].to(DEVICE),c['delta_scale'].to(DEVICE),float(c['alpha']),c['variant']=='RESIDUAL_FLOW')
  def predict(name,k,d):
      net,scale,ds,alpha,uses_flow=NETS[name]
      return finite(k+alpha*scale*net(k/scale,d/ds if uses_flow else torch.zeros_like(d)),128)

from scipy.fft import rfft,irfft,rfftfreq
def bands(r):
    # Smooth complementary masks at 250 and 4000 Hz; sum to unity. No hard FFT bins.
    f=rfftfreq(r.shape[-1],1/SR); z=rfft(r,axis=-1)
    def low(c):
        q=np.clip((f-.8*c)/(.4*c),0,1);return (.5+.5*np.cos(np.pi*q)).astype(np.float32)
    l=low(250); h=low(4000); masks=(l,h-l,1-h)
    return np.stack([irfft(z*m,n=r.shape[-1],axis=-1).astype(np.float32) for m in masks])
def dot(a,b): return float(np.einsum('ij,ij->',a,b,dtype=np.float64)/a.size)
def wrp_features(x):
    # Inference features depend on DEG only. No GT or degradation label at inference.
    p=np.mean(x*x,dtype=np.float64)+1e-12; diff=np.mean(np.diff(x,axis=-1)**2,dtype=np.float64)
    side=np.mean((x[0]-x[1])**2,dtype=np.float64); mid=np.mean((x[0]+x[1])**2,dtype=np.float64)
    return np.array([np.log(p),np.log((diff+1e-12)/p),np.log((side+1e-12)/(mid+1e-12)),np.log((np.max(np.abs(x))+1e-8)/np.sqrt(p))])

WRP_FROZEN={'scalar': {'RESIDUAL_FLOW': {'beta': 1.0, 'val_MSE': 0.0034389427301220223}, 'R3_WAVE': {'beta': 1.0, 'val_MSE': 0.0035244098954878445}, 'KVAE_ONLY_ADAPTER': {'beta': 1.25, 'val_MSE': 0.003966979938257833}, 'R9_ONLY_MULTI': {'beta': 1.0, 'val_MSE': 0.0038126972063463284}}, 'frequency': {'lam': 0.0, 'betas': [1.3991335750812717, 0.9329967084648677, 0.07397671225521418], 'val_MSE': 0.0032481368619131307}, 'adaptive': {'lam': 100.0, 'w': [0.679628379519777, -0.007609583346960635, 0.012093604981605591, 0.013371384563388565, 0.016532557985177138], 'val_MSE': 0.0038405851479624943}, 'feature_mean': [-3.491916160819998, -3.3769951649184136, -2.7843688027670916, 1.5971909249394316], 'feature_std': [1.2586068468427192, 1.0860964280808403, 1.372819993493557, 0.27229560676467074]}
GENERIC_PROMPT=protocol['generic'];PROMPTS=protocol['prompts']
POOL=['COPY','DSP_ADAPTIVE','E0_GENERIC','GLOBAL50_GENERIC','HERMITE','MASKED_TCN','WPE_LONG25','TAIL_NET','CLIP_LOCKED','ROOM_LOCKED','PARALLEL','SEQUENTIAL','FREQ_SELECTIVE','RESIDUAL25']
def safe(x,y,cap=6.,residual=.65):
 # input-only constraints, do not normalize upward or alter untouched samples globally.
 d=np.asarray(y-x,np.float32);rx=rms_np(x)
 if rx<1e-8:return x.copy()
 a=min(1.,residual*rx/max(rms_np(d),EPS))
 for _ in range(16):
  z=checked(x+a*d,x);gain=abs(db_ratio(rms_np(z),rx));peak=float(abs(z).max())
  if gain<=cap and peak<=max(1.,float(abs(x).max()))+1e-6:return z
  a*=.5
 return x.copy()
def lock_mix(x,y,l):return checked(x+float(l['alpha'])*(y-x),x)
def specialist_clip(x,herm,tcn):
 k=CL_LOCK['candidate']; m=clip_mask(x)
 if k=='COPY':y=x
 elif k=='HERMITE':y=herm
 elif k=='MASKED_TCN':y=tcn
 elif k=='LINEAR':y=interpolate_clip(x,m,False)
 elif k=='SPECTRAL_PROJECTED':y=spectral_clip(x,m)
 elif k=='HYBRID_50':y=project_clip(.5*spectral_clip(x,m)+.5*tcn,x,m)
 else:raise ValueError(k)
 return lock_mix(x,y,CL_LOCK)
def specialist_room(x,w,t):
 k=RN_LOCK['candidate']
 if k=='COPY':y=x
 elif k=='WPE_LONG':y=w
 elif k=='TAIL_NET':y=t
 else:
  a=wpe_stereo(x,taps=5,delay=3,iterations=2)
  y={'WPE_SHORT':a,'WPE_BLEND25':.75*x+.25*a,'HYBRID_50':.5*a+.5*t}[k]
 return lock_mix(x,y,RN_LOCK)
@torch.no_grad()
def generic_outputs(x30,z=None,generic=None):
 if z is None:z=encode_native(x30)
 if generic is None:generic=flow(z,duration=30,prompt=GENERIC_PROMPT,native=True)
 # Attenuation is in generic prompt mode, not the previously measured known-label GLOBAL50.
 q,_=traced_flow(z,GENERIC_PROMPT,modifier=lambda c,t,h,v:.5*v)
 return render_latent(generic),render_latent(q)
def blind_pool(x30,z=None,generic=None,requested=None):
 from functools import lru_cache
 x=center(x30)
 @lru_cache(None)
 def enc():return encode_native(x30) if z is None else z
 @lru_cache(None)
 def e0():return render_latent(flow(enc(),duration=30,prompt=GENERIC_PROMPT,native=True) if generic is None else generic)
 @lru_cache(None)
 def glob():
  q,_=traced_flow(enc(),GENERIC_PROMPT,modifier=lambda c,t,h,v:.5*v);return render_latent(q)
 @lru_cache(None)
 def herm():return interpolate_clip(x30,clip_mask(x30),True)
 @lru_cache(None)
 def tcn():return clip_predict(CL,x30)
 @lru_cache(None)
 def wet():return wpe_stereo(x30,taps=10,delay=5,iterations=2)
 @lru_cache(None)
 def tail():return room_predict(RN,x30)
 @lru_cache(None)
 def clip_locked():return specialist_clip(x30,herm(),tcn() if CL_LOCK['candidate'] in ('MASKED_TCN','HYBRID_50') else None)
 @lru_cache(None)
 def room_locked():return specialist_room(x30,wet(),None if RN_LOCK['candidate']=='WPE_LONG' else tail())
 @lru_cache(None)
 def adaptive():
  d=spectral_transfer(x,glob(),strength=.35,cap_db=4);gain=np.clip(rms_np(glob())/max(rms_np(x),EPS),10**(-3/20),10**(3/20));return safe(x,d*gain)
 def parallel():return safe(x,x+.5*(center(clip_locked())-x)+.5*(center(room_locked())-x))
 def sequential():return safe(x,.75*center(clip_locked())+.25*center(room_predict(RN,clip_locked())))
 def frequency():return safe(x,spectral_transfer(center(clip_locked()),center(room_locked()),strength=.35,cap_db=4))
 functions={'COPY':lambda:x,'DSP_ADAPTIVE':adaptive,'E0_GENERIC':e0,'GLOBAL50_GENERIC':glob,'HERMITE':lambda:center(herm()),'MASKED_TCN':lambda:center(tcn()),'WPE_LONG25':lambda:.75*x+.25*center(wet()),'TAIL_NET':lambda:center(tail()),'CLIP_LOCKED':lambda:center(clip_locked()),'ROOM_LOCKED':lambda:center(room_locked()),'PARALLEL':parallel,'SEQUENTIAL':sequential,'FREQ_SELECTIVE':frequency,'RESIDUAL25':lambda:safe(x,x+.25*(glob()-x))}
 chosen=POOL if requested is None else list(dict.fromkeys(requested));assert set(chosen)<=set(POOL)
 return {k:checked(functions[k](),x) for k in chosen}
def guard_pool(x,ys):return {k:(x.copy() if k=='COPY' else safe(x,v)) for k,v in ys.items()}
def basic(y,g,x,k):
 nm=lambda a,b:float(np.mean(np.square(a-b,dtype=np.float64))/max(np.mean(np.square(b,dtype=np.float64)),EPS))
 gf=paper_feature(g,k);te=paper_distance(paper_feature(y,k),gf,k);ie=paper_distance(paper_feature(x,k),gf,k)
 return dict(MSE=float(np.mean(np.square(y-g,dtype=np.float64))),NMSE=nm(y,g),paper_task_error=te,paper_input_error=ie)
def candidate_metrics(y,g,x,k,p,partition):
 m=basic(y,g,x,k)
 if partition=='validation':
  m.update(calc(y,g))
  m.update(extra(y,g))
  m.update(additional(y,g,x,k,p))
 return m
# Exercise the exact validation branch before spending hours on fit/calibration cases.
with heartbeat('validation metric smoke test'):
 _t=np.arange(2*SR,dtype=np.float32)/SR
 _g=np.stack([.1*np.sin(2*np.pi*220*_t),.08*np.sin(2*np.pi*330*_t)]).astype(np.float32)
 _x=(_g*.7).astype(np.float32)
 _m=candidate_metrics(_x,_g,_x,'volume',{},'validation')
 # Populate the waveform-only schema before any restored case is validated.
 _features=router_features(_x)
 assert len(FEATURE_NAMES)==len(_features)>0 and np.isfinite(_features).all()
 print('[FEATURE SCHEMA PREFLIGHT PASS]',len(FEATURE_NAMES),flush=True)
 del _features
 _required={'MSE','NMSE','paper_task_error','MR_STFT','Mel_SSIM','LSD_dB','LUFS_error','side_NMSE','envelope_NMSE'}
 assert _required<=set(_m) and all(np.isfinite(_m[k]) for k in _required),_m
 print('[VALIDATION METRIC PREFLIGHT PASS]',sorted(_required),flush=True)
 del _t,_g,_x,_m,_required
def export_zip(names,path):
 tmp=path.with_suffix('.tmp')
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
  for n in names:
   p=OUT/n
   if p.is_dir():
    for q in p.rglob('*'):
     if q.is_file():z.write(q,str(q.relative_to(OUT)))
   elif p.is_file():z.write(p,n)
   else:raise FileNotFoundError(p)
 os.replace(tmp,path)




@torch.no_grad()
def codec_candidates(x):
    assert x.shape==(2,10*SR)
    H=2*SR; starts=list(range(0,x.shape[-1]-N+1,H));assert starts[-1]+N==x.shape[-1]
    names=('KVAE_NATIVE4','r3_delta','only_delta')
    out={k:np.zeros_like(x) for k in names};den=np.zeros(x.shape[-1],np.float32)
    fade=(.5-.5*np.cos(np.pi*np.linspace(0,1,H))).astype(np.float32)
    for i,st in enumerate(starts):
        xx=torch.from_numpy(x[:,st:st+N].copy())[None].to(DEVICE);o=eo(xx);k=ek(xx)
        f=flow(o,duration=4,prompt=PROMPT);assert o.shape==(1,64,87) and k.shape==(1,128,205),(o.shape,k.shape)
        kn=dk(k);r3=dk(predict('R3_WAVE',k,f-o))
        only=dk(predict('KVAE_ONLY_ADAPTER',k,torch.zeros_like(f-o)))
        vals=(kn,r3-kn,only-kn)
        w=np.ones(N,np.float32)
        if i:w[:H]=fade
        if i<len(starts)-1:w[-H:]=1-fade
        for name,val in zip(names,vals):out[name][:,st:st+N]+=val[0].cpu().numpy()*w
        den[st:st+N]+=w
    assert np.allclose(den,1,atol=1e-6)
    out={n:checked(v/den,x) for n,v in out.items()};r=out.pop('r3_delta'); only=out.pop('only_delta')
    out['WRP_FREQ']=checked(x+np.einsum('i,ijk->jk',np.array(WRP_FROZEN['frequency']['betas']),bands(r)).astype(np.float32),x)
    beta=float(np.clip(np.r_[1,(wrp_features(x)-np.array(WRP_FROZEN['feature_mean']))/np.array(WRP_FROZEN['feature_std'])]@np.array(WRP_FROZEN['adaptive']['w']),0,1.5))
    out['WRP_ADAPT']=checked(x+beta*r,x)
    out['WRP_KVAE_ONLY']=checked(x+1.25*only,x)
    return out


def new_case(r):
 g=read30(r['track'],r['window']);k=r['kind']
 if k=='real_rir':
  irrow=next(v for v in rir_groups[r['partition']] if v['sha256']==r['rir_sha256']);path=Path(irrow['path']);assert sha(path)==r['rir_sha256'];a,rate=sf.read(path,dtype='float32',always_2d=True);div=math.gcd(SR,rate);a=signal.resample_poly(a,SR//div,rate//div,axis=0);a=a[:4*SR];ir=np.repeat(a.T,2,axis=0) if a.shape[1]==1 else a.T;assert np.isfinite(ir).all() and np.max(abs(ir))>EPS;ir=ir/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);x=match_rms(np.stack([signal.fftconvolve(g[i],ir[i])[:g.shape[-1]] for i in range(2)]),g);p={'rir_sha256':r['rir_sha256']}
 else:x,p=gen23(g,k,r['severity'],r['seed'])
 return g,checked(x,g),p

def waveform_hash(a):return hashlib.sha256(np.ascontiguousarray(a,dtype=np.float32).tobytes()).hexdigest()
def audited_bank_input(r):
 cid=r['cache_id'];folder=BANK/'cache/cases'/cid;prefix='cache/cases/'+cid+'/';done=readj(bank_file(prefix+'done.json'))
 g,x,p=load23(r);g=checked(g,g);x=checked(x,g);gh,xh=waveform_hash(g),waveform_hash(x)
 expected=dict(protocol=PH,case=cid,input_sha256=r['input_sha256'],reference_sha256=r['reference_sha256'],prompt=PROMPTS[r['kind']]);assert done['identity']==expected and gh==r['reference_sha256'],('Bank reference/provenance mismatch',cid)
 status='EXACT_BANK'
 if xh!=r['input_sha256']:
  if r.get('audited',False):
   # load23 -> case_audio already checked official sparse numeric audit and RMS, not exact parity.
   status='ORIGINAL_SPARSE_AUDIT_FRESH'
  else:
   for fn in ('features.npz','metrics.json'):
    pth=bank_file(prefix+fn);assert sha(pth)==done['files'][fn]
   with np.load(folder/'features.npz',allow_pickle=False) as q:
    actual=router_features(center(x));assert q['feature_names'].tolist()==FEATURE_NAMES and q['router'].shape==actual.shape and np.allclose(q['router'],actual,rtol=2e-4,atol=5e-5),('Bank feature proxy mismatch',cid)
   cp=[v for v in readj(folder/'metrics.json') if v.get('method')=='COPY'];assert len(cp)==1
   yc,gc=center(x).astype(np.float64),center(g).astype(np.float64);mse=float(np.mean((yc-gc)**2));nmse=mse/max(float(np.mean(gc**2)),EPS)
   assert np.isclose(mse,float(cp[0]['MSE']),rtol=2e-4,atol=1e-9) and np.isclose(nmse,float(cp[0]['NMSE']),rtol=2e-4,atol=1e-9),('Bank COPY metric proxy mismatch',cid)
   status='BANK_FEATURE_METRIC_PROXY_FRESH'
   if (folder/'waveforms.npz').is_file():
    with np.load(bank_file(prefix+'waveforms.npz'),allow_pickle=False) as q:
     if 'COPY' in q:assert np.allclose(q['COPY'],center(x),rtol=2e-4,atol=2e-5),('Bank center waveform mismatch',cid)
  print('[FRESH INFERENCE; NO CACHED LATENTS]',cid,status,flush=True)
 return g,x,p,folder,done,status

def cache_case(r):
 g,x,p,folder,done,status=audited_bank_input(r);cid=r['cache_id']
 if status!='EXACT_BANK':return g,x,p,None,None,status
 for name,h in done['files'].items():assert sha(bank_file('cache/cases/'+cid+'/'+name))==h,(cid,name)
 a=torch.load(folder/'latents.pt',map_location='cpu',weights_only=True);assert a['initial'].shape==(1,64,645) and a['states'].shape==(11,1,64,645)
 return g,x,p,a,folder,status
def context30(x,start,short=False):
    idx=np.arange((start-10)*SR,(start+20)*SR,dtype=np.int64)
    n=x.shape[-1];period=2*(n-1);idx=idx%period;idx=np.minimum(idx,period-idx)
    q=x[:,idx].copy()
    if short:q[:,:10*SR]=0;q[:,20*SR:]=0
    return q

def ola90(x,callback):
    n=x.shape[-1];assert n==90*SR
    starts=list(range(0,81,8));assert starts[-1]==80
    H=2*SR;fade=(.5-.5*np.cos(np.pi*np.linspace(0,1,H))).astype(np.float32)
    sums={};den=np.zeros(n,np.float32)
    for i,start in enumerate(starts):
        vals=callback(start);gc.collect();w=np.ones(10*SR,np.float32)
        if i:w[:H]=fade
        if i<len(starts)-1:w[-H:]=1-fade
        for key,y in vals.items():
            assert y.shape==(2,10*SR) and np.isfinite(y).all()
            if key not in sums:sums[key]=np.zeros_like(x)
            sums[key][:,start*SR:(start+10)*SR]+=y*w
        den[start*SR:(start+10)*SR]+=w
        print('[C1 WINDOW]',WORKER,i+1,len(starts),flush=True)
    assert np.allclose(den,1,atol=1e-6)
    return {k:checked(v/den,x) for k,v in sums.items()}

def c0_audio(r):
    a,s=sf.read(DATA/'ground_truth'/f"{r['track']}.wav",dtype='float32',always_2d=True);g=a.T.copy();assert s==SR and g.shape==(2,90*SR)
    x=g.copy();params={}
    for j,k in enumerate(r['components']):
        if k=='real_rir':
            irrow=next(v for v in rir_groups['validation'] if v['sha256']==r['rir_sha256']);path=Path(irrow['path']);assert sha(path)==r['rir_sha256'];a,rate=sf.read(path,dtype='float32',always_2d=True);div=math.gcd(SR,rate);a=signal.resample_poly(a,SR//div,rate//div,axis=0)[:4*SR];ir=np.repeat(a.T,2,axis=0) if a.shape[1]==1 else a.T;assert np.isfinite(ir).all() and np.max(abs(ir))>EPS;ir=ir/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);x=match_rms(np.stack([signal.fftconvolve(x[i],ir[i])[:x.shape[-1]] for i in range(2)]),x);p={'rir_sha256':r['rir_sha256']}
        else:x,p=gen23(x,k,r['severity'],seed23(r['seed'],j,k))
        params[k]=p
    return g,checked(x,g),params

def fixed_master(y):
    # Track-wide loudness target and linked lookahead limiter; NOT D026 learned EQ2/M2.
    z=y.copy();u=loudness(z)
    if not np.isfinite(u):return z
    for i in range(3):
        u=loudness(z)
        if not np.isfinite(u):break
        z=limiter(z*10**(np.clip(TARGET_LUFS-u,-18,18)/20))
    return checked(z,y)

def seam_metrics(y,g):
    # Actual 8s grid boundaries; 50ms local derivative and 1s level jumps compared with GT.
    e=[];l=[];rad=int(.05*SR)
    for s in range(8,81,8):
        j=s*SR;e.append(abs(db_ratio(rms_np(np.diff(y[:,j-rad:j+rad],axis=-1)),rms_np(np.diff(g[:,j-rad:j+rad],axis=-1)))))
        l.append(abs(db_ratio(rms_np(y[:,j:j+SR]),rms_np(y[:,j-SR:j]))-db_ratio(rms_np(g[:,j:j+SR]),rms_np(g[:,j-SR:j]))))
    return dict(seam_derivative_error_dB=float(np.mean(e)),seam_level_jump_error_dB=float(np.mean(l)))

# Verify original hook/latent parity on real cached case per worker.
r=next(r for r in ORIGINAL_ROWS if r['source']=='BANK');g,x,p,a,_,status=cache_case(r);z=encode_native(x);verify_parity(z,PROMPTS[r['kind']]);q=flow(z,duration=30,prompt=PROMPTS[r['kind']],native=True)
if a is not None:assert relnorm(z,a['initial'].to(DEVICE))<1e-5 and relnorm(q,a['states'][-1].to(DEVICE))<1e-5
del g,x,p,a,z,q


import base64,io
EQ_SOURCE_IDENTITY='a7318885bf0067545958c554129723b44ab1dd672241cdacaa4c3d6c2c65446a'
EQ_SOURCE_BANK='886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480'
EQ_SOURCE_MANIFEST={'numpy_version': '2.1.3', 'scipy_version': '1.16.3', 'dataset': 'Restoration64', 'seed': 20261211, 'source_url': 'https://zenodo.org/records/10072001/files/audio.zip?download=1', 'source_md5': '2126b8facfe9468cf806c6154e09bbe5', 'tracks': 64, 'plan_cases': 384, 'generator_sha256': '851b88705e838fdf165088f4538fbd2fa27381a2cc2defe8b53d839a3cc841c4', 'note': 'MP3-derived reference, not verified pristine master; source-ID and same-offset fingerprint dedup only; test held out from development'}
EQ_SOURCE_SPLIT={'fit': ['song_002', 'song_003', 'song_008', 'song_010', 'song_012', 'song_013', 'song_014', 'song_018', 'song_021', 'song_022', 'song_023', 'song_026', 'song_027', 'song_028', 'song_029', 'song_031', 'song_033', 'song_034', 'song_036', 'song_037', 'song_038', 'song_039', 'song_043', 'song_044', 'song_046', 'song_047', 'song_053', 'song_056', 'song_060', 'song_062'], 'calibration': ['song_004', 'song_005', 'song_016', 'song_017', 'song_048', 'song_049', 'song_050', 'song_051', 'song_052', 'song_059'], 'validation': ['song_001', 'song_006', 'song_009', 'song_015', 'song_024', 'song_025', 'song_030', 'song_040', 'song_054', 'song_055', 'song_061', 'song_064'], 'test_reserved': ['song_007', 'song_011', 'song_019', 'song_020', 'song_032', 'song_035', 'song_041', 'song_042', 'song_045', 'song_057', 'song_058', 'song_063']}
EQ_CHECKPOINT_SHA='fb8bb8b82dc542b344159419a32060196b55cb3a42cbc391890ed8aca385072b'
EQ_CHECKPOINT_B64='UEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAASABAAZXFfbW9kZWxzL2RhdGEucGtsRkIMAFpaWlpaWlpaWlpaWoACfXEAKFgIAAAAaWRlbnRpdHlxAVhAAAAAYTczMTg4ODViZjAwNjc1NDU5NThjNTU0MTI5NzIzYjQ0YWIxZGQ2NzIyNDFjZGFjYWE0YzNkNmMyYzY1NDQ2YXECWAYAAABtb2RlbHNxA31xBChYBAAAAEVRMTZxBWNjb2xsZWN0aW9ucwpPcmRlcmVkRGljdApxBilScQcoWAwAAABuZXQuMC53ZWlnaHRxCGN0b3JjaC5fdXRpbHMKX3JlYnVpbGRfdGVuc29yX3YyCnEJKChYBwAAAHN0b3JhZ2VxCmN0b3JjaApGbG9hdFN0b3JhZ2UKcQtYAQAAADBxDFgGAAAAY3VkYTowcQ1NYAZ0cQ5RSwBLYEsRhnEPSxFLAYZxEIloBilScRF0cRJScRNYCgAAAG5ldC4wLmJpYXNxFGgJKChoCmgLWAEAAAAxcRVYBgAAAGN1ZGE6MHEWS2B0cRdRSwBLYIVxGEsBhXEZiWgGKVJxGnRxG1JxHFgMAAAAbmV0LjIud2VpZ2h0cR1oCSgoaApoC1gBAAAAMnEeWAYAAABjdWRhOjBxH00AGHRxIFFLAEtAS2CGcSFLYEsBhnEiiWgGKVJxI3RxJFJxJVgKAAAAbmV0LjIuYmlhc3EmaAkoKGgKaAtYAQAAADNxJ1gGAAAAY3VkYTowcShLQHRxKVFLAEtAhXEqSwGFcSuJaAYpUnEsdHEtUnEuWAwAAABuZXQuNC53ZWlnaHRxL2gJKChoCmgLWAEAAAA0cTBYBgAAAGN1ZGE6MHExTQAEdHEyUUsASxBLQIZxM0tASwGGcTSJaAYpUnE1dHE2UnE3WAoAAABuZXQuNC5iaWFzcThoCSgoaApoC1gBAAAANXE5WAYAAABjdWRhOjBxOksQdHE7UUsASxCFcTxLAYVxPYloBilScT50cT9ScUB1fXFBWAkAAABfbWV0YWRhdGFxQmgGKVJxQyhYAAAAAHFEfXFFWAcAAAB2ZXJzaW9ucUZLAXNYAwAAAG5ldHFHfXFIaEZLAXNYBQAAAG5ldC4wcUl9cUpoRksBc1gFAAAAbmV0LjFxS31xTGhGSwFzWAUAAABuZXQuMnFNfXFOaEZLAXNYBQAAAG5ldC4zcU99cVBoRksBc1gFAAAAbmV0LjRxUX1xUmhGSwFzdXNiWAQAAABFUTMycVNoBilScVQoWAwAAABuZXQuMC53ZWlnaHRxVWgJKChoCmgLWAEAAAA2cVZYBgAAAGN1ZGE6MHFXTWAMdHFYUUsAS2BLIYZxWUshSwGGcVqJaAYpUnFbdHFcUnFdWAoAAABuZXQuMC5iaWFzcV5oCSgoaApoC1gBAAAAN3FfWAYAAABjdWRhOjBxYEtgdHFhUUsAS2CFcWJLAYVxY4loBilScWR0cWVScWZYDAAAAG5ldC4yLndlaWdodHFnaAkoKGgKaAtYAQAAADhxaFgGAAAAY3VkYTowcWlNABh0cWpRSwBLQEtghnFrS2BLAYZxbIloBilScW10cW5ScW9YCgAAAG5ldC4yLmJpYXNxcGgJKChoCmgLWAEAAAA5cXFYBgAAAGN1ZGE6MHFyS0B0cXNRSwBLQIVxdEsBhXF1iWgGKVJxdnRxd1JxeFgMAAAAbmV0LjQud2VpZ2h0cXloCSgoaApoC1gCAAAAMTBxelgGAAAAY3VkYTowcXtNAAh0cXxRSwBLIEtAhnF9S0BLAYZxfoloBilScX90cYBScYFYCgAAAG5ldC40LmJpYXNxgmgJKChoCmgLWAIAAAAxMXGDWAYAAABjdWRhOjBxhEsgdHGFUUsASyCFcYZLAYVxh4loBilScYh0cYlScYp1fXGLaEJoBilScYwoaER9cY1oRksBc1gDAAAAbmV0cY59cY9oRksBc1gFAAAAbmV0LjBxkH1xkWhGSwFzWAUAAABuZXQuMXGSfXGTaEZLAXNYBQAAAG5ldC4ycZR9cZVoRksBc1gFAAAAbmV0LjNxln1xl2hGSwFzWAUAAABuZXQuNHGYfXGZaEZLAXN1c2JYBwAAAEVRX1RGMzJxmmgGKVJxmyhYDAAAAG5ldC4wLndlaWdodHGcaAkoKGgKaAtYAgAAADEycZ1YBgAAAGN1ZGE6MHGeTWAMdHGfUUsAS2BLIYZxoEshSwGGcaGJaAYpUnGidHGjUnGkWAoAAABuZXQuMC5iaWFzcaVoCSgoaApoC1gCAAAAMTNxplgGAAAAY3VkYTowcadLYHRxqFFLAEtghXGpSwGFcaqJaAYpUnGrdHGsUnGtWAwAAABuZXQuMi53ZWlnaHRxrmgJKChoCmgLWAIAAAAxNHGvWAYAAABjdWRhOjBxsE0AGHRxsVFLAEtAS2CGcbJLYEsBhnGziWgGKVJxtHRxtVJxtlgKAAAAbmV0LjIuYmlhc3G3aAkoKGgKaAtYAgAAADE1cbhYBgAAAGN1ZGE6MHG5S0B0cbpRSwBLQIVxu0sBhXG8iWgGKVJxvXRxvlJxv1gMAAAAbmV0LjQud2VpZ2h0ccBoCSgoaApoC1gCAAAAMTZxwVgGAAAAY3VkYTowccJNAAh0ccNRSwBLIEtAhnHES0BLAYZxxYloBilSccZ0ccdScchYCgAAAG5ldC40LmJpYXNxyWgJKChoCmgLWAIAAAAxN3HKWAYAAABjdWRhOjBxy0sgdHHMUUsASyCFcc1LAYVxzoloBilScc90cdBScdF1fXHSaEJoBilScdMoaER9cdRoRksBc1gDAAAAbmV0cdV9cdZoRksBc1gFAAAAbmV0LjBx131x2GhGSwFzWAUAAABuZXQuMXHZfXHaaEZLAXNYBQAAAG5ldC4ycdt9cdxoRksBc1gFAAAAbmV0LjNx3X1x3mhGSwFzWAUAAABuZXQuNHHffXHgaEZLAXN1c2J1WAgAAABzZWxlY3RlZHHhWAQAAABFUTE2ceJYBQAAAGFscGhhceNHP+AAAAAAAABYAwAAAGZmdHHkTQAQWAMAAABob3Bx5U0ABHUuUEsHCPhEEkjMCAAAzAgAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAGQAtAGVxX21vZGVscy8uZm9ybWF0X3ZlcnNpb25GQikAWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWloxUEsHCLfv3IMBAAAAAQAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAHAA1AGVxX21vZGVscy8uc3RvcmFnZV9hbGlnbm1lbnRGQjEAWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWjY0UEsHCD93cekCAAAAAgAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEwA9AGVxX21vZGVscy9ieXRlb3JkZXJGQjkAWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpabGl0dGxlUEsHCIU94xkGAAAABgAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEAA8AGVxX21vZGVscy9kYXRhLzBGQjgAWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpiYVc+9GZuPl0vOL6qvk49CDQ2vqdQl70fdIo+bF99PvN4Kb0wCI4+nwZGvdkO1jwpUGk9x9wEvqnzuD193Du9n+I4vgUbk77cENW9CN87vKzggb6ul4y9evIgvgshkT5CumI+0weXPrd/4zyn6ZQ+qphMPu51TL5nHBq+fXjcPTDNHD5w3dO9N4rBvHeiNz6146A+eeM9PsKIZz6OPTk9bEAKviwtlb4sf/S+LichvuBIjb63hEQ+7qb4PSzHqrxsiS4+3oBpPjsUiL4UfwY+IqwOvvz46L3BIkq+awYMvujaLL6mey8+Gl8dPbtQBL6GwxK+pfnzvRFAjz7xmpI+P6KbPjqokj5H2z8+EYkmPdeKgT6aiT09J4YzPi5uA75mi2I+6YnpvR+GX756hGg+DhdBPoxcar6/de69zAebvkUO0r048u+9VxNjvhRSM70uUL4+yHi3Pa8xoTxy9ZO9fSiLPPrgij430Zk+MCK1vcAeMT0xBvO9TQ1svgxuvb19SQY+BLNivZSsX74qxzI+3L8gvpQ1Vr6f/QK++h6iPalwZb7QeSG+WXawu//SDr6tIiI8zTQFvqx7lz7KJ4g+3eemvWbwN76MpMc9If/4PFSqwL1pfJA91LRxvtCrkT4FnVs+3eQdPvas8j3eQsc9801xPJin+D0zkqk9IypYPnPalD7WGG89iuqHPJ3THD4l6Eg+CaNdPqa0/b0P9NG97FfSPTVlMj51xVc+9ZBAPhG/cL5cyjg7pSzSvYH/ODxgGag95CXIPDLYrz60Qlo+OfezPbPCkr06Tl49F2IlvnIYEb4uCw49wzzwvTxjtbxUFxw+jhccPodFpj7RJAO+4P1jvdyh9L5W4pC+v+17vpVJHb6Zh0E+sffhPQlUUj5WxGY+1FCavuY4jDxy4kA+z7+JPkonCz5Mj++9IhKtvCVGTT16D6y+/hDGvoiH+74AyBO+byY2O/Q0Yz6gNnC8Jf0yvsRbgT0eK5W+z6jGPVAbUz5cd4a9sMyKPgpnwj6iSY4+duOGPY+MB75tEos7ox2SvijrfL6Z2U0+fgk3Ppifw73oE329KHRXPi2te75jp9w9YaJhPij++j1tzqC9dlEwPhpHGj4MxIq+78C0vi6c7L4UkmW+XuwivnBlp721Ezw+Mb0VPmTDXb25PHM+uTM5PQ6H6jl6fYg9j+yWPVTDwbo+25e+WZVAvgVZUD5WNbi9oDO+PqjgyT4HMEY+0i02vvQakb5/+LG9Z+sFPqHoFT7kjrm9QnpVPjXs0b18BXQ+FFETPn7tMb7L3z4+kcrQPS9lFb7sFFw+KP5UvVVekD7yCtw9esonvmaKyj0oOLi84POgvVcBrj756YY+wxCove6bGD5aCwO9HvzbvTRieb6+EgE9Sh4HPnTSd70Rwik+vakfvWcs272JB1a9rnA4Po/0Jz0zE/C8x4sNPrQnVj5ymDQ8umefvZvonD46s8o9Nak8PbCT/L38xRe+c6L3vVNl2TlvAPQ9LwD3vbwxpT2Y4s69qLUsPi3B5T0wC6U+DxI7PTFVAb5rMEQ+wLASPlXbLTzB4Eq+gOxJvniLHT4cwIc+kxlmPQyJQz7aFMu+pr3ZPUQLbb5F14o9cMKGPd5h0j79mqk+UmjwvfSLM7wGUA4+A204voBTTb6CGny9MHrhvG+Uqz65hV0+8tElPvFSrz32v5U7i4K2PdlgbL5niP49VV6Fveqb3DguzUU+NTAHPn0zuz2m2hu9WGqvPftqVr0rsIm+0LSZvhqfZr3l5Ma+0SCkPm92HD2oQTy+VyO6uiHedj6Qab2+wo9IPuTp8739ET0+ftCaPvJaLD3+/6S9swBxPsmMNTyN8Dc+0XerPWjhyr3FUrS+JgeJvoyGWb5cboy+WU7nPVoxOj2hW0O+tuY4PfXiYr0p2wc+5vWcvEaXjj76zIg9julTvqwsjb54oaS+RfkMvpWhg73E+Oe4BmhBvairW75p1cu9QQNuPhCXoT0+4ya9mVTFPZcE8b3y9zg9lGmQvb0N+j3Ydy4+D6UiPmYxDT5hP5k+CkOCPjFaAD6YnUu9X05RPVDy1D2s02E+ABrjPZAIFb1nMi8+lToTPrR4ez64Tgs+4/LFOzRqQj7quSm+BcusvlVfHj2idgw+Dc5LPuTYML5T7je9IOwavX84v712PLO9HqEKPpF3U75GqMa7qsqvPY0kGL4/PMQ8Z+xyvnchqr7pSfW+ikuAvgSk873LQ5e9Tn9ZPv/hij6+4gS+ZS6kPUTlET0InBc+3inYPbEOQL4+r4a+HGsPPvPD/T1YFyA+Yir3PXSyZ7wf6ka9bO0kvjU7dj6Lwvu84J9JPlhavL1s6iY+RdEvvj4WhT4LQM48Y5NEvgnchzy6qSk+ZyHMPcDURz1FVSO+MERrPhTmL756SBY+OLeLPQkCgb4Kb/w8uf0GPuA34Lw4Meq8qecfO8UbA77Oubs9+x26Pqw4OT54U2u+tVziOxqDqb4zadK+nsCmvkiw7r3tOdY9Al5pvjVI+L2WARO9Sy2FPpo82D27yM69rlh/u/Qblrx0Sao+9ZB7Ps8VOj7Mz7W+bKHNvqBzVL7sSH6+u5lEPqjzDjyTIOI9l4rfPf/tCj4tMp6+SrjUPbrngj4lPzA+aPehOuICZj4EX1m+m/9uvmvHkz4R1Es+K1twPoENez757aO+S7MbPk1+Ar5/K7A9aA1Lvn9RVz7zeSu9q9tOvrCrCr3B6DI+oKckPjMVgr0oFjG9u2iJvhzhlTwcWKC9W/CcvqYrJz5cD7i9b1qRPijxSj5JZq4+OhkJvhpbML6YNhI+6GsBPgi7Ur4XQHy+RcoLPHKucz7EFbC9+c0iPqG02z2nCLo+4sB7Pjx/hb1iz949p3YUPd7Dhb6XnXk+N9rJPiFmIr60xT0+/N7mvTMvoD2Vsbc9NxyCPipojryT+9e9zLpiPhvdkD0dvou+4UyCvSxBTL1UKY++lICYPamvlz4/pXY+FGUbvm7/YL349qI97HzxONCnp72T9xw+L3KTPuZLZT7KsGg+JfQ6vAPQ7D1wbS++xHNnPQ+IVD7WmVy+QQhhvSa9hL4tTJU98aVmPu40Hz7N0hY+GctGvh8IIz6FdPo9pv/FvTLRPT6RWFM8bzSPPsZJwb3IR2M+WXK/PSZdxLxrYE6+qXf8vbK57DsEjRE+CrCePeO2tD7snJw+UmJbvlof4r3pj7G91RKxvhZA5jx9IaO9f9kzPp3VXD2kQ1O9kXyXveCQMD7rfoq+eWqxuYI9IT6dumA9tEJDPVn9Kz7SnF6+igMdvnQ3rb45lI8926DivdVUjT2d5kK+D36tPUheXb4iHT2+Lo1YPvyaY7630ly+VCP6vVUMAT5zSgQ+BX1jvpLkNz6IUR6+RHgmPnRDNz6ydJ0+6q+gPvHOHz7pI3I+zfAfPjm0Pb4XfDG+j4favXe6qb37awA8cv4vvp7mIr6HsxS+XXuBvuv3vDy+eDA+or50PncZM71zeju94VM/PiBq2L2pmrA9+fCLvk7AwT6NXZk+LAiFPhw2Bb7F0Ke8FxSVPTAKmb3RRFw+zqoUPpfY5D0w0bc+3AN7PuSxjz0kiEW+7u+pvaCUXz20jcG9oUNWvphok7woRYC+l4BVvrvKR73zsU8+K0FGuzeFbD5QQjy+djfzvCRGmL3z7xC+1pVZvnoXHr6QLi0+X3JNPohTmz7gNMk970uZvJeJubzbwY0+XUiWvVZjnj6BrHA+BfJDPtFN4D3iP12+h00yvui4Cb4Q3So+HBWhOUGUjTw1aJS+VoRXvmarBLxex4W9gW1bvS0izjwqyxM+00YfPaOGCj4jVIA+cUQPPiw1yr65B5q+A6fDvku4+b2NDVU+lIoNPvM22r3h7B0+wWe0PetTyrz2m4s+34aEPvZZiz6ywXu8QCXnPHsIVj7UbzI+9F7+vX86Cz4tGbO5/7YUvhkkRj3CaVm+LvkmPWUL2jyi7ZQ+o46SvkBeC73s1aE+1w1YPts++z3vfKc++CZYvnrLKr4AFqq+uZOEvvXX2b4PiYM9RfZgvlciFzzN9629YUWiPacAoL3KO0y+Efxqvnhld75YY1K9DSjJvd03H75z6Oo9iDXmvYYRtj2zNO68JN6lPoQHuD3gLH89cF9jvl9kBj3gLaS9IAgovsPSID5+ZV+9eQi8PVBqGT6A8Io+StdUPofZYzwzy9c9yNeqvUW3670GzmW+SkZEPgbg4juUBsu9eIesvftOfD5M1yE+u+A2PUXAdT7yMS8+a5s2vm6MBr6BnIU+aXSnPZOAmDxwDD49ilh2Pf1VV74igw2+U96Zve7Jl75VSOK8rKF7vRWphr7auie+qoinvJ5dgruzoqy9Mi9kPhh0oL0sZ1g9XQCkvvpswDr68Oa+m0nTvtuVMD7SeMM9ACsFPsDFpLxFQ5W8J2C7vvzsiD4Q5AM9W87evSL4Y75FkCy+MyB5vlu1tb4otHK+oGVqvhpenT2dF8G8FrOZPrDNKb5gSiY+BNyxPXMnzT68V5O+y0HMuRuMR76Vd/c9StqiPFtemz5VJWe9/ya+vf9RBT6+JDO+YOv1vSnhlL0re6C+xWfGPe9uB759VnG+8hcUPtSLDz7gzpq+eD9ovsAq6j3JmiU+g5EbvqPRnL5+kpC+AKCdvlv0Vr64aBe9nXfAvemm2L3AT6Q+P0V6PjtZyj6FwrE+iSZXvn7pXb7wty89ymf9vXbLd71AAy++7Ah6Po9Qij4tlxS+eqqwvlubBL452a28f1kHPjVEQb7aQKg9mAowPqWtSr4lEcC9aBI0vXj0cz7R5oI+giTHPUhBtz7pF8O9Dsi4vZxiwL1q/yw+rKShvjSZIDw+zlc+qptmvka8Ar5D9BW+8L8BPnL3Hr4gOIQ+AQaCPjGvnT5X8Vm97+sROXMshL0T8vi9kzvcPbh0nTwLFS8+mDr2Pe+fNL7zUn48SkJ2vsQ5Iz4/UDG7rnOsPZkwir68bVI9S6R9PcMf5r3HPig+WujPPZ95O76/I5a+HbjyvS6T3r42LM++O9roPWxksL2sJgc+JmaPPHE+M74dNZm+aU+Pveabzb0xaT89ejaJPvtcgD5b2/a926FavUB8pr7WsS++xamgvtgOP76nrEs9RhEnvrEMZz0+dUq+CZtAPmPB/b3q3yc+2swjvpuOej1BJNw9qo6MPmo/gD4Ahqe9uGt5PmT7cL6JUQK+0nezvISANL5KiFe+LZlcPk+hbb5+WXS+WU3GPVZskj0rBgI+9y5fvDbsTj4Snqc9vTUiPuOqDj4S+BK+3KjVuxZRcT7NlP87EL9IPjR9Yj43lB2+gJjbvbVrg75lcGS+57WCvIfROb5Dio++v7E4voN2vb4PWKS+XUS+vkZzmb6G5zC9u7p2vkoxNT4dRq8+3+x9PqF2+z18wrw+wVenPhigvL7KNBG+Qcw4vpEOFD6XJjK9fv5VPumgdL7FQp49tKaJvpIyDz4j+CW+djw6PtzAHz0JJxE+gokfvhlEXb2t23s+09NlPk/j8r2A6TC+j5MyPnDvGb4JnOI9z7cHvTD8Vz6ksT0+ba7hPTnlDD5G2Aw8SOeFPox9cj6RcKa9lI0xviAyIT7RaIS+Uhh1PkvpWj2eFhA+M/RaPR9JTj71ECS9l4jZPZgi0L4T68y92pQBv4Fuc76ehH0+92g9vS4DPD6qYVM+puWBPlKHdL5PTNO9HpalPUoqRr5MYkm9Xcb3PW4adb4BC4i8vDp6Pu0ni708FYs+339KPtr1Nz48gOs7GHpQPX7hi73+mRI+picavj2YBT6BL4A9Cvy+vetTYb4pD0S+sTiZPkjunz7RdZK+hMTivtwGz74X+bW+GTm8PYTyVr0kAk++AvmkvfoSaz5Mhh0+1viPvUBFBj4Qn2g+oC4tvqWwr7zsbhW+Z7/ivf3jXj56Cj4+nTSBvQSWgj6A5Z++ooolPu2Bn70bbPm98o5LPffAzT6+0aG9k0m0valWsr6va3q+m17LvjJny75LJYe+5E3MvkOVbju5QRg+6YaFPo0vgD4HZak+iKFjPkj1uj74zb4+mcCFvq2coT1vymq+vngvPb8SR73NhS++9pxGPmE+dLsM4ok9zg1Cvq2zgT6MMaA++4GXPgsaiT6S7+u9xc8Mvvido73mNwi+qmsrvDB7V71VDjC9A4ffvZxFCj0OgSY+iQE5Pt9wWL64qw6+TsSovpNii7pOmgQ9T0wTvQ3D/L3qzpo9sr03PmBGi77mQMW97XZTPU10yL0PrYc+Hdc4PHOpdz45DES+S0X+vPfiGT7Ci3i+RS8iPl0enL00AXw9Q6x+vZi2gT12itS9XArWvQDJ9z2EjwO+6uQJvrlaAT6z9oa8iw1yPkRuGL7JgVA9ve+NPohEaj1OGsy9HpmRvFIIKD13014+PggGvj4lQL7AL5g+Yuc0OxNzHT5jVgg8XdtbPhpSrj4sm289Ml1IPlGGBr4C/Ji+/wgQvck2Mr7pYDi8G00dvdJ3iD28azs+nec+vvSCkT0CWXI88HxdvjMK/71maDy+PWi0PcpNoT2j9Yc9jRC5Oyk1hr0Melm9c+PEvekhg76EjiS+1CYQvsFbXT5+Y16+rb+NvcQybr6hKtK8gJWgPffQUr7tQbK9EuIfPi9BBb75Exq9lN/GvoamTb18D9m+TfbxvZV5jj3u9X89YKzwvZM3gD5OLG2+17QaPnQaZD7bcC++vh64vbjcGb4ByaU9VRWOPvdKIz6/rH6+vUVpPDNNlDzylrI8ye6Hvt4Zlj3OWRy+1iOXvkbjFT7MSJY9WdMPvvjoyL7L1Ky+GBZ9vbycTDzPA4M8t6SVPBCrAr7DoKQ93/eGvY+g6r3ghlw9OGqTPq0Tkz5hjb4+ee61vvOREj7HyE8+vRiYPYKktLzDW0c+MJxpPdY1y7xtcB++2uEWPjcy6r0ahaY+c3E7vdc2pT0U6im+qISRvl5BULxjVNg9dEi6vcGDmr5twla+l+VIvicTub7d5vU8KQWqvpd4Ar7wgzK+vqyBvhJFB76tNpg+uAQgPWlPyj7cx70+vU2+PiF6EL6PbQA+IiZBPtPwab3YhtI9EXFxPht+Zz6YI4M+sK6tvm3k3L367Wy9k8ipvsREEz5+skM+6+f+PIiOTT5Ax1s9r/oXvlwy2b1xb+k99/YLPt4UPz78gZE9OENzPnxZG75idc08r3WBvgYTvj29RfO8XAe4PuSWNz6wuIO+KvSVPHy8cj7w7vc8N+0tPog4hj1qspK9lgXgPK/f4Dwf/2s+if1BPSLN3b2Ug4I9XlBzPm9ZZTvyLk0+uRabPgRj172BK5C+Fj9mvpg+Uj6F5Ky9C/9EPjdPPj4XAs09MGrUvaNtMT4CBi2+RQktvqRrMz6rtSg+wXyZPmmb4D1KwU6+aNhWvYQbmL71VTm+EhfHPCm93L2cq62+xDdFvjtxYD0JEu49GKBLPISsdj7Xz1+9iwArPo8Qgr2qPxO+GxMEvgNtob2XNwE+xF8GPmRhQj6m7/M982I9PgMTZb64nmg+JpsHPjlri75ZdgG+AnF6PFpJAr6bAq+8BYUAvj0ZOT6EioY+PdOSPhreRT7kfyi+5S1GvqvQHD7HzkI8tlfPPUoiWT49bdc9hjudPaYlVj5spXe7NjjAPQ+/jz4GAVQ+tww5PqA0Bz5k1Dy+CzkjPvCHr71rNGG+NClrvKG9Lb61Kww+8D3sPYFzlD5k+Ls+qLmCPrxkA74HCb++oHvKvmRJH74MH6O9RclJPrPaCD5yywU9QH5mPjwJ3T1CHLS+OMiRPdy3YT74/v895HGFPXJX5LussMa8WSGqvWKEAz545r6+6zsCvqwdg773C5i9289SvW/GiL5hQNI8R/L5vQ16gr6sHyM+GhQLvlNIVT7RoPw9o9RaPh5Hnz5x2Yc+6SUCvTS9wr0lKma+YfGsvetruT1fE6+9LZTSvegRgb09WaA9G7KzPr/GrL1kr2k+pBFYPiCYRb0NmTG+R35WPl2QqL3XBN09UlYKPcJkn728foW+OXBQPgGaJj0adzA++mB1PlicGL6oFFS+vBlhvm5xrLwApkg+GUxyPgcZLb4Md5s+7emNPsG3Eb70sIm+zBC9vnU3P74CXU2+SqdzvhqHNz4K0wq+iwDtPA6ZBj6nKWi+8+nIvLA7WL7i8pm9vUy5PQlHmzw0VD+9HbIPPiw0vzychbc9PSR3PpxJhj7rJ2S6zPoGPvu4Zb5pP0U7ff0NPE/zmz2tQ6I95E7UvHZDsjw6uwk83ZpNPu+dh727oy0+0cWFPkUxPj5hjnc+sLd+vOM3IT5mA5q7/w8/viRVc7wmfL29aHdiPduG1Ls5/uk8dWdSPcAfiz7Apwu+HVqIPsgtJ77kHbw9doW9vYCNt74+KVK+y8eBvnbyvT2K7Ek+UlgePr9PoL52GIm+jaCbveARGj5Fgs29cBnJPPCDAj7Ytyw+lel7vHcWb72tTIc+0k3Bve6DlD1zcyw93hZLvdJdOrxRup2+Krm7PhGYT76xwlQ+0/gUPsMiGD5gaVy9Yr+OPmCGmD35A0A+KfAzviO8sz1sFyc9ZZ/UPc4kcD3xxEe+8DpivhGXZT6b+7K+hi/dPab0hz3eeBc+sVymPNDwmD70oJy8YFPdPH3iNb5CB0a+LeOYvu+yBj4j90o+CBKbPcKqS76sD3i+2X9dvrXJ7TxQSwcIOBLSB4AZAACAGQAAUEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAAQAEIAZXFfbW9kZWxzL2RhdGEvMUZCPgBaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWrDJPT6K2Yk+BCJcviaStD2eXWy85nkBvmzLsz4+8JI+Og7KPGxH1z2cAxu+lmVSvq4jKL6Vt5Q+QotXvu/mmb5cCpy+BcL9vS26nT6edrA8pPdGvjoSVb6Cs4o+QBYovsYESToWnTY+0oSlvJazN773BgE+2wrGPdzBe77/EgM+RqMRvRKkd733GG8+TORzvHi8Pr2dRXE+2a+XvfqhvbzLPgw+ETpdvmxRCz7Xuoy+S6rdveRlqT4vOSk8VBA0PXDrXL5oCJu+VoUCPqBnCD4AWR4+KEcuvmYuJD3o1Dc+aeubPWrGF75HEpQ9Ru3AvvSOwL6R5bQ9FD2PPd6nsD6VJZQ+6GnaveHWn77WM6I+j6mZPeyu5b1qWCu+P7eIvmjonL53PQ0+O+HBvS78rL7/ROA9jGpsvolviz625LM9aDFGvSzNIr5Bui+9wuibPuIZMr4lND6+bnwtviNL9b3f0oA+6oAnvoJBnT5ZG9G91/6RPnGDIL4mAWY+GBbRvVBLBwi5HqfsgAEAAIABAABQSwMEAAAICAAAAAAAAAAAAAAAAAAAAAAAABAAQgBlcV9tb2RlbHMvZGF0YS8yRkI+AFpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpariYKPoAO3LxFWQa9fGwruyq/BL6rnIi9gCMUPSzK/TzaY809gUYbvbacsD2aoQa+al/6vKn/7z3CPO49pSAovT6zp73SdbK9K+QWPsaESb07sBU9Pg+NPaXjTj0UQ9m9/QIEPUbghz1gcyU+6OqivYlthz2uj0q9x6itvXw8xTzVaVg9eLisvGff1D1Bh3m80J/yPPxYdzvzuog95jhxu0CjWr3mJDA8BfJgPejggr2qJS28ROfMPU4YqDxGmyw8iCkgvJm1JDwovfa99hYtPfmeWj6cIEW9MLjOPdfqwr2LbVG+vSKpO3jKK71iqSq910AYvW2OhLz5Kh89HNmUPY5nvj02GqC9Xh0CvVOICTyL/j29tOBjvvgOS76E6dA7iUWjvVwiCz6c4BY+JC8JvcYkdD3qB6W96hBZPbEimr18B9Y9jUIVPeaqvjzDH9o96q9ZvaXFhT2TToI8TaHCvQZm9D2rasC8Bf7ivD6zGT1PDMG9Z1SKPRS8mD30HLi9YxOLveK3J74uqKa8pdmtvUiGzr2ZFQ+8m62QvZ6bmr37I+I9CmqmPRZzuD105ps8a21DvCPijbynANg9SelfvUwei73CZec84UbEvXOI7z3kGd+74jOvPZ0PwL38utw9AHm/vR7IvDyHAus97S2evcfntDsKmTA9PhusvaMYbT5jDwg+LannvUMbqz3Mz/c84nE/PmMQBL1LEQ0+64g5PE/yUz2M1dM9PBs+PUx7yD0sIX092XyovVzvG74h0K89RJSQveW5r7uOVQ2+9MCgPWzTSj52FZY8cDORu6hfm72bBCe+JDFqvYGU+j1DF6U9axlpu/aEVL3li867oUQmvhmfFD1qJpY9k0jUuzfyCD7iVqC9YV5oPNhbDT4vifU9XM1/vbd2hjxbdSw+qZlWPR7NmT2QtY08fBmHPam9cTwSgxM+pS37PdUu1r0cVws9SzLJPVUh3ztRU4I9MEnWPTfNAD5LkAk8Phy/vckGvbxAVdy9eS8UPk3L4D1yUTI8gXuFu3GlMb6n4Yo9hjEXvqc+QT2QGLe7dUGCvhA+/LxyjuS9SNluvVzqlb02N3W90Iv0vGzgvL0k8fc8Vu7pPMPo0T1iaKQ8aPnivWpgSTx4Ig29TbQZPhRxirx9gXO9vdKXvS6Xoj3PEWe9EiUXPrhsGr4Ypfs8vKL8PAMEPDyQPlc97bOjPNRaq72n+SY9NrE6vXPZwr2BncE9ehEcvrB6iD10hIK9wz+Kva4BnT3jEmc9WPqZvbnjRj1rpqS9vkhfvef8Ar1Biv+8Hiagvcd0g7yh37I8cS6zPUpRm717QJe9e+25PRyI2L2JfLW8Ecs2vPdfuL0u5he9aPXbvJvXRr4aYQI9fIOlvMJsPL4EBKO9mHjBu80HZD5dFik+3G7ePSqCuzzSkXg6WvWlPX2yajs78NG9Mk9ovSEF4b2UYgS9nj3mverekD1NGN29TBk5OVkcqjyPt4U9atZTvbH0FL5ywLQ7X7XFvS0WRT3j1Ry+XbubPXkffL13P+w8XDYVvuaNaruYNHM9yqDQvCA6HT0nXSq9DPn3vV13mr2b+pq9WWjcvSxhD72cjr29bnHLvc1zvr3+tqW9C1urvYylAz4sEVY9u5GsvfcOGb5p5PY8PF+ZPSqw0r1b/3S9ZSfNOybFCL4ARLe9aePuPVQ3t70xZIE9S8JcPTxH6b0RqQ08PN4LPZDPS70ya5E9UwtTu8Wt7Lw0UKe8t4JfPSdGYD3f8cW9C1knvX3oXDzwB6i9izsGvcjFCz4KFY289TMvPa/Gnj3FVWm7FJw+PY0H570gf2M9Xui9vZ7iM71T4JE9EqgBPteVrr3RLfs9gb2CvVb+E760+Sm7d9gOvYsVVL1PG9E9hUiQvdiUUL6oOY68FnETvP1TFT41XZM8KZeePadlCL3hsOa9HkSwvcBxjT0sSn09zC6LOyx3e72bjuC7kBzVvc0NwD3AVYW9B5m/vblAC70+HKi9F+qhPSXnub2BGXY9/l2NvTi8W73psN08CxxVPVCiEzyElwk7Zum+PdUFwD6Bzj2+50yjvbA/x7251My+Wg/DPpI9GD4sAi49e7olvVfvNL4jM7S+M5IQvoDeaj5TbJe+kNkevWXc5726JKu9OTquPk5c2byXi6m9nsWyvs6usT7Uxae+4IbaPTP2kz6/FUu+XS3OvsXSiryRJOc956TgvQbgRz7aiCO+CCCpPapskz2o/4e+DnRWvrX6gD7XGuI9Zj1+veAO4jt9nZK+wYGDOzVjZb5qWqi+rPGlPgz3Vb72C629BWROPONQOb6D7d29NHZivUc1lLzznDW+dkLivai4pD1I4IC9gUmMvuRzJb7Cf2m+MmjqvZjljj2Izc88xtLOPhPczjtHQI+71jaTvgs4TD5RcXa9H+DCvngBM74akNC+cgyVvjedRz34VTa90/bQvR+G1L0rj16+2oXdPVDsI764s/q8qqhQvrXcKT20cC4+SW/juwEwUb5Yb5q+iriRvqnKej5/Txe+k5RtPVWYwb3XtTw+KWOivL71kL0AdV++vmCMvfTQ072t/tq8zN53vTO1pj21lIQ9he9zvQwx971du8+9CGZvvaSPAb4i/xy9wkzPvNSzTr7X0iM9RrXcvIWZxLxtoGC94MnzvXHXZLxAa7a94VGLvGeT1719LYW9GhkGvNG5Cb6RNlC9meYlPdEjXbxKmVS9BbsJvc82iT0LDiY9792kvQy61jzzuJS8Cm6CvTzg4r3t2bo9vH8zvOBZVb1VVic86KbyO082lL1QGOW8rYcnvgcUPz2N7bm9UVgBOn2qa70lS6S8/aGHvTQVZb0YQBw9E9OXvb6XLb2eAuI7S/zDPdPw4b2XSMI94eejPZtVwDwOSpC97hdCvSWcTb5RSb64K1PtPYB7Sz3PX608VoAYPfaX0z0wELA8MAvsPdFpGb2B0as7LE/AO7ovzjtP6bw8iV7XvLuhhr1a2g89RNJQvLLRlbxyFMK9lOwNPR7G6LwK/xC+UjrEvBIWAL0cdMC9XdSoPDsUxbz5QbK9DDBCPY1muzuYjzM80SY3vvBhNL6T0ry91vXgvXKb8D1BEe08S42HvQyHlz1iKck90FJOveEM0L0Zank67LeTvVCAbL7QDNA9Df5RPXpFhD1nieS8jP4kvs2a1btf6Xy9wEsKPsmSxLxn3Ae7fOW/vXOWG7y85gC+H3K1vJ+YL73odyY8pJZsvXxvh71gORm+CxzJvaY1071T6AM+klesPbtpqr1xYVo8V8SNvHKGDDw+r7u9kt4ZPdSnDr2QDBy91y8KvQVBKrzv/ge+kAk7PexvNbxovKY8KVWJPKtAqLyE10q9mWg5PbaPw70NMa48XLgxPczerL2z1BC9RTN0PZnTbzxe3Py9CF0+vHRNTb4aAUi70yOCPWui/71nFhG+hieuPZ87kT0u/yE9fc26PS6QP70I/1S9FcBZPX4rdT3zs3a9bcKxvSsAcT3PMow9G5GCPeP3Tz0VKEW9PbVTPO3427yJ2VY9Ku0TPSiswb1efYi98C5LveulNTyAkwO+u+wIPlwHXb2/67i8GWAaPqqsUD65JAi9QvyTPbh0oL2FL+M88tcCPmI7VD1+h4e8tMKYve6mij3Odfy8oCZtvOCAOj7ZZA2+afrTvSHP9b0un4G97cNqPkeA4z3jq789/e19vUEmbT4LMtS9/boyPVtqgLuLRJk9FafEvQY68j1k55Q8KIvPvTJUCj4cyI+9PKJ5PdM8YD3VWiQ9jol/vcyQST4wjRg9wOFdvWXZ4b0EJTE9SrRNPcuKx70nMaE9DcV8PlQDU71e+WS9cEqJPalXF76LUcq8LCrSPe+5AD1/hJM7nAVYPVG43D3EY8Y9LAARvhYn3T2n5vy9PWVLPPqdgj3ktVa9mF8KPvpIRz4azTG+vnQbvokTDjxcbXW85YMXvGj/r71S23K9nz8rvjgtIT3MQ7G9kGgIvuFMuD2VRSs9K8ILPo/uED7+Vsa9x/GRPW5E4b0HOMw9CpfJvTENYLlkqLs9055IPfE/Dj66Xda93Nb3PYYJAL1/S1A+pg4kvU4TP71Rips95KjvvLiTbr2+lcw9XG/SvfxWij2p+qS8NbEkvlsn8LwUHgQ+LZaavWb+cb3GmWC82/WDPBtnNb6haNY9yNh7vAnw+Tw39VU9fsUlPMnTUT3DjD291ayOvEYPtL1lhZM6jB6iO1dyzT1KT4+9K3eWPbdfCb6X0vA7oTKsvdP7dD2uTzk9S2wUPW34gj1KnYg86x2kPJP/H77HG+c9/zTHvEWj6L3JYYg9MKC6vYRydz3EdYO97O4TvmeWn73+IlK9vGe1vdEh4bycwTC9P8hDvX1Tlb0ejUk8neQXPfCKeD3kOR69sAGoPatv5D3fqwY+NmzjPdijir1hzKe9VYiPvaJN4b2W3Bo+cNxrPW+/GL2QCMW9FEmHPXTd/j3/98A9QD3lPTTs7rvKwXG8HysPPeZlkD0i9vY8sXjivSivJz1E3ME78TWku28Og7zKi1K9bUC5PdtZWb3Scq48IvyzvStD8zyJlS69g/n8PPB72j0Cjxe+ovIsvaw9Wz2DmC49tn/PPFol2z3/k0C8Bj2+vcecNz2NDxe+LklcPu13OLzjmNk9Pzggvo3ncL3JxAe+j1UqPcRdOj7nvBm9G3ucO82987qkRBg9E6MLPubT4DukqP28HVkbvUq12zyjiQC+MZwXvg4wqj2X1wA96SppvR5BEL7/JAM+RIPgvObQ+7oY55Y9NcoqPdWS7j0zPxi+5s05PT2ymT3KB3u9rYGBPRA0ar1d3ki8hmwdvuvZs73Bh+C9IopkOWF60TxF6YK8CLG9vaTU2r0oa7G9dI2uveCRr7zH94m8FHfGvAsBsT0qoDO+PKQovN9GkT2LG+e9aXf5ve9DBj6KkSy9q0sXPGoeab2DFo69GO+/O+aSpj1NFhC+bWuQvXt1GD1s8ym+SvDcvJrJ7rymD3k9bAejvSvfmrsUcYM93F2evU8ier2dIrI98JENve9lYb1aqz68DXiVPZGP1jzxaIY9WJCBvUSbFT05+TW+mtyyPByCEj1YPg28RkEQPaWo0D0a1Wk8dK24PLO8Nj6HSgU+7gw6vehZ0b22HHG9aPxLPi0tbz0bG7C9nzY1PkeLxD3cRRc+/OGwPfEorryCBNe9TpYUPcFNJT1x2+i9BVfyvckPrbxO1pC9/ZL5PESF6ryy3LA9UNmZPSm/wjwEQyQ+fGl9PDmQgj6LRSO7PIumPS0++Tzu9829cK8rvM59Izzmpoa7X2JYPIDriL1R/w+++CL9utA30j2G6p29YHFJPsryaL2Aluk9ArMZPd6utj2sYza90ezGvdId+72p9IQ88Y9Kvd2ugz43KMu9tXmhvaqeTD5AoGI9TLg1PBxOLD2CydS9d1C4PNVUCr3NMMG8VaVFvXQLbT5Ui7S9U4SMvLCy7jyygQg+Ap+AvWuyML7I3gu9gEoCvR3yKT45vMo7i2YBPY6EuTwxDLm8k2KdPfStFbyHANO9SvP2va3T1by242u9/RLgvUfnSbwY/xE93s1cPeS+vD2ZdL89okSXPHLqX72Wf1I+zgwuvQs5dD3TabU8qrVdu41K+TzOJxe+yfi0PB1LM73mXSC+wA4VPQ8qQL1XauA9WqUEvuOGw71gUM+8iAF/vcMxqbrF1qo9skg4vb/vhjrdnKS9K1cBPslj473fuPi7PKV+vTIh3j35Dt08aJP/vck5VrxBXxs9fTFnvcji7rxpKbI9jeViPG7A+j2oHJY9Iwy0Pdr0/jvFAXC9fpikvVHQRz7uAPO8VR2GvRDPsb26PzG8RotyvZgngL3c6xe++c9/PB8X2L2k6WA9hVOVPXy1pL2Jq4y8zKVevPOHAj6iP0m9a+TFPfllz72IF+q9lwrlvQrOwLzK7x++S+yIOmVrAT7esC89aLdDPW0yCr7P7Zc9qrSLvfSdIz7PWg+9CrEnvLYG0TweBli9OBgFvkMl7Tx86Ms9EG02PTTJu7w1Gc48LWgBvBVFvj2dfSk9OlomPSWqEjyW1cQ9FiR1PZovMT3mECg8t9TUPCdbNjyvkBm+N1/iPWHAoT3yoci9C6KSPT7ThT3kBdc8LpaIvnekb72yEzM+wQK5PXTShbwPUzk+uZUnvhAMCL4cjLO93FqHPlQulD5vE8Q+t8GRPuB5or1CZ4m+bri0vR/t2j27DA6+cU8gvueGjT6OSxy+jTwMPiKYWL5pJCA9pmAmPnALOb6t6tk92NAtPnmgwj7wIi2+6CUAPjUwR74yVze+8IGrvfWGkD3PBRo+DU0JPpjbbb2b8kK9xMKDvf4EvT0AsRg9rwEGvG2XtruhIWU+EpQ9vvDSqD1HV4y9vYIHPnQ/Zz0LWZu9vMClO1TbAz4ksnQ+VCU2vg4BRD5UhZU+smahvdPY2Dt7ftQ9yJgrvRyZJb0WXns+v3f0vX2WUT4zr7K9/AcovXxGK73Z9PM9o7xqPdkjdr5nQio+i+66PfW6nj3csDq+r2m1PFrkiT1Icxg+J3NHPkmHFD4vqmI9MNoIvIJPBD7CuZc8LzT+u7+LkT6eCAw8zhjCvKXFQ73X0pI8MpmQvRpsir0yVyw+HvG6vT+Gqz2Jr7s9aWzqvUSR+TwjrOm8mhpDvUANjjyklB89Zzp8vAeY6r2fEQi+fZckvWQs5707oZI98IasvSmRIbs8qjA9Q9msPBfWUr3mwBM8PPmnvaHrmLsIO7y9uMNGPf03Cr7uaU08AYudPdDpKr1A+aO9cq/nPeedS7ykX1y9KGbePV14uTy4h5Y9IuF7PTdZmry65nG9G9KPPSVKGL57ydo98qmAvbZoXL3x1rc4840iPHyJtT32Zhi8U7PpvYPjZ72X+gG+2DqQvaOHC7366xw9lEILPeyMhb1eP1K9dajXvZdkjL0lWni9DkGjO8wtpb2S0mY9Oc8IPWzNo73aSVQ9zRXUvUFXYr7WFLk98DkMPgjBEr7o2FW7wZIqvN3yXT7oO/A9aoaNPCN6DL14FNm925LUPVfNqr1o1QE9W+4+up0/ij253t+9lWeWPW8E1LxthbU8IvPbu23sfj2aPnA9v4fSPcqf8L0usGG8rutvvcR1ar23+oy920ugPfs/RDxIkhk9kv5UPb+ThD07ZZa8cTpWPWeAsbvFfzC+JinuPXyRLz27FWS9L1zxvKZJPr3chHa+XcSPvVyUxT2tzzw9cRQVvdHatr1672a9q0qEPuK4lr2+duC8vpenvRm01T0FXNC99hhfvRisNjs7vWu8R4G/vRUxGbwFO6c9aF6cvY7oBD51Wri9MfQrvRbiPjxk8429VN36vYvBXz2xV7k9jb7OPbSO573vRoe9GTKlvQNpW7yUbCC+4KFNPUxeAb5JX168zibXvGto7L1aUE+959eJvViMKz3I/aC9e1nVPPAQhj1yv7O9P8KMvb955Tw5aYk8VSY7vWEG2D2j+rQ6YjFePvlr4j0Ojs+9lWYfvtd6Jz448oW9kzXVvQt/ir0Th4K+2fX3vWCUsT3+rSm8kpGNvZt2QjzMX7C9xeVXvaTYtz2Xx0y9u/OFvXKxxTwhOdI99UegPUGTIj1Ko+w8n5srvvivYz2jzvO9gpQ4vckdYj1Nnue9363nPDrXVzy+paS9vYsIPtsCYj5XFPe6h9K5vLVa0jzc8Fi9t6vJPVaGWb1NBre9RdGvPZdtqr03ete9DZe4PKCX6T3hjCG+G6iaPY/OrbzkpAC9vqMmPq5yTzgMCku84n/2vTyCMz4lRsU8wb24vIlRWT7IUB88aQCLvVm6Oz5+iiS9T0qzvebEGj65QIs81msVPX2c9D2D/Ae+lqSzva27Vz09j4Q9p1d0vVhzGz1UvTu9rcDBPd8HiL3+5Kc94n2vPaSTgD1k16+8DDopvY29Vz3jKii9Y92EPS9qhj0P7A6+WwgKvY7pET5GPOS81fGcvJSgfT2lSJs6P+/lvcizz7v9Bbm8dtIyPTtFVT5tJtu9Lif9vSSLVT1e1nc9EyN/viHfP74abIi97IQnvvpm4T274IW97hTCvTvc8r3jByS9ndevPU5xAT0+rem9andtvRgrvr1jzuw9QkYNvka4wb3dXOs83Qdyu6hPLT5JT6c9d29SPbxAaL22dCg+XqGFPO+ghz3ohdG9sVsQvlV34L07tR29ldWbvOTQIz2NHcy7Z/yxvCE9GL0SJPK7/2icPBE+vL2NJKW9z2GqvWRQgr04Cpa9UqqPPZIEyT2HkJ29vHZcvKImq70uuKu9pCqgO9Q+8b3OMN49dmanPUfkD75qCFa8NOa1PXkVXL2MO6Q98ol9PWxudzwmng++RzNBvWfxT71Fnw4+6LBEPfM44r0dElC96ivevf0+773DiDC9YKmIvQ6YqL1SLH28QAlsvXU7Kbu789m99S7hvf2btDudyw+8Bb1hvclZC74YF9i8SpZkvC3VBL2bUqq9/5NnvQWoDD0Nj4Q9mmT1PB1PnL18Wca994YWvYeSe76z4VI9qEQ/PXW0vL164gS9FA+XPY1MED7dy/c8SQiPugU3GL0M6tY8qRV8PYmH2j3ze/e9+ooWvmhBTr3j98g9dv6rPUbrVD06jOK8Ij0WvCvmWD2NACC9ZWDzPD1Yr73c6Ny9vT7vPcI6ib1r4Q6+j7JmPRjqWT0P0PU6QaL/PRVVVL7HMwe+0mYAPU9NhL3hSqm9qoaevvETtzzOvAA8VGegvNti2j0CRmm+1RjsvTLNxbxHDE4+dqjJvJ1VZ7101O69Irs0vpQd6L1roqW6z2yhPS2nSL2l6a+9Sf3zukkHcD4YNsg96jp0vd+PBz1Bimc8gEOlvBOmED4Dqw4+bhqQvCc0BT1q3dk91XEdPqVgDD3Y+k87HgYpvQOSoTy3LXU9ORZYPosJJT5DIZg9mHg3vt1Z5b2KMAO98nTjvRxwsD1k2ri8XQ1jvC41DD6YpRC+iRNbPLkChr0xJLO+xaXRPU34G72yPcA938QjvTbrIL4uqVG94MYtvtqVdz7u6Uc9bnCvPZ8Zqj2gtwq9NU1JvpXznDzMKWw94lYIvB/UHj2CxCI+UAjyPeN9sDy8NRc9Qg4vPdhR5L3dDhs+/rPOPZ9phj3LPFk7RoJPve6TBb3O39o94u+PPebZCD5MrYA+irS2PK92gL0J40C+rctCPm0xhb1+4309EKQavpHdg73UCZA+ZmI5Pb8vr71zxxs+A/9lvhx27L2guGi8KPtxPiZNlD6IwHI+7XlyPvpzYL4JT6C+ezqyvabg1j36XQ2+x5uRvtbMjT5hBBG+JtYcPkWJM74hil4+noijPtXH+73CYW8+1LYEPnPuTD7d/zm9zNh/PBtU5L2CI0y+71SSvWeGcD3T3nE+CLVDvCc50b3ACOu9rBxzvs+PAr0m2Rw9ac4nPlaDBL4wTho+gLDgvbl+RD4kHrK8/6d9PWfVvrz1yIW95oMZPle0ATx7XWI+7YEBvrLJTD7tsn4+3WyRPVnYsb3LP3u8ZvQaPlJpPD0dlxU+YMiBvVxyFD4nmyu+mCjePf3+Ar33xR0+vBDUPdftX740Ouo9O1k+vYIrdz5qNwO9anSePTwABr4Y+SE+1lgBPgkeGj72pRu+EKMhvhr3DT4PNjS+dPL6vUoTWD7epgM+1zwoPoiN8j2S08Y8/lQCvtIz4b2sD0E+4T2cvTByODyxvW699vrKvbB6u70INC4+NOKjOupJXj0NIrI9bAoMvn7YAL1+tTW8w3sgPqV7BD7zpIc+qwcjPikag71nxzo90R7KPQ+zYzvEK2I8PyLlvbQ5YbtreIa9NdPuPcIbob0x9do9UKSjPVVjE77DFIg8jwM9Pr2xFD7veWS6mqVpvcn05byZA5q99IwzPE4Erb1KVhk91BhFvc85DDymZ1c9qbx4vHxJYD35Foi9EnRSvSZdmr3jFkI+qOzYu5Ifiz3OK5A7xCWEPMWz3z3wUD08HrjPvfqkJ74pZt09kSO2u25T0z2NrUk+vKMwvX3uSj2eZGu7whIlPRLFNL3RGl89kQyavdd1/btFoTm9YJifPIIpDr66+cW7zkOuPSozAD5Rdgo+6zN1vRH9hzy9A66975WYvIPVpjwXOFA9k6BYPeSzLT23cGq6/NtTPQgerr3lsWS9x/gTvdlxLD7nbN08BKmHvVJC/bx/GM8936SLvOpeOjxShJC9qlZuPag3kr2JXYS9E9bBvYAoBb6jI2w9bKN+vdEwj71pt6A9hD+xvZok+L2hDMS8Vnf8uX0KHzx6vlM9XLfFPeut/bwBW+488SrgPR+DMj0N3BS9Mqntva+c0r13NDo9eJquPNEmj71fm4G9jVWIPPEdwr1zzmq9pEsoPcGOIL7748u71D3NO1emvbxK1hc9wvhXPfnnjj1jSAY9eUP6OzkIxDu/9X+8pZU8vfPR1b2LETo9h+hKPZyZ4rx9wUs9ry8vvm4i4Tz2vNS9W7yUPX65v7w4Eca9+R78vJ0Bnr1hZ8w8P52ovYBdhLzk34i97+KmPCD50b33ygc+6D38PeSoBT29pJ49Cb4LvuDnRr4lziw+NVKOvLJUQLsJCP69iDObPCxaqz1CKSG9MT8XPogVPL3976w8SazSPXjqeT1A6MQ9cKEAvgMgYb0MQqC96OIAvU0lnj1mVD89bgdsPQ5apz1BNi09OotXvaf8rr2wdxw7S4Z7uxnhBbxUv0a+8ZRyvSEDHT0lIeW8y1YcvmG9C75yU/w82tPbvXTLm7z9o0C9CT3evW8ZjD3HS4g9NEjKvSBPXL0Ljcy9lkuwuyxAZL4I0FI9y8ByPTfF2D1vGTK9iYUuPbewkr09+za++ui4PFfiX73bt8K8VJxrvZfD37vUbvm9iL7pPb+TyL2p6wA+ge2GvAym/z0CVOi9v3ljvS5Wez0SmCE+Q5PLvIRfwDyeh1s9q8a6vUKvXrxNE6U9TUCtvLBvpLzvJtm8AoDnu7veeb1XWG69RJ+PPZC7x7x30vW8W5CDvQke6L2h46e8sqSFPMd9PT3WRiC8qrfcPNbr8zyQVKG9jNnMu2bN1b3UsTc9Ae6GPa/YML7jiTs9wDSaPCFpJj1gEBG+lGUcPqLZKz6Bup69B9SLvTmt7b0sHqO9sh0SPe4Z6D14bfm956T/vYMmKzy4ypA9sHPavNbICL5XVcA91ZS8PR42ZT3fsM69U00lvd/xxD3bXC2+KTThPbwB7D1gBXO+5u1APdMS3L1lDwQ+uIN6vTr1I766+0Y96CPzPEALIj0QKY48jkXZvXQ1cDxSq7I9/9VhPcFEIz5BqhM80uaZu5P+ir2pHn09TQ9RPMDSfD0soDy9oJq+PCKZ0DwX1Ke9oZctvRu/g7uQt6a8xv/hvZzkpTy9hBM8yRfhvP9wML5IRxk9OpJcPS8L1ruYqAO+tekQvtHV8LxYbsO7stcTvaUTD75ABOi8/A8FvnO+Tr2YB2I8x6CAvKcrjjyiU0W8dmUrvoL7Zr16qMS9CMu2vAGi8D0ykQ49KaShvOIT0LwxAQy9CxOhPenVPj3N0rE9JUzqO17iPL2FG+Y9D6LvPXD8zr0sX847d/8bvhs1RL5u4Kc86JMAPQbwI708oOW9bLBcPuUwQD5kKsq84SaFvcpEub3QQJa9Y30lPdAkj70DjKK8nXoRPKWItT0RBJE972/tPTNYwb19haG6EGqwvDkKtD23lCs9z/jLvZSBar30LqW93fJDvdP7wz272FW+jCDkvDrnor2VsyC8Z4sFvpQ4Vb6hY8S9h6ZyvMFHtbysZEC8XzxuvrnQtb2hKf68J8cvPQZKrr2ARW29PRSJvUc4Mr7OlYM8fmuEvVgQhz3ubj+8PJ7lvWoXUD3sEOY7ad7vvLXT7L3RBbU9FAiIve3tE7251au9GBK/vOENuzjwc9s9A32KPdr8Hb2ollI9WEoJvcqn7L339N88p6W5vQlMv713ziS9rz4XvlzOFT1EoZ49mQwPvcXWTz1pGoE8GEG8vdtfMj3jq4C9yOFRPVILtL20tBq8HhRmvYQ4Ob4xALI9uPdBO5WATr344vI9Tlw2vAn9lDxCr928/k28PYbjv701Rkq8M83gveKziL32ARc+vbikPS9kEb6yWNE6e+M5Pt7ZpjxUOdo92i8lu+yUHz0m2gi+6mPCPboX2702SBO9hG7mvfHxdj02Kqi9kKbUOhZilbxIBgW8KqSGPM6y1r02g3+9qnrMvS0E3L2n0Da9C2mvvSa+Pj3lxpK9UeRWvT5C7TqUSou8AkZtPYHjzTyzJuQ9pcfWPQqeeD1Nkno9n6gVPhSe6ryrDZK9yscCPIJAhD10zac8dDGqPd6fKz3+PQy+9xiUu91oDz2WtjG+fXqSPGB0aT14YTs9/qdOvZA2yD3zoYy7bYYUPb8KGj4PgtM9xMM1vXDqCj3XLw885LaWvWkNGD5xMqg9FFnIvV756T0c3dA9WaJova4ZVr3SotW98TiAvVwpibyvUY09enuMPSYNNbvKIAM+l1LCPfnVW72e8CI+nh0ZPY+bur2z+2s86lWZPVbHTz6QFSu9gELHvHFyOj5JDMU9yZ7FvWjzcj1cYzY8ynIyve2pDz2/cxY+Z0bMPbY9dT5pHtq7AkdjPIR+mD2xgrk9rV8IvnSBYb7Erwc9LWazvS+y4zz8ydw9stDhvZWI0j18MLg9Vn07Prwp7bswoTQ9fuowve3Gnr2ktJs9JyxIPMO5ID3Nnrk9TaopvVcJxD0dkgO9jCSAvSMkpj2lEBw92xYZPd73qT3w/TO9cK2gvRMX6r26rbk9SU+JPOswrj21s+m8L44HvVtVML2CyRU9E60SvbMJRD0sN+E82xyjPeCiQ72m05c9gvpBvXX6Bb1+WmS9Z+sZPSDYHr3iVgo9/Zu1Paly27wTGsO85UXUvdVhC72HZ8w80wr0vRp97DyBLxY+uzHDPSvOxjymWak9IT6/vNnGHzuB0wI+C9UvvE9sAb6AKLa8W4WlPUQOobv1MBQ+tQcOvWsP07yqtpi99GV9vVRY+LzJt6k9bQRMvI25sLxB6zy909GNPax387yCoM09nTTXPYX4uzzM17a9oY8lvYrgvTxqRya9+0yRPc6zaryJawy9LMVQPO/yJ74rOfo910Z9PUw9sD0/9bM8BcUGPclAET5cQ5Q9dLxRPPbDib1ZA589VhghPbuRuD1tOEy9PGI3O4+0kz1XUOM9zGVJPuaSIjyo7pQ9mAb6Pf8PhjxCklQ8QQlKvYm7sz0IMoC907u4vX6pTj5xRAS+IJT6PbMbcj2Bv8Q9KA4Vvm9wJL7a0YQ919iFPF7cNb1IR8491NUhvlZTYbxiMKw9F3vKvc5AwT0uoGQ+zwgGPQ7L4L2LGKi987gVvfvnMj23y9e8qk5DPc+/TjybH1W9zGmOveJ6wjwqhtM7DDIRvTji972vLiC+iGpWPZrYBb76lPw98+itvdzW1b2htaO9wvDrvbroYb3xIiM8EgRZvR4hEDyRfls8exUdvfq2/71lz0M8Lw9NPZdQML2qe2e8gtGevV9MDz4tnGG7Cbp4PbOsOz0kCAk+zGTrvflfLr41HUw+puXAPVA5GD5mcRw+OcCqPJQ6Hrw4sGK9qmcevRBlD76q2dM9RDjAvZgwa77NPIQ9lk6lPU3Tlr32SAq+V4OaPRpjtj2mEZm8EMWEvTokkL0SL8W9mVhtveCsSz3N14c8FwmQPZX2sz0aiYm9R3aevf2kFb77sbM9zU0dvUF1pT0+nYg92UUbvQ4WrD0u5Y+9jpZnPVWQuT22RCI9iIcive4OMr02OQE+dh85PlsMvj0vYFM9t35/vTPvgj3ggSq+hFXWPbJu7z1eG0Y9sOODvfM/C7z0Dni+XsG5vb4DbD7YLxU9q+HdvSIVA71hgAC+cOlsPgIIPTxmlvQ7AY7rvQe5Jz6tYOm9n0OnvRxfGz6Pbje8KjOIvniFtj0Cewq9gPGFPX8SDT5QMvM9GXxgPdMODDy/rke+HpqxvftovD3nKKw9qkHqPebKmr1usgm+2UOJPSPEl73W2NS9Qc0wPUXCOL2gFoe9pKOOO8ZPYbzNzUC9wqj3vIx4iLuHrPG9fpRwPXuItD3IyNu8pzYDvQtlk7xnOAG+eiqFPTgRID4ZhGQ9o2R/PY6KVz62Rp08/aphuuINZT0mUoe9mc9kvotJBb4aq6i8n5IhvlXaZr0URVU96pwJvHMzxLzoBOS9yhnFPaK7rL2qBNi7n2atvWmRKL1qRkk+m8E/vVpczr00fZM9S6NYO+2nCT6Hmws95KxePTcNxr12l1685Xzhvb+CQT0TAi294R8CPo4Y9D2XMp88XdLJu5xwCr4pFJg9KWskPYmvYz3bjau9BkYPPg47bz08doE9KFc8vY62Cj4vZky+Px17vaTcnL17lk6+yNZevXQbGT4ss/u96ve3vHVwAD66sye9dlHYPd7gKj0wkBg+ceWFvTqixT1ZwQi+dvaFPGUSrj1vAG49+TmqvTNjWTwzdLa9/9XJvG+e9rwOeiK9s1K5PdoAeb2cKLM9lBnKPCHMzL1kRDs+Do4LPfOtcj2cWiM77V99PaHZZ73nLoS97vuYvQNqHD7Hgx09irWAPRUxQj7tMpk9YcQdvS3/3DsEbx+9ZagFPPuasLsL3bo9k6ghPoJYcj6Rq268wwopvTa71j3K8127TTl0vjT+Bb7iONG7aYO0PK0Lirzh2sM97yMNvjFx473d4qC9k1vYPXwc7T3DiOs8c+nIvV0TRz0NAvQ9uYqrvfsvyjv7BoG9rfFyvM4GMD5wDvE93GnBvSncA74JGUc+alIXvWByvj1LhIa8bVjfvVBC0L04ubU9iDmCPWQYlL2UHK49FwYDvuyWJr02GtQ9aoS+PSIReT1atnW9Jil0vb/l870OPtM9RfySvQdg4rx9Ydq8AWx/vVhWOb2WpUw92Z03Po7I5L1YMps94HyZvec6qDwV8MQ9xHLFOKjSGbxUPpY99W1cPQxwLz1ublO9U7p/PdCryzzVq3o9iIqjPTdFrr2Dnti7CBClvMxuyDw93q09RenwPAZF5z2OyiY+mlswvmsW5bweeBu7UbVYPQtGpD1+LbK8BAfIvLtNwT1aXJU95CnNvFRP1T3nscQ80trOO8mpHD0cPAm9ZRvAvAzWaj0iytW8LqMMvvpWBL5QsCe8aFUbPgVjoD3+vyw9Ed/jPd/DOz5tTDE8i4jIvCrRMb3+BkO9OELAPXth3byK6Li8G5APvrJHBr2n9O89ImrePB8btDxF7LA9sCrWPRXKYz1Dglc9+B+1PLKsfz3+uSS9JsIQPPvgoT2F8Wm+QOIVPltSlb2/M9E9tfdbvvcZdj07XQk+RkeLPfOrAL7o7Ts+KufNu7GXAL6P6BW9Mo99PmAUgj6MAlY+fSmSPlHtdr40mI++rnlPPejWRj3aKO691AWEvgy0fz4Eloo7qV+mPd8TGr4chgM+u81PPqHMDb7SQ0M+CbGGPl0xXT6aSBa+rl7RPToPQr7+qpC+b2ZSvtZoED7Enlg+XiHbPCJoqL257nm9+M5EvoZbCj6lWfk9WQJlPq0M0TxiYYE+iCa9vaUxAj58pz28eGsPPrjqoz06BbA6Cw9LPS/OZz2EJZg9HNXCvZ8liz5eRXY+v3NZPdgurbzs3Xm9YBosvcjwxj0QmTo+LmmtPDCJ/T0ZWlm+BB0JPNs6wr3jESg+uHq2PMxoO74laiw+iWfDvRDGWT5KKke+LZ29PHaLBb7rNN28bbkAPhMRcT4+Jy29YKcDviQDgj0skCa9FEUBviNzdz6429k9CSsPvd87Bz5vhxA+x8tWvViZCr5d1CU+1LLgveHYmD1kjrA9XRc4vaSsP70RWCI9yMZRvInM/73A7l89pfB6vgwgnDxLTRU9ZfQ/PpfIC71l5QQ9ChYDPoxd4b3taWg9XOr3PDuNDD30zI+9sMnbvc5WvjzO7Ia9z08fPuIxe734ScM7YrsovYC55T0INsw95UqgPYx7TT0sawe+pxZDvS6O3T0wQOU9zqF/PDELibySf746USiNPfQtFr6vPck9xj3FvQaotDuTGBA+zmY/PnQXMj1/+UA+e9dkvkT+gb3r2Yo9TBYMvYC0/D1Bk5i8xrVmvCdJND4UljA8NcdAu4vCBz4E/2q8iT+UPdvJvL1CDHy8pR+0PThlSD31/pm9Yo4DvpqyYz7Jx5u9CwYNPi/sGzxsvRI+33VrvFLrxz1cmS68v80WPmebXzxHNAY+i4nhPbHIvb2agTc8iXInvfJsLTwFM5G85HVjvZcqFb05Fk6933jQPPw9gzz99DU9MeU9PdKziD3wt409eJylvcjKgD2uITa9eR0CPg3arz253H097aLNPd5FRT4SEAW+qJeLPI9gM74fSkO+MSekPrGFVz05FLQ9EGnnPHktTL0pT0m+Rrb0vUhzlz6Atx2+8+F9u3w9Qr60F6U9BnYlPsDV1by9exq+BNxZvg7vjD40yy++ZT9PvSoRdT4N1KU8qrGpvq3kdT3jNgG+rTVGvWEI7j3ZYVS++/uyPRVr3z1EEhK+BP80vnEjej76tKY9w8GyPefG4juVD0G+bLDqPCnPjL2m9om+qSATPvxSU776ZeC949S6vCmAmL3nmAS+8n1bvcDihDyUupa+0hWyvVny071E5xO+17tJvnnT+7wPlfm90cGivX+xIz7JkLa9dUVdPuFCKj5zCJe4oLVrvjI8CD5SD1I9M5Zkvq0wmL5sDke+vSxjvtuhEDwODRa+Do1Gvug/s71jKyC+iPyxPbMphb1R2QU9H1OmvR3Ht73socs9kIgAvssY/70CCxy+IiBMvkbUBz4mPLq9jHUSPof7sbzZr/S5fYgEPSHpOz1PBx++wXWSPS3bQb3JQNS9I/jrvVhOTz26Ox89SqirPZh7lD1bdv49BzKkvbKMsj0Zuds92J0kvR2nl72Z2dy8ZGjuvSnoWT0AFAm+SlIsPt7CSj11pCO9QPHHvdQCXz06Kmy9njqzvM3qnjyHxM69w2zAPKsOIb3/uAO9PhflvZ+to73FQdC8qa20vfcrJr2ZkTk92rizPcfKyD39qh49S6vBPB7xG76QyNC9D6nxvUmE2L25Mh29zMiLPVfaW71zP9Y88pzkvTEE273F/TU9gceGvR2VAb4Lgbw8w2v0PXowqTwpMTk+trvovYJCQz37jRi+LTRTvfX2kz1K8669T00tPsuBSb4y5M+9AGceOhiQIL2TVfi9k+MbPeKEOzw29328TWU3vdFeDb56BOK9YS/pvfw9zrstcKW9xbRgPTGdLD4l9WG9GQstPUYk4b37Ds49fSUGPIhjxb372nc8L/IEu33pyz3xuzq+YfugPRgSlLzsr6A96ie6vRWdrj2IE3S72KgWPkOYfD4YhFQ84bgcPC7U37zRtBa+olysPqUyNb397ik9pD7lvQNPxL0UZ0C+J6l9vfROcD4z2lK+o7HjvAGe1L2yi4I8tThRPhmmiT2H5Ai+mq1svr2m7T3a6Ve+c1hGvYxUnT0Tvla+FqUZvrTCY7yVDHs9AmMWvY+eJD6vG0++BvE8vToHabwBs2m+7I+IvdBh1T25qw0+nBwDvQfQnT2ZO8u9NwFtvX4iV775/oW+qJFYPj3SGb7QW1K938LKvT0A/71svcO9S6DkvVS4tDt5Duu9HQ23Pcp3Ur2uh/O9RacXvXfn+b1VcR++m/wMvfBPSb3uVmY9xEpAPsewwj0rWg096BcbvpYLCj6aqQM9ra+qvcROAr59Fza+HyZ6vgeNiz1oFOu9wXkUvhJFPD3Y6/W9Ov2PvdUGQjzNV929RyoLvV2HE73EN6s9IxC5vQ92kTwSGP+9kY9cvtQtnLr1V0S+Rsj/PZHCT73Ybao929QavTAtg71L4MC93kvrPVXoQT45uZu9zN4XPWOxu70O26q9lqbJPUM5BzzI8gM+x/oTvGW2Xz3YEty906GHvRt9Wj1saO+8Igx/vMlPRjybvcI8rG50PntPmzwhyOu9LRk1vsvUhz4NFga+7q+KPV6RqLxitwO+UAz8vSlpsL0rCYq8eQG/vPx8QT3oYeG9zUGgPLPMyT1LKZa9hFAJvNJmXz7S0Qg9l4mKve/bJjzR1Aq8lTM1vtsYYr4FSIK+bq10PuN5hDzJbU69ZoQAvYU6a72aOu+9X1EIvnIMmLwqZTm+Je6BPStWqz3mHZ+9QEwevqJbgz1Ke0e+OuyGvOtJAj2nSPu9Jv9vPrQCC75AolY9U95ZvjEfQD5O2vc8mcywvXnRXLxFBYS+ZMJhvnh6CL2JkY698rMSvb4Mgj2vTzW+06KVvUJxGT4mSp+96BelvS1tkL2l0lc+8Tx7u2m2Ab5f7V+8zw0SvvigsT1lKlW+cijCPUXlGz2nFwG+m8M2vTtXUL2SkbW9NKbkvV4Nar3Glgk+aZdjO5X/C7459pw9DelBvvV6b72sS4o83reSPgatiT7LcmI+tJGAPmeuGL5Eci6+HQKuvbM5Gr2frjC+pd0jvpf8Hz5oZAK+1sIAPvgYir21Hyc9zrFEPfjWPL3UUxY+nZlkPtBMmD5Wdqa96GOePa17Lr1p5FC+a9+MveUUM725fV4915UmPjYTi7k9/pI8n3KAvXM2oT2RmK68ySSHPT0AqrwLZ3s+Ktkyvv6YnT0WVC48QFwwPpx7CLs5MTq9aMSxPdGL1T2oPiY+GlyYPOqfKj72dpM9jER0PSzPuD3YmDS8GGzrPbiJXDz4i30+KRz0va2SEj5f9FK9w8IAPv5+rL1Xokw9vrY2Pthwlr2vVUY+ZqDZPdkGCj5KlBa+D6fPPZ21x7xj9oA9XnU1Ph4rRD4mxYq9nL9XPTnriL0ruww9NGPDvCiGYT679lq9XBQQPmssH73LNQM+8uTRPE7Uib2l/1u9+orqPXWgYz2WLOA8sJDivaEXEb0qvMU8JYqWvC0Nhr33d0w9YmzSvX+QYr27MQQ9IrtYOqaXhD12/Kg9Be4bvXLNebvJZoY915brPZpvzT1H5m09RpI7vo9EXzyUTdy9HdnuPfj8570GTsi8o7iuvN96xT2/TNY9cWEnPehI4z2zqJC9AMM+PZKoBj7HqyI9rHCOPXTHPDyNGPa8eUTaPQZu9r0IJsE9LiVBPQLtnb32dvs8DxSAPSlhqLyunDQ+j0TcvTS1BL5fC6A9eqtFvcjEtz278o88LM9ZPA9hnTwG2D09VLFUPV5WkD10GBm+GIh5PY+q7Tx26pY9pCHkPd4Zqb3zAQa9MU4ivRHOHj01Tgc+xgoaPkibNL3qma89gs2TPXuMAj2QLtI9oDQXPjoT2T3Xg/09s6Fbvbursz3XIKK8lU7Avb9y1L0qwHk9tPcDvfz0w7wVmEY9z4tavKk0lzySW+C9vM1YPUVFQjyeVgM+4uzivAS7XD0bcCC+4B+mPbQaBb2kG0Q9HHAuvk2Zp70Obzc90u6/ve/Jzj2kAKe96I8Bviv8Ub1IaNW9xyFIvXhniz0PE6M9ykhMu642D73u+fI9hKn1PEyqqz2SXTo9Gt00vbA/xTx7Bsq8Ee+QvfBOHb4bte28gawEPlaV0TzVA/G9ur6JOy7Q4b2z5Wu9IONHvX3iB75NX4+9GJWovRg5lrzqv7k8cm3Hu3OrK76wQzw9LG36PC+P071o9cW9HJ8IPWCizz1o8OK9YkbtvZpgijs0OGy9ql5+PDRcqr1X4KA9JzMiPUgdOL5KQOg9926JPAkmj70u0sw9RMbYPfJcFrvZpRk9cXTUPb4lAr5NL4m9vza5vaJwrb1+6Bg+9wPtPXnZjL2zKP08NhsuPjjMMD4bM9M9Ul/ePPPx1rxsaw095DiuPXA/6jtt17c7La1UPWgUuz1q8eq9uKGfPSz6jb1O5NY9wgXOvRvtQT0jHUG91rGhu6vum73yBY28JbkiPTFwwb2nbdO9XFr4vB0QF71UZa29/kc9vqFn+L0otCa7eYifPKjC7DvSDIo8h94avmKfXT06arY92Gm/PNqzlL3UrFK9+8hoPLlB+L0sOM+71T+FPddUxz3LQ+Y8OSWvvca9gb2KF8g8nWevPLKA1L1pY4G9m2kUPT1WVj1jwX69Vp1LvF72ib2PFWG9Hl2CvRMRLz0+pAC+voV+PQA67L20kjc9YlCLvAJyEL7SYLA9hsW4vf7zor3lNlO9hBIQvWdGOLxBzII8rIk1viWNjb3c1Qa+oEO4PWB1Kz0PMK48ZmtiPRcGOr3Mxpc9BgHYO6ioFjzKLy+9l/86PQ0wuTx3rDm8DNoSPJOIW72lP429Q2ARvbUear5XlWa8woA7PfZQh7xsX9a8y9eHPbgEkj1zaQo91WSYvcrBbb14ko09hwDiPeBJ6bzf/Ka9RaHKvRZYtD06B629N21lvfgNQb03Zpe8aIC5vW2zzLwdP4k9qKLcu0VK872ypII9wYCzvVADNz3xvNi9ZM6guYR41b3PBoI9NKO4PSzcmT3nRaY97RQaPTCmJL27ycG9tnAmPrjiHj0N05I9PHBnPZJ9QT1qlbe8pypLPLZSwj0sFRC9mHvvvTyaFb5KCLi8m/y6u8hTMr1FQIG9HoafvZc3KT79hA89cylOPfVnqT3W8Ky7CZwJvZmrPz53Nwu+kfVEvTC4Bz6JwAi9hx6JPfnkCj44htu9+o6OvQv3Oz4x1t48sRXCPPefZ70f6Hq95FXHPQGr6Ly70Lg93kEbPvb8eD1owkC9Uw+TvX7s+r2QWcW9MdI/vMhUID5wZty7IvT1vDkIlj39cw2+uc+4PHYLHj0u3sm9fs3jva7oJj6o2C29EyKxPZyRjD5DFUQ7l0zxvZxKij2wFFg8O/UUvrXwUb1SoXO9QzYjvrKaXz1u9s890j2YvVHznD26jWY9+w9HPFOcTL2Cz4O8ycOfvZ1FNjxvT6g96b+WvAxtYz1YPV49+CUGu4cMxT3dO3M9NiphvIrYWr0bULY9FCI7vTbPsLz1IVa9iPcmvSItx72IADK9EPiIvCo7wrrQLOC9NG8KvS89ar2yu4c8am4tvbMG9Lw8NTG8SVdTvZw6Vb1fBRG9XPgHvJKWrT0KFWq8phylvVr+sb0nWQu9E7KqPAhgeb3NnTC9+GLGvX8Ulr1cFtO8fdznu1MO8jthrAk8OArovJn0pzxzx6o9Qj/lO0rSDr28r1e8EDfdPesj/73eQLg9gxjuvdGOLz12yII9YBGXPfh/k73Vfue99vkIvutqcT2cuQ49yR4hvOeOED1ChJM9g2OTPYc+Zb1Bipe93jq5PbyffLyZZyG9IZW1PZRFxL2SmXS9gD9FvdNukjyM4pe9RUAcvrxRb74bJcc9hw8rPZS+Ar4hDj694jedPcz+Pj7hqk29pJLYPY7ySb2BdcG6x+Zivc/vjj1B+5o9hN72vaKzOb3RFL09jYhuuyDjyryc8sS8dOAqPSmOGj31Yfe9mrGUPeu0gb0KNtM9d78mvcF+vr1xT6m9PD8BPkU0K72BzHY9Y2bbvDMvT70JjZw9JiayvWbXR70rTIA9WVanvTXDaTwlDpu9bCdSPjP2Dz1rj2Y+m+74PYw+372unVi+SrrIveqDrTxx6PG8GmF9vgf43j3enpg5iFUXPjV9lL1GfY+8Hjfeu0OCAL5XNLo9YQIwPnsiVT7kUMg8RCjlPYvjoL3T2gG+Da+dPeFFoL0XmCQ+wznHPTsaqbxugAC+Bf73vdReRLyDmxU6l134PVlNLr3PW0o+RUpIvXWBYbzHS4C93dCVPa/xqD1xvxc9Q3yXPYn9SLwD9DQ9WvmKvSjuMz4CgLA9ZiTKvOyYzb0N9dc8euUfvbtq0D26bB4+YrDHvRSQ7T0aUtg800GqPTPLnDqiB6e8OKBlPaVhjb3jXhA+YuGBPHXnN7w/Q4+8a3hBvaJ8ujx9PTg85ozvurKA3z0rWAc84EbmPG2dDr3YLlG+2VjDvc9ukz1mrHq9yBXKPSygZT2HeOE9YZYUPIroyr0CAQI+UTSMPfsWhr3kZ9W8o9wbvU1WgjzvwUy8uRfCPYiwZj1XkQu+HejMvd0WZb1eRtI9I+1VPdqF4T1HrNe9zwnqvSshBD0IIsU9BWMvPWe46L2kObm82J1aPTQ6Pb1eBKW9wC/IPU9Wgz1UQYm9w8MyPTGcGz48DpM9TlP0vQsurr2OWCs9cTQNvfFa4T3AYaw961+KPNBO1Tw6vu68GYEDPrVPED7yxo89NXUZPZPkKD1FB109XWhfvRB6zz3ETTK+4TTnPQsMgr3leBy9J4/2O+6D1L0aigy+8HDuvC7VTj78gYe94iy0PZXFjL0Nenq+frrKPcAP/j19oZy8BkUZPe6moD17MFq9oPonvVZ4QD7D7ZY9C6TQvKJTND7egrk9OJiZvU6XHLtcQ5C7LeDhvQ5Pg7xxPhs+8TmVvFvojT3eFA+8j7osvBFqsb0EwgI+aSToPSb8KD2r2R8+2JtYPVUlh7x+Xl+9uMDGPNkxnzzewfc7ogqDvDBzgL22aKK9qTWTPdyzGzwFMa49srfZPXJpV72S0PA7I1PLO3d4hbzu8H28qtJkvbjy4T2qo549kjRYvWWu/j3mPqG8vorDvFm+EL0VySQ9rqLTO+Txp73SrSe9WcPzPWNQsry4WbM98q4Dvqhubz2DAdW8ca4JvQbnID5MuDa++twbu2Zkwr1Njjo9I5DqPBNUCz4I1e8949q0vbCbKr2TKgm+CpG3PVtfvT0SKJO9JKxQPbYdOL3RFMa9/sjRPRaier1xRRa+vCqTvQTayzx9ODE9DVAvPQ/Rjr00PRY9tjm2vH9JA7zv+hs8Bd/YPRRjcjwefxs9ju5yvQ8zeD3KxF29UM2gPXoroD1khAy91uBaPcWVnr3RwCg9jXbOveQC6j0jQpW9nG0KvnE6FL1azQO+kQCUvFaQrbt50GA9tQZhvWeymbwWmLA88r2EvaRWiz3CYYQ9QtgBvQ93fD2wvws9oiFbPXorbL1nYWY9MyqMvex/FT54gLk9cPgnvUtR2r1Pb727Uoogvdx7r7ya3Bm9hI0JPr2q7jv7/t49YSeAvUB8MzwzmYk9tN+EPY0Ftj31EUS97t/OvN9ImDuwork9hoaOPWGI/z3z3aC9J8qRveDaLT284x6+i+gMPmF2lzxxTHC91HhdPHx8JT6fqT08oY3aPSqQLz5GIwM+3fB0PC0OFT7ef2C9ilSXvOyMDj6b+GY7YnFHvWGUkT0rKaO92h6qOyWLLDzCka69YGfZvf7LKL14NsE8MMkXPmnPDr4OhIM988fCPamNYD3Gsoa9c7YjvYpst70tz+y8+TqjPaDuAD3IdtS8DPeBPQ1UID6Zbgi87BSlvV0tAD3m2Qm+ulQPvvjSmz2qYQI+GMLdPVVXTj6fJie+OFqsveNSLD7m+BM+eklVvrXSWL40XRY9lhJSvf0tc7zgm7+9NP84PfKeDrylcgw9pwAvPlFMYj3ihX89OjfhvemVdT0bgvE97dDCvdbWkj1fIrU9FNurun3uNz7R74G9TsD+PFptpr2N6zQ+uIqWPTZWaL1JcbS80wqkvbzN27zC2aa9/atCPVjVgT05Qv88L6sevF0BOr3iw8C9/tMQPRcV7rz5KR28JzHivZQd8r2uTV09COIZvctpdr3NF2Q9ZQbLvTNS/b23GjE+piLKvACQWz2yu8u9VzglPnTGi70x0zy9A8r3PT3Iib01VQu9bHhDvehnJb60SDO7Pp7TPTurJz0Lv+E9Ssg0veFvPL5jiH696pz+vcfA3LyWbaK9vltTPLHYsz1tij+9F8ovviSMED75TL6937o0PRBLCT3WdCw90PNiPaKyXL25Kw490nwLPkuSfj3bUBw9CwJvPUxkLr0j3aE9DcqvPL8Okb02BRm94eiwva7GVr0ruJY9jNpmPdqPQb4Oqp+91hnUvcgdm72cD0O8ESJ6vMPxIz3Tbag9+w89PbUeX72iQqa8NZ4DPdw1+72o34S9rXWAvc1Rl7qEDbm9sW6kvYXi6r15+0G9/bsiPkECp72OqUY9ImP7vVjHK764mC8+Qfy2vQ5VJr1cgcC9fJwlvvXu2b3iP6Y8yeRePSE3jb3oSdc9mjVEvZVYSrmTko09p2YZPGhUGT1nXUY+5t74Pc3V5jz4Qg2+lT5pvdK3i7y5j5c9tIOTvTkKtDycguK9dQMaPuMbOb6jK4q8Dp6OPfWaoLw7u1E+Xo1gPjpnLj7EtzE9wEZoPUFhAL1+O9a9NYu4va7Wtj3050g+4NOzPVEPPD3emU49OpG8vBc7PT1znpQ9SEvbPdYVIT0MRRo+V/TmvXiQDr1asSO9SZnSPYNCrD1zaZe8i7ORPavhPj0n0Fk9MKHfvYYz+j3EZlE+eFPoPTQ2ir0kxEg8BV6GvYA+DT50gp+8drrgvWpszz1rqag9JKHLPcCKCLwj0IA8h8L4PSOk0bxSCS8+2ZefPRKYrryteQS9rv1cPWbraj3Izhs9QD+4PUrFAj6KFZ69tNDnuwTW67rXlyS+O7CtPC7Y/z0yUdI8Um0FvPUN6Ls0uRK9taKOPXcf57yy4+c9GXqEPZ5ytjxAFQM9TyS3veipK75y+iA93AeEvei4CT0Y/Fe9PqA4veTcfb36AgE9N1YEvoifez23jBa+Ga99PB7lhr0nvDM9/s2ePZOM5zsOStM9MsEYPQOVrrykutC9jINJvQbZAr7EvTU9N527vZr3kD0CNgA9nbkGPQFRHb6sLBU9xYPAPVrbkT0XYu29zlaZvSIh8Tx9caG88ADYPbO1tzw7Ri69W/knPS4Rkb3h/dE9qehVvTupYT1jDOS9qfsmvmdYAr6pXdW89OKCPeEJjD0e6qw8PAfKvZT4Yr3h3e48c2VQu2GgUz3E2wu+98grvfKxZTzujqE9m7PGPedTczsm3wO9jYGvvTr/Lr6Ry989t/X4PZ+uYTyHGBi9eo7mOx22KT5lGKY964G5vSkMgL0hvMC95OlsPf9puD1wjoK96oQNvGTeJzxybmo8KhDUPYEYZL3Xv9Y9vZaMPZruej11YUg8KqN2vQh2wL0XDSS9faCVvbwZ9j1m9YO+cp0EPGq1vb2RJtA9gQAJvhKxj7yqL+Q9hrJ5PYI+hb2FD7U93s+JO1EIo735x109YXgkPum33zl+8Bs+PWEXu6lNzr1kAFg9WeytPSuzjD3S2Cy9eJKgvdzgDT6Rf6Q9vaZKPtYa27y45pw9EvnGvZTh+r0RkkA+awTfPSejVz077oS95lkDPs8Rxj1GmQK+g+j5vFn1oDxgCTE+kgzOPflT+rwe0YW9n1eDPfhaM71DBds9zoO/PU7D1j2NEzA+3vw/vdSKCD0fVXS71ozNPELB3zwrOKi9uyyCPYyJyjzf7QU+D2uPPaScO7xmlkA9NA9DPR51GT3Z17w9U/XtPPsImD1W2Rw9zF2PvLS7nD3FTds9XjeWvCWqKL3QKla895MPPkxt2D0TA7c92i5/O397pbu27pK9oJ7NPWRSNr1c7rM8hrW/vfpvCT3B2Vm9NOKLOxxJXL3BDFY9ITH3PTKcH7091+O8hhLQu2sYar3d3A4+qECnvatW5Lz1Dxu+E38cPo++lD2MrU89MZ+YvaZfm7wRMnc+75AKvZnRMr39c7U9JCsWPRjzsr1saOi8npsFPmeqKT62E6k+BXkpPvSJ572ZUla+XXiTPaiDKLx77Ui+m/OXvmDtnD2/3tG8hp8aPkUvZr7TxZ27lGyMPhvDij38qn8+W/DzPYEeuT6qKGq+Q1DGO3OvNL5J7Sy+nlo/vrWlVD3NIxY9du4cveMq5TyjWAi+TEUYvu3oNL0OLZ49lVBgPmg40r1+x58+KnCSO3RBtT2Ptkq9KUuFO1orA71lfpc9+yoWPkU/GT44tN68VowPvmpAgz5om4o+p2irPA3lpzt/sR29Yht4vTWO/D1WgSw+o8T3vRcG/D31J2K+JbRqvOdPi7yZsgs++mGJPYcUlr7W2Fs+1deNvU39WT5L4ee9KQoyPY9lab3ebS+91aouPri0iD5HLF69nC0RvTQ0Wr11zRC88UDFvUS9Cz5Szpw93CvBPTKrgT2lUak9y4aNPTxMPb60fXk+jonYvaGN3rqFWxg98dXHPF8oBr6CSwW9UK6YOiKCIbxyMzc94C4svlLYhbsgBdw8QjGWPWYDCb5DnHW957pWvb2J3b2rNvY9L/DJPS32Ej536lY9VS6mvdTf271CqLI8cWItPBqCMb6o2ke9WknOPbWSjbyZ/QW9kgkLPpBLmLxdGDg9DzObPR0b9L3jmQU8rzoaPUKXZD2qr4Q9Br0gvSWKsb2FpyW7nAsZvlmwCz6cLYa9y7Rxvcp+qz1rWJm9o6xuvC9FWj0o6lg9z7qtvJI0gj2yG3Y96ECJPaZJsbxIZ+69eZLtPEedKb7vorm82G7VPRYiv72ir5s9e9VxvI8YsbsOFWi9xqq0u+U8t7wCo5g9VnSmPT2HEr5wLZm91VWOOaoe4DwZdPS8l5nNPZTKK70nnye9xPenvXqLtr3k6IY9uF5xvcmsHr61Kqg9PqKkvSh+C72Fdfy9kReIvGjjk7xl9KM96BynvSD6j7t/kOw9qDKjPRrlNT0517w8eU3FPYtbWz36tjG8tcL5vdTMyLznxrW9uZjAPGVCHr09tqq9P9DEvWPRh72gyd+9H6eoPRVbgLyBSVu8RqjWvK+4LL1JdJM9+ZOAPaLmkDvFOUw9+dMVvqGXyzzUPlE8Pk+mPaV6Fr52nLm9YWczPSKP9r3WmiW9Qp7PPRyiJb7KdYC8dGObPcNnh724eoE87sYpvatGnz3/WWA8/cLXPFPfjjyz1oW8QNKRvWwQ07zA6k496fWpvBf+oD1d9jE9TxVuvfTcBryKBqa9Sn1iuy/xwj3Xp1i91/+kPdgEzr2N3869f0E1PQN9LD3T6Cq9QVR/PRQi9L0Fq6e8UXoovAr6gr3YyZ29+eIZvt5KXr6RIuY9cK7TPYXY9b39Ico8VcVvPTnWJz2vB7W8N1AEPoIs+L01F588ksmlPUBKtjy63QY8pO6lvZluOL15PIw9JzE0PfImgTwWmAa+rYrxPAfJiLwp/4+9RV0zPZSqpb21A4g8J8IOPF8dmL1vtgG+A5aSvbjfN705eFa9Qlj9PJIZDD6dQVc9ahHfuwnpor0s2uq92qd1PmGg5Dv5kYA9D5SLvZboJ729ZW++sVvlvRaRnD3DT8Q9xx6IPX1InL3T/Jq8VcR8PZvctb3RPrm9map0O748ED2Zk1e9QOBIvU2MGT47zBY+jiWZvZpbmbuGLy49xYTevVqSNz4OUd+8WijFPOz19z20MwK919nWvJIwHD5YIbI9y7+uPUjLaD1AcZ29SMmFPVVhIj0J5ia+KA0yPpoSrTtrMN49cTffvfDdxL1y7pK8UNzivVy67j1BKqq9QTiFvVUDhTwrI/699Y2tvfnnxz1ZYaA72XeJPR3C/7z2ceu91ntoPg/ANT7heQE91vkFvmuPiz0AAG29hvIQvlNe1L1FTSi+z90JvZ0CpL1j/fq8r2+QPZShLjt4HSG9d6+VPXRMuL0c44s9+RAiPRtsVj0v5xA+cBq9u552lzx3SqS9fUDNvIMRO7za5fW9uAPsPTvygr1Nw8q96cipu5r2vT2CVWy9NOgMPWedpr0pxk299jypPSHeB7wiKj49MoUkvgqnlr1moMQ9IJUFvcizoz1vD0S+oTA6Payu+rzPp2M+5xdRvY1vgz2j1+C9l50NOhdxhTxQ82G8n6VAPrRMyb1uO8I9XFlAvRpwHj0W7ds98hwrPc0sIz7/bMy87jInPKnmgz3/1R4+7/ouvUDIt70A2m89F5YqPSWahb0o9h294mn0vPY8hD0UEii8HNy8uzCV6Ly6klM95wQUvot0oDzdurc95LbBPTf1Gjy3/fm8VEqavZ/QAj4pWmO+g7nUvUcMrj0wJyC+nzFkPbfn5z2ruuU9KMTGvGhJr73Yga+9cygOvljOhT4v0D49PnsEPkBkkjwuA0u9LwV3vR57vzw/WbK8AO4EPnr0qz11/js+xKl8O3fyrrqCeke9pT05vBk5or26rw49u9afPRaVKL2LpJ89vo8EPTZCCD3Ol+m8XRNoPYifcjxabps9Cgp/vYSdgzyApl6+oqEYPpqEwj3bO2+8mNDfvXbIOb32zFA8PBwGvijUvr2YX4E9w3zhvYIV0T0+Nxc+a3c1vTdpfbyJZBE90ymBvNH5H75Xt0U93IyLvSYLOj1vCdu9d5dXvXnq3L3FkDK+ijYSPsHiKjyI45o9YNAtvgSHnT0EkWQ9T5dSvWsPmbwIw/k8STzgvUXSJD4aDDO+SHyWvZ0WLj1yHCM+LCw5PjW5FT2IAOc93ypwvUxl0Ly2kUE953Fnu2kckr3W0/+986I+vPud/b0LevO8YEu9vExSK73fDEI9iuEfvlvDF72Hdv29DUfovWrB5ryMjlS9qq+zPYyd/j1cwNs9P4CmPRGWeT0FYyy+hpvBOwG6m72l8qA9S8eDvfGurT1FhVS8UhlHPpIlXz6rJGq9/OFcvDPOG7yIbuC8OTeivS5lZL2bn5e9isyyvVSwOD6rFBs+VHwsPiqDXL0QuGM8C/W6PdzalT2pt8W9s4HzvdlRWbtqIRY9N2JDPqpIAD7bMTW+6BOYPdP6aL1z5ZA9nXafOc8gWj4Nrb+9jeJHPIXCjDyYiDS+E5B3Pu/yBT0C6vw9+zDNvMHs271LLAO+ThiyvRgNiD6WIwK++GqZPWU5Db6BWDo9wzKnPvXgfT0AZ4+95m2GvoHXjD5I6pK9riwnvnKopzzmewu948amvqFFL74ZF/Y8W/H1vVAmwz3gbB+94gX+PZBeFj4s2K29s27NvAbHQj4OrBU+E05oPXhDe7w7vy++LWZevmX2JLtdP4W+RL0DPpXIHb6Cop08vkIkOynTi72uUoC9AO5svOqLxTyZJG492V+zPU5E/71ZPUa+KgwevpKhITxLmKa8pHZlva3EpD2gF088IXuhPnitxLzIfvQ9KYHhvXxGKT7gIr88U7YHvSWiHTxUPYK+JyKLvRNpoL3sFaq9+1GNvfCWQz2Y4mU85lzKvIkk073ArpS8CVT0PW3eST2loig+IRVcvYzHHr5+XMu9JrZlvsizYDz53Xi+EvK/PZt+rj1XjlU9UGxcu/w9mj2smwG+pySBve0vIr4woLs8xBiSvdd6xz3IiqE9mL5QvlH6qL2jEO69HtC7O9d6Sr2Zl5e9znB0vXYAr70ib4y9tIBAvWcmO7xsY+s9hRnBvU+RBr4nosm8FimAPKZB+73xsZi9xw8NPQIG0jyXzAm+iFUtPkK3Db7VS9M9jFqWPGWIL749mai9q6O4vYCKuL2UWfO7HHSavZinIL7Si349mbfuveGW0jwBprC8A+loPAVaHz1pbUi9eTIbvq117Lx0vha+IQ/uvS6/Cj2fLOE9CdRTvZyLSb2OkrC9MROWvSGBzL3GECO9+JMwutH5YD0fD5g9oxmIPb9hXb0CJGM8AAgJvvW6mrwjtMY9Zws2PdeDMb40G5i93afTPdHpJj4Jc5Y8uDxAPZyiWr0SaCU9qTSyvetI5LwIGh49oJlmPIOwRz1V2xW9nvpNvSdMFb1TsvS9KrF6vQodyDu4W1O9wOGLPWkH0jyWkj09L4uHOlXZJz2ZICq9AUPXOh+gub1fuz68Std0vIqVIb0K8zA+2vOsPDC3cz0Gfns95A3bPGgg/jyBZCO83MVmPa1v3D3sxDw+1m16PeJLkDo+fs293X7AvXyE170wpy6+IykKvgX/Dj5eN/a8t0IAPtie/L2+Siw+uZAOvMQt+Tvckuw9Fkk/Plcmzz2CocG9DqoLPeJOzL0dhIq9dO9JPf9dCD7S2gU+IFZbPcYRC754C9q9ABV3Pd910LyLUbS8YeuVPW/U4jxzAA0+d/VRvQJK1D1m6QU+dgxjPfbsgz2WSLg86iZlvcjd6T1e1QA+Yhc9vc0cCD7ZJuE8r3yeO6dhrLz7Pe49GfdEPRsvcj2qTDc+6IPPvesZGD7xNh+8Xr4KvQNZrz3MOas9BayFPX3RKr7SWQs9PhazvYZ9Djy0VgI9eYq1PdOaEz1hOeI9gsAhPnJXwj0rNJI9YWciPWPZjb1GHny9Jg9avSlRJj1/g7Q9P4ALvatuAz4N5xo8wOSivVGPBr3Rtfc9EoFYPZThEj0erQo+jNeOvQqfv71tTlk+77mBPS4Iurty5ss9GdzLvL+cVb3+S8a9va2OPmfr6j0dgJY+iGeuPVLCFL72XlW+oJKlvTQLYD0wJQ2+F30+vgcXgT6VzL29yw7IPThYAr7kWDc+jfRTPiG8D76dUPE9pSRpPuu8dj6ihDK+r2OZPRIjKb5az5i9Co9wvYKjHj3XAQo9TrUMPn2N2zy6mZS89iFrvqzx9D0RMzO97vjaPe+CGL62wXk+bWewvfuwJj18XUs8PoHFPVQxuD3PeO88KbSbPazccbxR3HA+6W1EvR9ejj5fIpI+WM5Pvd5Kt702h7Q9D9SiPRmK2z2XtY8+xAuQPe+iIz3re06+uSWSvRPA8L3SWD8+NC8bvNAlFr4229U9XjShPT7qUD1X4U+9U+58vYx0Hz2bDMO8xx8xPjfvED68aUk7thyjuwtVJj01WQ2+ECO0vbKH7z3orHk9kdFFvaoUHD7PycE9PtMFvuEHrb0vjTE+KvDLPI3bUr3Okry51v0PvpomEb4vl/89Df+aPRYKHDrhYZg9Vbq/vfOVn736i7I9noW4PKncqz20wCk+kloFPFXX5b3quM68aKXcvSxazL3cPNm90FcfvmXySD70LKG8uoYkPkVWs70G0wk+3j3mvACe8r0O5ho+EFW9PaYWWj6kg0695PRHvCzbBj3AWEQ9kR8tPcLch7wslUY+NQLGPG7dkr33egk808efvfgmt72xoQU+owbXO7rinL1dpFE+GQ/8vTnT3D0gBgY+UCLxvGli4T2MrjI9Q/5bPQD5ojxfoY89YMxZPY2+oj1D5jU+J3N/veehrD1OQ809qiCwvYHoUz3WcgI+RmmZPPGOGT7BTUW95pi8vPBmujxVg0Y9p8MOPvPm4TvDOn091bOOvZeL7D1SaqO9tZGwOyn6yT0UDWe8JxQnPhrUGT63+ds9GVYIvOjCIb2J1NC9hQk9vXEe2D35rKA9jPYRPYFMJz4+8so8/kOlvGjLDTs5Tk49SRSWPXlsjj127RI+PpgVvNv7S750znm9JyQiPXt9Mb0ZlYW9aQjyvfExIb0t4WQ8iAYkvYIku7urh4+9M3WBvaRhhb17rUw9zSJSPYhcCz42h/E99+7gvVEf1DxQqxY90EfcPDBZWbweG5g99pUfveDEJb1ISSa+BnJoOyPQLj2aa+w9oK9xPYQcEr6P0Uo9eGoxPZEs472C/Gm9BF9wPVeyb7yN7W89zmwHvjUjsDwRQ6q8+Z24PH/rgT2Gnka8K7QrvnsFDD56L5C9/5aiPc1ZZL0DE8s9uh8Ivsvfg72Biyy9KlndO1yOOTxQmR4+GaEDPRW0fb2TWlM8IpvuPJ1INb6Y5KM7dNFhvhUT/rzz2Ng9lO3dPQv4W75V4528464JvYuBOj5anqQ9d//MPb91Qj3mG129JRq1vdpVnT3tsC29957kvOUYDL7Ceu297bsevpHk5bx9+FK9IEEKPSZbg7227029U32nPdTYt71P+809s3LKvXUtI76gnsw9d/AAvcMoH74ejLG9IceCvZKnQL0HYQI9zgsRvRLAbT2M+L09KzyhvNZPAL7cl1S+xEngPV+7iD293q49DGOZPfb/rr0Kana97y4KvbrHhj0wJwi+O0qOvuKjKL0bqE+93hMdPbhu0zyqhq290gvCPf2G5T09k0Q+E3gNPuABND4j+qG82okBulvwHb6fYOY9l4WVPGGPcL1YM189fOS8PeEJ471/RjI8E/SgvT4OED55Mb28GB96PhDMbj2LLqw9EHfAveOmNzz85b68FbSgOrnCozwEVhA9PpGru2O+Wj5nrDi98AnpvAVkSD3IMDc+PHUKvPTiY70ys9C9gZmXPJlSJj3YOIs8JZsYPT82cT7yC4C90WXmvTyyhrxBJBQ+3ePAveMJCr4I6gI+RkCiOvyjCT6aKVA9Hl+hPafHv711bFo8Ujc9Pmj41jvjyw++4TU3vg1iDj7sUFS+C+TwvVKAkT3Tche9pA8sPoI1db2NQns+62flvS50Wb71l24+TpD+PZfVeT0gcXS9Z3NZPJ99XD6AQ8C96qRvPQi9drwxBBc9dPEnPhc0HD1MZVA91nFLPEVfsDyVuii8JRkhvWoLUz6tbEC9nNyyPFUwq7004Ns8zpcwPnuaqT2Ivqi98L4wPNwoPT5KR929nu6svV/eRz2q7Fe7DvAnvc+JJzw68co6mTh9Pc10/j0fztg9X9qiPZHbYb0iMDi+smEFPTnHIj3KKbG94VkLPk+Yxjzd8lM9CKCePSYWoj1aZhm9zanYPciuG71hOwk+fGcPO8tLEb0UrlG8c2EfPR1ysj2YJT29E4gmPYPbLb3YyNC96Et9veH+7jyw4qq9q2XWvN8utT14O2+9HXULPuw8Vz6ly5c8ieG9vfcgTDzgZ5A9YXZwvkcFhr0XndK8FLTwvZ2i8Tx7JXM9+iTUvNQYYT2Qors7kUAqPp+Jvr1KdoK8qOoAPVsLAr6ThgQ+AerBvYaIYj3DQrq9xeCtPbSz6j03ZX29cAa+PU/6xT0JOLA9mqIqPct8wryXtKI9UEsHCHPFxHkAYAAAAGAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEABCAGVxX21vZGVscy9kYXRhLzNGQj4AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlraRi49gTeiPD5UAL72Jui9GwdhPgJh/r1ajt29yOzmPYz28r14Ykc9L2kGPueKlT0clpi9380iviCQ+z1pi909XbWEve9tNr0NBNy9Fea5vQ9VEL4jtZC9BwSUvePvrLxOO549qrXiPOvoeL1RAfQ97JUXPgepGb7CrNk9Cx38veIETj4GogS9GzemPeJjuD3Wq8+9qjJyvaBflb2jRQa+d2sTPgpQGL7npJu9Ue5WPWUoybyQTSU+qIXWPRlt/71p2cK9yasgva4My7sbCgu+XoUbvRLwnT2I8509A3MuvSx97D3kP9m8BPX2vFG6bj0dUuO8Bw4EvZoxUT0J0Rc+UEsHCLRJjTUAAQAAAAEAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEABCAGVxX21vZGVscy9kYXRhLzRGQj4AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlr2f1Q9YcVYPOnVr71Z1mS98b90PqGbmL0xkOm968sMPlu0jb2J7/s8BQOaPbETUT2j3e68aUdfvS2fuT0f7ek9XJ7DvSkEJTuy+hS9nsZZvXh0cb1yOYS9iG9lveT0fL0wwHw9k47rObjfdb18+KU9uP37Pf+vS72FebA8zIQHvSl2ST5WRVw9YUUYPhjBKz53g9S8lcxGvezNYb28XGG9/vOXPX4Rub1tzOy8vBbHPLMzvDyr/aI99vQqvVpeIL3oja69XlvGvFObHD0zqKi9HQ+KvXVVgT2TpAs8VihnvANfDT6/BLm9Lq+OPEUQIrwpjDQ8e8OFvQ1qB7zwvaY9IvUuPSY3+TvhVLe9fJZVvYZmfz6TBJu9oy73vShnED7ZX5O9nqUbPdYUoz2KFmc90eflvK6Vcr1vRro9KPTpPfW30r0ZZZG7ZTsivUZ1X73RH4K9b4Z7vYoJi71PdJK9J256PXNj3TpbXHi9TvCiPd/a9j19IFa9RLq7PKrXGb16o1E++e1MPecCHz4vUzg+sJH9vINnZb0AE4G9FKOAvYgfoj1MRLu9L3D8vB5q1jz9Dbc8CnCgPRdsDr3yvyy9u6jOvU0VAL0aby4920uhvU7emL0su4c96dM6PNpyNLyZWx0+6hu/vT3orjxs6wi86hpBPHvpe71vCvi7ADi3Pb5dOT2xcNs7GJCvvaT0S70tHXM+4TSavens+b19QwY+Rb+HvaY5Bj1dAKI9D8RcPTqp37ylwGe9Bu6oPZLV3z0rQ9W900+lu0TICb0gl1G9PpNvvVQMnL1a/Hi9NAGHvQPKaT37XF47tfR1vfpSpz08ce09j11VvVwfozxAHQa9MOxEPnlZJj3qxRM+yvgmPpreCr1wy1S9tIpivV3Ibb3y0pg96b25vao3Dr2Exd087KrRPBWImT05xgy9BChMvWeDwr3BvfG8p+ggPaVOir1nXJC912RsPZ48bDwmw7O8tCMRPiYRs73tYr88mhjBu9wyJTzwfGu9N2Ywuunusz39jZE9WTlYPKtFib1weFu9HHFrPqwFiL3rKvm9tz2xPVyWSr3CMU48CC+PPacIzzyX0P68IRgnvUbBlT0zr/g9dtflvXh++jyIYXK8CX81vVAcHb3p95W9M9WfvKWjQb14Nos9CJBju3WyUb0GU8w9+6oHPrpPIr3bhjm7KDNJPSAkMT7EwIQ7CvQGPgch/D0bSsu8tg+2ut7FFb0TyPe84HODPYu6j72tEBO9o4O6PGpaDj2pb5o9px61vAmPeL2Baim9IggKvcoIgDwq/y69PWBxvSRCFz3XddM8l207vXBP4z170Yq9pWbrPGnd9ru+Scs7p808vWGN6Tx+A5098fJfPW51cjydXXm9KIVEvWe1Wz6QY2a9N0HFvd9oqz3gKiG9OPHFuyL14TwA4AA8dJ8bvDqpwbzXvVM95+a4PfeJwb2UzOM8ae4bvPvwxrwdxK+8VYAgvcRGITtPB6+86nVPPfBSFLub3Ji8PE/NPUzR4z3MODG7zrWVvN7w1jwdMRE+xK6aPMKX3T3az9Y9R7IoPKDZCjwHNa28JeoXvNSRTD26QGa94bjVvGzVjzxkhA49jMqcPV93rbxgOz+9qUhrPANW5btKLHU7K/ZpvVlWML0+tFU860koPC1MRb0qtr09wVOCva46rDwRe5m7ntpEPOPZz7wqqqO7F8hjPfqivrzlqD67HrqOvTqtwLxlwTU+s0RRvWt7eL331OI96ngwPMYkAT1xr9S8iwwmPHYcFT31du+818jyPMGLqjzh5y+8vgSpvT0u1ruY06o5GsGgvLwu4Tzf0OI6ESrSOjx+7TyyFBY9vpqmPV75LT13BmY8vMbPPGtkij1zyNq9li+MPZdvAT7W2JM9fLHCPXURUTylymm9mAIRvHavsLxzlJY7yl/1vHRGJr0ayYW8m+gCPbpALT3x7qw7nyAdvGSAzzwZ5wA92/yXPNn8W70CkAS9hfSmvM4DN73aAg29DuK3PQpwhL1WFhc9XqgvPXCSKj1hJbG8b0O1vcbqqzyZGJG8qk+EO+BFZb2GbZm8qj4uPGbQjLxGTh29jaaSPRaEzTyPVZk9KDtLvPiBCD23jg0+KBzUvOjQKj0OuiO9dioHPcrPvL10qn89PVg+PRTlg7yCHR09iEkBuz/3qryWTyg9sTwtPc51nz17rN67ssmZO9WS+jzjGwo+L02ivfBilLvGo/09z1VfPFvEaD2ng9c9rUTjvOvaw7yMIwK9qrtqvBpgsLyHW6g8gUGRvLtwnjuFf4Y83wCtvKldhz3G/gI8AQU2PclYpT3+7iS9XwPxvP2qRTtVmOS81U6KPLYfxD0Xglq9jvKJPQtQ6T1QnYw9Yt6Qve7fpr2B15c8gctPPHhDuDydMly93GvvvB+aB73MZPq7de53vakMVT3jdy67TNpCPbyGCT2KNv88yL8VPt43bLxJmCY9XgOovMB6eDsMYQa9xXadPUgEHj1W3ke8QU59PHGkZ7wQgvm8Lf1lPf7unzzonHM8KWIOuo+Mgj0n1w49sykaPiA2kzzzNgk848Y+PdchELvCpRg8ibISPk38hjy/LQe9XcrzvFvJ4ztosfG8cm1bPRDIlTvPowO8XQLtPAGg6bzVkLQ9nFEOPBkhjD0s4Pk9ZURNvfPj6rxTWc484JRcOyU6FT3KOp49CRdnvZdsbD3G49895tOSPSYYk70aQBU7xXAKPe8cPj0tFQU9YRkYveIKEb26ILu8hC7hu7pHlr0LEfg8HzCKvIcJZzziCKk955yKPOJt9T0a6aC63PsDPYXCrjy1ui69H4cuPfOUnz1LJtI8R6Cmuzm9z7ypD6683vQyvThWgj3TPpC6Qqs4vUGo0TxVgPU93PtSPUBUJD4i2QY+/lbZPFqBe73okp6462d3vHCUID4Azrk9b5ctvexgkry2iSU9ddMnveoiej1bzMk86mx8vDZBPz2ILv28JgjXPVJeITsIqKM9QwETPv8DIL2YKua8hCUMPT6JGD16jMk84k+GPcPdSr1W55E9XsKzPQ+Xlz0oRX+90AycPQyfTj02lEM9gAERPRk//byZ/L+8AnHPPOr1mLwBGFu92YSpPOTQhzvDOcI81Ny5PcbNADy3Nfc9FBBSuAmc1DyysD89Fi5QvVvJWD1ucqc9fJ6oPOS1BLz3S3O9wD3lvAObF73hMGs9NKyJPABNaL2bzw49MgbfPXGTfT1qTTE+EIvdPVgjuTxWdbK9XIxZuwiiYb16Hxg+ayykPfhXHr3fpda8VR4NPco2kztDjWk9IKrKPN4X17vw5yw9iNZcvB1Ctz33Rkm7YXupPb7UHD6oO6W8xmSGvI30zzwRGUM90oEKu5ceWT3m0Ru9Juh8PWvsxT2aCo49w+g4vYsVtT2qAV898EAhPYSQIT3bPDO8kdyHu5pGhz1lTMW8Y2gCvRVD9buRR/Q8bzHJPG1VzT17VHq65RqtPeMJODvBwhk8+kyTPRSHhr1VTZU9p02VPcr3zroehSa8s8O5vfQ5Nb0Miwa9fGlDPT6dAz2za7e9i3vmPKrptD1DxIY9H8olPr9gxT3e0hw9GDIBvnF/obv8Y6C9N/HQPcG3kT1rPCa9eh0EvVvz/DwaTFc9TTk8PReKzjzbRxE81Ca8PGsqsjy2SpA9psRTvGA3lT10ihM+2OX6POZAdjuq0p88Y9FIPW5L3LyjmgM90RuDvI/UWD0uVrY9CZVcPTy2LbzVPfw9akdQPZcCvDyYLAc9Jn2MPByoSTxsMOg98WrBvKTbzjkVPlG9ygpEPct/Jrwix149/IjKvLsdC737ZQs84T+tvPsshz0F90+9sgepPaRGBDwrnx29U0tlOyOHn73X4I28nRPfOjpqezwlhd88y3SivXnMqTwzFKk864FcPbA9LT3ESo89vHUuPaT+Ar4TiTk8Jja0vdEv5LywKmE9CNKouygQ77uRWcE7mVGmPe4Zy7tIKbE8sJHtPKbDYryRVis98bihuyQvtjxktQM9EvASPXariz2RjfQ83q1bvLH/ED1itgW9BRvfvEqPODyuwrw77EagO4dnETxDMSk9BwfPPZM9RTzRynQ8w58OPSRxAjwrLyI7XvCuPQbWFbxtC5s86aIfvVMOTD0+dB+8JAZ5PMX6qDuGg/W7JmlWOy9lpbx5r5Y8rTdIOxnnYD3/vEU8poVcvFrEJjw0sm46uCo/PP07wbvkspU5f04GPW7aSL0BoL+7PSOguoMKmT24NsS8iQ+EPe+j6zxQT5e9C3eNPJ6AzLyDVoI8dmqGPT+sZLrRLAc7aEaru7SOcT1NUzG7VnjyPE0ypDwVkJe8Va3/uyStIbzCk2U9g/pEPfchyrucxhU9J06vPAoxD7zWDgo9bdmgO32z57xXrMm81WOxurvhoLuGS207t0UEuwdOBT3+Kbw6hicRPai3VD3X48I72YivvA1LPL3LtKk81klYPWv8C727+Ic9R2mcPI5vzrwM9149frZgPK0hDzyj2ss8AWCVvE6rTD3dg1890zL2O2v3cTyDLKA8GirCPd6cHD3Uxbk3sJpPOcT5Dj31qU685tQTvKVyibx8LcM9NR87vR8Aqj3q+og7+JQru941czvaWYU9YWxoPQ+yqD2YiIC7xmCIPGyNx7sLOxA9/CUhO272Kz0T0pk83p02vELrhb0BxKI81Qi5PbAzgz2GuJa8u20oOhi7gzs6hME88dU8PQCzpz2y8ok8gWYBvaz3MDy12Oi86gMHPVecPL0X5vO8B8eiu7wUPj2LiY49DNuDPL4lFL1zVZu9hJwSPeQk8j0sGSG9ArHhPVGIMT3iWyy9arymPV76vjwpvb07+w05Pfk1Mb0ezMg9mPmlPQDDwDugEdU8mRbJPHDVPj7SCmQ9x4F1uxU/rroZzEk9xBiYPAqm9rti6fm8ZdIKPoQ0Nr1608Q9aKwkvHY0DD0FBky7Kv+2PYo1nT20/e09NHi5uu+e3jy+yp+6xtGoPU86mrsQ2n091oMGPTgQd7zvsNi9BmA6PeuZDT66FZ49JwfJvBhA/rssqf477aEYPW+2cj1lGh0+jDsBPfBYA70rQ4Y8nzscvXn2Lj03QG29HwKSvb5jn7ySDS89dgSaPdnboDytZgq97x2DvVinlzzilu49PRUfvZ4dCT7gomY9jsMvvT2tsj24uHo8hXi/Omk3Oz0oOSS9NXywPdrHlj1SyS486+7cPIBCwzzmBzY+ODhWPZ6vCjuinmC7AaiFPdeB9DzO0DC84SMxvdUvED5f/wi9FeulPYi7E7y+3zQ9LCRSu/hFoT0XpJM9jSzkPYOVmzs63sU8JRjRu1u6rT1bZeS7y2mBPd07RT3tE+C83qTMvUwXSD1LYgM+vS+8PSp5xLw6N9U7YDaOPGVCDj322ko9jmMaPq6NHz3Ek/+8URKSPGbgCL0wHh89/e1DvcROn71UPd+8UEsHCOHnUsMAEAAAABAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEABCAGVxX21vZGVscy9kYXRhLzVGQj4AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlqV2FA9841gPZMxSj2Yjuo897yzPJluJD3l6QI9O4WQPDa1ejum8eI76si3O5RuSLy4FaC8OnLcvHZTvLyJs5i8UEsHCIEKLYVAAAAAQAAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEABCAGVxX21vZGVscy9kYXRhLzZGQj4AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlqSCo09F7EgPiXM/r0PB5o9pb5PvV3/gTq7+RI+nSsvPrAuyLtycGk+yLirPGyo+T23Edw9vkyDvYf7vztq6V2+SGeXvtrbw75ZNXy+WjUOvgYGpb52glC+b+SDvelWiD4ro/Q9ZHH6Pc5bqr0NA+k9Kf4QPtrLub0nBo69q5HjPXQfjDwBWdK93tHBvTIff73qwLu801KRvTPCCb5WfXW+6+dfvja9OL7B81S+u8NXvGgOMr66vum8Qx9KveXaQr4g4OS8qqJ8PPdIUb4S2Qu9ANodvkjdh718YBs91AaLPcmfhj1ZGaQ+wZOFPszPQT7U+zw+5IoSPlQ6hj56TpI+Wk6PPtaG472NQaY9JpTRPNmdFD5/DDY9DtU+Po2wjr1fZS4+J2SrvMtlMr3yoo0+pieFPtQvkDuy8je9jDAAvv3Xlr1dzn2+/AiovnnnXr7mY8A7u0DwOoSADb5sWYS+xlO+vHblQj5wu/89v6aavZakxjz7qoS9mhXSvcoYwLwLMU09RLOnvB0Qlr5xXyE+nF3xvdmNgL4tuHa+RTWfvWXAnb7im2u+oAXtvbB6bL7FSz++ONOWvvvqALxJigA9jRQ7vsYOoL5HE+y9ObbkvU0BM76xeAe+byg8vj97Pz7+WFs+vP6HPppeiz4zXps+YxdUPi7zVz7iGVA+RBmHPvUTlT6F0h0+m+IrPi5rBb5xh0g+01S9PbXt/L0J/VW9RgLqPQH+Cz6GMg4+vpQKPoclJ749TfY8CdwCPVjIjT0bPac9ZZosvAGTHT4WBfq7Ar/Ivak1Sr6v6z+8PIbyvfG4VL72P4a9c/RgvsOG8r0422Y9xgC1PHEGRj6ifTi9ifnaPQZwCL4NNai650SmPKAXIr4FGRE+P1QpPehwAz4/LSI+vtG9veWx+D0vjTM+RK9/PnMYiD4uS7o8j2l9OQQeAj7Cuh++zHT8veOji77xCS6+dxqYviweFb4Td5i+ASCfvghyML6nxbK+5d73PdJJkD4dbVK9SawjPj9TRD5EogA+KlOsPSwktbyd0OU9vvSGvXNCXL4EADk+2S0KPodrHLt5SNY7ojFePiLvq71SJgY+7NhTPvRXBz6Ybfe8CcGiPQ9HvzypBU2+IAj/vbfnob0v59E9VRvMPLM4Kr4JrMw9KfjYOwOU+L0CehQ+ccWZPe1u472u8Nk8E1b9PPzHFzu+iDq+FYoZvnyOKD2tdiO+6XcAPihMjj45Cxw+GaGbvdMwvr2FuiM82/QVPpNoDj7SiSY9JOsrPkd9I71F1kk+RjIbPkMJEb5EQm49+69NPRCBv73Bz1c+Fv0JvH4bbz5rXIk+DKjSvbF/BT7uSyc+V2NkvRSndDzuAM494WTKvR4iiD3NXPe9opo4vjDMYb5R+p08lMTPPMFL3z1IINA8RYM1vcRjCj3OU4I8rW81PiSekz3fgey8tlWOvJnm4z0OYrc8rXDXumiPQT4LIJO9AGLWvLuyXr3yNk6+dXEqvipBAD4jjFw+uSYcvVL+9D3lBxo+cn+RPvcRGD70CIA+cGqTuydt9r2H69c9+oymuzpjxL2riDS+jUkavgXhID4o5x8+RodhPf2QGT5W8hO+vHUyPn0Z870OHr89Th8NPjJBfT5TMWU+yFrDvcaZqb1gtoi8+t5IvswqGL5HaIk89/mjveoFgrwX/Mi9BA6Evf4NPr3ajeu9M6NjPXrV470PkRs+ysZ6vW3vMj0A9SQ+zmeRPXt4fD2TRLa9ts0KvZ9DSz0fbYa9/28ivOg8MT5EjxO+FXJIPoIi3jxoWv69KT2AvFftDz4h7GW+8IlBO5X8I75fG8M9ke8kPvxgiDx68US9WXhhPsKLCD4B0Ig+EuJHPlqRhj0Pnla9MUYyvtRTSr4TjDy+SRDGPV+p3710m6S9pOYuPLNCo70TxFM9V3PuvTlRuT5zwcc9Su33vc1ebL6B2o6+lMcvvntsSr7YKgy+545MvtKmqL67v1e+12IzvY0kyr1vXOW9Hfwxve6Rd76aILu90sQivouDb73bdMW9xPb3vGwWOLxKWVk+/MSRPuIYej7I+xc+Rpk/PocDZz7gaJ8+tPuZPoIX4T2rA34+/7R2PtAdEb4HNQs86lgSuj0NIT7tXxu98u8DvoP0Fz7AW/A99aJCPvXvFL11wcM9v9y1PUcJQD0LLyo9g1sWPvW+P776JTK+8HdBvjCVsL5aajC+oZQfvvnTRL5gLrm+o7+WvVddVb2YW8m9bry/PRUADD5hKPS9iXAEPmYpKTys5589v1CCPfRHVb54p/G9W06NPW1GSD0IgwE+6vc3PukPlTxT4WW8SGwavbo4sj4yVxE+sc19Pv6TJT3ispM9XYZvvlca+D3T17+9AhmXvrMsgr7EYgm+GVMJvh9gGL5Gt5i+3whyPisgED7AC749tDUyPVFFPr4vQmy84fuKPa5Hpj265Qc9ldL8vJ/Gor7g8Ao9sKWePS8EDb7j7qO+QYcUvlpQor5LuJW+T3SUvgtNhb5ZQ4e9KWGmvq64cb4hNvW9Q0+KPKzL0L3z4JW+awBfvpqBE76SG+W8YlSePN6lFD5n04S7bZiFPY1caD5DDlw+S1+ZPpifLD5ON3Q++ZprPnS5gT4aY/67S9FSPmqP9r1UvQc+1vZavY6cNz5Urgi+CyvNvVNDZj7BIJY9LJpNPuaEnT57wM87FDpSPnzLXLyIax49xA4lvqEQg72ap2u+NHDGvn9WoL5xwSK+kjAEvrxzib5RjkG+l5u7vSCwpD4vpgo+SkqkvUxNWT5Cnj47rXttPnEaEz6EBEc+PJUTO8IClL5npjY95rQEPQ1J472MYcq9EBA2Pe52Hj7utKS9tEa/PU8x27r011Q+mvM6PpGQiLpXMgk+OXilPcZ/Ib6xtVw9Ey68PQkam76QgHM80akOvhxgV717GEy+wsPqPeBV2LkWqca9oM+JPaVRYzuzjZa9cxXCPIkFODwWdA2+C9MIPiX3Ab19FRA+vq0Xvu5747ywhF096VyGPdFkrzpLa3k9ArlUPlxTVT6kaxY+LXeFvb9sAD6HaES+n9fjvMU+Hz7QBqa9Bf04vkJakL6JC968vCxiPSXgRD0jrC49+Csjvnq5yD11+4o9H76Ivd0Swj2dJE08nIPsPVfXs71XozU++Tp5PQiakbzEqdC8tTAcPZVH4TzTTvg9XPSkPZpeej5IxEU+cfgAvgXDxb3JfIM9K/khvaFcRz6spba8cewhPq/SOj1Cfhe+NkUIvuV+lT1Jk8y9GvkKvW7KdT2BZKQ94Fe4vNKsljxXJCi+j6Dvvbo7Rr6NDnY9hbfevSfU3bzL9lm+8optPR6+Vb6cdr+7O3jAPehxxr0jJqu9QY5GvR85GT7dqWQ+pJGOvAZ6ZD4NqIy9HDXwPRX/Qz3CkL498S8NPrkRCz73hJA+isI6Ps4oCr5TCTa+AH39vcKayb014OG9wtWcvhH4U76cZOq9q7ZJvoEmIL3non88PKbKPeyCAr64xv85OfC1PS7RVz27l5A9iWBAvnnPEj5YuBg+4SE6PhYM1b1JDdi8+SGhPdxu2ryPtjs+77olPoFmGz7D93U+DZInPpARpT2/ao++eYFNvrjmBL6nmCG+X+xhvikHkb2ZvK6+iJUgvrquxzzwLmA9MbUcvZsVPT4zMpu9wDDYPaYP6T2nqXM8hTjAvSwQNL5Nt409uFmLPD8qMz4kWo09Sze0PSiyTbz9dR0+9cwTva2biT7nSUU+jjWNPgmuRj42iQK+8u0Gvqyxmbzc1pU9uGbKvVueDb49J0++gXYpvpEhI76ZPf69clFYuwUAhD2Dy6I9d9+vvMazgjxRseo9XGQSPkzWD77c1se9fkctvkkfAr6xhTE+smsRPun5uL0mSPg9kEXiPfVJarp4rYE+FUtKPj0L6D1J78m9m393vRbdzj3xFAI+ov3ivKYmKT4LcAg+of/cPR1ohD4wZTk8T+/kPejB8z0YAm4+tNh2viIaLL7zEyg+AC6+PZ9vKb20oMo9l6NlvpgiBL7+pSS+PHCdvbyHi71tcCY8ouhqvon3Fb4b3WK+s3ravSXFRb7GUpO+TTGdvkVyt770cBu+ne4mvlJIR77jsja9bJVXvgD3Nb7AWp++wYgLvR5Vw72nR/S9JtQCvgWp7T3QitI9M31+Pb0usj5Whxo+OuZZPqFGbz6u2Io+n/BuPiujCj4fe4w+MPdsPvUIRL78hv27uVlePcoi8TwQUXG9EQ1yvQDKMj6+oys+KkA9PdtVlT5vOBw+AaS+vZMLhL31CBY+W9MIPQaZ/DxT5Tc99cq2veJaub5yJoC+sGahvYYDlb7TJ1W+MGqPveYLGb2ko3G+5AIiviJayr07Iwm+bRCAPbAFWr3FNgU+H+QrvkNZAD6wtpG+cBMBvv9t/D0fQNk99BEWPt75Izw/kHS907djvtCF1j17suQ9UB+svOkzFb1VTfY7zUuXvMffFL40iUS+v2kRvsedDz5Qksm9zNUQPoA1U75KS7u8AIWtPaL4lD52Q9W7HN4pPXZRBb41WrI9dMQqvO8LGz6Ehby9QmZ+vW8nHjygoDO+VE6nPUEYq7y3mB++41QSPhnUK7071N29RiMLPqPL9bnoYSa+nC7avaJ76D0liE4+wH+qvfJJEb5FE6S93CSDPN+0gj6sHpM+OxELPiC2lTviubc+fp2dPXWToD2/Ug8+LE0BvgeLTr58Bda85WYivmjejr0s2Aa+7ofCPZaqUD5WIxG+81fovaZZg70TcIg9lEfDPeDk0L1arkY9Q9dfPUc/fL6nXT28uavuPAhxgz58fY8+bBQQPpFjLT5hPrK+uX9Vvi+fK77it1U9Zho/vm+sLjwMJII8eBwUvmhnSL3gs+O9LZjKPRjMvL1yAB4+3VVCPuChOD6td8q9l2SFO/5ymr0poPK974OZPCS1wjyjo8o9OP7zPVfXhb2mgZM8U4a+vf27lT47eDQ+Wo1OPkO8WL30lLC8A0OQvSkC7r3app27dJb1vamWr751QFW+6rmyOzSgib6HYKK+wFHuPZhfYT3J46I9Ko6svLAkG74uxSe+ots6vYtGA75OYD69e+b4PfEQr70xvES+87/CPer8Or4y/B+8awlOvbHnuzxaI3Y9D3ngvSBYyrsbKT++H6NAPbaEmL0kllI+YQdbvTZlOz0SY7M9uiFpPjY2iD40Zum8un57PsVHrLy9iQs+6RFLPf09370C/Q6+GsL6PVaZQr4WOTS+eeg7vY4myzzmlGA9AjWIvVLxKD7jpkY9ijf9PPEmuT2GjqK9RLCYPah9HD5epeg71XACPhmwUj6FEPi8YttWPfGw871JIAm+2hBmvGHrFj2Q3rK9wNY4vYupRL4SKXC9YO81vprt570Zas89INv2vaHMpDw2RdM9Z3uFPW7u1bwVruM9g+dNPZUdur1lGTq+XR1NvsXZdT4ySAC+IaFUPvKAMb4tuQY+/jshvraFKT7c+5G9HXzWPepdcDzvdZ89MpU7vm4kE72bIGs+u1hZPtS2mL2kyby9ZI5EPhbOqz2ddGE+NlMEPiZvfj5pVY4+sSnjPT9cOjynUxG9URUNPvZ+AT72x7290esevov4mD3mP0m+wwX5PZIPsDxwtjQ6qgxKPe9iHT0iQba9PK7uPYIH+r2wrwo+v1RevtcK9735D7U938iuvc0IHz4Y52s+r3eFPuc8X70+/Xi+/dzlvE26H77f6229WpcjPif7/72EL/O9fe0wPtLetr2m/8Y9kM9pPd9tqz3I/4M8G+6sPSrGy7yJjek96JzNvakEAj1cWZq9lh/+PIsGAb4l1se9ijVfPsYXQj4X9+S9LvUuvtuyU75WmT++TCeZvYK/tr3KdPi9qWgIvSP4Tz7TeZY+WVVBvNsyiD5AxYE+y3O6vdEYoz1O2tU9xvObPJU2kD1D0Ng94868vbn9pz044Ei+QBWyPSoS4b1phsu9vg2JPAgelj6dsdm9IGUtPq6X7r2yUbS8NQAGvpv1Ab6zQ4i9cK9QvlTkKDyFA409IwY1vQ7VVLvE/lg+QqANPhu1ED6ILdM9qViiPc9qMT7SexG+sv/uPdnR0D2zZy29J8h0Pi31EjyWNTc9O7o4vn20nD16ZRw+Iy8rPhyPMj6Xmcy9PDHvvU0h0rwR3fm8hkedPUIJOLwgmze9QIqGvQoVfzyevuw9m5XVPZJr2r1jNpW9fpJWvupdAD1WM668VVMdO3ttTL0CayU+DmFlPht5KbxMBdK8hXcmusJssLzOcY0+TA0YvjvO/bu+2Rq+WQCFvT/Oyj3JCvC9E87tPbOdR73vtSQ9rFGpvWC3mj7HxX29y28SvkdeDT66SMG93DO6vSyANT3AYi69Z5hMPrdJ8ruawck84espPq7rU7zxXE2+OxcZvR1Fkz1QJKE+ufYSPcn6GTywmTw+B+GTPScPAT7Bxrg9dk/pPRg8+j0l5Qe9TSoTPvKkz70Kby2+/Q9QPUCgg72wx2C8ul6XvZlUOz51FDg+ckYqvvDyOD1qm+Q8k+gEvsC9Vb0w4AO+eeucPdXRDD5CSxA+XTKmPRh+Orwytni9997kvbtnwL3H3qa8mYmwvTGt+z0b9P+9qLQVvqlmEr61SdA4IVyVvGoSVL6uEB++42LOPBalN76N49w7xYEVvr4J7j0yVTq+JUj9vfw6Nj4sd8Y83sM0vp7iHT4oowy+V1iAPW5HLj7j+Bm+Uka+PMw+4D1x9FQ+SA+GPoSfXD4GexG+EBvsvbuBfb3rsKG9st7JvkfdWL7p7p2+MHylvlisNr5CzEO+EpyMPFP+Kb0F2zm+b+uvvJzUnz2Dzvo9TkQSPoLQuTz5IvE94Qmmvbzvk74L52s9eee1PT3BCz6sXTA+qsS4PEXpOz60kl4+YGEbPpeq8D0ts3w+1g0wPsk72D22ZQq+FBlnPRFQtb0+z2w+aH4Pvc+6Nr0CZp69kUQvvsZK7btLa0O94YjIvZ/k+70Ay5G9Kc9xveIJUL7IIp89ayZEvpGCtLz7eSS9FQDqvVbRgr2YYhI+xBYqvu5/MT7eGAA+QfQgPsF+kj0g6909ZMgUPrBiEr1afC8+m8qwPrzyfj7nAiM+dK4lvnZH4D0Ioo+8fklwvhwG6bh4lFc+sdrnvDwG3D1HPO49r5oDvB8ee71kXMo8/FyAPTlADj6KWJa8szyWPU5zJb7pcqM8zWP9vbE6nD4VVZg9DzzfPc9F+T1S+RW+EsV2Pf7PaT7W20A+lEUkPkRY0zxc7s27FaAjPrE0Hz7Ctzs+baqSPQ4egr2is6K9yfzRvOYxML6VF0o+ezM9PgBt3b0B+3y+S7/VvesHYj2Do/G9R8OuPR8s0D0GyA88xpIUvkBKUD2Onh6+BjAjvoPkwz2OHwa9fl5uPlRqAj7XY/69vfvAu6y3Cr7rQzS9Xn+svRRtq71KiTm+/PUNvr8jTT2Z6iY+rVa6PZ4O8j0Q9PS9rxUAPggSpz1gd3C9e6xJPRV3qT2R3n0+wtwXPqozCD5P1lK9M/cDPo6RRb7rXwc+avTXPax9Pr62iQS+JOVbvU36zLxnO3w9wyAkvqbFGT6d0Q4+DHdHPsYZIz6+PMq91zeovf7ndD7HF509vuoWPjPJaD5MjIo9xUwlPYj8Qj4y+DM8Lc+ePMeltT2/oyQ+ieTTPXxd+j3BoJ6+F5+kPYKQmbw2izC+fKYgvnpXQb7Hk+e8zPpfvdkguj0iWGw93BdGPeHAibuybj2+Y7fjvZf36j0HGCY+vdhNPlQuOD7kZGM98sRAPonN4D2XxVm9hHcZPpPWiD4td+I9F4sGPffS0b3dBoW+ehdwvuIfP72UuZ2+NLDDvVLUar4k34y+lsQOvVk6uL0wmLY8n0OkvY33kr2ASi8+q8+bvU4tHT5flHA96ODePZZNqjyP2tE9FM8wvlBWkL13q0C+D55svbh4Oz0fhOK9tQGrvS5HMzt+cqg9a0lVPqfIi71WYJo9u1x1PcFq4bxwxve94Z2+Pc43Kb5MQtE9+SltPUu6gbu6ptK9kjicPUuXY7sXEOQ9dhhLPiy5Z71W9cm8LBsIvcRZZT24t00+7mBuPndeKL7eRHE9rxVmPve03L3OjaC96AYSvjaQXTzUdIK9fpUNvrsssz3VaRa+EWWyvUhpmTwv+6y9oB+WPQph9b07xKQ9rf1xPp6ZUj5CDpq8lYcjPra18zxCfqs9d6mhPZCBtT3I9e68MGRyPWq+Xb63l+m80sf+vCg+DL09aKi7oj2mveHsJr1RzKY922QVPhmx3DwNRwU+fAk2PsoY6T0KQCE+fzPDPSipRT6++HU9Tu5FvJXrUD2b6VC+MOASPI7c5jsgjqE8JySNPBk2Az5v7fS9JVSkPUGs1b0XOCg+8IdLvfrMer7GYEG+2Ck5vkx3kT25m/I9gTiSPSl3Tb7K3zC+VXLTvUvqbD7MMuU7yM7hPQIf1T2urwo+BUgOvC6uyjwRgC8+23yyvUJjmz3gTwU9pkOquh1qHbo7QFu+PH+VPcKDFL7AwmY+nXQQPsMPXT47oQu5PyelPdFLpLxJF5M+jpYYvmD1nr3VFoQ9HbpHPaNfuzz0hiW+ukBRvu964D1cR1q+BKg1PVWaHD74hiQ9OGHVPNpOOj47J3K9GiWJPbNF2r2eo6K9RUQ1vjzStT33Yu49c2N2PSUKIr76yjq+i44Pvmt4PryjV7c9DrL7PZRb5btACDY+d38+PPoCajxz27I+gu8xPs27lb0IIt49fRCyvV0qEL6e4wK+0z3ePUfMLL5clEy+mdlfvnirvD02pCE+fHzQPaaJ7b0E79S9CxL5PUstcb33lao8ip89PULx/b2STDq+5cYwvF9VxzzpDDU7BgXPPVXLCDz9sPK9Rgg8Pp0/Nj7Xdac9mXm5PYW5oLxcpx0+7JXyPWkebL7KOZY9mo0yviul/L3wOws+y5xXO+RvPTzruSi+BVqovaPQgz5zsAI+4zLLPeM/xb0wB7Q8otvSPd/xcT2mhtu9GtfRvJ52Ur5gYzW+kLtcPRVgAT6q5ok+0i14PumGpb2fl5C+PTdJu/qfwb273T6+kIU6vnlkf74/o5m+7hhsPVunJr2wH4G9wfvSPQTFCjzVg0A+YTCqPVYY2rnVIMi9ZiFbvXB7lj2IaAS+p5oivtQsZr0fLIa8ddQ+PmfNfL2wqTE+pTQVvQxOgz62Je2761+bPg01qD348+w9am0lvkMdxjx/68e9TnR4vs1uYL5sGqm9KgCXve7zPr3XX6W+dXsAPRfSzDtsJc29u98aOj5zyD19yci9A5qkvT57h71GALs9mqAivrMX7T37Y3k+4CwPvKW8vr0iePU9xWkSvQiuHj7IuOE9xF5dPTEVbzyltwS+A6kvvncH0r3RDcG9wx6DPeGgOT1Eb8s9tv6tvWzeID3sBMu9GOk1vru/DruZFe89xdkxvvySZr0xdkc9NKMCPuyqh71wr768/M/WPJi8BL7Ycoc9zgcYPiCfHT6L5VM+Tk1bvhfbUb7f05e9xltmvljCBb44Mwm+detNvllqO716kVW9NrKUvvcofL6kxY+9bxuAvqv1kr6EADi+S95cvuSjozwOMS6+BhtGPhF8gz7mFpw9tHR1Psq62LvtVdg90pvevIT2Wj4Yl+w91wUdPlGzED56KW09pmKXPjuMkL6B2IG+8QYHPipt6b2radS8Hxu1PYWLib2W09Y9MoivPf7IaL7d00q+zeNSvl8phL0sEJe9oPIjvXnelrwO+K68ZGeqvejCUz5ietI93nKbPRDkGz7s8fU6feGhPZHH47wwYKO9mzh+vaEF2D1aww6+MrsIPn/8UT2vr1i9T2MgvpknED7zcWq940eAvNuSLLqOh5O9T5zHvUctsj0x7hO+khr+Pdo4iT0e+1C+9L+aPbwhobx2tHM+dbBTPVl1Ij4qt8W8avwtPsEwAj4ykQI9CqxEPoKfuT2TWjC71PgHvqBNnT3MQSS+l4eAvcFwML6pcM09fpgXPsMaET7Miwg82uMtvqwwLLxhNoa+0ANNPmKPjT1cWmQ8xGXJvRJ9Qj09s+O9hiT0vVYBFj3q2Jm981GFvLm/Db6iKEA+kn9sPpvITj7qafu8Mu9JPfkSmT5tygo+IReCPg187j36PUw+RGuzPapxED5gAkM9hTNJvn3O6r3u7tw8AeGYvYNc/Tyq2u09d3YmPfNTGb6c7ha+QGQwvqdJ3T1A5dc92k1hPv77hDwrVBo+JpoNvEnslD4qGMI8NRA1PvbmFD7kkj++Cky0vUIJaL4pr5y+9aPMvlwOqr6CkqS+Ah3svTUWdr62AVS+6vHsPXRm3T0oWgc9+0fAPas9RDzyYCU+kHAGPnwFw706wRK+UbcyPhTZ2r0boAc+sYU9vkkz37yW7L08iVP5PTS22j0UzMg9xV+qvUAfIT2WqPu9DQ0IvmRAmT0YfiK+Y1TUPXLaEb5B+8S9Y4fDPbBu3bwGzQi+9gQsvY/SM74usZW+19kVvvyTJb0o+qu7yuLoPQomCz76H1Q+MqYyPODDvr3avx4+kUcXvvNgor1XYGI8fwyKPcVCgj1YKFY+4tqrvRGRLDyM2/u8ulIAvqBcg70es569l/ScPvG4hz7fLzE+3zL9PRjzcT1ohBU9/Gc5vSbCPL5gbdU97hn/vSaLOLuGahe+DJKLPXzNOr5/zyu879MlPUv3zz2Z4hu+oDNsvqTZDr5sfWu+OvHtPYR2xb3WcoI9qKrQvdW2hT0BA8O90AODPnahTz7lvmo9rrlXPSZeET1E8/w9wFdhPSuLhj0IFEm+dBhMvTYjN76b6Jm+BGYivuZvuL7z84O+1LakPAOcCL7/tLe9aI2YvS1bLz7HlZo9s9EavZep2r1ONxa9XHk3vsgULL1WgSO8O/fDvfF/hT2cic89/ruuPEYenj2vs+89m42avH28VT2L0v08xhjaPVDMNjwOtCo+FXeUPXptRL5txgK+om+zvAs2GL66VlQ+aENiPlpY/T3t1ac9A6+FPVzjs72wNns+PTsfvl6qkrwsgSe+tghSu8SXQTs8+yc+yEYAvmHsHD4zPSy+w2gbvjXBez7Zcg0+oSYgPQ5Wij2vclq+5Ic/vqSvjrwtjTK+mMCxPUnxzLz8ub09TXF4PbntL75YbGm+NipqPdlSBj4mf7I9ot7cvUttGr1SVTa+wcIdPVYIvju44LK91Ob2vQBkar4CwrU8VuWOvagBQj0pwL69wvIvvbIaXT3mxRI+5ZX6PdPShj3lJVm9LPrdPQowib5hmEu+Ns0zvv8oj74zegW9+uwyvZJgLr2y2w29NxCEvguzfL7/ISu++U+KvsIwnL4aueK9a3XFvVzoir4rwmG+odSUvU3CYD3j2LE9/zd/Pt9tST3DNp0+n4l/Pkb8ATyYhWs7My+VPuDxmD6rdCI+wbFjPoLMfr4N8yE+NzXHPDUjAb08PFy9PKUauyPdjz2JlYa91hgEPXz/wr2AcPq7ZhjbvZCLK76ouTU+EBS2vIwSYzwNxcY+UMYaPiOrRz3JZJg8fwkvvdbuYD6KsUO+nhSoOmmPQbw2JT++CM11vpO6vb0ql2u9Gb0Qvhz2cj2llOU9ispCvouOWb3LuIW+1TUcPvBpPzvVfRG+tcKuPVhfxr3g1d292D2oPfRLgz04g/Q9FEStvTGPp733xMA9uOcFvvizwD1YGCu+Ba0ZPhq9LTzMNWw+0SB3vcRg871SyK+9apiKPs23iz6rnAG9e86UvDpdhbz0kcs9wCPivUoFyL15Gq67YrmQvdxJZL2oK049w6WgPbWSXj3jX9y6SIRtvibNSL6yVa29BWMQvpkoNL1doDi9TodCvtZLcb0WNz++Bypxvgwihr5F7xq94r/APGYKFr5SW9a9FJ/JvTjiE73PQi4+U4ehvYupCLxJtSC9ea+uPZyYE77aoWG9289FPkVXUj5XlF69iORPPvqiYr6tB9e9csggvrd8FL1v89y9D8tsvsrPGb4m9qC9aNuTvjjzG76I7aG+347gvTNUWr5B/KC9hTxqvq2oZ76fEkS+Mt0Dvk9KCzxZxZG+NHvevGormT0lCnE+w4pLuz91jz5Np44+qreKPlqvwj0pTgY+Xd1qPezYGD3+Ios+mlysPriKL77LnwG+qbcKvuq94TsnRuo9splnPfRfXz2p4IA8svOXPSw6JD5F+z8+NQsePdN27T25P3y9GH/hvQI1e70yz4s9YpqHvRLae74cg4K85C7YPHReP75Do4u9xLGIvUqdST1sgOo7+aVmPebxxjxMDz++1C8fvtbXOL6vsQu+vwgLPkzyIT4QTR8+3uAUPo/cRT63yE+8AgUvvkYRqj2ozkC9C2+HvUI4Tz5jnBA+cTr2Pc08x70qmam9CKXCPe1nlbyzeEI+olJFPXtw8r3jaH2+H6cDvR8JEr46l0O+Nvlbvehy+r1k4/W9Y9KxvVSARb7vGRq+ZWY+vhhUsD0XfIE9HWkHvu3MLb2yPpk9OgdZPb+RFb4QKA8+JEwePIKp2zymAjI+zYbTPDZLJr4mwxc+Bqf+PYHWAT5TQvo9BF+pPUnWMzzMKSQ9hLLEvQ/LTz5KgYE+fniBvXTLh7zVQnQ+hBAZPuhbXb75apw9M33MvcYHE76/N8m803Bwvg09lb5wMxO+Usc3vrt40D1YUdA9Vo3CvV7+T73I6u898/M0PhD7m7wr0ok8jlNSPmOQgz4ycWw+jdI/PrXcG70x2BC9CPWhvUPxEz6dE7I9mMcRvvG2mb40czi+C2+evUL8E75R70O7zZeWvfio5LxW0Jw9WoDVPf4qZb3RrZg9rSrDva8qQD0khx++ddoRvaraCTyUHIi+ldEOPnCRT73Ofj29xSAuPNTeU70ZvgO+qBINvtNPxb2mDqU97jhOPWsKIT5nwpk9KEphPtscIr4zAx29DsEEvpe0Gz60She8VDoOPquULj7Qcis9mn9LPkBzgTyCRAM+46VGu1TY7z1GaYm9K6wsPv19tz2Nrh6+zTITvogU1j0B3Co9OPLJvdSeyz0o8zQ+pHczvSYDCb7FqSI+RRARvtw/Aj1BXGw+pQo9u2WR2z0G5Eo++oJ1PSpBtz12XJO+hcyPPBYohr7hT+C8UhUUvpKMiL5M8YK+bAJ7PRIxsr1i2QO+hydEvrmiP734yzM+A/oWPlcxiT3I4Mu9MbP0PBsVGb5woOS9U66RPmOLXT4uOPw9kYZrPqKOy70nyxg+1aolvqz51b1JMEC+LAhoPEDVPj7eNR0+msWdPeAdr73bghE954uPvTXznD7loQE+LkPvvZEDYT758YE+FJQ6Po9j9z3cxrm92hvKPQJxobzRgRS+T/DcvcnfrD1GMg++sAggvioPST44kMw9Jc8RvlbBtD2pmCC9ORgkPVdhlD3vADI+48tNPvasSj3tUfq9NiYSOxJaYr3XR5i8zsLRPa8B17z2x749s2ervaJdxb2o1x6++QIQPPg72D0Urgg+pXmLPVqqCb4GWYG9kSMrvkFSDD5g2xQ8lbUZvkZrKj0HR/m9RVTxPDH9jD2QIY29Q92YvB8jTr2WcDC+tsjAvTGcar1fJxu97IqOvTGskbyn6ty8fuRfPdrgez0qghc+RxdtPmtpTT7c0lI+XKCvPV+XhT0cm9o9dRExPl5KlD5rasM97ecTPL6vhr20s2y9DTe1veonfz1Y+h0+Ta1zPEvhoL0rST48FNSrPSZgKz7BlDA9z5Z5PszfkjyoZQi7aE9cPHGKw72VQTs+xW8+vawzDTzDDwO+obvUPQtxnL2HeAU+9cNcPvehMD0OECO+j1MyPijv+z2f7HG7m70hPjh6xz318xG+u9gNvRAilr4e+x89EYoVvkvGhD2kylK+mzidvaWJAL4x8a89EZRWPTCgnb3L8IY9uH89PjMrtT36NoU9Q6euPZdWK7zlzCQ+3ifEvWkrbb6ieie+WAODPZReqT3lD1Y+7iWUvf9FKD4uBkG9sIH5vaQSXT7bCe09cLE2PhOR0b2tliY+AKT0vNDkdb4BSK66NLZRvdvH4LwFmx6+qnkYvt/1mr03fC++MtbaPQ7zib12EiC+3AF8vkM+Bb5tXhW+z3+wu3jw7DzckOu9mvJOPtVWL7i7hsk9lvcuPlBIS73dQVu+owIAPoJD8jx74wq+21ZCvSNtmb7hIGk9+0t9vSaMob4tpie+ggbOPJoHJr7x3IS9DuVQvSgT5j2N/Wq9D026O4JrYT5+vU29+12JvIn8GT4MURO9oMoOvSElib5HeUW9m9tDvZb5z7w3yPu9MeMfvlgaob4rAwS+NAwcvsik5b3CRVe9xh7rPBEPJL7I5zi+DGzwPIKDeD20ype+iqYMvnneFr6RTI4+mhpfPnRMoD1jf4c+AZZZPkkbkD7pKWQ+glqeu3X2Mj6vWY0+lsepPtMll74Zmz++KiGGvn7ev71bkOO9Ok0nvqdtrD0CBve9UlIjvsFqujvKCo+9+mX4PX0UIz7ZPSY+CA64PGABur1I9II9DDoavTCzfDzNgEo+aUihvEByP7z+YiQ+4MsSPiVNB76eJvU9GV9ovO9WrDy6Sga9kFwjPut79r1h4ii+DbsbvvdPXD6GVEq+MXQIPqiBur3COuC78NV3PvZxeD1rTws+M/QfPqXGWL2iBks+kmZEvSSu4b3Ol1y+IQTnvKplIDxls6g9nH8fPE13AD57CHk+VK23PCJHK75leA09GjhJPgi8GD0PABE+CkzdPXAmOb3OtRW+0Pc0vp/gXr6FDiW+6wHFvbHVSb7TCJ29imMHvod56D1+VIc9Rtt9PVs5pD1+RrU9+vkVPhMwgj5Xg409PhZNPgjHOT65R8G91OzHvG2n1b0eXkg97EKtvf+Fmb7v7Pi9W4A0vib5Cj3AQpi+yxIqvk/SGz4cLMi93wojvpgOqT2Sps+9IpjsPBIJJ75IlRS8+1dIvl+luT0eook8pZOPvWKEEz6A/+G90l2XvdEK6j1apwQ+z+aYPUFpbj5z0Uw+ntU+PgbOgj6ZFhY+pzc/vVLZED0SL0S+4vB/Pb2ii76ZBFi+PN8ivmo7oL3RrxO+T1OEvT2Ug70nQkK+A++7vfR6xD2Jthc+Qge8vbTgPbsf9Rc77uMKPrlP8T0uTsI95W98vTvVk72P8zy+27J3vR42Br73H849DFVAPi+sED7KU829jQVqvuno5T3LaLE9OAhuPqcbSz3am28+02FjPs0WeT6fG5+94chLPvHjlj5bzJo+JK0FPdExxT0f/068KyeMPePgOL2b7v28Au05Pf8qVb3AQCo9tRuTPRKSUz2VHII8eqfvu5GrKr6DcOY93GXwPRZBfjshe/I97pHUPaFm4bxhXki+cPjCvfvD9r0f2As+d7O6PeD+ZzyBWY+9F6ylvXKRiD2/bOg9TbMiPmmpTz4kVZc+0DyFPnUFwb2tT829Jr0HPhZC/rxGBLE9mNWUPYBrN74xyVq8Yq+hvRQBBr5pWze9XE5/PQ7+A76/Cwq9DQARPsXB8r2GCqs9C1IDvl0emb2OKTo8eyOMvFyCubwYU14+ajOFPXyT8rtuVJU95I4jPjWbdTx11ka+a8vsPZ9abLs7l1y+xWlTvFthU73oh7E8E3oBvT0nI77elce9pglPPqjVGz7QjCe+EjVYvKAvQz1Cx0K+MvXHPZxouj2+rv+9Xscsvj8V0zyw9a+9iuQ0PoyymT1dMk2+Yv+8O1HO5b2GvhO+xNowvne5nTyrJnU+7Vf4vHa+/bp61GC8nycKPvrYQD7OJJ8+d42nveRz4j3fUbY9/Wo5Pub5Bz4GMYY8G9vPPdE0sL1Wsgm+pCNnvkbRYT0UUi6913KHvQuUBj6resm9GCEOPrbl4T3J+ye9MRQ2PsXGhLwM7oY9pw8MPgZTZT5xgzw+Lovmvc08RL51hWe+jDaUvl52E71A4Hm+d8k2PX859b1bNDm+SVEzvpz9H70hcz085HM9Pb5RB77iXzg8EIUSvoRUrzzw0wQ+6hp+PFp5ib7NA+U992SaO4Qzu73dnC8+0xYrPt8tbD6nqdQ9s0QLPH9lI75KVCs+vqj/vAfPeT6g4LK81p3WvRuZwjy3psG9rP6fu7MXG76pQmW8yQsQvtG0Jb4A9j2+e7+9vdrPlj1vrYQ9gh/OvHVhhr1WURu+FRBPvZGuGb7uFZi9pRrHvbqHhD11kPO91Z/yu/+8vT1bSAm+hvoyvgS9Ozwuwg8+iEEPvnOcgL3/7Dq+9FntPSiF8z06gAe9/hOIPDqgLL7AYss9/RzuvSlWGz41hzA+6bErPtFtwL1CX7Q+sTkxvf5kDj5XoVA9UGENPuVpLT4u+zc+iz57vSSPa73rIde9mycKvmQ69z1Rcdk9EDIBPmHF1j1g+3w8O2ApvYB6xD2+7hg+hYsHPl830b0tgwK+y7N/O0CSTr7+s8S8Itp+vU2KK75ZawM+jd4/PVdkoz6iz7W8drPwvTDqob1pY5M+9UVPvoUIB74cHcs9eLuRvdn2nL1VnqW9fqw9vug8o71HYQc+NhdTvXEhhj7s1Cy9yLywPKNdDb6OY829txmbPMy2FD7+Dxu+7JAHvX2rij7IwqI+l3GmvTwGDj2eqQu+vJRPu1bhG76uuc2+OmzJvuNlsL4c0q2+H7K1vnm8hb7GPqi+MdQ1vIJO7T23E6c9h0YUPimH4D1vMZ49PBEjPs/LiD6camo9I3r8PWjppr0YbEI+etEAPjWrpr3lUxy9t1lRPvbzh7x+yxI+xmbZPQU2Kr4HorY8bH2NPjMUMj23A/S9PJMMvOr3eL2HO06+WgC+PRBon70QiNq7RjkRPeErhrxv85Q+Q8qePQQ4oTzskh++kVJ0vNLjTryuMxG+0zuVPWYKaL5oTGM8cG8rOzWsgz1QSwcIZooocoAxAACAMQAAUEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAAQAEIAZXFfbW9kZWxzL2RhdGEvN0ZCPgBaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWoOlBz67yk69pV0RPT44T749yAI+e5sqPUG9R77wlyG++Y7wvTdJhTwTEm+9+AsFvhRY+j00agK+zSF3vsSoBT55q8Q9ZBMsvTwJtT3eaZS9PhtsPdDjGb7ZOh4+19zkO7wSHr50fXk+bogIPbXbKz62y2g9044sPoIXFr62BGU+VqXcPZUZaD5rGHQ+MWGovfgThL3dUxm+qF/XPdRfBb5xL8i9phQXvbL8ED5ZhoK9YXMcPlughb7zOZM+HL8Hvnr6E717R1g+B2CvPd5fKT4lkRy+zLQKvmrTI74aNJg+t2WRPZJURj7TZNU9JOczPoUEEb7EQSm+PYdqvfIEjL6vbRu+SAwnPYLxAD1swl2+GOUPvooDDr4lfiS8YekAPOu4Kr7cfhA+skmMvRZaC70mZFa+45ezPaHnAj0RXkA+1npdvklPFL5b4UG+wrvoPRH+Mr5LMkq+jLF/Ph1kCz6VF2M+KJNCPtb/Lz0rysK86SEMPtPKDT5YokU9Ds4qvlBLBwi+vP2RgAEAAIABAABQSwMEAAAICAAAAAAAAAAAAAAAAAAAAAAAABAAQgBlcV9tb2RlbHMvZGF0YS84RkI+AFpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpanS4Xvj4IAzsmB8+9/KX5PdRLNb1943u9UlfIPXmR4bxqCji8DMB7PfhfGLz52BO80tsivgNDWD3clP28KsMCPVDuYz3DwHG97Po/PYjBE70Tpa69p14BvR0O1r1nfh4+XX/MPcubAr7YQoM9AjJWO01ax7whsL88e3K3PQbBBr3G5Qy+aOPau85hsr1wKOs9oLWfPbcIw7yaOLS9xEalvYayUL2u/nC9I+bpvUOov7238nu8n71nPQvi473lTzC9r5u7vZAfKLtZuwu90PmlvRjRMLy0q5+8+qfPPDc+pr0KpIa9W9X5vX2zMLx+udE8V0ymvAjdzjuEWxU8kWaFPScm9rxXNGs81GKRPGaIurztTrk9jAQ8vQaTkrxmaum816NUPXaJNbwsri27FtVJPWJwFj6CQVO9AvccvhoMDb7gaRg+nUgCPis3/j1GrpG9YSiJu0a40T0Bppq8Bj2ePP7oor3IPYW9GZCLPBu1uL3Xa/28APBaPCAZoD3d1DW9VRMtva4uM75bmJe+gTb9vfa68b1lZPK9wE2QvtMpy7we86S9+gA2vr3zwD2F1S++Aw9TvjCnJ71y9+q9RorevVOuB74eviG+q+6gvYugHb5kDb+9cVOcvrpsq7wPqIC+ksMBvuytCj7u5tU9B0EIvQAlaL6+sCs+atItvjcCKD5ZPhg+Mw1KPuemWD78lHw+lV44PQ53Gb6fDxa++pokvqF3IL7BKry9sWeSPgPIrTzYrrG9VTcSvmpENj4UhxO+HJ2UvTvauj24t1k+l4ZPPd/ksb4Ipo48AoTJva86Xz5Kqz294Y+LPsaeC76Ky5Y96SkfvstDnL7Q8OK8V4trvYjHwr0uCvI9XXa3PbswS70lQFa+XWh/vspu772GFV69Xgy1vn1aej3TyEa+fXoJPvZKC75y2/s9XqGFPb7XgDz8Vt27Z95fvVDJQjwTNI69JWybvnmYlL48m40+3JkqPlAbED7bOko+pWEWvktB7L0hNR09IuNhPg3fCr7ynLO9OtpDvQSMAr5lSNi9XZ4dvmVIpL01D4u9mPyLvl/Iv73TFjE94NbpvaHk1z3ZAlO+ENpJvUmuGb6xX0q+yIEOvvnIWbwPf+e9oX9QvSM74rqS0Se+K80rvoDBSLy75nC96BBivFYEzj1b5CM+bE2AuyjDgL5v3EI+X5tBvpDZbT7wpAg+GTlJPr3VTD4zcj4+75nzvf+djL6+Gha+eJFLvq6+Vr65bp29lsl6PhNyFb6fKi2+4U3FvbxTkj6+CIi9mng3vaW0qr3wtcA955tFPrJEm77Hjjk9un8ZvrExdT7gMoA9/6OGPjJY2L1y4ku9nJ3Uu0tWML4cbxO+C615vfeY970hbFU9SA2OPRXRbTzfeSK+oCZCvvXs3b0IcaW9mfi9vv20JD6YJLG9NQWVPYIAfL4yf0M+QVZDPaNbAj3taEa+7lFGvkiIYj0pE6i9jkOKvklVeL6nLnw+Tix2Pg/VJz7OnxM8rNVOvswhXL1mA/49s89GPd4Le71bB1u+V7cvvRGFn73nGe48VEaLPWa8jTyqiRk9z6+MvT/S1bsu5KO7moIVPgJuxT0Prgo+dfnoPN6rbD37Pds9ntDIPQ9W5bzPz3s8EQRYvenzkr0Gs1+9T8qrPVKOtDv6uaw9ija4PbmX3TqXzhq+rzmOvTk+cD0esXw7UHolva6BnL2N5q28Ua1dvcRHpr1U8p29y+d2vcyqFz4Jj4k9iQsUPa5NwD0qx6a9Am33vV/OaL1K5Rg995aiPRvHG7y3Tjc9ydqkvCGgtD2y1S29ndsdvukBpbyzXYm80RXrPExvVr2mUgE+1be3vVYuFj3yU3a9swrBvKZ4NrzUAzs9iFXVvH+ngT26Wv26bsjRvIbfa73WmkG7AkinvBR4BD6QJzg92H5Tu6sxOrza9ke9i+F9vTSXgrvuQao8+P66Owph2L2JPhg8Wd5rPQnf5b1xbdS5IUmVO50S3D18rQu9m9JAvgRMbDsBebY9ogAyvXBv3LzV2cy9gAYVPaLElb17ZiG+SR7ePalECr1yF+s9RIcKvqqYTb2XJx8+FuXSvZhPJb57nPe8PvCOPN/zGbyEBue8nU1APjrF6j0goau9vvcYPuzHlTzuJeq9Dm+JO9j8sL2Xwh4+D/uIugFJgrxppRG+OveyPMkF+zwbjnW97fjYPcX/s7z3q8W83+8kvZI2tD0QrXQ+gWRkPVxWTz7PppK9a73VvSwTmrsEOcw8oWqVvK9mAr5dA209UyA7PrmKebxb+ew9QOjTvfF2+D3s+Mm9p0CJvBR5oL2GP9K9TxXNPSynLzwIuga96E4JvlFlzj1/JlC9hYqCPavxTbyTgOM9pHDfPaIenD2svpu8RZkIvnDM6L1cftY9K2TovHtOGD3AbjK+dvOwvVH5JL3AX8G918s5PXIvJD22CRQ+BhaiPcgQKb2/4WE9ssnBvGQ+a7yqsfK9Zq2zvUTDDrxWmp89yFChPUOZjz1t/4Q9lEhLvbyoWD23brm8VLi8PfoZULwyr+q9V7Q9vg1Mtj1T2OW9cD84vCluG70g+NY9S3J3vfy+KTzrtki+ql8SvaOG9TwSF809YcwrvgrqHr6TffW9F7DjOwiQCr4lDCI8c1DpvGhM+T3AGlW9sEEyPh+K6L0SvQ67KBLgPFIvir1Qpr69W+ZqvbdFdzzyq4q8cJrGPu++bb1Ekwu9OGvePP5qGz6Cum8+ctoTvOswm7vFSRa7D+hOvt7+Ozxz9009vrOCvTxpUT4Jycw954A9PrPVJ72PfMY96fxUPae0Z76Xv7g8hQ+PPa8Mzrxti7o9rPcYPnCeVbznvZe9stl6vC0w3DrLJsi9bsZgvbj8jTrAq8S9rwvsPQ8Vqbxds208NKCfPaPCPLx0LlC+bq3RvatKmryrRLK9cegEvamr3byx32y87najvM3jhz1nuN094S8XPrLVBj4dh7a9ql1xvQTgrTyixIY95VLHvcrLrz1mmh47nB0gPXhrNz7tRFW+BJcXPqrcFz1T5i6+AMUSPkGk2j1ZbZQ9/UVfPNpPF76viII+TZ9DPWr6Pb0YiZg9FNRDPHSxAT3CCTe9L0cLPXqyaD1UA+w9ZXnhO5S2hD3yT3q9Va2uvdDGG7pGjtS81cJlvQG8DTwsi/O9orvfPRCqXL2kiHe98FqlvZSjlD1cx8m9s9YuvlaMwD0JChg+g+0JPV1QvL0R9jy8uu/TPB9gHj6Sf4M9T83DvI5xu7wFKdS9kkenvaOIGb6+Ybi9Sw/GvQpUFj3zIXc8vuwVPmeJBL28ugG9/RI0vWBenbyi4ju9CVI/Oz9r5j31irI9Y/2GPQ4FLDy+l+K9k397PHPwFT7qqAG9pIpQPS8M37xkHqU9WsYQPvfKSLzcTBq99NTTvdoCrr1uikS+Q+T6PGkZBTv6NNq9BW+6PSlIFD1daja8U6HpvcpsITxRda+9giyePbVC9b0/hce84ALVPUw4+D3NjWQ9mWFePd2u97y9x7o82367vaK9D7v94Og8JoP8PKKTmL3e/k+8U6QJvNHa2D3BL1o8jtWsum6UpL0mSJw9mofzvdQ9/70qfNq9lH99PdSYMb1kGB69OfIEvYAokb27Tmc9jBJWPRP4s70p2dK8O6ggvs5H271iwlu6NmAkvuIvO7zwB6e9HcfSvB33FD0kj7m8CC+qvECS+rx8CsM9+KvfvazkmzyBk3c92qHyvT9WPzwq3wI9OunwPf1nKzucry49jv9CPT8CR74QPiC9/TiXvSWxdDp+9JG9cP28vX/t1T0BFbo9l0rou4uS/rz183u8VKSCPD7AQ725hw49p2a0PbDTiL2SkJe8omxYvYqHor3Gp6o92e8yPN5TjztAWd06DvbVvaEygztpWF+9nnliPQQhSj1b0Is9s/KcvBMqoj1n+eG8dWgfPTm2E73xNmw9FLO3Pc4b+b0+Vrk9jAU1PV+k1z161la+YHr4Pf7ryb3WHT29DCIAvqI9kT1AwDO9abCXPMVWnT1vMV09mpLWO5rcM75749q9AD3kvG287r3jxV09W0wFvqIRmD2PVNc9o+LdO7YZjLwloSg9/rO3PeMdjr08vXc94fh8veQRBz4WZZU7EgYgvhgBFb6KHiG+pVgNvmT3ET1GjhS+++dEPlGv8r0ETTm+fjxRPbwj8D2MGge+3VGiPB4SGz0hHBI+1WMivuzkRD0mcwq+3xJqu8eg+z13sUq9dhVQPgD7zL3suOA9RAgFvpZdQj6Y14c+CySFvff/Wj7bY6g9DTFnvogJSb7QaCW9rwcFvl66g71/62U9okuqPemdAT195PI9oREyuxqF9TtzsTI9oa9kvV4nDr6KxuU9Sh9sPucCSDuaapS9Y7vGvWnLZD79ahI+oxakO9K8dT1wF/k9wQlLPGxxCb5B/tK8KgAJOwhi/7wh8YY9NTaRPCPtQr2joZi9CiL/vfl1172viOS5V99Gvhp3DD1SJXM+m8fbvUxCUjz/+gk+wKQZPjjLyLsrC+A6zyoQvtIS7L0AeVm8qeA4vWKYBj3ulhc+6RIJvaNW2T3EcSO+Ym+NPKRooj3MkbW9QyN9vRVCHz1Rrka+TA0fPZvmFz0ygDg+7KxQOoV28D31pAu+DXINveJQJL0Xi6U8PyEivmRZAzty2HU9XEv4PXvgg70TGp276JONvThRKzz62J69W1KKPaemvL0wS/g9Q4XMPOqQKz1czVy9AeO6vaykwb089Vs91b8mPlGnlD0THiM9cvlaPWmmyzugEms+Uh0fPWpMUL3GHTA9aOE1vj/o/b3AMSy9oXprPepDBD4+Qs89pfXwPZJjRb2Ggc+7H8HSPSBrhr3umFQ9OvZcvfo/dL36Aac9sOI+Phu3sTxQb889RV7BPag5AryEGha92a/IvdcmYjxKYJW9Vr44PppgBj0k1Ma94FmgPayma71h3ae99rnRvBUqxDzCzKI9VTmbPG5BSL1aI/I9SReXvDDbAL2xGh0+DOxvPYg2tT3jn7a9w3m4PZI3Rz6KF5M9IhrMPenc7D0ZcTk8fMXZPHdtij3ERci9Ay+1PUfkqTzG3j++mVRXPCQkAT7nqD89Z5n4u0JOlT2MS0M+hr2zvUfnob3lHSI9dnq6PW0Ynb2qO6w9cSc0vcPKN70ArrU9GQdUvOLUUL1VNsc9jTQYvfDmrLwAdFK9wqd4vTtCiDwS9s+8EE2FPTXSOL0LX829lLAKvY7VwT3k2Im99FCwvCBFsLw8qam9ME0Svo/vtr2HfKk8tA4AORA/lr0iIAi9eUgIvheaHr7cbv69sC64vQ4XBD59+AQ9efKCPJXCYbmmwN47DPdBPU6j+r3TFf296i+5PLFCRzziaFk9AMCwPZZQnT2C6Iq76CnbvWdqjbweSYU958RhPQ2GZD29rJa9uX6Uvf4ty7xeyPK8mVaOvWPnVbybGg8+49smvX+o0L0Dt2696xmiPXUcCjouWaW9OHmtvTdcojwpiVe9uxm2PfCr+jsUHAm+qfCsvN15vTpdJ7U8TuYevHxh7bz8cHu9gAXxvYjOtrxsT7s968JFvRkS6zx/B5G8j4rhvP2q4TzpUgo9BKLGPO/Fvz2GVws+h3hbPLbQyL00Dc89NmAOPmxCjL3sFRE+4tZFvlrB5T1b17S9mnnZvT+S7T1Sz3M9VRDvvVsUYr2XhTW+XrSUvQFHdD1m95g8ACbuvZpi0Tyh8vW97HHmPQdNSL2kiVU8cR1Nvb3bGz07lwm+7w0ZvohS1j27HW8972cUvWniqD3tGxA9jWUkPbdpND4NYVI+VvUDPlYxlzyLa8q9k1/zvOpLA74mVBQ9WYOkPca8672z8Oa9D9kOPgLcOr1ITZy7Wv4Hvv6D+j3g8uq9sPffPBOnSD2YytU8vQocPBRWMb715oO9CZyGuzLIST6z5y49ZEf4Pa79czwKVfW8R/DpPagHhj1T8AU7O47xvckevrunhMg803EkPiAag728Aya+5CQuvX6IbbsrLOc9pp4lvviifbxpVgG9t4GDPXSnpr2dEoq936CePdsSrTzJUxC9xYj1vVPArLxZZQw+P3SSvf+uPr4x1/89lDMGPitWTz0qCOc9aNaIPWDWBL05jBe7UjiIvVrPljzg8/I8bsXxPa7nd7x+/dK8qLw9vuJRybyqEA4+tLhcvqaeAbwdDxy+lvH4PcJ97Dt9yZG9uPK5PI7XnrwExlS+sKu6OIVcIzxt9Ra+2WRwvf0MMT6SS4S9992OvU92oD1C8R6+Ne+vPc0fhrwbt4q8zw3Ivc3VGbv+dSE9+oSbPNte5D1djRM+yWFvvaWqnz0oRqG9tbe5vWNoNb4XWWu9a9nRPbLSOb7DzOQ9uJvSvCbB2bywj+M93Q8fvpowcD7afo+9uQpiPXXtBb3ebRO9TDObvAbpzr2BIhE9UmS/u2BJZj6aTuQ9pjf4PUHctDruxuA9caF8uv3fHL6O2488rJfDOzsVvr0eKjg+apqvPf5qBL12WEu+49EPvn/O7T1gUm68JnaEuv86vr2TUps9b4UHvkmSJ76VBmq9YIiWPVdGrD1z+Zm9cuMlvq9Pj70IVr49jlSKvWCexb3WeUg9D5a8vANEMT4FG749lJWmvZWUWb07YD47zbzqulnXzDwaYzS+JhhPPYueMTxA7T0+ZvOWPVHXsL0nvxw+XqKtvcbTX7wN0No9DoWzPfYVizv5R4+91CtVvOGowz1REY078TO8usoHbbxqghq9gBcPPVyx5r26sOQ9O7oDPibnqb2XjQ49nNBcvQNmAD6D0y09nqWGvJgCsj246Qc9oqtSPJf1fz1p1Eg9KDozPQzmJz23rLW9hvEYPYWGhb24BWk9q3QpvBZmoj0qe9Y8v0zjPdN03D3mWQQ+OuI8vaB1MT2WT668o0Y7PHIInz3pY5K9GKpUu3OqOz4f6Mc8e3rpvNpKlz1AePg84pE2ueSo7z2KLM+91hpsOx2d5T1mype9VXzdvYQRsLyiuf+94K1UPv1ncT2u4XE9vr+mPTxxkDxVNIi8FtwGveFGszxyg129Vr3CPVpxH75Bdm+9rXoAvs1PuLwAdKc9tiQlvRXWEz326eA9dmG0PWirKj1EYlU8bwVkvCakDj0FTY69fyOWPXBQQDxcaSK9HGCavMdvD72WT/g96iOru+28Dj0tFJG9ISOyvR/DDb3XNFM7VbHYvSurHr6kW1E82ZhVvc55LD1klhy+xDU5PlmNJr6iBc29QPdHPaooRT1lRAu8fOkgvEGtij2x3xY+1rznvaJlh7wvz429gHncvMb0Hb2XcUI9CmOmPvuux70LxuM7sLAXPPndiz0em8Y9JOlmvUCyPD5duok9D9IqvsBbJr7VcoU8xVCEvWWtez1l/7k9RuNJPk7IkD3nL6g997KFvTcwwT0qsRm9dEU6PTrucDw3/Hc9o28DPhmeMr7eI1S9gOakvU+tVT73Dyo9eSMqPgX2sztNYEC97GoGvV7v3rxmPtW9ISSfPBYvIb6cXRi+cZ9hvQ7Bg72bkYq95K3KvaAN7TzGXfI8FCxgvqJYBz6d2l49caqwPFOwBL6C+iq9WNEEPdrZvz0+2RG8FnD8vVgoFzx/brG8aAQZvvdCkD2qows+zZiVvObFmz0XDoa4dNEGPbf4yry3wvE84u69vdF8SDwVS0U9eJANPuMtHj0YSak99N+dvbw1iL0bcZo98Bo5voAAhzwUSzg9rjOGPWjR8b0ENzW9Hh5RPnA+Tz0WzLq95imfPRuXVz2iYui8uJfJPcua4by+d5Q9bGaqPIvqIbvXoZm9q7OYvZ0FBD61TZW9E+lAPvzHa7pjJsy9+vDmvTYOCT6u7YI+RCDbPDrykj2A5xS+TcKMvQK5A75z5Dc+DbluvRF0hLzoy8o99cY5Ps3qTT0cRBI+ERjgvbfXtLxJmuY85hkDvlOzlD2I9S28Wl/LPUULqT3WpJA8MZEpvIZhAz6gU8A8HKK5Pe1JF7xvL1W9X7D6PdaIsz0Rmly+m4RivX9JQD1cKA2+OAXkPZt3IrsgjII8bCBovNK9lTxOAtO9aX6wPIaRxzzGoFU+wE2yPRsaMb7Rbi29Yyo9vSPuyzzHjki9hQTXveP/y70jKl+82v8SPcGdpTsYspo8RWKFvI6bqj1JVA6+w4Y9Pd/vhD3hp4O7PKk4vV4G4T0NYxg94qGTvfUQGL1bTLq9Ax6hPf6Z+73dHvw8LKiLPa3Tjzzrn9c9FSuZPVIToT00Zto9S8ncvRwclD1FLiY7OCG3PBaV2b3Nvqw9ijYFvj0Bf7wIN3y9q3snPdojHT0ceIY9NXJuvSMk0j0kx/47PxO7vbnqkz2ci+K977QlPSMcAL6ZPOu9U4rUPTHPpDwFXB09RLmhvLfBrT05AdA8ktqTPZHkCDz5aIu9LZ8ZOmxvlT3SZI+9EBRCveA1/L0CrJC9+VDhPHL5Dz0eeIy9yqGMvTho9Dqq47O9CDzWvIzTEr61kDY9VHi6vSPHMjuSK4k83Us1velqoT0brme8rTblOm69pT0j4B29ZJcgvVPL0TzNOO49SniVPZdu5L2G8nw9gJK8PMtdmjw4HAe+HczYvSG3S72/gOy8D1wFvIbSrL3a5Qc+KDCtPB5PZzwezIq9EfjAvLftXb1DRkO9poq4vSJc8Lr4GNc9wzAdPMTCxzxeejC8q4QUPflkoD0a1529YsJXPgOntLxvzri7vU4evlEqUz19eRI9vprzvUC0pLwiL6g9hQLOvTdrsTs47pC85DCqPRKVHr1pqM08gtemvImu7T3o/sW93W3aPWrU1zy4dIE91eExvHf/5LyfAQ2+Eo3svIhy9T31XR88cUyPPvmuPT3jxsO9NdLtvXeIa7xcWJM+ZUqXvcTsgDyJXnS94jAOvUgZAb1g6Ss+XbjHupG1h73t8IG98fovPMMT7Lxvy449PiVGPBVzCr6gMzC87Xo5vlV8471GCQ48HQgCPiIUAz2D38O948chPUfvlL2SwSU9BS2BvQpV3j2lH069ZBNEPQGoiD2krF++28ppPYb23b069Ku9fsZwPeJi0r07fAG+BtOIvUIxsTz9acA88whtPLw0l7u/XAY+W8oXvTHH7b1Z1EO8uhIMPb8hqD3TbES9z5bUOgttqLyXSD+9143tPEJYADw4F3S92t4ZPVLazz1CUVW+ocAyPgJti7sFJGs8PHU9viFD1z0U2CK9CvpOvNpJWD0IfgO9Qg2gPVQRTL0RZL+8/Dm2PT+2vL3o05c8uyqvvTMj5rw70o89dbnivZyHP7y/PlW9Ey9gvWm6g72SJh89nx7cvbb3nD38mv69VuBavHj+yL0A+9W8J1OPvdfAN71dF7S9R8iIPQ/2L70SJkM9DNWKPFBfVjtWXzO+ZMgRvf/qlb0WvyK9yw/VPZ8R9LxVuIE9LydYvQx3nz0A1kG8ASLRvZs5+b1YIAW+HnlePWdwHL6XiRC8pI+avTHUg70z6sO9SDkrvoEbkz1/Cdy6ITH1PSFb5722eFO9wQC5PNWNFb4E6n+9QXM0vVy45L2FkfY9ZBR5vOIQDj4fjNI8s20lu+mpvj2LXts9XlGqPedJLLz2eZ48j0oYvfuEYT2dC629v5XWvUWrnj1F07A81HoYvp6JTr0qc8C5dnVzPaxdZj0USLq9mnnxvHM0wj0EVwq97u0bvvqPz70U1tM7EFbyOHVIIL2ViQ89mcUluwJeTr3MPcO9/1zgPdi6YDzbmJs7H9hPvcP9kLmUFEQ9xTgSvr9xBL2Q5s49J64BPbxQdDz81ga92HjPuvUjxb3w+V68XevJu4CkkT1ApAk9XJKMPSR1vTo/oNO8GqRyvB5pvz3kSAC+FrmFPQ67kL01iIm9fn0iPsJsVL3W/Ka8omtLO14dPD0ml/U94XBUPXXWnD0wf0U8p0vlvI+fQL1lL0S96ce8vetNqzw6QUI9xpobvdNEF76kScO9NS4bPZoRID4heM28F+mSuo+yi7nwZZm9NuvhvHjNEL6LAL29arAOPXHYHT4Qt0a9uBAWvMyTsj0Mo0i9w9iJPHQksr2B7xS+sZnOuydjIb62TTK891KwvS3HLD3tAS+8kNoVPMpAZD0y/CC98+4Vvo753Tyb+lS92pA0Pdo9Lz1BRd+9Trx4vTRG6z1OhNm9picNvg6nv7wip7w9rEQmvRDOI77+Hvk9PXtVPY1J9rqeHvu7g4g7PQkG5Tx6dhG82/DrOyx4pL31vf28441APdGWg72yDnw6XdG2vbNtm735gI+94W/DvRhvMz3v5LQ97UBEPV6sezwc78K96ETxPIi5wrxf6AK+zYL/vZlSkL3EJsO9x/FoPYQC0r2b9uO9Gsx9vKOnkj2iYvS9lvQBvje6FD6N3f485aLKPWgBgz19Z+I8ppdAuifODD4v2NO80FiDPd9iTb3/rwK+t7wGPpJQGr3i1208Vo/+PPmIvD0UuMa9jHiTPV7EWr0lnQC8ZhL3vcwqvT0JoYk76s3SPVxiAb1ePT+92bqlPFqzsbz4PMs8Efo8PR2BtD0qqBW+IqD1PRV/4D0r7ay9lA2lPc07h72SU1M9vmjZvWS5AL0Mg2i9B1kPPquYsb2m1RG+rkWBPYEYIr1hS989esdLPBqVxT3RQGW+4SW0PXLOyr2y+la4lcBuPUl3Zj30hrW9myo/uyg5I73y6S4+0TKOvVnpZr2cGVi95oolPph7/71wbfE9TmpLPd8zTr1PkJQ8eAP4PRyl37yqWoo9P4eePImMgj3Lchk9YyuMPbX7wb19JSc+z5P6PP3Vd7xYYfQ8bnSpPPw7gj2ViyE+PNQKvT6hgD4Jq4m84RFiPnfuzj0/xdo9I8r1vQwk/7zEOla9w7B/PdXorr2an9M7EWb1PBOIMD4//aG7DUsPvm7ABD5enKW9XSI2PZKvWLwk9Ti8NYarPZksqzqedRG+pIPpPYseKbx/CDw+DRemPQLEeb1PR7q8fGRQvdoQ5rydXPg9YphLPf4aJr7gMq49Rt/VvVQqfT1m3pi9WYWNvbWvsT3VXGY9EG3jPROjGb0rQYO9ynXdPLMyEj4Ku4e6TlI6PSbkST0XpdC7taqpPfw/pD3qKbw9lplSPrbcd7zvs/s9bi/NPbnNvb1zKqM8aS9MPnRHlj0WpqA9ZfQBvuQ7Cj3D0Ay9j9gmvkgIQL4MQ8E9ULz7vAPZprx5jH89F4QTPQsMKT2qXA2+PP+RvRsLuLzuYRw9Cn7RunwDijtDuBG9zNHbvUUI1j0wwDC7ilEDvj8PWz16+5S7omAHvLUFjj2R1829BDqkPUVwiL1Bzui9+6OyvAnRQD3Fx8o9V64WvSDuYz02lu89H0Nvu0fGUjwRncY8sDDSPN2YZz3/aK+75nbGvfFRbb1OBJW87SrVPdddgDzdC2Y7eqYMvRbWq73daBW+Dh3uvBT6Er7NPna9InwNvNObrL33KOC8FJKXvZJMP73zPos9DfuvPSW4kL14YK69Pg4xvS0khT0xD6a9t5M/PbQFGL58PF88+hW/PIrW+72sHpw9sfzOPRbLiL0fXwE+PiuwO2TOmr0Qw268D2coPOVQzDtvfTQ9cuCVPa64Rj3UKAO9sv+OPf/mUT3xbYg9NhwsvR2jpT2dZ9c9dRFEPYKlmD0ZzMI8TDuUPZmve71Prtw9AwV3PVQ5Lz1bjg68dyrHPTmWnD05RFa996n1PbjbtL12lIM9XRDQvfbXrj30vQq+BkavvNx/QL1ve8e9sSOUPeJaML1d5wK+44Q8PXOJgTx66p69OtkJvixBIL1HqwK8AP24PU/5P7yBYmQ9fvWzPYK85D2XXwk+ZomUPSQEE75Dcee8x2yBvUqIiDvcn4y9uhdDutO7/zwJcBu9Kr6BvILgrb3hvQG8EdfxPG5YLbw7UpG9+LatPHad/j0eE009Ag8vvi2wG7zFWAi+XxKevMf0Lz3JSx2+lbwKPohdWr4wJ1+84pc9PPf8Cr3XQXU9TTqlvCr0lLxxb2S9VPwcvfmk5b0n94e7qiJ3vdcQF74FqTy9+cgLPjxrXT2Gnf+8FeoOPXdYlz0aHoE9qcrwuzfdXz2KUyu++h9pvQRgOj2NL+S8ZuFPvdYj9T1cHbI8feSTPWZlvr29DjS+wUt/PPadoj0d5sY8r76Xu4BOlL3wwK07xKjsu7b6kLzMrj69VP/vPTGkGr1l9w6+AYLuvemLhz2JMJW90QKIvdaxFT3m2xE9bU6evVZpyr1UPeW70ps5PaIDC74Jzg4+gQDhvcyknz3AS649IG2qPZb61b0YS/E9+93QvGEpGb0D6Wc9sAehPaBwEr27g3W9nhf6PP5ylbu1hhw9LuX3PHwD+z1X7tE9+rt2PEBmezy49nU9SROhva5Eu72SLZk9cXoUvr18g70TUzu9jeNavccdwDxwDgA+XTNrPVCqBLzHlrW9ckovPbW9oT2ECLC9JpN/vI72lb2Y5r29xyuVPdecij0iHgC9ykwwvJpxID5vXJc9dNtCu2c1nL10zG29uLGevaccJD1bxJk9GNFlPUbHgzuWdqe9vJvBvasd5r0YhvO9xyKgvaNM1j0cYJQ9V3UoPWWJUb2Razi98rkfPfzdJz1rGoO92U70vQvi/j1SE8y8R+fwPPq0Ej6N2rY9SjlTve4ZWjuidrE8z+MSPQVZ1T2FeTS9cxsLvdRXzrzlndA90SXJvTtsrT2YGeM94ZTvvVDwEb7Lh3I9NuGNvMRpGz3FSLK8JoAQPXnZAT6DUng9XHfJvZt9Q7v3B4258adXvc2xOL2YID29EsqnvXipL7wCh9G9FcNqPU7QP72Ep3e6uxeyvcKJkTy3f+y843YSPRBvVb1/naM8sFLau8Gwsr0Hk0i9X1IEvfvYZj0UXDy+2qaDvXRHMj2XVrS9hI/dPM8ajr2bOi+9/352vSOhsDtk9Ri+fWnnvRkaPbyloJ49aTeMvT2vnz39UBk8CsBpvSSK9D17wio+YYnRPG2DWDwWHqa9y9OBPQroML7/ZtM8k0i7vU71mboRdsk8N0YIPoXgLr4p7O+9ItG4vfTILz5fKIY9QsyLPFqp/TzHHFU91GPoPVpI9738C3G94t8OPfD1ID5t9R+803D0PRRko71D56G9dowMvmTppT3+x/O83V7jvQATP75VF/C8JNe+PGKF472Sucy92aTpvPs+kDw/RLe9gvjHu34O4jseefW920yIvXZ/JrzUPlI9N7V3vWkI6zzRuNo8yAjDvR6qkL3CE8s8ZTsgvfdxp72v/+28M7wIPmPOW7zCng4+VEoavSzW2L2bLp09z+YRPpWij73EzmY9s8QGPsEFIb6/+bO97uSIvmAIB73AAXI8O7mNvrUClb199xu9PhG2PZlqyb3stSq++jY2PX/Anb1E/lu+YZ6KveD5hr11+Y69DAPovWIa972kSfS7ErpXvWawuLstcHe+EWpXvi1pzj1wxmK9cHHLPcCgP711sxE+uILdO02RFj6pISw++DZIPpHFkD0AyIw9sYrfvMfnMb4bOrq92g09voS9E77BJcS9ApF7Pn5nKb4RO0I8iz6mveQcsj0rfhm+h86JvFn9MT2vUw4+kKlaPvs+Yr7ZDtS9MtsUvk+Mhj7Rw2e9/qjdPbOcF70o53g907RJvmGgf70VrCa9uicpvli37738bKE9eC+EPVQnrDwZl4S+SIFwvhbSzb2npNy8k/KCvgrhtzz/jo69NIEXvRn9Xr44ta07myyvvTaHAD3II4a9UEmtva/v/b3J5Lm9AwqBvjYshb5eFi49GMkUPrJd+D1ivRk+ofBTvTHhEL53bdU9hH8KPvhQ/b0A7FK+7AFtvnYUtDzLHJe9tYQMPsGw6jyV80i+W2S+vUslyr0yfEQ9PtMAPdi+Dz4pDqU9QW5OviJjv7wX8tE7vEEKvRGZ273t+ms8cRNBvXREcL2ps1+93d9uPZvB+rtNWVG8y5eQPVHRTz1bwzc8crm4PFJQMb4cScw8vyZ4N0W60r1jTXe8Mta6PWTsQj1lBhs9e6cWPiUQCT4vLY28ml0YvDGJpT2325s8l1K/vcB3cj0OAhy+cdzQPS99WL25rWK9zKGNPNJ8pr0/VmG9cnG9ve/7Ej5cwz89A73YPTvdQr0oIxe8Zr08Pf5y0ztbivi8anTSPIMwYz2Hi4c952QEPGJ+Cz5f6PU8YCHmu1RktT1mcBI+SvYYPdpKBL1bQQU8JbvMvL9vp7ugCCo9MFUBvY6rWT25b0U9HoyEvWqU7L1LzBI+4sDDPTdaJz7QQ6U8boUIPXF7rbufvqi9m9SkPADlTb0NOIY9qBAFvk4q3r1zui0+Mwchu4u/NrzUgI880jKvPUIjZb3Q4D09V81ovFO9yjyvRP49GfeFvM3w1TzEKmc84vmmPWi+9rvHUJU9DKUmPeFmmL0JUz887i5mvK8oir15J/Q7fiiXPJtXg7tcSbo9+KBhvb5nuTyXNdq8A7oRPROytT2rliy+vQKgu7vMob2TaAq9TzfrPVp1Q7vtTEQ9EKIdvukkD76Dy6W9SzyEPHyExj0dO6m9CtmePcDONb3FaLW9qDEyPDYEC77djJS9vY8Avqt+obtwynA9FoiEPQlKcb2rD/O8h7xmvI6XDr28A5Y9WFeLPU0qgjxQ/QM9yzslvuXwbD202Cg9cFXWPL1DKj4j2Fc9AzCgPUM4573FuQe7FUojvlMNhj1QnXy9PsmjvWCnTT0OWMm9QLbcPdJLjr0wew49vA+EvWAbJj1IwTy9cpu1vbriNj3iszg9w7lsvb4TJz1apZ+9bTp2PfuRCr0g/FS9OR56vbOwfj0Y7Oc9msOivDVok71PtCQ8rHpfPTemhb26bHC9n9yFPRsJH77m0PM8A86DvgSYiD2qCR898c1/vktkMT33xYC9mYcyvlnWQb0bjY69wGKTPPBw9rw/Nre9Qf6evSBbeT3tLRS+/VzCPUeg9r0Zami9crftvZnjmD3Y+QW+GO46vf/FSj4Lpwo+WX0cPpxslb2qpus9tn7dvQlIdT7GrGc+bpqrPQgaHj5y4zS9DlvkvNDnfr4wLwK+ZB4+vuHfCb6QypK8Vb5tPvMiBr4ALjS9M1DBvT5KeT5dmyC+4LJEvUXFgb2ojA4+HZQwPpiYjb4/FuO8X0uGuzKcgT5vize8eEcLPpps4Ty9VzG9kdQxvvnIB77jS2+7nsdkvfVKyb1pIAK9gxY9PPSvnDxDKVS9wdtdvq9ts73oi149cKRFvnVexTslkji+LYnmPVbcH76fc+Q9qwL7Pe4Qoj3ig2e821hLvj3hSj1aGp49JiNgvtjHHL5yh2o+EjX4PZhWEz6+fVm8cgknvDmCf70CSgM+dKEzPuRtCL70DJK9ASUFvlL40L1OQkW+VLjJvdgk/bz8Byc9THQrvlNMJb5DIHC9YyvSu3arAj0UWC6+VSwYvn1YTb6niZa9rg2ivbWOOb5IN/O9MWCNvfI1N74eLDa8Bc9Tvkk5pj3j2o2+M9gvvUIPgj1e5wI+z4NIPVQfUr6VcQw9cJX9vdYD1T38x9E9Yo1wPtYATj72Gi4+S4S0vT3Dp758vLa9GZxxvtPAUL4ZCxu+TbAUPudN5r1jqjW+MJxHvjAQjj7NGxq+M5CpPTw7jT1Wgus9ELxHPuJqiL5Tgwy9OdDivEJenT4Rw0+9qM1WPpOTh70ItR0+6AgJvvfiJ778MG29ul/evUD8Vr601dY9Il3nPWZhBb5AWVi+yPOeviJJKr4t3A6+h0WVviXPMz60Dr69JHLbPfuSoL66T5s9aqQ/vKt8N72/nhq+SfghvvgNlr2EH/C8R6KOvulYsr5KBgk+UNlkPuWpQT2vIwg+gH6FvpeEF76zEQc+fMsBPcD15r0JLpa+QShRvXfJCr5gysy9rUYbvaIchr0+n7C88L0GvhTivjznEug9YCosvtXelr07g2O9JEAbPHrMaD0hyhu+4gPZvVHaRL0rr2w9MrTFPTe/9L05sdy9vdcPvMGw4L0HRyC+nAXSvLPK+z2HSP09hzVkPkOnibtRDQE+1UQTvS3xGj6RhAc+qXh6vYTJID73bLQ9Eg6lPKKWqLxjNBI8dcm6u1xywTwF0Tc8c5M9PgxF9TvwCzW9eQ20vas9FT3j9W29PT5zPWYIYj0t8hE9LLbqPS7gqr1de0m96R32vVZREz6w8s092idhPpCsoL03A5S9ABTivSb4+TyzXiC+5p0QvhxMYzvrJTM9twSVPbJZzLkSM/+9239ovU52wL1PnNY9wQPMvX8GeTw3Dj+9KM9sPWizdzshoDU9m42VPZQOlD3AlOm9yUayvUwPary5ZTe9L02yvTaoiL1ggAU+DFFWPUmipruz+Ra9Of5hPaEPor0sKiQ+neUwPXj7Wb2y1Ek9dqfAvSJbfr2gbsU8Uf/APIrN1DlvaK29wJ8KPhA3/rtYLY097QTHvX3sRj1gnZG9QojlvfFqALwjes28q1cRO41n4rw4xHU9VCSCPRmcYL1rsfO9V7pkvYuij70m3C89gvHMvTmnyz15ef09qzcRvafcxL3rTT29mAARPg7JVDw9ZP29cKWSPPl6OL0FxdO9DuwDPl2d2z023QW+Cj6aPen0dT0+f7o9Kp8KPEDBSry3fQS+1NmMvETzML7b5k89UbvlPVSpyT2KPHo96AsYvsbZlj0pEqk8X0gQvB01kD1M+gm+79UIvtpznryNG109ir6dPWYxAj7kraQ9fGaaPJhHHDwlnMe9hdoMPk00Dz2gpWA9O7pDvd2Phrz5zMU9k8pmPGvDPbvyS2y+KwCkPUvVoj08yXq9mEuKukZ8fDxGbLc8yjOSPTDPyj21JsU9INJhPRlUqbrQtCe9sNRBPf27Er7z45U9kxcmvsv91D0IE0Q9lWgmvHFmo73GbAk+uOX8vBiQfT2Y8bU99CwJPvvgr712p8Q9SkraPTeAgTtqFc49Nqn9PRO0Bzpbnfg9nmyjvf7ZYT23SLk8NyQWPrf8jz2SvYq8E8kNPO+LUz1Om6c9GnYMPpSBbD3MN5o9sdTsvb1thrxGOq09uuYtvQ+jOTwOjMK9+A3+PSUfJz1GSSO+HE/UPE+SZr2fNgA9Z+y2PWgKTz3lGFS8Wwq3PbKsrjxBnF49G+ctPepgtT2dwiQ9IfngPSpsuLyNyTI8ZMX5O64lyDx2MNu952XFvN9xzj05UsY9CwQAPp8f9710E6+8vbFLvQcByD08UUs98vh1PFMhHj61HRI9eImMPQuuFj63vD49wAMlPBgy7bc23kA8XgwJPid8xbxmtN88APF5PZXPH73d5ha+F1KRPUYOsr2APwy9OoA9vnUJAb3+tOu8i8jnuxG0ybzeT/w9KJYOPujE2b1BU+O9aqwovWbhxr0ZTck9C96svZAzlb2K0x+9g+SgPGrrFD6iQVw99ltBPmNvwLyheU8+6eYLvu3GnD0BGTs90oRuveTm3r0ceG49gMTkvXWyo70+Uxg92O8ZPlAfAz6Kuum6OltVPkC3ez1TRje9tsNLvVp7BL5MGkA+z2KCPUnoAr6BO+69DEexPW+xRj7gKWA9w+FePmzaRz6g1w6+PKBRvQ6wYL05Qiw+WdejvaVntD3DjFi+GBJPvs5SV7hK/6s9gqqXvMcAhb39N4I9G4AgPtQeA7jGNFc+3VAJPUeau7z2Xe+9LJM2vvcErb3Um+k6+R1nPrs61D3mdhG+lIOkvdW1CT33QaE92O+4PZpZHD7H8gK9dFXHPExWsD0KijO+tXMRvl4r7r0BzRe+pYEPPcVBx7vS10O9PAnuPbyTv71wwsM9fK+Ivf08Lz4sCg4+4qowPU2BFr7LUbG9Aa2yu6JN6T0YxNM6cFs4PEyIBr0n2Ks8wCmhPNdl4D3LgqO8mbCquYKYBzxtCR++iH14Pl5uOr0BhYM9VWuLvkwxwTwIlQ89PzmJPZJsSL2xdOa8D5HJPRurib0yAtA94bk1vcuaN7wp5E09Tw7PPfdSjjyJxQ09BzcQvQs2hD3lo+s9ZkfyPWOc3z0/TuA8BsHku+rKsrzJ8GQ93OeovJbOAL5fqkk8w50KPgzIujuX2UM8OgMtPYxQDT3J9jk9uAKuPV8KML56PJ+8V7QcPRj2ij3Ppi49N8ELPOafSD36gng9E1q6vafT8j3hKV69AS9gvqb95j0GKzi9dRTQPWYwCb22X+k9eboivRp7Mz1ZvB68z9ooPVzl0j2EWbC9V12JPUFMKr6VlIQ9LWdyPTAIS710FQM9Hr6dvRvzDT5L6yk9N4XkPeiYzT0eKmk93Z5pPTJwPb14bN27Z/sIvKv5j71HM/O9G7foPeUkRL1uo1q8bIUKvt6Py73XkN49RK0GvXDdKr6ihiE+1XKNvBbllb3j3OS9qmxCPZcBjD0kAsA923Ndvud8hj2X6gI9kT60PdVnZz28EgQ7L5LIPMvHFD4oOmi9s94Mvid/CD09tCC+0c/BPU0ucL3rzve94crPPPN3rr0Qs8q9W9gTPmeTGz5F8So973gVvRRwY7qGTS09KPn2vF3T4bx0D1a8shImvR9zJT6tZps9U5J+PS84bb3w43y9xJ34PYuCAr4pglS9hbEBPXBzBL7p6Au9Lab6PcOE9r34PGM7Ahqrvfzwtj2E5dE8rHSaOw+HRj4Av329YDhGPJ7+ublcKc09B/3gvcv68j3+XJ09w/aTPG+SlL2O+hI9EIGMPIv8qT2bGJK8Oo/3PX5ZEzyQX7K9kJNnPW+tlz3avxI99CsKvdccVL7T0Q29ICZjvb58Aj2iJYs9x/qTvQa9pb0lmdY9OIsUvX9bTb2sE509voEFvfBclbxjH5C9A64WPgVNEr6lnNM94bFyPXf1zT29JPw7hhX8PMjUC70xV7Q9iMWPPalieL28XAW+iR2jPT1jiT1goYm9YjUAvRAPPj0CUdi8enFZvDMRbr2DBRm+PAlxvfTBYb294NG9mMtRvZPjiLuneBE+zGW3uyKtQL14x9Q91FTfPdoP27yxBOo8/lRCPc2wQ7rwSW69a0JqvcRTqT3WCtA9onMDPjfYw7ymRqu8JuPgvfbbpr0qcYy9OwAkPopm5L2/wwk9xLU7PbSmQD6DECi7gRj5vVSmhD03ZUY9Y54/vRUXbb2cd6i9BWg3vYZdeD0KjK48EWjtPNmqtD1p+ag9BSOdPaQK5DwFrC691hPaPO/a2j0/gWe9O3xKPDL3BT64Xdc9eSuJvRCn5bw3ttG97J44vhxQsT2+89O8QZVEvWyajLv4Fxs9VqRLvYGiFT5llZc9Wsz/PJFVoLx9mqq8Gle9PcLFnz3GhM09+enVPAMzDb3lgD+9OKFdPQ3Vej0lDWy9OuMHPn0Fy71CRLy9Zf6xPT8xkb2Jv8K94Um6PC9LEb4FLVI9upcmPZbWljuDE7k9laeGPTrmRTy4lBa+aC3HvbEen71yKPa8aAiZPRWqO73k+Km97QnAvIiD6j04Cbq9EBFaPj2SiD2JBsQ9PyAVPtKMYjn/Pos+5/7AvNFy5b17Wzo9e4sSPS9Sxr3twZW88jlVPt43qD6CRhQ+gFpOPjQHED4cIPI9yypTPE1MQ71G4/w9lLsWPiAnLL75wCU+AucLPeIYSz270fS8hfkgvbLDaT7zpN29Wza5PCKvgr71Kp89INYjveLm6L1kI569zjo6O8K2U7xpdDM+aXXgvGR0IjzHWbK9bGeFvlDGB70SQcg9jkL1PN+n5735Mhe8V8iWvbIciL0soI6+VboAvpXhEj7r+ci9AJv0u4rCGL540z878GKnPFYmqT6u+4M923e0vdovwT3j2US+k2APPbadJz6LjnK8D82TPkPLFjzPg528QMUwPm6MUL1fxTS+BvB0PtZNlLyPWUs+f/scvrdwo72lm5S9UZNrvm0EdL6PFwU+joLgPbjzSr3fkCU8bl79PT9dPT6m3rC9AGo4vsyN+72NhDi+L2OEPUZ9wrqVa0m+Ia06vpEmpz4wndm9aNFNvk18gjyz7wm9TiM3vEeo872mFk29lOmKvfXCqj3C4wA+KVNduZq1PT1apgc+3zkAvpbvEr1H/Zw8PcT9vfzIDD0ydaS9a2WSO2AQ5r0IZ7i9EI2lPax8XL0kZqw9jHemvRQevz0xO1W93AiGve1dprxg3+68bF0fvdCTE72rnPm9v4uMvPsCtDzhv6o9qtUePn28AT0Jiuu7Arl9vSI62j1uQxa8vMNQPdoprb2MxBm+cZQrvc6X1b2peqc8xOfTPHx9bDrNOK49oxc4vvaei709HZa9NrRTvVP0Tb3PE/Q9s/pZPAPni7teu409UcSHPWBQors+K5m7guV3PFrOgT3MYi+87W42vaTLDL29x7A92F+hPUjbBz3nqSG96RWPPfO/rj2MZS2+WW83ve755b3nayK8NGX2vSuDOD20LOw94NnZPf898T3fwgm9idwNPTgdAj3uxI69m1jCvSgOgr2FxUs+qyYGvc6IKbvsIx8+KlUnvfw05L1m+1Q72JVRvnPsrjyk1LW9cfqXPS9bc7zuQNy9CTeNura3C71PhN49mbRIPbBJqTxqH/Q9PJzmvcLQ1LyONHq9bDs6PTfhqr23nTS91Xw6PNLrlT1EdPa9oSzqu+kc1D34SJg9JzjxvRhBa708QJ88LAiMveggAb4zemC9o8bTvIrfbb281km8DLHbPYZHpD2ItKo96O+6PY2Cvj264IQ97MwNvcGbfD3jGMy9nRTEvVN4DD3Dpba9Q/TGu9mhCL50lho9dl19PegeiTyEWP27R4y6vPaqCD72XsU9CbiOPelouL1hCp+9DNUVvmb4Pr0MCKM954a6vD8TsTwo0/w9nCsBPjdG5T2/0nA8WtouPGJD2D1nGPg9GnOcPViDlT1j7Ce8jxoNPlJdjLwRvLa9UXV6PIjcLj0zI/Q9UfgWvTMQeL0/Ygw96FTyPesUQz4giTw93tZgvTrR072KjYq9GkXEvRJiiL3f+VA8RzAnvfpz3zy/1ds9414APfI1YD0VxdS9gwVFPpcjEb0AeSQ+WD2zvXNL1j0XkTc+SexVvqnrKr43c6u99fZtO8E2kr0vlOu943nQPYgnPT6xqfq9nJiNPbVbkzvquIw9WWKfPSbYmL2mUv09PAqkPFKprr3KGvG9cj/HPPPaGT5PMQy9+XKmPnhvCj3BqRg98or9u2XUlb0QICE+wFLQvefMDD0FeD++4lVgvpoMBL5Be30+iltbvdM54zyfYXM8O5KSPC9Ppj27vII9UMdCvTwvG759zh2+N/iAvjdcrbylf4e8XksPPm2jDD6voAq+AZHsvSn05r2THqG90MU/PD45Wz6nRaU95ZUCPnNDvj1n0we+84K2vbMaej1UEey73IJBPXWonr2kVK69ytgVPUUZzTwyQIO9v1BnO1N0yj0XMIg+26W+vdOcIr7Zgm89R4obPd4pkT0jtC88y/8ivS8m6Lzn9vq9QQzEPOeyJz7BXMO9pQYBvQfdJz5G4Au+YSYkPtu54T2Wmva9SeJZvp+ckzwwIUe9WTIhPULWbr1NO5c9yZ6iOwPdCT7m9nA9lc+OPflHAL1EJE+9RLeNPbU9gL309RM9K4oqPfGaHT3t57q9zEq5vSvvyL3oaEe9jZ6bvbpKWz34lbO8zsJ/PY0CT72EGK49YPMFPP45KD2ABR6+mP04u6aepL2uhgm+YjDQPYhce74uwuS9iS55vS4K2LyI5UI889TtvQmWWLyKx1u96u77PbGEw7zgS6i9E98YvmaNQb3H4Ii8QJNYvFaHWL3zavw9LKh7PGDCzDwOeee9IO+mvaKiIDxMeLg9FCUgu7J1Nb3kvxm+lJ8rvmpADb0vjzs+1J9bvKTahD33wCM+SdqgvAY44LwHlwG8j7Qwvh5Bjz0N3747KYwjPEEKRL3cnI69rDhtN7OoE74IkM08TweqPEMvCj3g6x29JcmTO8tsmr3WHoA90WvwuybnDr5lDlG9qsB6vWCWC71MZmG9IVk8vjrOPDwEtrW9bQiMvR5dFr3A3uY8V/qdPekNgb0PDvU8J/BCPlDpJ74x8885iaglvlWCxD3NPuE7rvJsvrnWP74A5dq9X6mYPXEDHL4lqzK+38xFPQJ/QL2hWtO9FjXhuy+5ID1J0Vu9FSSgu+vKED1mNiI9MYKavbRnFL3aEs+93TQOve0SrT3xP7K9efqFPk8YZ73YiFO9+gjdvOoalT1tqKU+bPixPZ12ET5YDAi+YNC+vUzw7b2ZFMI9PrgvvrCzCbzGadu9t1IUPrj2M75ju/E97irSvfwVQz3W9lS9yiauvXNeqLuLX7E9lVFePlYvKb5iolo9lpTdvTE1kT7WjYA9Zi4xPf2JNrvZNDg+mSvEvNWqA71ZKkm9BiqCuSCzf74S9OO9UeUWvkCm0r2SZcu9bfuBvlz2FLxWndy96riHvVd0krtaACQ+49zEvXboz71wI4u92zeOPXPvI7yCYJK8TNShvYHVk72O3BS+6NASvpNnFr4nfcQ9uF36vD0TRz76KoU9c8tRvU5DhLy2XWQ9XHZpPaVxuL2O/W6+nfUAvpqSAb6w/OC7erTyPSruGD0PQgu95qX9vOnr1b2p1rA9U3z4vPayK7u9LWI9UyrDvWkYx72ob/K7FzYOvrJXxr21rFq8cKiFvZ9FxT2rDUG8vdGfPQhXDLuimKs9DmasvA960L0dH428Y/+OvDFwkjy8UJG9r2I8PUSPi71bC848jowIPXcAE76wPrM9xUTKvSG3Wj2eeAE95/uSvKFtc7xr6Zw9gygNvnW4D77nLwk9OHdSvcAdK70Z8xM+xm1TvZthtT2Zf5087eumPH9XKL0PHAc9U7vpPVCtr70q04A9II9OvuRj3jzJYNc98cXavRA1Jz11AAY+MoPePZt2Jj2134y9EZYLvt9PJTz0v548bWeFPcxoPj2lH/u74xu9O3NivTyDK7e9sqSrvLSq/j3mUZu9H+irPO6eCDx7QvA98p4pvVwGDzxPLam9UJ6VvdtbSD1saqm7D8HsvDYjNj246zq9j1iCvYLmrrwUA6w91IaBPUZZYryYEL09nDOhPTlW5r0D4vG83n0AvWePpb2v6Uw8ZVupvO8yNr3Hylo94olNPHtdl70uLgm+FqyyvetulT2cZ2m9UldAvH2Oiz2ei2y7464RPIE+Sj3GnPu6O3cVvAr10T3xAIK8i7ySvTdFnT1B2Xu8RXs5vkTMAT6/Cxk+t2rpPP0/iD1i5uQ9eD4YPerzDrzkE/u9LJW3PT8LNbvz/q08OneCvRsteb37ujy8r6DIPA+uMLwI9JO9n6rSvcVUYz4HdRy9usrOPdXNwLypv0E9Dg8Mvv1fPr2c27q9Z5TDvZPIIj6hjqg93KbdPRNtQb1B+Ig7vzCbvUTxfb3I4iE9PpwcvkRgPL002ZU95+YYPp7tAL7QsKi9dGIMvkAdAz6C0xI8tP4vO6JwEj4AngO+aAqTvYMCJb37xSS9AkqRPAg3272HNya+Ogg9vp2iv71uBl08xbzGPG0gI75Ovxg7V8yFPYAqHzu4vg0+UW4xvdYlkr37huc9hgrRPEm3Pb7UUu29ENh/vT8xCL65YCO8YTM5PKHJ4j3JEYU9iQywPfQMDr7mErK9TqsLPYjkBT0KTh49jDhKPYoyd71+zHY9D35RvVrxkT0dhlW9vSiqvYyaXb1byye9URs8vSK8mT3foJa9WYKCPPTXdz3wcUa8FQ1EvRskNr0RqOs81ExoPf46SL7koaK7FzUPPE16K77MZlW8xGJ+PXd5MD0u+cM9f69XPf/soz1n5y69uqcaPOS5lTs0THu9xTR/vU9PG77JDxs6aKxbPPfyIz0Q/oK9ZOEOvYJ4hz3831Q87kxJPXkJiL0gQl49uwnGvQceMr2Gy669SkeSvMEC1D3kVgo93IzlPXKkOjxzGAm9COI0vuwXjj0NnVw9a2uZvEQ7Bz2GITu7agC8PDTZuDxKRws9sIeoPQaVDL1DJJO8yIXcPJ3PlL3B8Ja9gZqNvYtHzD341Mm9MmY3vcftfz01cqm9WJx6PL2dCL71Jdk9H3zUvQFrp72KcKs9VkYsPuB7gbunt8u8xU7HO/RE+T3zICc9Sg8vPaUIYD0sKxq9RphoPX28gz0za9U9GE4AvtX8ET2PaLk9BCAUPL1nxzxxeY+8AIhJPZaW2Dv1H449A0vOPZGupDwdBd6825lSPUOCvD3jXoq9nOIgvgyNpL1GRzw70gqbPqwaJr3v5ce8ngqDPb20qD1lkj4+TmocPpavO77xHh6+w2zTO8bAnL0v+i29/3SkPYjz1D0gA5M97pEHPsN81D1co449gflFPV+r373p1rc9m8vPO2e3wrl6GuE9844OPqfpBD2C6IA8awpNPX6YtL0Zqca9ghhzvZYfjT1VOWG8OnP5Pfg0kj1o0h2+iUjvPF1rmT0Z0aq9mZsjvRETob0LHWk9/w5gvHrCNLwEXb0984JvvfmOZD3U0Mc9qGtTPdOvoz0S8io87TXwPTXj2Dz/2Yw8FtIiPTfnZbxWL7o9JCjNvdB1Aj7lAUe+x3JYPq8ItLtWShy+fyQlPjQrBz40Oa09+YKTu3gyxLsKLXE+Z6VcPA8CRr3YzRC+7h1pvq9eNz1I+W69VhxuvuTzS71khqu9ltaZvHcWNT0ryMW98I34vCjOHL7BjF29H8pEPGCbtr1wr8y95lN5vTDMC77Iogy+xqYyvnQBVL21jPC9OqeJvQTrJD4wv/W7mNDsPf8qOLxfiem8rnSaPGuAaD1Qo4E+xtOuu6inAD48dys9SY7OvQbUQr5pmJi9pjQ3vnujF7zEWBq+4XWrPXYTZ71vT6m9FfhUPN1OeT6LvBG+hPNFvR4JGzwDQrw9+8xuPBUbN76BlfQ6gdwXu/eFHT4Kwkk9sPkMPk+1kLwpxuA9RbYJvoKm9b2fH4a8uNWWPKvQCL5goRs9rZe0PZkQD75LxyC+dLX1vSmOhLuE9gq9HulDvmHpxj2unJe982mkvBZfQr5dERa983VOPXrEsz2EHhK+k143vv1BSz1AGgs8oc5FvnarGb7t1ek8+CY9PiOxHLwXHQI+bPgSvuVf2720bB0+86MEPk6wKD1yquu9jgHVvbczV73PBxu+McQcvvq/0r3qBxk9J3pLvW07z7xPCKm9j5umPdKGhj1pZUG+5qm/vUX957z00hS+pKaevVN8B77SBVe9+0GuPLUmsr1MXUq++wlEvgvrpL2G8FG+dX/YvXqiD7zCFyM+0ALNvWOCIb4VXkG5wtVavYgoID6ObPY9e154Pa9TyT3qE8k9D6r9PAsxq73XHq69xJUBvuNE+b0sUXI8BNAfPkJkujvFSzO8VLqsvNWcHj6KYv69UGSePapsiD2U9BQ+OS4APb+zbr4lb7y9FVI0vh+nDD7lnmg78UCEPe9iNj2sWLE9i+kwvv/3S741E1S9I+qPvQakjrxm3YS8tIWVPZhIDb79ReO9i44Sva7lob0J8A+9MAo9vlnFuj0Ok16+u0s/vBdAab4Fp6o9YnXxO7sdyTyp+hO9YlLpu7W2p70U0Eu8LVQFvkv2Cb7sf2U+HbwRPouilj3NH/Q9biOgvN2Xob00j788fX8QPRZEgb2Fdec5S6EpvtsEUry2Wey9slIFPvp1uD1LPbO93YPtPYY9dTrKCVQ9I+lePfwi3z1DGbg8kZs3Pb+lDz1oFv49DvbjPLe07L0oPjM9dLYSPRud37yjDrQ86JxdPYJeurvvN2M9DJ2lvTkFLb1ZAh+8tRyaPb1fWL12aO87WUYFPo7RSL4tOY29mXm5PdmZGb4jXxI9prR2PWNcpbqJZwo9qhKdvc8mtjw2T6G9mIQ6vignjb2C1DM9Bn32vKSENL6Ial09QQ9bPetGVj0ntpA9xiSCPH5Phr0LBfs9WYkFvZtGFL3LNoY9XO4Mvj85cTyHHJg86105PLFt/zzt+qg9kR/Uu0urwT0DHZi9UifeveKwYTyztb+829GmPCeswjukG7a9xVSqPJTIfb2Gs529PujZuwFY/by6Bf69krE0PdCxxLu5/L28m5q5PQl78rx/zPe8Tp1PvVA5Wb0/FeS93v9OvMLQuzxHdMM8ouR3vct3QT3Jy6K9KNoPvZTOwr14n5Y92gAvu8Iprr0gCik9CK9/vjIvbT0m7Y49VTQ8vdyo6L2rO269/IuJPUkj0L04iTS+hCDrPWS2eL0w2ka+Jec7PXkj7D3dB4c8zx2sPeBpPj3JJgC9SCkLPeq/bDxh1Gi9V9cYPWyoVL1auIk67j0MvidK9Du0l7o9nQplvTAErjyMKkC9zdgOvvhm9T0BP429+qS5vfinC71pcKG9zXrlPdzBPL5Gh2a9Jez8PU8PPzy5WaW9LP/DvWV6TD7wZ7w7Y+/qPC+HZ70qYtO9cGgOPZrFKL5adDA9CTw8vtJmmT1i7LC8FqPAPRLL47sIIc09WcO8vZkJsrvIopM9cXGvvSen4b27EFG8Ei5KvRf1AD1P8CC+3rarvEqn4TzfrEk9EXUpPV9Wdzy8VhO+DDDcvdP2mLyspwq+BD4KPtLNqj10/UO+jnkqvuryR77FPZ49T1qXvdqgHL6iUQo+DAzQPc3t2T1x9jq9chnZPFd9e72GV+i9NyM/PQTg472FLTC+fil5PmtUAT4rclk+XCsZPSH4CL1AXYs+OIMuvhL5ib5MkRU9gF1CPsZeo70vNE69ovyLPigtlT4GIqQ95xmXPoZdKz45JDo+oHsEvDvhEj0qqRY+e9GQPZ8A2b0ko6O9y4YnPiuUaD7M1Se+CO8PPvrtaz4KD2a+iNgGPVxhOL4gHx8+hE2YvR+aHbzVLOK9HcIdvj3Yrjxk0nI+HL+WvRBwML2VaRY8OO+DvqC1GD7f1Y89kvdcPacvDb4Vu/K9BUqovnkOMb6hPc++F3YLPqt0JT4X3Lm9S3TivIDm1b1BWgW93ZTmu2X4mj7jT+i7U4AOvvoTND7/xF++YhRZvaxWj70MqEi8J40MPkMzdL0LCaO9S7AUPvW/Ez0hKT++F/1VPklk3zwOfzI+ZNZ/vhCHsb2aSqE8AkHDvYZEmr5q4jU+svaXPRqbCL06k7q9P6FBPT+3ID4T+gm+1+RDvmNcgb3sMGO+xrGPPXyov7ykTwu+alilvvMmhz7I2Za+QYjJvZR8mDy2T6+9df/mvFd5Ejzawi49umd4PfFuiTztERE6sJphPvUfcb0HNYa97COUPOhWGb39S5Q99WWNPchNiT1inYk9etKEvamp1D3s1xC9jtZZO/TLATzfGrE9YGJFO7bWcTt3fGe9ep5DvssL5DtLPre60a31O96hcb4LaOW9VYrJvYK72L0/xr28AxygPTjTJD65zNc8u8dmPI1foz1oHFw9mfYjvhktQ71ZdIi8kEsIvn++s7tZTee8FIG1PJwHoz00qya+AxoSPSqg/zwMeW49TuOuPcPolzyptZK8az6EPJPDkD05ByU8RtbuvUH06j1PKgw9nI9hPX/HmztMdAC9wmE9vdJdeDyKf7O9qJd4PU6vGz609UU9hxszPSymmbwyYIi9spuUvevLOL0M2wy+W2EZvMPjJb5EgUm81PZcvbL+BL0uJKO9cUr9PbLLXL1Ggy+8qdKzvVEgPz1gPZo9obmhvGEvEDz5d5K9FBXTPQ2lRbz78xa+61kfvrjGlD0k5PO9c7tlPe6Tbb20UA++1UygPdJbkz0a3cm9268gPfAxZLsdV709tsWQurCIp71Raus9U8bLvcFcBz3jsYW7TFNwPQ2UDb3WbZ896C+/vYb4sL27g/Y9lg/nvK5yFr7RzF29UPDJPdPHwTzHm3m9oi7oPBMoLr5DzGI8vdF/PcWqbzpbFYO9jVLjvIvHfT2m4ho9Kt5CPd8/1TtIray92vSYvQX3jz0QqkS9RWGWPdBjt70IN2M9j56ePXQQBrv5Pqw9qniaO1yhjj2L0me9ak58vMYN2b03syo9zcXbvcQjCL5b8d295ZqaPa8RwL2J4TO95mCtvILcCz1uYYA9fW8IvW78ML39kfU9+KeIO36A4TwxT6M7MTGVPQsAxb202w8+cjinvVsswr03Thg9cK6MvPHHcjyxcys8ZseKPd6OpD2Ehte9uIpIvD1YHD5Tw8i9IwIgvckkID2pJzm8rfi+uzSi5L2uJYY9YBYIvdIawj1Zs8g8MpydPcfcYL3RjJm8WGkLPpgkkb2M1gg+VGCXPZwzDb0CW0+9etnKPTqQKD2unsw9CueCu6o0ez7QbYW89Og9PqdvsbsZivw9Jmr5vSs2ez3GfCO9eaqRPSB5or1JAq09AeAfPdypVT7iMBm+fVA/vk3F/j1Icq48K022PZGbEb13dOC9y6+MPbsXCj1Ur3S8Bfs8Pezv5j2LvuA9yVKwPQJxD72gVcS8fgAnvqLVAz3kV9e5QQDFOmuOw71B9ZU97omgvRzBxLvdJdG9qZ70O7zGDz6BtQu9EZbAPNLlQL2IoO+89FEaPIMhOz49OrG9hHc0vQMm+D0ui4k9SLjnPQ1m3z13dqA8mFgzPjtuqD0GtZs9fifMPe95IrxhW0A9Y6kwPcSEl72doKE70tIlPdt/vrzlwHK9HA/jvUzfOL5RCY89wiIaPe/uTTwBg5A9llgXPpARHj72dAu+LBY0vSIu2z0YM0+997gevT7iAD3YGK29Zy/lvan7TD3MYjm+GBcWPqZ4Sr2qEyw+3m2CvR6HZL0QvCe8avyUPXNcabyKMEu808k1veSdErzCQvs83vUuPhsoCj6nQMU85BzJPW6BuT0MSDy9g0qjPNA+kr3Q/DE964GFPaLl7LwLQvg9VxBTvEEmvz3FzfM6T11FPsB69zzUPwi+EIw/PO9t57xP6+48F6o5vR6UNLyRbyK+8Ux/Od6T6DzXeTM+f5kOPVJNWLw8XsI9zAbSva7FsT1xPZk9YcMavVxrQb6xzD87ouYaO+7lNz0FtOq9H2L+PYwasD097cG8EfacvKo1Gr7UWk288f5cPUuxVT4Mqbu9Ba0nvCwUAD50Kwa+YyC+vdDyxD0neiW+VzcaPsz6vz35zMw94/06PnJrEr5/k9w92+YlPp7tEj3Qzcs9tpJVvHhWHr5gbSM9xr/lPFmS+jw4b4Y9/Od2PWDN2z0s6aM9W2ElPXcnPD1R+T2+GPeQPXdiqL2Cetq93EZGPlze0T0cfnE96t9hvhqNrz0vBI09vMVQvVKO2jzEKGw9nY1wvquaQz3U+p08IRv9vajk/L2PSes7/BoBvInogz2S6W2+3XajPbLzfro8dEG90L2kvZgICr17p3i9IpREvQYl9zvt/dE7JX1tvczPxb0FNFe+TcEVvmmtCD7jpQA+l5sBPoTzs73Fdqc9uqTQvYvsOj5302I+mwEiPlJyGz7t1Q29AWNEvlw7Qr4Pz+m9f64dPNxs372Gde296MNJPkYg2b0lV4o9zVEavaXVnT21N/a9EJ3bvYsQzbvXRGA9YkXYPRAgar4Wlna8gV0bvjTJZj6ZPZM9a+l3PukMCDt2ZtW7VcSPuxTscr1BUpg7SpkNPfNc370YTLU9PsEovMAQh72+RZW9NRIjvv/Fiz1bimK93JBOvpQ4AT3Chji8qbH9Pc5cRr5dAVQ8BRUJvPOF8T1O0Jy9e6kqvaGpl735che8+TRCvljrTL7SPdM9VZK3PXZ1Wj1Za6U8LACnvKYVRT2aiuY9pTOYPWUK5r2Dup+9XhD3vZRjUT0XDkQ8CNLsPCXdTD3v9Lo7I2duPXxB5T31oSE9xYWuvR7wSz1Z4aw92rHKvbesGT1WZG48+9sdPcQ+n73fCb89EgSRvQNopjyQHnW8RpMwPAHDgb2xz7k9AjZNvOZQnjziIHq9qo3UvMK5d70B0WM9IIA9vT9EQzzJMSu9wpAWvWSL5zxqLSu9pXzFu92Q9j1yvrw9VWdeveFahT34uCQ7JXqyvbfljL2BIYw9xzlgPDWL5r1StY09c7e5vYocxjvLpQ+9nIaEvbAvtzxDA8U8tkIGPsgWiTsBB+C8NPgQvbnGnDtOrc08QbCfu+LQqT0ZljQ9/idbPAGAeD2cW5O9spEtvbvn3D3tg/c9jYjiPZ5ZSr2b7uY8inwNPkv9l72GNQ29bnRnPTsMoT1KGAw+WGPyvf6rEb0ovZA96liVvKMPo7wTL4M9ClIAPC5WGD1iAiQ9vOZ3PVk6vb36Ac49gG2OPIeK9Lw6OLo9/ghHPLGKST2ZMUg6qxqdPVlsAL41Bfo9a9Z1PNYN4DzxOCA+FT6mvZXiNz1wrp09j7+VPSjgG72W5MG9Ncx3veq/9jzE69W9N4zfvVi9or2eTEE9orKsPA7l9b3NUDu9OtE1vMIbKb22Lxm++OFrPId9hjwnrpU9GomyvRzyjb05zKe9C+56vX6+uTwDaaW7i98qPQVKhj0j0o69Q9zLPdiST70SJZu9dzimPMIoCj3jPZS9mOB0PV7bML4Jlme9uMURvvi5cT3bemi9yNxgPes+K7wzXhQ9IjiPPcEiGr6oiCC9G3hYvUDzDj7v2na81ViDPfpiubxTWeQ9JUgpvYUysj1yWa49l8McPQ828L2Dx6W9BCbnPZXKhL3LdV29HfOvPXG25rx4U+Q87i6vPchHtj30eh6+xSCIvRltcbzY7gC9L/XyvU2ArD1Pe4C9Y+WqvSU2lL2FzwI+c2L7vSji57wShnk9AgcfPq+sy72n9209BwFQPXcwnb17Th0+piXMPfzWE70iJq677DcGvYy3XrzfTBM+sGNdvINtPb0HQCi8yvYEPIIMQboSTPA9PigxvR0oNb2YaSC7tmsyPYWvRr1O/K29c0GPvWNnnrzSi6O9asa5vW/5Er13BOy7vzmWvFdwKT2C3ZC99saWPNSg3T0uawO9RNWpPayFhb15VS69qeITvUcAdT3HM3O8Gh0CPkMQxjsTqxI9ov38PB6aG763o+m98SB6PWBIMjqOr0A9GSAsPerAEj16Y4O9mFcTvK4fyz3dJ0M9ZWaJPNRNgj0f+y28zZGjvTnuGz2x18K9p8aYPXc847wWpBe9SpMVPHHkXj1FN8C8vyAPPQBDn70OV1Y9+uJkOvFAL73kbBy9YXr+PaB4a73+UwC+UMILPT4VAL0yAGm8WoE4PRiAhLrpZBS+qGnQPa4cRr2UewG93ZsRO2u+3j1SyXG8CIV3vUrZXT11YBI+QgvbvdBuIb75gG09OPAkPpMmrr2lgtw9luJtvKURsD2NlI09fCQTPQdrSjwy+0c8YHyrPqtdmblw+Ww+xUKLPaGUZb1RI4Y+2XuzPKtYWL7zWpU8Bc9BPchaSL6Xugk+iPJYPu5FfD4a/ak97cCRPhwYHLw+SFs+4MfwvWpGo70dXPM9tg1fPl0Ucr42MVk7fCroPau4ID1LLLy9oS6APYu9qT2E3zC+L3nEPa2kWL63pug8KmVUvhu+h7352pO95YeuvCfPWrx1u8U+PbsDvS20iD0/ckm8vBk+vhPbs7x40Ec+0q34PSnyvr41cxO+zhA/vue4Rr6Nxtq+TsDoPXx0Yz6/yAM9QTsqPttXtb6W3B2+sZIXvoOhqT6esXs9V11zvaffLD7QuYW+WgslPl8NKT0/FS++hK9LPRPImzwD4hU+UuQXPXcaYT2up2a+z66EPl6bK70tJ3k+DMj4va4uLb7cTPm9baimvpEJl77/FX0+gnTzPfU1uTxvftu9XXQTPu+lpj7EPNy9PU1hvjFTnrzmpz2+UjA0PlUxgj1HW9G9Dz2CvoXFhz7aKTW9crJzPaq6Oz2o8II9s0CyvTI7tTvn242868qSPTDPDz6XjYW8QrTjvfh+rzsAk+u9fBnzPYS91DwakJq9q9k1PXGWa73JhCE9zE2cPXoFjr1D4f89SID1PfJqrD11fsK93vk1Pe97Hj6wl5C8On9tPo5nFD7Cn5278vR8vQDX6T3HywM+wNXdPW/8A70/RVC9tL65PXaVm7xE0PA95X0OPRLNFD4XHLk9ONACPgG1ozwTDxw+uO77Pbvxqj1O6MG9KklCPUzG2D2njt88adFcu3++9j0plci8ad2DPclffD18ifS9dfPUPQHRUz4xmMG9ta0aPhP3AD5yvha+ru0vvWaZBj0SFb69xmU2Po/bUjxrOvM870UNPjolm7311eM906gwPYXyMz5Pk/89813Tu6XITLyR6U866SxvPPuqPTtYDDI8/1KpvS+DLz2tYe88e/MmvBm2WD1IKJC95L90vNZrd71s/oc8xCIwPu4IsTxeu+c9igg2vblN4T1HbDk9gYDwvRhlcj3jokS9Ji0dPVajjT0AyN89qZZXPPb3Z7y+c4e72RHcPUmZBL0af5w9tHkqOzUGK73Hx2Q98CyZvIdj7r0Zj1M9KxA8PbyYIT2MOtO6MaVuPKtXkb1FnWQ9QS+pPAurcTyzIo29K9+YvaLL9b1iWWW7wkcxvaluvr3S1v69oiWSvJBxx70yVC49So0WPXqswj2NtMc8VApavUw2rL2/6km9SDtnO60gBr5iXEo9JSSJveQ/pL1rDDi8AXvjPfnuST1cenE8/2SLu8UQBD0IK9A9DzVkvaprhz0Qvp0920ArvVmyjz2P/T29n6BwvOXwi70M2Qc+D1rlPYrbxD0zudi8LQBLPSBytj3nfb07JwPfOrGTjT2qVaA9Q58dPoiaDj2Qcoi7yF7rO1VbQrqZO5u9LIeEvB0+uTxEbDO90SQqPRULgL1a66U9pZ5nPcapnj252JA8YAAru2ac570S+3Q9I1OLOi/frr31s80834PQPbzkpDwrOXm8UEsHCAnEkG0AYAAAAGAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEABCAGVxX21vZGVscy9kYXRhLzlGQj4AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpJ9su9wyeJPWz7Iz54xFW9mJInPvFxgb0ENJo9oTzxvUrl9j21T7Y9fP+mvV1roT3jP0M+2MN+PVC6CLsEwgE+0BkMvqwmDz48S6K9tUPePZYRoz1ychG+aYi5vWSs0b2vWKW9oB/hPVHeTT7UnMu93RGmvQ2RFT4MRRU+4c/XPakji71r1gq9EE+ePIOEE74X/Ba9K9O9PWcNCb48gw++3d0Kvv47Qz3qjA+8/05OPqKN4b0SNp895eP5vdL8Nz1odyA+T1adPek3z70XaBU+etu6PRM5iz30e+K9MH3HvE4XJ72MIi4+Fyv2vUJptT3ATMk9ul4evtPTazypmAy+UEsHCBt2/fIAAQAAAAEAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEQBBAGVxX21vZGVscy9kYXRhLzEwRkI9AFpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWloXdUC9XDQVPsdRJT4DEUO91yq7PXez8jzVtfk8/BxFvY0D4z00WD88pW5AvFV2gj1EZuU9VPilPMuitz37tYQ9z9lDvW6rQT3a7Ca9brU6PQpRSD1AiCO94xYvvdyA57zfHyG9REuvPVGsKz5kw3a9JINFvLFcJT4jlg0+b8y7Pb9CGL38bAa9jLWaPVCaUr1Wkoa93nscu5/tVb0qb4q9IrGBvSrRVj2LkAu9d1gZPqNryL1xnZc96dYmvUAGHjzy9Ao+eqa1PcP2kb17SOI9XGtOO2Eb3LtB32+9LUwrvXqyOzyJdRk+kK1OvT+RXj1kt4Y8GnN4vb2mBT3sCeC8UXRVvQyLIT6bJCo+Z8EuvYDIvj1yCbM89E7vPKRlcr12m+09W6ROPNWGFbw5s4w9Qdj3PacRuzxcPb89PvyHPUrqS70dcTk9lGM6vVTDNj3c/kU90Dsgvd73Ur2NHBi9pP0wvZjMtT2yCSo+U7FwvaKR97uU5i0+kWARPjG5xz39tR69hbkCvby3nD3JaVG9xoxhvT8h6bsJUWS9l1qGvRqLgL1LsmE9FCP4vEKXGD5On6y9wKW/PX/YI72t5cQ7LyMQPv69xT00epa9K5PePUu0DTvGPkm7jhWAvU2TKr2ASUU8yvQZPmk9Tr1zgHI9CA6lPOpBe70RUQA98vXIvEqKXb1ldyU+DXctPqJnLr0h4r49YlaiPLO05TxLeIi9YsD1PVWqWTwsp/u7Ez2PPdYbAD5zLLE8j4HCPY8Lhj0LbFC99gdFPXsFQ70BDT498t8/PQ4VIL06PGK9n3MovePQN70TF7w9bbIrPiNId70AB8u7WeQxPsr9ET6bdsw9b5skvUx0B72oKZk9P3NRvcFJZb2/JRy8tpBpvdr9i730boO9rTNjPUTR9rzW4ho+OOilvWYQzT1oFym9ucLfO2jZEj5Ppsw9pKmgvYXO4j1QgEo7envAuYBEgb0SWC69e+BGPGASGT4lmE29WqWAPUbWpzwQrn29z2UEPU8jzryJF1e989QlPm8xLD7rCye9oum+PYknmzyMCeA8ZtyVvQZg+D2rc3o88khiu3ikjz0mywA+wcmOPHfGwT3HxoQ9sL5NvUxDSz24UD+9Gaw/PXw5QD2AoSu9yLhcvR1qJb1YnTG9Mzq4PbYaKz6vwXq92O11uksVLz5smBI+lbfHPdJ7Jb0ULwS9l2KUPc/fT71yHmq9Oa5OvC0cZr34g4+9YyaAvRt5ZT0c5OG85e4cPqrBpb0lD8c9qGQovbCgHTwX4hA+6ajKPaLMob2YGfA9+gOXO2yzJLrArna9T2o9vYIpLTx6txM+BoVGvf/Pgz1fi508EVt1vcOrAj11UZi86JRIvSSuIT4fAig+ln4svZSXuT3MeJk8xhzjPDgRmL3DXvo9g+GKPIBVmLvczJA9FTn/PY1eOzy9gr89z8KAPdkXSr1EblE91oEuvRsNSD2SIzk9clE/vXtLOb13BBy9rXkkvZVYoT2erCM+BB95vYjvBzmKgyk+I4cOPnkaxT3omiO9e4f1vLVhiz14GlG9IOSDvU9Ph7yx2lq9UPaRvXGQbr0AjHA9OdeovIS9Fz6G0am9lLasPaAvJL0tFVU8SVYJPtEcvz1Adpu9JYX5PeRY4jugb2G7XxFlvQlfTr1/nhU802QNPi+1Nb0zD2U9tnuQPI33Z71xMv88m1RbvKQyNL1FXxs+zm0gPu6tOb2W7bY9bDu8PA78+Dwg84y9zgr3PSZ4rDyd9PC74UCRPbsf6j3mbgs8Xym+PTqQiD23fD69DopoPTCgHr1BEEA9CZwvPYBiSb2nuQ+9++MPvXCAFb2q0Yk9K28bPjLwbr1DUB+7mEMjPgumCT7+97o9UxMqvZ4I67wQkI896PFIvRL9h73AFKO80A1UvQXAi72Galq9Z06APXq+pLyTCxI+qSGvvYfUgz2bZSO9dmGRPGul/T25Fqw97AiLvXLz8z3ZuN472aZgvCNWRb26uGK9NhQXPKgzCj6D+TS98109PfKnczw4oWS96ET7PB6TYrwLGhy9sPccPubVHD6uqmW9nke1PdUoHT21pBU9kjvfvHA44T3Rsw49xi/qvGQ3kT3rXKQ9PScJO8PQpD3jraI9yQoevQ/lmD1W3Qy91IcuPcOcMD1tvFi9qucvvFVxSDrGngq9JZNJPX3kDj7IpVG9Qwnju2RnEz47+xQ+rw6NPeW+Kb16FM68fjuuPQIzSr1UEIa92YnIvLpfZL2c3mK9CT0dvSFfsD19eTC8fRcFPnkHw73jT088RVECvfhVAT2qGNU9oNWBPXX4CL3SrNM9yokYu6oP+Lx2DPa8ZCCMvcC+UjwHgAs+OtswvVe0OT1z3SU8+/qBvRex8jxMZK+8bc8TvZ+THT4clhs+l3uJvSgWuT1I/Gw9R+QbPdb8u7tszuk9puZPPfDlI72h7Is99M5GPR1OH7tHvZ09kxC6PXmjHr0kg7k90LwVvYd0Kz0XbB49E5x4vS6BBjsqgo08c/4QvQHmIT0SLgU+BJFEvX6Y77uQ7BA+28EaPgu3Xz0CWTG9/xjTvHReyD0UDl69LlFyveoNHr2eS3C9vKFkvXw4Dr0jOMY9iobOu8MU/z09ncK9ReXevPpF87zyNzM9Ml2/PcbvSj1VEX680L3KPVSSPrymMlC91gehvE5Gqr0+SpQ8QtUOPlO/Nr36RTs9Hv+tO+t+c72i1tw8jYj6vDki87w9rAo+E5gQPpBpob28iLo9f9aGPW41Cz2cggQ80L4JPsoEYD2EjCu97JF9PT6JED0w7Ag6WladPeWqtj1kdxS9FKu5PeAMF73JlSE9vuDqPK64Vr2xnki7lz6DPK4zBr3xbio9tU0EPoh/Kr286Um7WUAIPnITFD6KWUU9C4QWvZzEpLxcGNM9B3lBvf3lMr2uPji97OpyvUbMcb3MKwW9BG63PRfQubzaQAQ+XtOava01D735KBS9jetAPWH8uD3o8i89f/gZvJAYoj1A22u8CXtavUoYzbwOKp69i6eWPEscBz7N/SC9q5kwPVqIiDvtAWq9uby8PCr8Cr3Bidi88k3tPbnU/D2wM3K9lvWUPbhJDLwqXN08gQGhPHz6qT2PHpI8F9y8vEfRZD3HepU94YBcu9oGtzxPgSU9dYKhvLP1Bz2PORS9NG0VPeob9zxKH6W8pd5avJwH1jyH7tW8x2BHPQ+iAD5Upyu9NqFYu/iM3j1MARU+AKCXPCoZnbzzOK87I05mPWXqDL3mAiK9EnUKuwVmC73L4IS9zOayvBx+/jxrobS8n3zyPTEHhL1IFAu8D6MUvQktuzxGEp49rhoAPdvjprvAJ+k9ULRWPFX0GjxKOya9qPjMvLi1h7uC4OQ9+q61vEv6Sz24hgI8LDIzvfkECLo91Om8PCbmvHKozD34ccI9aEOcvHrmXj0UoZ69W0u6O4cXV7wijL88yyftvEjslTwgN089DHHuPakk9LsDc0C9IIWuunSLuLqKiKS7Y6j3vHWQIT0vgPM80bEDPN+drLyjsgQ9GL45vHw/eT12HQE+UrxQvS60SDlCYKo9G6obPumk87wMgQw8qrUOPRNqG7zvIcW8Hi5avU7+SjzOv1s8sWaBvfRMt7wTHpu8n++BOx8crj19OW29qukjPXLJJb0TXgG882SQPWNmGT3iNB28cD8oPhOBSD0rs0M9TR1GvbkJHz1J4Q+7wVOZPVnJCLxzcYs9kBdLPBeb0bxloYa8cNDMvGZBvLzM8So9Hk8cPb228TxxnBE9ZJXkvWG0O7vj7nK8KFwIvbw2RL2xVLA8whg3PTtu4T2fHYo8ksJnvXmwCLz0JZI8/XpDvZmBlrzzza88wcjFPCUZgz3EmLC8XlS3PANgeLtAtUM9wUK2PXRL7rxRIwI4LqNwPQmyuj2sAJ289VuOOzGLaj0XioS8Yqs+uzRgKr2QHmk9Z2mLPbUw1rxwqDq864LrvNFMPTyRL9M8de9rvWpihD1ii/C8nUPDvMv1ZT0mtLE8DpVXvCwVAj4aB409p7x0PVknIr2bBsM9elMGPPb2aj0k0N87WW9hPZq1YDxJZQk9y80QvPXo5bpGc668QlyZvK94eLwn96E9VM0VPVwk871IdhW72dkBvBy8ub21vGa90n7EPCqt6jxCPK49OJsTPfsmNb0sele6MIbUPDqeeL28Zea78B5LPMR4wjwMQuA9Slg5vF9peztDPXY6oAYmPbcWDT3+GxW8XEiHvPgOLz3xpNQ7zVkOO/sUdjtDTnw9mBTvu0cWNTyNopu8uMPkPU/mJD5hbJo8TX4bvP2GtbyJJOO7UdiFvUrUfr1RBsA9mdcGvLEZJr3L2RU9x1CYPOIj87yiq6Y9JPoEPpnEhD20Fte8gskQPmOqkzwyykE9A3e3Ot7vED0en0882OoqPvkerzsOIUg8r9utvJ0d87xo/NC8LBqePX82Jz0zUsK9zq03O0pGnbsJIq69izNNve23pzw9zqo88V6YPfl4Lz2SzPK89wIdPDoS0zzb9TS9ZViqu5ZN8zvc+ZU8CrbePcfYgbxySgW8e5YkO1/0DT1PZvE8C7wgvDaxuLw+Lg49cDOEvFelV7tE8xA7bIBkPRdiSjwHboo8tkeevNDuzj0udSY+TrOoPEAfgLyxuuq7hKaovH5lgr21IHq9X8m7PTggB7ynjCa9D90gPbr3fzyeHRS9jTstPRfLBD7BTkM95unMvCneDD7X0+s87PIZPb5BKbzq6bg8ycktPMx8NT7PpYk8J0SHusWdo7wM+6q8cKXOvM1WAT0bHF49AFMRvSiI1jtMX546CMkXvWGEs7ycg5O78bSoPCkt9Tt88U09tFKbufZsOD11ToY7b2lKuWVAdry6Rsu6EbNKPCu0mT3LCTO89SGTvHm4FrwHYLk8gBY6PC0Z0rtb3/a8nnEJPT8Bzbyxaro8w6mmvDxm6DzC0Y897XqBO7/oBrtaNaA9vjUPPgQJNzxLTJu8H29IPT/4Hr0YNXu9VApevZ4BWz1bo0K8sWOAvJh0zDzTwTk8/q4KvVwrtrykEgM+jRStPAxNtbwwEMI9wTQXPUEASz1/E6e8rgvwuGZlwDui/D0+Ud4JPcHzBbwGwiu8dAwbOoy/tLw+I4e70x6fPWeBLD3NK/g6EfbEvNz+JDwdJr885d8dvcbmvzwUMY290E1VPdit/zwHptI9yPgdvAFnnT0+nWq80Jbwu359mTsAayE9NeCauw0HAb364/K7SJN7PPx4VLwTpqQ6Rwb2vESWMT1VCvW8HAgcPZLAIL0sLm08qccVPsBrTLuJB8E8e2+DPNSy6z3RMnc8+SyrvORBAD5a8p69Xq2PvdRih72O1pE8B8+YvG2SXTwcH2I7fMTSPNazIr2CmLG9nnYAPu9bI73Dz++7NloXPeZFhT0gxCE9+XWqvGtberxgErq6viM5PgHYdD0dzhi8ROPfu/ZFtjqxd2q8hL/euyAAsT17Rjs9p5paO1mvFr1rwtE71k7IPGKdHr1JsKk8Nm6SvQiGRT1RHO48qCjWPYjqPbzOCZ89quhjvBg/mjo6n3g6qXgrPQRXOLyRowO9Mihsu/asiDztVoO8G+/Lu3Hy5bwZzBY9TW3lvFC4BT3lYBK9kXW+PLtjFj7mTPm6JsaSPMX3TzzyCvM9hnk7urgEyLxnCv49pD2ovSB2Ur1bt4O97MixO009qLwysGU8OL92u1ajoDyqLDy9472MvQY/Bj4xTyW91UUnvBEqJz0FZ4A9NL8hPc8zm7yA2sS84napu/2/Oj5Ve2M9qRJhvAVoqrvmVgK7WXfOuw8v4Lsn5LM9/DUdPUiM1ztoJQy9GQScPELGtDztSBS9WdN8PBSMY728DC897+vYPECTxz3UkRS8+wiXPTguWbzW+807Tll8ut+WPD3dG2y8+OsCvdaMMbqtI1c82rl8vMAKHryc6AG9orHkPILTyrz2a6s813ndvGOpBD16bw4+IqMTOwGqazybP5Q8vS/5PbAeILww5Zi8vfn3PSE2pr2BQf28UdZ/vW+YKbusbtK8t/5tPKVD2rvzDVI8mHs2vUP0Ub15Qg0+RZ4Lvdh7K7wK7E49ACl1PVQWDD1spWG8wO//vBmrpbuFUzk+jtVHPXBaibw+1ey7GOmFumVnjjpcFLy7gSGrPa5LzTwTx1A8LGPTvLpiUj2CObI8icIWvTkjLzz90N28DekPPV0t0jxVS609FhKxu3edjD1kV1e8U3XcO6sqDLv2F0U9jtqTvAAuEL1tpgI6sEw5OlLZM7yFdgu8S7oZvYU2hDzJr4O8K8FtO6vuWbxtbB894bcGPuUw3DvNEDo8I8bMPGts/T0SKGO8GZwEvOhU/T3WfqG9oJ7qu2f6cr02zEW8EknsvDFckjxZ2967CY9PO+GOBb3idVK9F2cSPtBX3bwedNq7a6lePS7Gcj3O//I84j6ru2hgDr250qO4tjEyPoiQNz3qVZy8q5P/uyMIF7sRzkc7aB9WvKmLqj31sUM8AZycPAohu7xYn7U9iPbSPD8KMr3PudU7nk2sOkpr6TyPnsQ88+eYPYMmZLoAFJE9bvVlvIDYiTtek9i7WSk0PW+8e7wdqC29DWpoO4zbeLwiyms6PCSouy5CTb1p1vM7UGwCvEhtW7wFBUc5Nrg2PYBN/z2Rp208TmozPM5vwjzmpAQ+s5eevBAywjsrnwg+G4qqvWvZxjxMOX+9TWe2vI5UG70v1vE8LyjDuzqjh7ttYJm80wRgvSPtIT4lIN68ixn+uSVaSD08q3U9We7DPKJskju0HCa9eSe3O+D0MD7Egic9vkbavAwhKLw9KoK6gmm9O/RmQ7yCi7U9U0mgO9n1mTyd4IC8niLzPQedCj19gi69FZNKOq0xxjynHbA8My3zPBYYjz3fRCm5lJmaPd2FXrzLnNg6V91XvMcCET2vzje8Xqlbva0bwzswnca8uplBO6UlxbrCDGW9o1pAO2untLvIjNW8HlfLO8j7YT0hy/Y91bKfPEJzqDzM/2M8bvwHPhyMgbzZJXA8jOgWPoyyr71YaTo9SrdKvQ6TyLxT4S+9EvAZPbPv5rvmjKm7cBE/vDEOgL3KMTQ+YVD6vArS3DuMLy49dyCGPRmisjwNN1E8k+w7veaaGjxvPzc+AgMlPbLsx7zbdim8ZW55OyFvKTznJoi8ZqmkPYRWGTyQLLU8wjuju3TvET4otDc95JElvdoEsbvZmQc9JevkO5p7ID2Gt309clqAuqrspz3irES8IkiMO/j0ibz4pYg8lZ86u8jJcr2yVw88YxzvvH4/tLklixu7n5RHvegcUbt6nRu6ZFMZvSWZPjzIUmw92ybaPdAEsTyQb/E8K9dgvCjM7j0aQo28xgybPI5AGD6nF6S9nfpiPfL6rrzQ9xK9xeAwvbQkQj0EGQ280tanuzW2RLteO3+9Q8gyPrsHGr23RFE8C0uPPAQ8gT09FUc8k96HPNfgU70nRws8aN8qPsUPGz1teKS8WYahO4eEvzzQpHk8sR8UvaQb4jy2j1E9VzbOPC7NrDwtyiE+xSGAPcVkGL0r1iK8ageeOZqknbyfxTU9z54DPahwzjpV0Yo9wb7muOeKPjv4aHa8QKQVvaCYYTwhyxa9hkKSPAYZNL298Xw5JuRbO+EljLy/SUq8s4CdPDlLZb00E+U8zf4hPQcbUj2+nIs88ccAPdTtf71crK+8QyQsvFRH5zyOAcc9c0/dvAXuyD0e+BU94BChvcDDAr0WD3M9B7PmuxRFNbtv2fo8EKuWvatCcz1nZka9M/mlPF16Wr1cjSs9KQ5UvMDK2zwXskm9vYLGO02h9bu+y848XbgOvK054DufuLE8XJebPMNkIb3HVA+6mFeHPRp3Bz2c41U9KlAkPreNhz0VCnK8SVh4vAN4ArzaGQi95Ap5PcpGCzzLpJG7TpNhPTVtaztZri07IPDWO8k5Xb2qj4Y8+VSovKAVZjzQ2D69mveBu5KbPTzlh047LabTvKY8ojxS5Du9SFcYPYaHnDwxf5Q8gPFbPATKvDz1XEi9OsIlvQ/bvjpRRSQ9xw+cPRPvlbzX19I9WPimPScgrr1fPHi8be6KPfu49btwjg27XelAPVUAYL3k5Gs98RnhvKEu0Dw2qrm9NrmYPCUW9bwz1iU9GHAOvdklKjwYhrq8q4BuPEQaqjzbc6k8XAaGOj+6UDzqhQa9eHmcvCTWij34V+Y822ypPKTUzz2Fo1Q9pHbjOwkP2bpz+zS9DIynvCIgaT2rUZA7xAOlO1e4Mj2Rh6M8YyyMvOXJyTwXCbq8BxyEPEFLGjygPK085RVAvF1W6DvQnrg8ipi7vGhSTbzdJa85OMyju5OoYT32C+M8cBT+PKQLhTxrQfG7A/+bvOGZ0rzzj8U8hQ0lPYc9LT3rNAO9D0i3PYjlizySj6a94HcAvCePez0MpIk8/8OKPINUsDwSDVu9pn84PNyNCb2mxfk8DpWovWL2+zwjrvW8QmdtPU/0yruhVY87dETou2CG8zwMLss845K0PGG997s7wRi8h7kKva3KDb1BDnM9jtQLPXbq5TySdTI8iDUyPYMKOTzYsr48ylygvcjMdTqx6gY9bCHzO6RAEzz7ETY9ZcOpPAFmOrwFoR89OvxgvIJymDye3SA9zq6JPCslUDxVXlM7OUyePOwMEb1pv0k8F0BDvCAc/jzsImY9i8U4PHFsIj1je2o8fd0FvWnWY7yuATG8mQPoPFyt3DzB57E81W7wvBhT5jxbvOq86HAxvY1gLrt//VE977K/PIaSwzyjiYs8AHeMvZXifrw/aj+9T4SxPE0oiL1am/E8N64CvJpdCT1/EYg8Qz+sO9iR8TvtCDE9ZyI1PG7Qwjybd3q8ZmN/vLpaIL011Rm9nXuSPT/iRj25m1w9nCk9ve8xHz2gq5Y8iCguPYeE5r3tKa08p+6lPJk3OTxFp4Y84EUhPSaqrjzMsQg7zMRhPamfHTqi0To8FIeOPVLHVzyxEuw8MfSqu7EdmTwv01q9miOhPDGbobyirUI9UVeLPQnnXjzEvCs9ADQGPKWdgr1e5Ee8wMebuyu2LD3q2sU8exvGOw5CSb3TZ2+8VABWveKVobyxjqu749A4PQjT1TwG87g8XBgkPBvKqr3aLBG9tHeEvfjkoDxzwUG9X4ASPUFKUDsX59E8AD/nPBqMNjzaYWE87NxiPRanjbtnTXU8lbHivGNXYbw6h1C9NrAtvXKRqz28y4Q9+03xPSkAnb0sZiM9uQcSPVU8YD2woRC+upYrPSScgbueQTk8/4q2PPvtvTyajoc8B7lnPPWltD24XOA8xvJQvH072z1jhv66en5CPYEMgrx9y7Y8je1evSU0Cj3M1rm8WvtFPaZ2tz1pUg09+YY1PWfoKrxrwOS98qmqvLPDvroqco89mkrwPPsvPLzXn069CI+EvbydA72ZgV876b6KusLQND07uNM8QF9zPIULPzxEZwK+G/GFvfwTob2dhUc6c/TgvFdJdD0cCha7eQVMPYx2jz3IA9g8EWqHPGGEkD349RK85W47PHzPrrwXYVS84SVavfsQQr1pfto9L02uPciuNT4WpMS9ZJo7Pczylz0b04k93RYnvpUHZj0hSwC87iEePDsR6jx1xZE7BsRSPNcD3Dwmauw926InPVKQ6bweNBE+xcYDvOWUgT0vrv+8YADxPD5fOL3R3BE9dw/jvAmGaT1UIwU+W7OEPbQ3FD1/OIm8zUwGvkWXgLzTzj26gbrIPe0OKj366sG8Z7w0vZjMyb3gk2o8qGGQPHz/CDzT+Vk9OJaPPPuPgDwk7LQ8NrkSvu5Ok73Ugqa9/oeeu1nVjbwqJoQ9RTXqu/vPkT2Fs9A96eE+PRVWpDy2NqE9mpQNPDqJVzyFAGm82BhzvAhpSr3lek69g5rRPdmXrz3OqS0+0Cm5vW/gRD1d35g968WGPV5MIL7Ful893+kDvAsZdDvivuE88KEcu2wIQTzMXsQ8kaDwPQEhJT0slqi8HwMQPspivbvjQFs95QHUvMFt7TyNKSK9cpcKPUvgpbz5GW89WmERPog0nT1/8dA826thvDZxAb5Jth+7HdsDueAktT0gpSw9zgXnvC3O57x5VLy9TiqZPClyLTyAzSw8ddGCPcVhgTywapc8z4HcPKFqCL6RJ5W917CFveHzx7tP2EC8e9dzPX4n+ruQcZw92+S7PTAcTz3JqKE8G8idPWGJojyfjBc8m4j9utAvprvIkwq9B7c+vVTM2T3KSqE9FjIfPpN9qb0aTDo9DTasPTY8Zz3zJA++nBRpPeDNMjylv5m68c7FPKQCY7xxd+o7ZiC2PMXx2T2oLi49q2SvvE3G/j2S+Bi8KUkkPTXv0LxejvQ8PJuBvHkj8zyQFlO8LNCMPbbfGj6Kvrc91h05PDWIQrzKlc69yrsYPOaj4rm5A6w9zB8xPcJc97wAdUq5jjOqvWXkPT2ZwoM8AdynPF9PiD1lvlU8fpaVPI/7FT1mMwi+naGmvVXoQr1epbm7MRkKO/qrYD3eFeK7QReePfW4jz2iF2Q9AP2tPPNHkj35cAA9eKvhO1NABzz9Yo870cfZvLc+L72O1NU9aH6MPQMWCT69roW9PO9IPST9wz1pAms9we/wvYGzaD398/U8IbfXuyMxozx12KC8cXaVOwzbmzyDTK49ay85PQLni7zghOI9+fxBvJ+LxTw3xf68iIgJPa6dVruK6uk80dE1vKAhoD1wRCE+RY3OPT6Mfrt+fsy7P7aZvXotODwS4NY6TL6aPR0DQz06NNS8puDmPG/Wl726iYU98MiIPAKkszxmHos9ATLsO3KVQTyv/EI9VSUCvpKeqr2P7yO9NnzKusGCTTyU8Us9QB6Mu/h2nz3360M9jat/PbyUvzw9pXw9i5EpPVBLBwggYhDjACAAAAAgAABQSwMEAAAICAAAAAAAAAAAAAAAAAAAAAAAABEAQQBlcV9tb2RlbHMvZGF0YS8xMUZCPQBaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpacfE8PQOYSD0c1VA9lcVLPfYNPT2rUik9lUkIPUTG7jxiZtY8fgAHPQXJIz2GXQQ9WpbQPBkiqDzKvYw8rAgGPDPwFzwncyA8chIiPJVYETwQ5/Q7WPJ7Oy3wHbwn/G68ommfvGDknrwNtqe8yw6bvLSmjrx+U4+8tpCLvJcIp7xQSwcInL/euYAAAACAAAAAUEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAARAEEAZXFfbW9kZWxzL2RhdGEvMTJGQj0AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWqP13D0YVCU+LEUKvhXGgz3gCoe98/pju96zHD4X2T8+6LX2uzW+Zj42qgA9E1XbPQCsYD34q9y9NXMfvBZTdr768JK+M2ilvg9nLL6zRBK+UCujvmGgRL510Ey9MiiEPshIET5VAfI9iG3dvSIaxD3rzhU+VdagvfYTer2sSvg9SnWxPVbkiL2v/7O9Pl3vvDiWEjvxhZS99UsCviwoVr6kkDK+lBsnvihKWr46OAk8TyodvhbMML2UpWq9N0gevoOlkruFwBU9oKk4vm+gEDroxAe+cK+gvOn4RD3CFZ49+ip/PcsWkj5Lrlo+K6ESPtOWED6crfM9JNaAPidmiT4lP48+wcdDvVWE0z13+nU8pHP7PUZx8Ty8rCw+yCOQvZN1Nj78SUU8n9/EvOkdkz4gWYs+PQ9hvFqwtr0v3R6+01bOvcypgL7kIpO+Wd0ZvookgD07IJC896IevhD2ib4TQKS8ce9FPm4dFT4WxJy9692EPEAwkL3z/Me9do5hvMqRTD0CqOG8hOl8vthSMT6y8Aa+3Ax0vtRBbL6iYJu9iHqTvp/8S742yau9aA1TvmAWM77tnYe+RP6iPGFM8DyRrEC+pFGJvpL1n71nGt+9iDURvg4InL3ZpU2+y8ovPrglWz5VM30+qIFmPlbBgj5NLB4+d5sePoFhHT6moHQ+OyWSPv15Ez4wsSo+wqnZveLFQz7889U9LXu1vSEEF72Zf/U9RUIdPqxUHj6ijBE+w4cHvqZwWT32lwc9SHGZPYn3qD32PJW87cE1PuIxbj0Jp/q8Rmrsvbh8dD12tcm9lSlGvvV+Qb1jsY2+0whBvrBA5jyuonc7wQozPqgBf71+3qQ9lEcbvrh2ibwfx+W86XEuvMHxLz4zidw8zM7APYJoAT7bbfK9OE/gPbaRPz6lg5U+FZGGPmcdTjxOE9g80unKPTo0k75GV22+6D+lvjWobr7IGKO+9jEBvmAveL65iay+u/Q6vhNrs753FhE+HMaZPr14jLxR5S0+5xZAPrS6Bj5Lt9491gi+Os4KAD5fmBC9MYH2vbhCNT5XvxY+C9UivOF+mrv2LFg+ujfEvecP5j1kI1Y+PWcCPhiBHr09QYM9wMjZPC6cQb5+m/G9AjDOvVr17z0Hw3I9d0Qxvo9VzD0u/Gg8uPENvspz3T0rQ5I9tAG0vX3TxDxsWt48jyP8OzxANL4g3x6+KSMZPdjpFb74hQg+rCBYPooA8z0I8py9YJnNveuO17soyPk9km8DPrMryTui4BA+2BZNvT3NQD6W/ug9Q7IjvvtjhT0m9YA99QgHvklaYD6b2Wc55yEZPq64Kj54hQq+Qn7TPbY8Bz61qC+9sb6DPZfMxz1GBcK9ESW+PaqRwL3YYCm+uTVGvh2uhT0Q91Q9IsGSPNdH6z2o5nO91OaoPGFL9zwGQUQ+qZKuPSDj6rxjCr48g042Pm3ypz3RlY89PadcPn/wW738hZ27TYVpvQ4sWL5xhBy+/3VIPYc3JT7HCJe90ZDrPT/O2j3taaY+pDlePjDDdD6EGOi8c8ICvnW1sT2wWRq9sNEFvk5eW77X8SS+dOaZPfV7QD6AcCs9xeL2PW7rNr5V/TE+XALtvRPEmj1lCjc+UhuOPoJVhT6J5ny9PitSvXBOcr0K+Hq+YmVGvv8/rr113BW+yGONvYXSlr25p6a9QsHJvUBCWb6lrNc9rUV9u+0LIz6eQJK99bFKPbfPMT5rhbk9EMaYPaO+p70OB2a7ilawvFqdFb6JbYO9vxcJPjazNb7YJzE+b28kOnZnF76AbuW8uaIUPr7zWb5AX/g7+xMbvjpguT3cxBE+92LZOzWdLL3fAUo+dwNYPTSuWj5FV1E+RfhnPXgNr71RH9O9m1vPvThLG75P+/Y9qRyyvWDogb0AAbk8ezmVvX3IcT2iVMu94SyXPheIyj2hLgW+8pJOvvnrg75Eayq+LPU1vrhl2b0VViO+cQKWvv3/P77/NYW798hyvY9l2r07ASi9PiJBvrSTV72Yeh++mEzYvO5fN71OPbe8txDuuy1iVT7ug4I+2ytEPqbtvj15vAU+j/0sPvZyhD7taYs+ePzMPUJUbT5hf24+v6bjvcYhDz01Hg463+8YPjF1Or1xXQa+FDUZPh/T9T1zC2c+GdZRvFMX7T30V/k9iTEmPRySdr2DlXY9Nwt7vn5Vfb5qEF6+iWmkvrbzBb5lski+pBFevkCWur7WoBW947FFvOyxNb3tPek9uN0KPh6X872iqRk+PosPPcCHxj0McZc93JfuveITk73RMZ09PM6MPCwy1T0QjBA+xFthu3F7qDu64Js8TuuzPpLr7T1m3HI+/ftruwn+KzxQiIm+ixm3Pb65OL30x0i+LIoxvrKHHL1xT/W9LNoVvg/Tm77vtXk+KwIZPpXO/z2Zagk9bQhQvuu/qrxx55E9bRe0PZJMEz3zXyK9MwCNvi+1ET1NaW89Jpf1vY38nb692BK+ybyYvtgOhb5d0nu+s25kvsrwHb3r7o++UZFLvu/B771TkrI8W8Bhva1BhL7mg1C+XMvUvZHkmzxjQSw8mZ8PPjk3K7yWxxY9w4cuPsNeID5gMXg+L2TnPcH5Pz68yU4+Dnx6Pvdhq7xQd04+WleUvZ1MQT53xB+9H/AgPvNoEb5VewG+y81MPgagwz2B34U+l2WcPgXALbtNZm8+iPI/vcSCrb1UmIy+3Y8SvmBek76gS8e+Kk+SvheLB75E9jy+9lORvquNPr7XuIa9qGSsPsXzOT5lLZS9otBFPlEX77voDXM+jaoYPuMpTz7f8P48OlQoviUlmT2LVL08Y8sDvuhx7L0Pfkc9SRIpPhcdmL0v/wI+w20RPfmndT4ZGmM+9iSbPP+s1j1/elo9N4wkvi3pOz2a8Mo9WhF8vhKRoz14sy6+VAetvf9lYL7HBqQ9irIhvaAc0b1iO1w95uUpvDk4or22wt881vWUPBwNC7576+k951puPUoqOD5WadG9M5savTEgJD0ff4M9t4g1OxsqUz1Mpm8+31NQPt1+Dz6yvJG9De7tPekYbb6teXC98ezQPb8zGr6qPVi+bUOgvuKUmr2xMqo7KkxEPBHeUDsl7we+RQsePoONvT12NXa9hRjoPcKBGz1KCwg+U4SavbbtRj7aqKA9d0mgvPUFAb1CUbU8bSOUPEXS9T2sAH491el0PvJlPD6oGwa+Zx+TvTD5ij3oFYe90gMnPhW5rLxeox4+IcMKPdqLBL62EeC9gx23PfCwHr5RJ3i9VmFNPdTnBz1Dx4G8SXvjPMalH74FreS9iV49vmXRkz2jiKy9KfFUO7aATr5HDVA9GPFgvvZvO72wF9o9wXjDvZWsu73TFkG9fqoZPh2lXD6mT8i8+P5UPncmiL3ekOA9/oqAPfjopT2g5PM9jlXlPblWhj43ZDI+An4Dvq4CFL5Bbue9Lg7ovf+f9b1Js5u+1ZJBvr+k0b0I6DS+c1ylvOMg+zyTxs896XIGvlX6Njvljq095mVgPV1KwT3m4T2+rWv9Pab1CD6ScTI+HNfTvSfH4by9JYg9N/JZvWnDMz58Oyc+dAMVPos8dD51aC0+f5uxPZo7lL4JUDG+4HfFvOMAgr3Tvli+J/NrvfmSnL6kgA++0ezZu5Zlkj1PgC+9QXQoPieTuL32ws09zEjbPTS0pDtyrcy9zPPWvVRnwT2P/8Y7chkRPtGdSj17TaA9qTE9vN7PKD5cxpW77o2MPhagTD7dlZM+IuZBPmJaAL5jNuS909EFvbuz0D1BU3y82sqFvXX4FL6txxq+tB4Zviw07L2jGYa8h71bPQrQsT2F1cu8A2aiPLqd9j2p6wM+pHUrvtSG8b0Doz6+uvzsvf/YBD6FVN89+1i+vTNA6T1JoOM99PWDu6Rabz67ESM+K/vuPcOQt73mZY+98aTePRbJFz4+n4S8pmI8Plm69j3H1oc9OGJhPqGrNL2Y6/094PEBPhPRaj4ftWC+gZEUvsDvJz6JePA9ncdPvBM77T1Z2VO+sLz0vVkHKr5W5I+9xLoNvo76Sj3OLnC+wBcFvrqzVb4IA9+9Zgk4vhOSgr7U54i+DIamvlwuCr65ugW+EGYtvn9PNL2hKlm+nEIMvvvpjb6iub68W8h5vRqAxL1XZDm+56TIPavf0D2o/VQ9+YKgPpaP3D0qgSI+72A1PvJkYT57RVA+wZL/PdlkhT7ThmY+5tkavldXq7zFDaY9L1LOPE4GmL3F0HG9z8QtPutIPD6L84U98V2MPplhCT5PHtW9PIaXveCg3T3tEM25rnoHPNxCgT1b2iy9VxaPvoXjML4ayKa989qYvkuaRb6L2++9wnXVvbirab6fIRG+damtvaZ37r0//4E9m8V0veE2ET4mNzG+bph9PgbfYL4UMAK+mAfuPRnl4T2nDwA+JU9LO222Ir0MO1++X4DOPZNWmz0fBzK92q6YvYIiMrxWhvK8PDgAvtIfEL4S7eO9ikpGPoFoS73PHSY+OV0fvlqV5TxwSoo9V0R/Pt/BqbydvIU85BEnvr+PhD0WBRy8hjwrPtq3tL04Lzy9jWjcPMu39r1X0I49+lwwPWb/ur0IPDA+FhUYvWQe1L1KXgo+7CGXO+ZPSb7WKN699mSUPa/cMD69oMi9LDrtvWu0Db3Av1A8U+9kPjEXhj4rJAY+eksDPU9owj4bE+I9WTe/PU3iDD5TL/e99xdJvjbsCL0d2C++F7iuvSY4JL4QTb89BU9MPqkps71f0N29jkOUvfNJfz1d9cc9Ah7KvYVlXD2Biko9iPxtvpVX6bvJAts8yUB8PhRHjT6nD/89ohNGPiZ5nL6XpD2+z5G2vSua/z20oTe+Lg3SPGYqfT2gCRW+G9ilvQjA1b2XkK091XMAviR7Az595jc+VqE1Po1szr3iFLM7V/JFvZ2anL2yWwM9a2luuvulqT1S08g9Hhl6vaXmDT0sd0q9n8WXPvpMNj4Ti2U+NNx2vaqcAL1EP2u9SFEBvkYz1TyXsRi9IP17vsBGCb7uxEs8SQKGvhjil77AYus9dQ0APS8qtT3/agS9hkYovg5eM77hpW+9jGQPvuC4ZL3lacU9i5SgvQHAdb6+ZXo8ASNWvkYhs7yhEoC9sng5Odrjdj0ahvG9bFGnuxthRb7Q9Hk9q6J9vXR8Uj7ncou9tA6EPXhQij3bgTM+ZDJhPkhJS71c6Xk+iiWjvExK6D1iZoc9Y6rDvVWvCL6XfBE+3rQ2vgjcLL51J8u8PWQ/PScmgD3sEUK93IYpPgxvRz3YAtY7sL1wPUTzzb1brFc9lNkFPp1wu7t69Bc+mHJmPsR1orx+KYE9DknWvS8o773NY2I6TwwJPdaxR70bE8Q81Ww7vpiGL71IeSO+ptztvfqgbz13RQi+h+I+PbOmxD2x2W49kiN9vOYNAD58pT49Ob3RvaW4QL6AQUy+CqpFPvZq472bWTQ+7/UvvkYkED7McSm+FEEhPpTUhr2hqsg9JK66POSNmD1toTC+okopvWXQaD7oBVI+vAVUvUs13r2G3hM+1j5BPZYzPD5wteE97+uBPnqBkT5HgvM9KI9YOoCmK73Beg4+AoYAPjHOvL1CEA6+6z68Pe3XS76psgg+TMyiPOIG9DzQ5Cw9BFwYPZkbr71OxfU9sYrcvRACHD6zCV++1T7jvbXhuT0TB6e9E5sbPlrMXz705nk+z0rxvMAFYL6ygwa9/3v4ve6Apbwt3x8+27Pfvc1zm70OpR0+1g0PvmNbuj1LdUA91CduPS9Nk7sU8KM9BxGfvPl36j1Yise93xaWPZQier09xym9lrYKvkzc0L2hoDU+JDgjPmh+Ab4k9kC+jaNpvjXxZb6g06S9ysS8veqxt71nJt26xgNsPlVfjT42PV293YxJPm1Naz4uddO8nzQIPlBEuT2scrk9AcshPubI0z0Vncq9CBWjPbRxSr5oDts99b2kvb6U0736uiA9qjBPPkbyyL2SM/I9tuEMvjJh/bzBuwa+xsYPvpNDgb0rOlC+JcS5PLIphj2EX7a8t9slPCqFTj6pdew9lfQsPvRi4j1bcwo9pu4kPtUu5L11ZPw9P2ThPYfMezvXLnQ+wD7GvLHOJD1/JDy+JrxjPcY7Bz4iLCs+FZk6PvVww71s8cK9MSv5vIPdJb5NYOY8mEgYvVRmk73gILO9sMpvvDaX0D3H9bc9JkQDvuUCn721bFi+wkJiPXIJ8Dmy4R88TyMDvfsjHz4ZpUk+qxGTva8CuLy/wKs9ncUOPdmHnT7r0Z69PBmDPbZ+Bb4gqCi9uz7sPWOp4b0sSuY9fY9ovTEhHz2765O96UOXPkef/r0ioSS+BffuPSxD0703tNq9iY2jPJiMab2dDUs+YEcfvVPYDLwZfxY+vnsyvBA3Or6BvOy7wOyLPSt4oD76ZpQ9c21qvGOdIz7Qfu09vt0SPvhmij3RhSw+aB5IPoGb+Lw/yhE+8M7DvQzAK75Ez089lX+BvdCcsboRH4K9SjOUPRAgHj75Ey6+GGDsPNzAJzwrzhO+wzqAvWeVFL7QEJc9blfzPaZSCj6LY4s9Nk+IvPhZgL0Ey+O9izr7vaeoxbycU1i9qlsDPobh6b3mqAm+VnoQvgRytruOuRG7G6gtvpU6Fr5wgwY9sEolvuaEvzx1sBa+hyLlPQLhL744E/G9PXIOPvZdnj0bPCO+06ANPgacE761zCA9T/AcPuCrAL5dDZk9wMTZPQ/VSz72KYw+aWY4Ph/agL7oGUe+lcsAvkEKAb6Xrby+QuUdvvi3hb7Jl7e+JwM7vpD3Nb5aqDc9zF2kvHp1Ab5DgzC8/8eMPYyz9T2aBBo+EbTwPBMG+z2nZo+9bu1CvkXPAD3Lhr89b7npPezEGD462S48yrAyPtQSTj7OcRY+AxXiPSwufT6wAio++sHNPdD5CL7mJoY9KR/pvUxOfT7klH08Q2O8u6IMr71iNUS+nZOjvDS1Nb24m8y96bHsvfxOdr1Q7C+9UGQ0vvmizz3LID6+ATravNAcGb1NY/y9FMW0vQ2rGD5c7Dq+7swHPsmyxj22OAo+bvGNPXN6wj2njys+t3vsOaK+ST5QK6g+m8ZxPtv8JD7oSiK+8zmPPenhWDwneza+sWrivC88Cz7SL429AzRJPUTzzLohqii8e/IvvKaUvTz0aT49+NwSPmD/C7v9vKo9/BcVvtzvOD36Duu9oO1jPgEOgj1MV5c9X7CkPcPTMb5C90g9GHdkPi8VNj4puyg+8aNRPZZIoTxxoyg+vW0RPuVvLj4kRYc9BcuavdH4P70pNK88jNLjvfp1TT4X/Sc+CuPgvStUR774L6G9C9NyPQeQw72Kk8A9Kp/dPfRxgjyWOhS+8ZJNPRlzHb5WkTW+4skSPhV5krtD4nA+UvkSPhzc6L1/T5m813UXvnIYZr3SQNW9tZ6mvXTKSb7VDhe+L7EQPWt9ID52QaE96HMRPtVSAb51E6k9kHwoPby3ub0+mDY9cADGPXuyez4NXi8+XAwTPtaoN72nGQs+DilJvnUrBD5cXvc9JFYovgRw+r1f9By9np4Bvfa1PT0S+x++qL3rPZY+3D3OmzU+294iPuJm4L3vGtK9R55LPkpnaT3ZHuU9cgtKPotfgT1Z+Tw9xjsxPjHNOTzrTD89kGUzPsIwVD7L0QI+6TQOPhe+hb537+A9YnqSvIVbHb7ZwRu+0dg5vi/5cLyAdCK9iwLTPd7+gj1yMDY9I17ZvDCAKb432sm9HvTYPZ0EHj4ewEI+Iwc8PpmThT3mGUk+lAvIPfW8Vr0WyyU+2xKHPsvzxz2jmuQ8y5rcvTkMjr6MF2S+GVi9PA3Pdb40ddK9mABsvj2Agr51xO+8MiTmvZSZGz29fa69yx+2vd6jIj4pGZq9RRYfPvBgXD2sbc09n7h3PbDjLT6gQbG9E+pYvTxaM770V4u9t19EPTyk4L3l3qy9bF91vI/3oz1xQyo+Y2jKvZMTYj3wVUM96t6evV88F74bpbQ9sFEmviyk6jxwJyQ87JLKvBcJvb2zqq4908cdPNE6Bz5e9D4+1e2OvUys97zEMQu9CKSRPcT+bD7be4c+g6NMvhnYjz0TaWI+YuibvXX2bb2AdhW+FE4pvOlzqr26Wy2+8XV+PZjLPL6lBMe9FGo+PHh3wr0tjWw9wq3Kvf3oOT11Xzo+vO4uPtBn07wJPS8+Xe1yPZRMnz2Skf09v7TzPZnvhLxRp6c9XwBQviqgsbxqIyS8nhR0vPDolLtT9YG99d/qvKf8QD00ghU+N9KmPLD6+D1EgC8+VC3YPflBET7W2rY9ZOxCPgcWjD00xHS8SwOCPY4qO758FLI8XRfEu1Jg4jw7BTk97ez4Pat7Ab4+W9E9S+DNvXxcID7hcie9m7pYvkZBO77mHTG+xWixPV0kBT40G4Q9Ta1avoANNL7+Md+9x5NHPllTlbsn8cU92JzhPYFsDT5AgWO8dWs3u3liEz4ihNi9wmulPRGEwTxAVHy8HOR2OobfWL4FfYg9Nf8ivnFZcj7syA8+wzoIPjPChL01tqk96zDBvI67dD4BGw++F+wUvRD9YD3Brms9mdgyPdEoF74vEk2+c8bvPY14SL6r24o9nfeUPWFuDz27BM48AVI6PqxsWr0IQ449YvLnvUfR471t612+XxCCPZvO2j0G63Y93b8pvh8uJ74YyPW9CeIOuU7bhD3bScU9oLCQvWkgED5CPRA9RFA2PQ3/vz7flno+2FyPPMtkBD6ssIC943PsvWcx+73eysY9ZsVHvowiYr7ERkW+0zf7utZbIj5Pmr09KcCfvQmZo70izgI+GxZQvaFnrbvwkim7T7gEvheeK74LYUw7NI8KPdUmlzwMR9g9qMcZPRC4J77jieU9pinNPS+LaD2qWuE9RgMMu7NTGD5QOiM+q3VLvkE5ez17xS6+3o70vTnhBT5mWpI7wemRPHyEL755Bom99RFuPuQEIT7yWsw9ZIDFvTGarDxtLsM9kSCAPaSD1L37uxm9FoxbvgjiPL5P0lU9dEfxPVo7gz48lmo+nqFwvWcIir4bo/A7/5XxvFkT3L3TnyS+uJBlvkIMhb7yiHU9MWyZvezVe70W5b897+CYvGQNKj5lg6E9JpaoO9ojx72b/0m9uCDoPU2D4r27xAy+z8vKvahxPr2Uei0+wMmIvTDsKD7qj7K8juKAPqZ8NrvoTJg+W2GKPWw+qz3P2Tq+SaYRvYIqE76Yqm2+wARJvuKS0L2yx/e988aLvWpio74u+4A9le1IPRKAgb3U0v07W1zdPdPKob20voC9inNavV5V4j1XxhG+RZvJPU8qXT66HXC8pvPtvQgAsD0snkm96ggWPk1FiT3LgP08UH2+OVyOE74UOVW+TrThvdpf/L0CyoY8pAIpvR+dNrz5zDC+I+1gvVJ7R75J1lq+hbvHvJDUtz1YCSG+nFEyvcjvdjw3bus99GZCvRMntzszqIA9PH+Yva5DEj7Tzn8+xjDDOxJQZT6sFEK+X0QdvpdSH725mz2+6Xy3vd8ooL3Eavu9qj0+PNBT0LuNPGS+PZ02vpzdRL0m5Gm+CeV+vkQlIr4GyE2+uTFbPZ2GQL7w1qU9fqs0PqQkFj2HZio+SA70vW7FujxMlMW9rJIgPpO2jT3BsQE+3isHPmKbLD0HfYg+7ad3vuITZb52kec96kLbvZzdv7y4uqk9avWSvcrF2D1kqZs9HNhevmA4Ur4efFi+i0CAvQdYmL3Hsjq9jyGDPAr7Rrx4Euu9Nw84PkuB8z2fQuk9wMUxPp/eKru/hr49JbTMvE7mv72O/pm9BZGlPciCJr7oEwk+aYWCPRi1Xr0E4BG+9+DgPTM4vL2yx5K9JAj2vKY/wr3N8bG9wWK3PQtaFb6k0Ok9NDOQPT1xPL6UIt49ILyIPEXbej64Kyc9DQk3PtPjT71+s/E9nP/+PY5Nhz3SIkA+8DOLPUI1bLx8ExO+l/RUPfg2Jr7lilK9mRcwvim/xj2I2SA+3kwWPtrZuztECCG+F0mavG19cL4+Ji8+aHSPPd7KyTzPEsi9n+sJPd4t4b29lfq9NyggPY7cwb19Y2a8xD0bvje3MT5SJVM+m39YPjanMb0wV7E7cDeIPnFa2D0eLWE+4/nZPQ2HSj5+X8c9ykUSPhIqhz1CeS++YE/Mve//Iz1ju0a9g1JVPdl05z030zk9trX4vbZcer0Iegy+a1+4PSXnoj1EwS0+df6uvFgPHj4xAQo9nHWSPgetlDlAGyo+6y+YPdRenr6n+zi+bNSgvlH8uL4Tw9C+o+akvsKQpb4G3S6+eziDvv6nT75dKQg+/mMIPoj50z2Ntfo9iNjDPGxDQj5f0DI+mx5WvWzr4r37YlY+pd3nvHk98D1KODW+XPcOvLDWlTyazOk9EqDJPTye/j1hwJu9U9ETvPTILr6jfgm+lK/UPYW3KL7Ym889LIiQvbuF7btGjkI+Tsr0PWuKuj2mnNo9QEKRvZ1nXL7Cxza+X9vjvXAbQb082rg9nr3YPesfND52MuG80OcEvv6dBj6E9jK+VxSiPRBffzxrS4Q9SskdPboXQz7Nfdy9t1EUPHdeY72kOSS+8Q6+vSmgqL3/H44+An93PmEvRT5+yhA+oLAUPYBJMzwGR1q97DItvgrzZT1Qtyu+K4j2vBeaA75rI5A91KhFvubfmDsEsEo9Oq3rPcNPBb75k1K+/VbjvUgQVb4hy/U9dDjavQ/yvz04cui9eCGhPG4n+b00fVs+EZ40Pvdnej26k8I9MfNfPYybBj6YvIU9lZpVPYn7Vr7Kh0i9zRJevq/Dkr6txLG9ogmevtJrV74YL6U8BIALvmuE3L0qtZm9fSY7PtHBvj02gzi9XhLmvTiuDr3lmTS+SLchvWdRqLv/rLa99Yr7PHzxiD2/3dC7uVqJPYlA2D3eP9i8VVrePLRvGTw9xM09kbKUPBebNT7WSbU9LpQtvti8970yi6e8KgAdvo16Tz4svVw+3UtVPbx6UD0DhKA9HlGpverZXz7Adg++jdDVPOKcJ77T4jw8P2/FPKdbND4WagW+S4MVPpNGIb570Ay+eEdWPgsAoz0YCxc9xDoOPGpuir6HXoK+5ExdvXryWL41gIY93cJ/vaodzT1MMxA92yc1vs89fL60uSg9wI6BPS37ED0nTO69ieOSvKPpc74Byt88gBf0OgNTx72kS9m9iYlTvr6lJD2d9Xq9y95xPY/pmr2ZfL677cLRPRCgTT6hSUY+a0/IvdX7Qr3cR+g94yhtvkp+Nb5yUgq+sMBovtYYWjwvMEs9/yNYPes+OD2tECy+HdMovtyAHL6jYoS+1/uAvgqcxL241uG9nF+QvoKXUr6z+Ly96iKdPEa5Fz3kI1c+D86DvLdPbD5MXjE+2k2BvYYIf70h0nk+OQqLPg5lCT4bnE4+VWIcvs81pj1a8AE8o0YQvABJML0lPcA5eAVePfI/gr18nFU8b9cdvgtBKL2A1s+9FfIbvho0GD6qrm690WZvO3cNqz5BPKM9EZwbOcg8Zj1xISC9vIpdPqfTIb7oHM481RlQO4HGML6L+0q+pzd3val4Hr38m/q9HIaLPfL88T183Cm+7UKnvZV8Qb4KHAA+Qhzhu3wZGL6Wg0Q9Rs0WvraS/70Eir490cKNPbYJsz0rLpe9OOnPvcqzmD3zxwq+htz0PR5kAb7tdCg+x93xuw5BZT42Pay9VRf8vdy2v70oopI+Ik+UPoPW8rymsNi8h9CJvGr90T3Nhca90qWcvQ0U0jsHJXq9a3dDvdy17DyTKZw9eKZOPf/cErwPOHi+xXVXvliYsb1xzBC+tDCEvUiIZL0+tUG+MUR5vZTNL75AkGG+KWmFvqIA0bxsmUg9OzfxvWakJb4dUhi+QamkvTJfCD4ugPG9RZcmvc5mJr0qO7c9eWgMvjWxN72Kt1w+YtNoPlWEGL0ZOmE+ja6RvowtvL2hbSu+bAVavJSStr3x7F2+fN71vRef7rypq2u+2kXjvY/3kr42LWK9WE4ovqHFlr0HCWW+IPQtvuxLIL7xi/O93E5UPXWndL5Iy2u95YCAPX2eZz5IhQ+9G9VcPlMkWD4gJVI+wp0APZNgkz23i7c8aiGaPDyQfD6Gk6Q+t78Mvhvzu70Vmt69dcriuwTixz0TjCI9n6c+PR2MozrDb6M9dMMaPjT/NT7HBa88GKzDPUvngL3bVM+95pyyvfN8nz0ZC5S8S2JnvkZ5ILzfQM48jX49vmHZiL1yMnu9/1SGPYIqejzVYFc95+n6PC1UNb5o+CO+1k08vhI2A74sAAs+x2QAPuri0z3gEv099oxAPrFxWLzZ1hm+pza8PVntTr1Jglu9mZxbPucFOD42bzI+mkMVvauBo70m9as9mcS7vPMgLz6Hf4o9NH6mvawfN76MFiK96wIgvqBCXb44p568S5CtvapY671L9ZC9lR07vrIfJ740Mlm+2iBDPe6dBD1rWh2+QJ+TvcnIjD1/qZk76Z42voM75T1tEPG8QCIsPCPuCT6I0aK7iyoGvgjfJj7RsuA9aB/SPUE+CD5XyMQ90YIOvCBvcD3vr7y9PKkBPv2RID4eeOW9sIEhvWyaXD5AVB0+pYQyvje2qz20A7C9zU7SvReLkzxnt02+ZiaDvgeL9L2SsDG+oXP9PJD28j2sh7S9NXuevVMTwD37VR8+XaMLvfbYwTsU22M+do6BPv60Zj4Jqzg+VdxPvUk9Zr0h/Li9OBHbPaHWpT11Qcq9ZsmNvjrWJb7qJa69vcMhvgybi7xuJom94+RBO3Cewz2y2OU9cA4nvRflvj17Kbm9c6dAPf2JE75U6+O8g5/suhbwTb7p3gY+AgcAvTzwrbxHXMk8kcAnvZMk7b330Qe+FFGbvXFYqD1uFIY9gfohPtrNmT1BvVg+FqcDvhEmqbwSNhG+fAsOPnqL0Tl4qP49aT8yPvIaKz0Rrk4+lw8IOe9y2T17is+8G1m7PR8Iw716sxw+n3ivPf6lKr7mXwu+V5TbPRHvUD3wod69atKpPe2mHz5IP2m9dhEIvtMcLD4AFQe+cAYCPUD3bj5XJsm7NyHQPQy9OT6IKk49lG3JPV5jjL6uvG09tRcgvjOfoj39hPe9PtiBvpMKe75VuSU9w/MKvoWkAb6x/Ey+/8J9vUvEMT5asxw+8dqYPY6SzL1Voh48uRF6u4/pAL53LoM+eNFMPvrq/T28sFg+4QDpva5FBT696Di+9RCgvbBMPr5BJ3y6DA0ZPjHyJT6RLqM97fChvRIBhj2sUaq9DfphPmUrBzyb3he+aehpPvpOhj5Ljlw+9e4vPvZjlL1wleU9TxKHu2NhB74O37q9slLXPdraBr4qbRK+EpwiPs8Udj2rwfK9pnaoPbx7Ob35PQw9jv6EPQKaKD5AO0I+l4YPPdKW+r1jhji8ekc/vXx9Ezy2vfg9R94qvfWp0z0VdXa9wxrJvYKHOL7po5c8lRDYPaCqDz5fjY49E/vzvcI+f70dVCW+DhUWPurOhzxR5SK+vkz5PENP5726k+U8WRjCPJhS4r3qttO96+f0vasOUb43ts295fWHvSponbwgaZe90wfXvIh+8byiQYU9dPB6PfB4Fj6JaFs+6ZNPPiqnRj5ALhw9fFAbPStetT3YsCo+qZORPreTMT60NVo9n+dbvTCmCb0grqG9AsZzPaeYHz62H+c82qGFvUZ2tDyJQNo9RCrcPXYwAr3Jpmg+rMMHPA7Dl7vj9pA7M5rvvSJpKD7G8rK9y0w5vINwGL4Bnmg96l/EvZd4ED7KBFI+l0NEPTTNKL6VTQ8+edXwPRBogL3JTRQ+n5/cPWMf6b3//ua5ZySOvjFpkj3t8d29v8O3PQB4OL4A5iW93ezAvUGTxT0A7U89hZS9vMh8Qz0SfCI+9gajPfwkeD3wDKA9fcSavI5aFD4fEvO97/hZvvA+Fb7GmIc9hEq4PYZubz5ROHy9ge08PmxAbb0obCS+DWg2Pu8rUT2Hoyo+S3G7vUX4LD4VSyw5pYxnvp86zjvQjR+9jLSvvEelHL52kwy+7zOBvX22Mb5GKNg95NqXve4Y271dQTW+QSj6vRERFb7Rc8m8HbaoPCxj5b2buV4+wXA3vOdTuD1roiY+M7uWvayLgL4QOOs9G+EqvLR7Lb6v2wK9j8uUvqPilLqWksG9izyTvmMjAb6es409lvPjveCZ1rvPpAe9ujEGPo7/B72fI5Q7MEtOPso5h72u8fK8zzpSPp8oQL2UVk29oj56vnrCDr13oQS9M2DKO5mrqb35fNG9U5qHvm84wL2pp8q9Rwd8vQOBKL33cjQ9iOLavSzCJb76QP084rDFPaH0jL6m+hi+MpYSvjcSgj6+gjU+Ks1GPFCQVD61oSY+xEtxPtYJNz4LqvO8qpklPgW0gT4DW6I+yqdrvhVwM77ESYW+Y+H/vdjDA74YTQ++QDgGPo8gvL1HpCO+NJP2OyVlKL2+M/09nUMtPrC1OD6i6iA9MkzkvS4LBT2UR0u9JkiQvPyyAT7tRYC9cBQVvR2lET5qwxQ+r3H0vWs97j095/O8Ih5JPJfr/bx4Fx0+WTcGvt+5K75fhBW+5hJNPq7JBL5omOs9xBHMvUl8JrygCVc+PlX3POhT6T0H+Sc+aXfqvL4zNT5blly9+10MvpHiV74vBvC7K4aBPBTMAD5RXW09wE7WPSulSj4QzT672Ew+viEF7rzjuyk+tRQnPbVQBz5q5NQ9gNLHvD82+r0ehh2+fuhEvvNfH76um9y9/M1yvqGjqL2B6Ae+YW6hPa+FHj0Flkw9ksySPQ8NpT3h6CI+slV5PuiecD2r8z4+fgIjPt5a7r39Lf28zEwPvmeViz0c/PO8fVmDvo/y2b0/cUS+8Wd5PIAylL7ggTe+Bo4bPjF5oL0gvxe+et3QPRF5oL24pQ89wLEmvvNzfjtaMUe+JYGuPaJoOD3eV6a8BRIAPhkxCL6O9c+9ZDe5PUx70j0XEYw9k2BOPjunPj77VSA+lxhSPsZh1D0gP5O9dwZsvATiW74sUqQ9lpJ7vrJfY768vD++GpF9vVp3eL173qq8xsMkvTAyHL7oWK+9AEbNPZZ4Jz6m+rG9Z2kUPP3zFj1FCSI+GdblPZ8Scj3xbCe+pHu2vQkaPr7JcpW9rvkyvmtYrj2sNio+pb/+Pd9+Bb4Bu2S+nVrcPQoIlD031FU+cL+QPfKJVD49ETI+9SVkPhy4OL1fIGA+vlahPmyEoD58CJQ9YiroPfpPpLu0BLw9dbj2vCHHp7wR9pE9m677vMmXQD2QbdE9b1SlPa3LcT3De+a70j0Ovl8nDj7ESdc9b9+0u9iO7D2oVLw9f1exvHn0W7616N69FtgXvoKy/T09rKo9D/wPPQnRab0ylNO9KuqnPHfrfT2DthU+/M9NPtlCkD7z4I8+ZIGbvaIWzr21NwU+vLMcvct4oT3onac9sdwkvuNSKLxWRIe9H+AuvpTvgb1jVbI8prURvig1Mr1TOxU+VgnwvZu0vT3NFQO+jxGWvZvBtzxYf4g8Dlj4uq3XUD5RbjE9/c+ePMAiWD1qw9Y9bB3ZPFzZE75ndPE9hNGAOgYZKL5spU68DrOvvQ1B0jy+CLW8jFssvsSh4L34vFA+X3scPjWaLL7vtk67BdmgPaRyZb7/S589vp6iPSTxFb5aj1m+Q9zwvOP6671yhg0+Vv2IPO6Uf75IcBm8DAm+vZX8273rrhG+75xHPRKuST4YjJO93tx4vccX97x8OV8+1rR0PioLnD60hxg98y+CPnn9Aj6pzU0+KasNPpj0YjwBg+09C3eWvePxCL68wEu+5tvSvLTTFL0eUG29vjP7PUxS271VPPY9ym7nPbhKK71SJzo+k1WuvBn8kz3S+xU+88pbPvT+KT5stwC+rqFgvvrpg74izZG++Dp7PAABbb6Wav87k8cJvqguK77VzCS+mkgavbm/FT1hhU091rUJvp04TjxEnga+EQwWPQaBCz79iTE8K6Bavspz4T3Mkoi6W835vQRNHD7AYhk+d+RjPjLlvj25yqc8kfgFvuTSQj4QWg291nFtPlH3YLwnSLu9JExaPENyZb3lpGw9phXMvWC/QLyvUBS+S7clvvfcMb7Mz7S9p7KYPbkGmz17NwK9GTyQvVkRGr5o/mS9EKIcvuColr33W/a9BXe8PRVbAr4Hc1K9SsyqPSSuFr6jT02+yVxlvGv58T2syym+LnSDvdraTr5zJuA9PTPjPcnDHr2BRMQ6zUYUviBC3T2/TBO+kxKhPQMPDj5T2lU+vwx+vc2urD70o948PRJkPlB/cT2nXxI+RC4xPsR0Nj7DJ1q9AsMVvZ4Uub1fK9q9TCeqPTjGij0QfQk+LoEHPukNoDwHlIC9ZECCPd5E8z0uqtM9X7bPvf5DEr59tOu86nhLvtjTHTuJ40C9Wv0XvgCKBz5D7rE8Ry55PjzQn71JaWq9ykcIvTqMkz5jjzG+6/awvTEvuD0y5oW9g7SEvR6PmL0Lazi+Uf6VvQZLCT78aS290qAvPsWp0zwvL1s9JPE4vmR6Bb6Wy4O9ODqDPYPLFb7KarU70DJrPouZhz5ia8O9ZcbevJxqTr7h/Ja9Z1E5vi1ZuL50m6C+gzeDvtFsmr5nCMK+7Klxvo9Ofr5FH8A9ZK4OPtXj+z0BQgc+EexCPegWWDwcqdg9miBuPvlvfz0CAkc+7BxwPA51Kj5YO/A93SfWvRtRWb2tvTs+PcPavBjl9T3SOs899OIOvg1HNj1GQoQ+JDYZPcCfmL1ifR49Rr+GveOtG77c1BY+C1uxvZHYbr24VmY9oqy2O+2ZmD431/E95cyNPVsCH77Nmva8cG6DvBNDFL7f7nc9CG1rvnHMoDyDlm686u/NOlBLBwjkihG5gDEAAIAxAABQSwMEAAAICAAAAAAAAAAAAAAAAAAAAAAAABEAQQBlcV9tb2RlbHMvZGF0YS8xM0ZCPQBaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaXqT3PUsXf71qP4I8Sq5kvtTw8j2s04C7mG9KvsniLb5LTR6+PJ3fvIWGlb1wYxS+gg66PRLFA75ZMoa+yfjIPRoJlj0pfm29OYK8PT/5nb3C7l49AccVvtY2GD6ttRW8A4MWvggqcj4kM6o8Ha4oPqihYD3Tdig+5uQbvivTYT6QHMo9TUVdPlldYj6XoYG9qAEbveFGIL7IUq89ITIAvlJFz71JDVu93CIQPv62gb0Mixs+POyGvjsfkD4N6AS+Nmp2vXuTVT67/nE9eEogPuwmHr7ddz++ki8KvvgilD4dbl89kvFGPsNmnT0i2Eo+BEkTvvsoMr7EZZ+9KT6Tvgr2HL7npw09v/bFPOXHTL5xpRm+Jo4SvvByAL2RlXO8VIcxvsU+Aj6GhZK9234OvQZGR77QUqA9Nh6MPZqVPj47eF6+NOQXvlHIN74HCMw9DXc3vj+0X77sXHI+g+gSPmG5Uj7l1WE+5pEYPYDOobype/Y9PIcZPvohsLwE1h2+UEsHCLpMo7GAAQAAgAEAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEQBBAGVxX21vZGVscy9kYXRhLzE0RkI9AFpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlo1Af69kMVwuxzjx70vjc09izTzvPkOaL3nRrA9ct6IvWiC3rw+A4s9hIgmvTQC6rxrngS+7k5PPTSWUb0xlO88MhI/PRI5f73vZAg9zcRMvcF2l73Oa++8sGfqvehjBz7YQNA9+1T1vY8THT3djCq8eNjXvD3F2LuSLb497/dsvT98z73LVEC9SGzGvaWI/z39fJM8Py9ZvQUkp73/5LO9+eeKvfkkcr0BxvS9aVsIvm2kv7udnWI9CbMCvqONUb2kIem9TfuLvOiGXb34S0q9R065vEFmQLyYnDw8SJKsvRICwL0fYyS+Pk/Iu5RGVD2wvD29Dx7JO+v3yLq6ZoA9V5dZvVlblLx6VMw8b4W8vAhAkj2oqY29uu/SvJdLNr0B4DA9NR6qvKcV4zxv/T89dzz4PZj2071QOyC+pdUavm/ZEz68RuY9IZCuPZBvpr304rG7Z2wIPvutUL3YdZU85YW7vVp3mr1suAI9OvS7vfj8j7y9Eqg8OaSmPdelOr2XbZc8ArAtvkcXZ74/2ta99KXRvdI8Cb5YWG6+ZtE2vVzxzL3lqB2+89xQPYY8Gb64OSG+O10XO8kovL3TCeC9v9IUvm4J5L2QdXi9Aw8avhhhhbwNM4W+dSb9vHDGab55HNW9CAAUPgZiJD3vFDk9wVQNvtALCz7QBDC+Lab9PWMPxD3eXzI+4qgrPgsyTz5W/KQ95v0BvsmY370+ZBy+JwAoviCcqL3ESos+veCGPT2t4Ly6Nvq9LkMQPh5QGr5omrC9y5W4PZTnDD7fHzQ9wzqOvgoqmrzi4LO9wv5IPvZqhr0NJGs+iH7zvWhmiz1WVwa+yK6DvvbeoL3/h5m9ME6TvW23jD0YBHk9rW2OvauKRL5XTWe+7jYDvmp/db2ag6K+mSMDPUTj7L0bUQQ+G/MVvaFb5D1n3+M9QciEPJgkRjyXgAe9W6gePH+BqL0fHpi+urwrviVEdT6qkRg+Pvv3PWv1XD5heo+9x13bvX8sBT1fW0Y+7oIfvif/Er17gey8TtgIvmN+k738ThW+meeevbVmyr0FjHO+n1oBvvEp1Tvlk8694XObPcgPSr4fzfK8NioFvm6KQb4IgR6+FUoqvSRyn7086x29lsRZPBK4Ar573h6+YmafvPiISL2TGC27QyXZPaqg5T04eR89GA9PvnjgKD6d5FG+x0pKPlGAjT02iEw++cQhPsfCOj5cFa+946GIvm0gC75MRE6+C4dzvlwEp70XzIA+6yfhvWLcB775Vq69i9uMPrbEj73Almy9uGC7vbsr8jw0Djo+xNCHvpEkfDwunBS+aiFzPj+ALD3YD3Y+elnlvXmBc73FLxQ7zRokvh8IOL4KuJ69ZR7Xva0CLj234Ag9gBxou3qRG76qw0G+3L/wvSh9yL3wZ7i+Gd7sPaUt3LxN7H89bRYsvojHNz6sKM89in8MPeGPSL7OnD2+zLznPDPU0L237pO+wfcZvlY1bT7e0XE+nAoaPsRlFz2IhCK+mMhmvYT7zj2OHpA9UhfIvTWRRb7u34q8+eqavQIgVj0iV4o9S8M2PZ9tLj1LSzu9IuvFvIW4F7x8AQU+qE6mPT7cBz6KEVI9mP1oPdYs1j0/LcU9XXeyvPPV0Dzu60y9yieLvfL+bL1ndaM9lpyAO6kQpj01Mbk9ELVEveERAL7loaO9vRGAPUE4r7x250a98EzKvaiT47z1PAG9WaPrvXcXhr33/p29jJvwPf9jfj2wNyQ99cO+PeUCmL05B/O9UydpvdAIID1qkqc9RQh5u35CLz3lUN68BOOUPYj/wLwB9A6+3kpAvTYnJLzElbM88zs5vak/yT1EeeG9ipoiPS8QSr2dHQe99vXBu0af9jwf5Q+9ZDVXPQw/ozw83IS8aSuEvUD52bv1IsC8EOUCPhOGIz1pIXa8C+AIvVf6CL13H3+9UxQSPInp5rw/Eik9VVDIvVu7yDtna1w9iUYXvlZY4Tv4LZI8qru3PUW0JL1+8jG+TtO4vFd9uD1P8+m8MEugvNxpo70UuEs9dQevvcob6b1BrZw9EC5EveWJuz24t/W9RYeAvcEVCT6PNbm9NG4Qvq4R57xr4k880QruOz6Wa7y0JBk+ONORPZZJjb0cOfU9Jv9XOfhh5r0K1WU8N0OuvU+CAD6U9Qy9IIEcvKEMBr53P8465m+GO++qPb1PHuE9fTaBvX2tsTvEF1q9Dn7NPQb9Qj6b9rk93aosPvw/aL32FIu9JrF0O/4lnbylVvW8CXrsvahEKT03fj4+ohkevIjr1D1fGNy9CXwNPmnTvr3PvB27ThqcvSgjQL2BS7A99BKcvHTb2LzYsAG+4NYPPq4LN70ZBqg9qgxLvcfB1D2OwtE9xZl0PTZmIjvOcQi+MwrWvYuT8D3Jsbi9+GzyPI9nKb7N3ua9oXVHvUdGrr24EJI8eQg0PPISuj0uI6U9kyNVvGA8nj2M3q870a98PKJdAb5BTLG9UnB4PCREqD1JJCE91EqdOmoNyT10Wc28k5M1PbTUUrxAjpA9XNihvNYbA76Z9PK9VjxcPY4fsL2piDK9DAkKvSf7VT3h35C9lvQUvXcYM77+BsG9FjpsOgIdez3KI/a9/k1lvpUy9717D6y8TBkevncskDv9kxW9ZAXYPeL0KL1jKxk+DHjgvQHpQruA9Lg8dwuhvaQexr1IMQK9Zw0yPdP+or3iObI+UEk0vSDz+7yYFIA8rCwDPs4TXT6//om9an8gPftNzjzrt1++SoK0PGL9tjw6fJO90HYqPmkSkj28S9M9WUihvcQqtz36mmA99lJqvixyWDvmNgo938v7vBxTuLr+zAE+WV3APGACc72nqy287zuevciBob3kdRm9I7VMvUAFFb4yM+o9syYlvaGptzxsJ9E90sKFvORTTb4kYwa+pRFPOXD4sb1B7E69ZpiouorSC72Pc+87t2mRPKr9iT0A2/Y9mLP6PVZTa71aL7S9e3mkvBm/ez0stLu9j6sYPZx7Gb1sm/Q89ZxjPkKhJb6Av6o9NPdRPS1xEb4nHRc+1ryqPQAaV7zOgyy7dD8OvnO0Gz4UMBU9jLMnvSTvTz0l4Nk7drddPAVveL2sV5e8VmLgPOFYuT0F8k082pdVPR4Ddb2f5bu9iapCO8L7zLz0/129ObXvO5ni/b1Mbd09h28zvc8FB709Yaq9QXeIPUJ4xL359yS+APbVPeDawD1GATo9q0KvvTQ8gbzmMY480rwUPioMOT1lED+9LEDBO8sf170vHt+9ZLMCvih+zr3jjda9L2GBOwJAfzsvZhs+Rk+3vGoRtbw6aDi9l3BavCoEab1tI5G83M7cPZjDnT1HC7A9k7j2PAa45r2wEI48YFv3PRRNJ7xDYTY9gZeDva+ciD3MQhY+CQYdvQpZRL2NUMe9XsegvYdDMb6sjMW8fD7FOyHE1b2KkJE9ceFUPeEL1Ly6Tty9CwtKvIKAWL0uZX89ljnbvWX5lLyKYqs9rCDbPUs0Lz0it3g9Uw1ivdOO6bsK2Oe9I/qwPN5OGD1J6QY8rXILvTMbJ73EFdy72KvEPZUllL0fdQa9DdCXveMjATwTD7m91PvlvfbB/b2DcWs9IraGvRrbsrzWdmO9Tq+TvbPKsjyTxns9e1y0vYIj07zYJ+29J+GzvQzPIbsbpAS+oXgCvMnKcb24lTy96d4iPf1aBbwknwO9MFIzvQ7OxT1ZOdC9xAFWPCpnQz3klBe+RfX0PMgojjzTxMo94/JYvKG0bT1Q2lu8BFM3vnWZk7wAct+9YceMvN0dRL01vdK9f9OSPZ6fqD1grQe9c3DfvFdJTrwTGy49BtyFvaAffDw6L4s9WEquvSK/IL3DizW95AaVve8ezj3v+pQ8vYB7vSbl5jq4Jce97iCjPEbse7192mA9mSMOPVl4TD1yozU72V6rPUYMDbwwWCc9IXeXvM5ggT3hc7M98GLovaSzjj3SARc9EvCQPQHCHb7QpdM9idPKva8Icb3uPOS9eUQ8PbJg/rwEsvw8O0egO7vWyzzZ9+s7j7C8vVD0z70dL069+yHfvZLkHzwO8AG+WBeBPfibZz0P9rq84XXLPEmoJjyouYU9nJy7vdglBz2Msly9B3HxPZQ8vrwzFDG+wl4uvg4WJL6e7vG9/HQjPZ75DL6UoQw+FT38vWKiM77d9Rc8DI2/PUNYCr6qwus8rQo2PToNCj7kiy2+LcRQPcYrB77zlQc8otsOPnU+K73nZkE+c5j8vV78Cz68Ngy+ri9FPl/fdz6kgh29WK9JPsLmvz0DCUi+wFo+vh//j70QxxG+JBRsvQ0DLj39maw9yYcQPRJK/D1kPq28jcWjPNXOQT0lwqK9bPgNvgRK6z0AO2g+LydtPJK5vb25E8O9QWd2PvTyGT68JO08JNbTPLBN1z2XQ746mUEbvv6kl7wyqIO806/pvGPZqz1ax7a7z4iLvXHSkr0/uSC+aYPovYAZM7g0lFW+QWSVPCFOdz7ImN29HM+HPKIQKT7RISw+1KuuOyuMqbxGoxW+Mh+tvS8gnbzQfra9ei+ivP+GMD5zBym9sRzYPWmtDL5ZWmc8DfyQPdW30732ELa8BBG4vMgcO77vRaU8j91fPXsCDj4eOMA7zAi3PaiZBr4mo5a9XRptvVt20zwBV+m9r+pzu2BLlD1xisI9X3TIvSS6mTuVkHC9qXd5O7jFjb18Fos9FP/TvetE/D1j8QE9kYI/PRuKLb1ML7u9fXKTva0D5DzBIhA+B0daPXqRED1ZwIc9qP3KPNUMWT4Vfpo8Zpfhu5ecJz2g2jW+j8ayvTXMZb1viEQ9DYT4PTQLyD0Dt9g95apevX8Tp7xUH9Q9aHdqvRbmaj1E9WW9BfYivVke2z1mBjg+jr9UPFUC8z3yPug9hCj8vKP6Rjqcvri9Ux1lu2ivxb24nkg+d3oMPIeAgb2EAuk9hWUfvfwvm72SHGO953BSPQ/Hxj1MElS6sbwFveXi9D0vcEC8BvT8vIZ+Fj7pkUw99MHFPefhjr2+l4w9QVlBPjYzkT2qmfQ9alj/Pc3+yroxXqI6NAChPSmXjb3qXpc92WJBPXvVL741Lqm7jDHtPfD7dTwQfDW9II24PWaTAz7DC8y9xYGLvaPzFz1edrg9l77PvYWkWj2/iCe9n4rRvMOBqz3eeQ69Mag5vb2DyD3T8D29zuERvFJHUL2q8IO9+OhpPFKa+bxofm49FjtdvXH7zb3MkUW9swTAPX06gr2G9Ce9BrQPvUZVb73RcSG+kPWavZLypTzyQau8Dox9vY5UGr0XXQW+pbAWvs/I6L1wc7G9/+zMPbB52zzXegE8iclXvJpUp7o0H6A9Ch3zvaliCr5A+Bs9itm/PHZaJT1DiLQ9UjWgPc+6ITybzOO9+HKbvHZumz1jo3U9mT0FPG9Uqb3B/GC9+hwqvTj3ob3nalm9wsnYvOuL9D1F2g+9cCPCvVD6Y72XFdY9TKH+O8stnb1nVpi9kfqtPHtIX71ID489OIYlvOkzAL4bciC8ZeEMO1eA8zxdkSw8fBvTvIFRer2eS9u9yjF+vZXgrT19UF2993SGPSfu87sdEK68SK3ZPM3OtTy6ZdI8/FK1PTzB9j2Oqkg8dRCgvUus4j1whPA9J+uEvc1t/D1AGzq+LGDPPWml2b2jFAa+T/SrPeNzJT1jZt+9+iJ/vaclKL7CSKq9ggWNPd4J/Tz/4fm9xFFVPBmx9b0m5ds9GPUuvRPp3zz3+EO9kFT/POl49L3eTBS+PmvHPdBSHTybs4e8KMycPYCw3zwIFkg9PyUbPrLfJT7ezAE+c4eUPMy5ub1Y7Ra9197Tvf7w8jwLmp09sOAJvhcg9b1CWhQ+42BDvYNjVTtisA2+94H0Pcph8r02dD08G9cuPSfxtTu0iEM8c7Qbvh7Gjb31eO06hrlDPp9OVj2jesc9MGaivHtxKL0zlso9e792PShwdbv81vO9xhnWO/UuAj0Aad49H+KHvdEcG77OuH29LK+LutR8yT0OLRq+WmU0vf0J27wTWFQ9z8dovWvvhr0I2lA9CahOO/vtH728rOC9nwn3vJmT7T2Rmqa9Zvkvvk0F/D1unPo93B+NPTL52z1WinU92PEnvc8nYL3Rqoy93ZJbPIMiLrxWlJ49lUbVvLduyLw6tg2+uIvIvPcA3z3APDu+RjzWvGb/BL5dieM9toMbOw50Bb1Wpym9rbqwPH7VL77dWhS9tCAzvOnPEL5zk4m98ZwlPtRGor1uaj+9gzqdPUAV6r1lp709tTQsvQsLHL1QTXC96DibvGKNCD30fTc95NFvPW3uwz1f2YO9bHFaPQpqrb3Koe68TeYPvtJ7hL0CVtk9GLQKvm7R7z1JZFy9xcQgvVmdxj1jtiC+pd5DPqb4Zb3g7GM9XboFvZ7Nh70eN3q9gzeSvdXbQDzTzCg86ZthPlN27T16EnU9s1wcvWwU3D21aSq9V60Kvrev3jxQqBi8JO2SvfBDDz6aEUs9E19XvUKJKr4CdAe+8fLAPQV4PrzEMPI8lXKqvX/SYz3q+gK+5SAXvu3o57wPF9I81vuJPfycTr3yuBS+Z8jqu5qE0D0bTGS9+vQOvumQ+zzBk1G9S/AbPjqepz2M6Ou9jQtOvd+t1jxCMvm7liZ/vNPOCr6TwIA9t56OPBsXOT6bCaU9Sda2vaVFMT6U8Z29CWHavMEowj0DIww+WXfnupfIfb349Ss8rE6tPfeGVzzQsa08Aje6u0oslby1Fho9Y3zQvR1wzT05+No9Us+qvVBNLz1D7329L06kPWPwIjyqmqe8vjZyPZgz7zxyy008Fl1dPf8kPbxsKFY9CNwKPSbfn73LwNk86iw8vUI4XD3O+V28d8eRPZ6jojzZLcE9EaXPPZmkCj50LEy9zEJhPe0/nbwURoc8ujORPZCRKb2JyBy8AHhCPn+LOT0JVLm83ZiGPdb2Fz0NFjC8MQbyPb3y6r1Jy1i7q5/uPc6TZr1RasW98gIUvPe75b0ToSA+DbWGPbkQhj1O04092xC4PAAKt7x+H8a8grqxvKRIur0+sZo9uxbevW1aRL0ijQW+tfu6vES4sT2DWQq9x9GfPHFqyz0Y6aE9AYFlPe91Kj0WNP+82PdFPUmzu727Nqo9/BaXO0W+s73EsaO7cLEXvbSK1T0CSAS96XVVPR+9i71Krjm9vBVJvZXPsb1Tx9a9+ugnvn1IMD3Hipq9BKUxPZ4c7b0P1sI9UJ4tvtp4ib3o/6c7tRtlPT6mK7x1ibc7BiRxPUdUOj6nFsi98T2ouzJs4bwXwgW9qCMmvb5+tTwCqa8+2xy2veEU4boElR88gbmEPQWbmT3UMiy9wOkpPm7fGT0Q9CC+YZL4vfmEYbyHWIK9Hu7JPcXPuT06+0U+bMGtPbwD1z0QoSS9B84IPVbl4LzReac8dn+9POHpWD0nrwQ+M2bDvUHfZr2SBmS9H9cUPo4YNz3MJBE+8Q9ZvUyKzL2JGgU9trmlvKqZ8r2DR9g8NonxvZ0HNr6SPLe9ELdyvVAz+Lysf6S9r6bZPOrbLj25hUG+hwn4PUAdoT1ISd48j7rWvSe057vBCsM8FfvmPT37i7sq6ba905ZxPQsLDr272SC+W9TzPft36D3AD0a9Q2qmPWKPGL0vMJM9NoyAvANklLxXsgq+aTa5u/55iD1M9wY+sVoaPR66oz0VIWW91TChvQ88rT35ozC+ZvZlPNMNZz0NRNs97yPcvTvKxLxxQ0I+LKUdPdUWlL1t16k9lbFfPQGebrxAlNM9JorsvJ2yfT2lTTQ8gH+NOi/lZb2RBay9grzqPcamtL338TA+1zDbvJ/ywr3GEtm9tGACPjOOUj5x6UI9e6skPQXmF76yCl+9cY7HveB4LT74znm9b30uO9e/vD1hUSQ+CN1FPVibFj7xnOe9FfK8vLz8Ez16iwi+lguhPU8pAj0ZCK098QTgPVK25TzYV6Y6TjUJPlcCEz1N/qI9oa2evH4lhr3+qvw9iVrKPSjSQr73wD+93+CCPZWWCL5JN4c9j5Kpuqq6Aj0/26q8DbiVPEIUyr3M7hQ9Yatgu2DOLT4EWZw9+3IZvldzIL0lQoS9RMrwPJ2WM729xMK9olGcvcgRV7zm7fU8w32kvJdV6Twgz+W8w8KrPaFkC77mPUw9T0l+PSjwC70kFRm9El/KPXY+Ij1QHoW9hVikvPSt371vO5k9kA78vbUUojxPom89QOQZvIwuqj1Mrns9z+GUPame1z0fHra90OouPbygdjv7Bnk8/v/1vaIGzT1Zrxa+cRbcvPvejL3hJqg8nm7NPNw2gj1OipW9l8x5PcIhxjz4YcO99khUPV6v/r2zK8I8bmgEvibg7b0wgcA9u0hBPOzgpD3XDgi9HbNPPXjyBzwaemc90tKCvECtlb17xss7ozBwPbVaqb2T6QO9DPvmvaVysb24QQo7B1OHPBHhSb0dw1+9Y1EfvdIMgb2QCKW89p0dvgguAD3B/ri9BDKju9ospzzhJm29zoFVPU+xBL29rGM8o/uoPZoFybzRMTu8MJEkPfGG8T0tIEc9XqAAvpfBPj0jPBS8kZAxvOwW772RQuu9D24pvdK9dL2MDUw8fbjDvduuCz5wv+I8i/28vGiHq70aWQ29W7bYvOZiD701O6m99tS6vPO+xT1Y3wg77+FYPHjlWrzD2BM92gemPWSue71/lEk+LUSVvFiRdbyIgAe+OfcQPcgtbj08Cs298ydrvFlFwD0diBW9xOXcPHtSqjvb0FI9bYtoveMFQD3n0p285GfZPTjus73pu9c92MzcPHdQNz1svD686Q6QvCs67L1ldfG8NRjdPQpWsjupRmg+C0XLPIsFl72tRMu9QqKNvLqIaz422Dq9164pvDdbOL02Wpc7as/XOxyRDT4TRRo7t8RFvRPsi7334lq8axbxvCANfD0jgms4NZHYvYOdkLkgEj2+a7nFvW9RUD11scg9MY1SPQqXrb0G2Vk96XVdvb/fdj1CmmW98SS9PYtGiL04TjI9h62aPSsaO747dIM9oWO8vV1nWL3nmj09Bd3Lvbsb3r0ErJi9THgJPZUQAD0UUOg8TdcmvUPapj2A3jq9kAa/vRgs3Lt45bo8QWCpPcXxbL3OqF08PtcRvL7NIb3wlQE9Yaz+vMc0+7xb5n08LkrIPRKHN76K1iw+Wdq6uykYE7zE2yC+atq3PX5vQ73GO4o8jshkPfFxi7wEQYo93zIXvRR9tLuve8U9IWXovWZ3Sjufh6a9GBk3vRDQfD2yHpS95lYGu28Gfr2XvjK9NBWTvVkuJj1zWuy9jqmKPV2d+r1/AZW8ZEPhvY35Hb18j4O9XkpFvanix71FeAM9DvwgvQBi0zyyPUk8MN4yvGh6G75Tqmu99eDJvRtml7x322s9szuFvc2skT1fRWq9KLRgPQVBTbwJqdG94LgQvnJg+r3R34A9gccdvg6HjLyYKLO9k/umvVTk0r1euxK+0c5IPW5MjjzLdus9yofyvY95qb0zq5M7rcgBvurrKr2Te4W9SDjTvQZQ2j2svWG8wmQBPqPIwTzt+SE8jyPHPbnmxz3FoYs9kSdJvEBBhDvKwWS9H67oPEZCUL3PBNm9c/KhPaBO9bwMSAi+7GlnvRI7YLtROl89Nh82u2enyr2uav+8jD//PU0/fL2N6B2+3m72vUlYt7xVUps8cKIdvZIm1DzaNJk8oD8AvdRsgL2SYqc9Ka0TPX21Bbx4G8W8gzHHvOJcpbxmuBy+usAYvb4j4z1QvHG68k4yPcJEsbvmkCi9B9fdvXibSTyJmoq8/veDPUHn4zw8BaU9HS8NO/VV0DqY9qG8fSrEPdGUwb2ERHA9N1qLvaY/ur2W9mE+efVuvdyG5LwpiHY6cHVSPZKS0D1Jzow9Ba2YPUyEODx2qge9aSuAvGuwcL1+tci9lpznPGQnRD3PmnS83tP5vT0tpr27iV89VGsQPmydqrzQLpi7h57AOmzUSL0RnEG82jfivffiv72vmmI9HvcQPtRxA71Oiem85pk9PftTp72rFlE9nT3CvfoEG74sE047PNj7vVecv7zARQu+3H9JPUFvkDzDh3E88fliPRSsI72h7wy+BPNcPAmQrLtuVkI9Z12QPfB8xb3pqJS9cI4APtkQw70I0dy9wN+BvOsElD31Fly9XDsJviH62z3sFlU9hZurPInIWb3AKEE9EEjePMAZmr3jBQC9lVyJvTe/Sr1acAo9JZyGvemaibwZFNK9B1G/vY0Pjb2jrAO+e1wjPL9TXj3N5oc9fjRsPAP+0b1zVS09rK6zukvNCL5X6vC9mqGhvScb1r1HN1092/+uvRbAv720xci8WC+EPQtAAL4HMOS97OsQPqHYz7zq3Lw9YjqhPQd9CT17TRe8xw/2PS+Sdb0Sz1M95uPKvKtA0b14oOo9z/7MvFGZLTy4p/I875VDPTPz2L2D/8A9oI8UvUf7PztRUAi+jEXqPRgYz7vv/sA9mGEcvfMEi73gVvQ8PRcnu5PdoDzK5h89FzyjPYBlA76wg+s9y1KgPYwY1L1sAoE9GNGgvX/bGj3yTuu9zGEPvSZ/yrxEs8I91I7Avb7LGr5npi49mzRrvJo9uT35qls8BIGCPT0IXL4VKqQ9fHGVvVZLMDxilVs9t4clPa0T3L1qGdO7/8OxvaAaEz43lqK90vYFvVLMBL1A0xU+pluzvefK5D3OSlU9neRvvYesTb3wBv491x7JvNxmFDumW4w73RRnPVCoOzy2ZlM9mQOpvUYQDj6ClNc8FCY3vUs6lDyFJcI8ex+aPWONDz4rj2u8HtY5PoDlB70jlTY+4XfGPVrv4j0GCfy9MJ6wvJx4gb1ou/s8owSevZCAG7xJoJA7NeK1PS20FrxWX8y9Wv+ZPYcVyr0R7RM9cKOUvMlTgrxyh5s9BhzUO21ryb1r16c9uJfPvFVrET6qf489YHZ0vfi2mLxdpqG8l6ZTvTAlzD3M/Tk9mykHvuANrj0uKd+9OXddPS0hDD3SDCe9O6RPPXmTsj1uVMs9xc2hu9KIer0IImy6+gTLPYexVbya3ic9xnMePAio2jv6J7I9YLeQPTyYyz0IWjI+bWqWvJJN4j2n9nQ9sJTGvWfvpjxYxjM+g/NkPQIWrT2BFfy92gF7PUB6kL2VtPm9T5YuvnTCpz110iu9x587vc2PSz3na7c8AZpEPUmwBL7eGxW90lGTvDCqfT2wZZS8O1Cpu1kMirvUe529lPQHPTNYnTzI8Ni94vxuPUodCT2+p7q76HqGPf/+j72/Y889yklXvYiQAr7Vqku8xps3PD740j1yaT67+mifPZHu8D2qQ4u6lbsBPZ7AyzyUTRc9xLiWPdL3MryQhK+9hQWDvdlOibwIvwQ+PL+WOx5H3zzYcQm+k/IgvUyBKL6hC0e96K4UvrsRlb1sqIS9MDravUqCNb3fu7C9BEBRvV+Xnj2xtsw9pySuvcw7tr3R3YK9ioClPdpurr0qNn89ZpMYvohLMDwSlRs9lmb9veD/yzwWW6k9zETDvTHD+T2J4AA8ON8WvmhDPL3iihA9vmShPF2kwLzDosA9mNNePYX4Db1e0pA9q69TPcAwuz1FZzi9oqevPbsR3z3/84A9HSzaPUiLrzw5bI49qRWrvRu4Iz5l0nc9HAkJPeK5B72ZmBg+dGulPSrei70DPAI+0jwdvkKLgT0sBLy9bSQVPuj+Dr7Z84y9J1aavS+7ob1Q7M89HlQnvWrH973v4n09HR48PO4qjL2wkRe+XrrfvG1Ys7zxhZQ9hdoLvQ2dBT1Rroc9far2PXxz7j3JZCU91wYRvhNeJb3QxUS9ZHMSPJvPn71ry/Q6SxrjPFdqDL2qjpa8N0KnvWuiyTphO/87OzVxvAawpr27cV88/ZXpPcgpcD2l4zu+wQykOqrLDr7nS0K9RGthPTmyD77fMbs92NFMvmZVOrz7Whm8sziOvet4bD0Uzuy8fEJOvaTaeL2xn/y6eWS9vQENMrwSb0K9Dor5vcZjfb12qwM+aR9SPXE+lLxt9So9Yh8yPV1xhz2iuBa8KAT9OwxfIL4FJsu8VKTCPMH2g71UrBi9KkXCPQr3rbsg56Y9FNvDvRSWDr7xCr8893m3PT5mkzwsmmG8ckNnvUTlzLq7ACG9JeQJvRdM/7yAXf09zwS5vHAlFr5O8qm9AFuHPR/rq73JrH+9rNiQvGCikjwmPLO9X8Ngvc6qZ7qUvH89ErsCvjku7z3E5M29/XmNPVTaRz2XmZY9t3qqve3h2T3P8BO8k1H5vCLphT1WaJ89z0qDvHoUjL09NE09Ss7evF8FDT3AJuI8wYGjPcAT0j2Yqwc9wU8HvB4xbT2IZcC9Qw/DvU3ZmD22NRG+C+uHvb9nX73JjHy9aembPOwY+j2nL1Y9834zvXAuqr0fJ4Q76vGPPSAj/721RZi80m6ovYtJt72zK4Y9w/VBPdZfqrzYg429psP/Pc4ARz1aUsi75YW/vUYngL0TIk69nsZmOzY3iT0deY89R+l4PPA7rr13vtC9KyIDvijgwL0cSmC91915PVMdxj212iw968tdvcFHsb1SpZc8ZcfqPGoikL35dP69jC76PXciJL1HIRY93Q4OPgQhoT0TY1q91g1LPAw1rDztmnU8el3RPbNAZr2EhUK9jrIsvX7+Az73dMi96pLIPWCEUD3Jfam9xo0IvmIeKj3AR4C84wjYu6iM4bx4eNw8IycNPqI+Cj3yH6G9de70vIe8IjuXWTG9K/w6vcZ2Eb2PboO9LOqNvP/Kjb1Mhtg6ki0avUYwi7vk54O9335MuyeyiL2YMoE96JdyvTgzijyAVw29/Oa4vUsy1bywEo+9t3ebPY8mJ74KTKq9pOTIPBSHwL0xbQ49ArRkvbR0Er0yRVi9OMstPIDJ+r3N78O9a4gXvQ1OSD1xodK9z13HPcbJjToYB1K9MCrLPTfHvT2Ad0M89HQ1vOmUer2Oj8Q9oLoRvpXLCjzjzo69f2RrvBS/6jxIoiY+GGUcvsxrAr6qf669uJQuPryslj2eKgk9vj8iPePHvTyc0aQ9MN+ovXYTkL0wGjs9ocAIPp515LuoydM9PHMFvkCbBb7XLQq+saXIPXyxDr2DbO+9428rvn/13LxFLoS7frXuvRgDpb324pC88FFCPSDxs70VX8I8ORCTvBBECr65tVa9YJ6HPY0xaj2H6yC9PY3jPEQNrzyou5q9OJ2pvb5sojzh2Oy8NVNUvQBhG73YiQ0+SK6HvH7dGT7fD0S9zm3OvTaIYj3QlBo+1rClvW/tgT2oWZA9EdUHvshd3b2YjWi+IRGKvRSRlL2QJmi+ZZoovUT0ib1kbNI8ro24vfJFAL5RAoE534rHvfjgL74WedS9q33AvQJuDL3nf569vbGhvdx8/7wDwJm9VYZHO4ZdS755Q1G+uqwzPQWwQL3GqMQ91J4bvUh+Ej4zNAG9MhMQPq6ejD12bWE+1rKkPIl7yz1R3yI9t2olvhHIDr7mKS6+Dkgqvoeeyr309YI+xiicvXe5Ybz0qkO9vHXAPf6kEr5qKxo7LuIyPVX8sz0k2xI+yahjvsx+8730YNq9YoF7PhGSdL27WP890L/FvUMPabwc3xC+HmCkvWMbh70FUiW+n/iEvUE3Aj4yevY8w5TbPD4aX77UBl2+KzvAvRzulbykJ4a+ZpACvYH9qr2kPBe9L5K0vURa+jyYw3E8uH5+Pf89gL1+HjK9XygIvkmGw72TzYm+TZ42vlRFfj2Xaio+mYfKPfITKz40Eya9lZMUvlAnlz3m0Bc+QrogvtTxDL4BRT2+TysbPVrupL0CXwQ+X+rKPFHbFb5pEue9bEDwvRRsyzw6Kkc9xWMJPpNnnD2aBxq+8INXvKsgUjt5Y4a7e8z3veRW7TyOBY699iOdvVaJer3ngVw9aEm8vKC2mbzAQYk9HhxWPdy+gjwq+WC88FcyvtuQqDwyJQ68d7bJvW9GFDz+x4Q9ATQsPUZqvj05oAM+WmnGPWcs7rp/QbK8XwlaPczCfTxbBsu9M3MpPUbmIr5Wp/A9TQwzvWg1l71QZ8+7ogDHvU0Wnb266qy9MfwAPkV2lD3JNeM9IEWIvYKZ6rw9G3Y9Qc1nPYPIFDuz5tE7h6E2PUMnVD31gog8BHUIPojmET06IhY9Jd/UPSZdED4eRq48hxg1vWX6s7umI1S9cv8TvR8whj1/hyK9CF43PYwFxjzbOoy9gCMNvh73GT4n18k989foPZOEOjz/SQM9G0AEPeqXnL2IR1c8qLeTva1bMD1ETQy+0tnsvQ6rKT7s1JG8OMe1PP9Z1jz3m4A9MyVovf1SBD2oQ8u8xjlFPIRsVT0pwd+8OW5COuU8Trvr6Qk9OsxdvKAMdD1Yzs48uF+1vYDxFTrXbhu9vJKAvWC+CjwaIcM88v81PJllvj1GKpq9s4gkPC29Ir012gw95M+yPTOdKb72PGI93vidvfwJOb3+qL09Q8muvNseYz3BQRC+4JQRvg/Irb38heW7jSeNPSNrfL3CxZE9YqcrveEJyL07ts28tKYZvgKLS71rTOK9xkmUvf/kYj0K5Gk98tCrveFNir3H8GK8zs0tvAIIjT0yhX09gAIWvAZctzxh6De+ckwEPeeo2rtS7po8H9odPqHX0Dy6Kpg9/SX3vV1ogr0GtjW+wsKAPS9ukb3Hx5G9tM79PBnl8b2mvcM9khalvT1DoD3CEJ+9c9B8PFyItrxGGtC99s4jPW6Cpj1siX69PiMVPS73w70pyGc9hqXJPA4MJr3v8Ji9n/9rPWXYqD080AM7Pw2jvY/rKjyW0MU8Ga+Hveusnb2X4UA9LvsZvi1zsTymDXK+kRlOPa7sWLx32Gm+mGotPGo4xr3Qkz2+4tmRvb8bQ72kDOE67PrWvD58i71ep8u9QPwAPSqe970/aNU9AZzQvZ/2Nr211e+9UtCAPQPK3b0WhBK9mPc6Posgsz1tMSw+y/9NvV88vT3LYfq9D0BVPiK8FD6ihMo9WWz/PW1UIb2OdEW8gm96vgF5Er4mCEK+2Ewvvoqe+Lz0B3o+jFHNvRA/Bb0v+5u9OUp0PuXhJb6r2HK92yuavfy1qT1wMBs+WMuOvkDzN73I00k8UnGAPjv90bxV7PE9a5ESvLgJlr3KPii+qHwRvqCeE71tJ3a9f7eOvbBpvLw9Gha9LLRZPFJlAL1ozWq+w2G6vcrtAz0Xoku+vPUuvag1E775gMs9CEmcvQW93j2BYyQ+NoSdPaejerzu3DW+8nzMPCNtTD0H0Hm+kD7EvSEXZD6Mwuo91YEKPkK63DqoozS80IKRvVJpwD1SPT8++sklvoo3qr1T4wu+SlrKvWDRL77M2LC9VHsrvQ3E17sC0eK9YYxFviY5s72juwq9S389PLz1Hr4OjxG+FClMvsTIbr2IzcK9gP90vpEyr71D0SW9inc7vhdBJLwWdVy+oS+rPWKqhb5HmiS9OxlAPbNq6z0aLyA9v6UxvqUmgzvlnhe+bti1PT4TxjwjMoI+FPkDPvZkRj4rwSO9mrGuvsZc0b1ZkXO+BaiBvojOHb6+JTk+RO6Ove3ePL7ylzi+EfKUPq2NF76cCdo99YSTPcNHqT0PqzA+OVeJvoQeib1f3Hq8kV2hPkpNpb3hP0w+PViovTwMCD6y+Pm92CUgvq1pr70JWgK+hf09viVUBz6Of509p7MUvvJ4Sr6Ox6a+0ZY0vm/JFr4leZ++/Y70PavXrL2QyPY9GGo2voR5Jj0hS9Y9ADmivNXLJb7ZRBG+6vbmvbe29Lwze6C+AmSIvmyh9j0984k+MbZlPArEIz74rXe+l5IavlVf2z3NNKM9244QvqxIYr5dIaG9Sb8IvjCw3L2nSeG8FJSSvQP/cL24FA2+0WCtPFbfvz2feS6+CgeevW9gO733Paq8TwiLPWB2Eb74Lv69Sj9GvWCIXD3pSNQ96+fDvclTqL3ylFe7DnbcveHpEr5Tx0W8hy/dPSh8oj00W4A+jnOYPJHzDj6c7Da9+d8QPrmynz2kaSm9gPsqPtG32D1qsy49FcMtO4HPq7uVnNq6OV71O1l5zjuxIj8+9hgGPQ4PubxZG7C9mRDmPNNteL3+GzM9CDtUPeh7OLxJ8sw9csjqvKkjab3CCfG9K8r/PQoI5D0BdVo+63L1vYpAw71tKLq97Cv6PMdTOL5A/Re+M+RQPCetRz2tJCg9Kifqu1PA8b2ZWEq9MKmpvQ5Lzj2nZpq9v0J/vFgOCL2mlU89XEoXPRv8wT221aE96ImXPe0i970aHaG93OeJvOd/gb2ftsG9eecBvebcIj4Rjec8CFmVPOelBb0fVKA98K2hvbR89D1+iCE9vYKEvXswpTzVxKO9odoMvV3JcjyzHJU8ZVxBvByohr2Tjww+zf6aPCK4VT2gHNy9jL8vPZkEj738rZ+9IbFAuwHJp7wadg09oibavFarhz1ggl89Umh1vaeT9b0un4G9yJyRvc43RD2pDOm902nDPT4qFT7IAb29gkmhvUvZRL0BTfI9qg40PfwmDr4jfHm70Z4MvXhGqL0B8gc+I+2vPZ/tAr4LlIk94zS5PF4Uuj3sNB89vj/UO5B1Ib6elN86Fi34vRy9GT3fs/w9HFrXPa3poz2NvBq+riCOPN7+JT37bvk7/kOQPDIFCb4AL8K9TiJEut9DLD3Q6MA9ugu5PSWdjj2q7i09I4bmPJZUh73RsEA+LWeDPVpHhD026Ca91kRRu6loxT2zIWK8XXi4vBJ7Yb6uvKg9gzqmPY6wib1bQ788i/KHPIzCkjxuJLk9u/lQPVEcwT3zPTM9NtLwPGR5yLxmPhQ9c/IKvrYlWz0OOkK+YmPNPRki1DxI26G8hAcfvYduDD6k/Fm8rzqoPTkKrT3+FwE+SoibvUHe8z3xS+U9GfZQPG2Iuj0XNhE+p1SdOw2H7z08VZG8FiHDPB20wTwN9zg+wvWtPWbTrzoE8j88Tdp7PQIjoD0uSvk9f+eDPZVzmT2PDQS+Xc+KvW8+uz0WvkC98pWHvIqL5b2+7+w9Vg2BPbdtUL5ZxuQ77uN2vejrJD35bKs9EUZcPYfeHbyBLa89D6kLPCpagz1flls96vvFPQgqsTyIFO09MTM+POcpUTyfKaw8WC3bPO1lAb0Y6ie8P9BWPbgs9z2l7Qg+kHsDvvwUj7vU4Cu9OUfvPem2jD1HK4A8SH31PfBzeT2J37k9O1MoPmhbpz0HAio8hYq2PKhzlDwwKvQ9iKyRvALE9zxxqjg92RtpvcZP5b39HHk9OY1RvYDqiL3b5iO+YWGqvIyM87xFnGw7914uvV2uAD4mmQY+7WmzvW9lvL2TIZa8sJqzvdD1hz1bUdG9GBOfveGrZL0Xjno8b7gdPvV3fD32jDs+UrvvvDIBRD66efu9EBpQPTdrdz24jDW9wkvNvQU9hT1FqFG9xrFevVg7VD1NfA4+9derPSx7RDxBclM+RgJbPW1WAb05LlC9N2gIvmN0KT7W0Aw9PGv5vXnC1L1mIXo9YBYnPvBeLD1AUjk+FGsfPo2p7r3P/Wu99bczvbi66D3AcUG9tvBiPWgQQb5MYT6+7iGmPHuJSj0KJfW8wUxbvUOUPT3Q7hs+oWL+u6J7Uj7GG948vFvpPGBv672VmDm+vmqdvYY+rz1zpFc+LcvYPTRv57323JO96aZmPXu2tz0EdMI9aJoKPtzvhr0UvdY8y1OoPaGrEr6PIQa+l2vVvU+7A74n9rK8UbrLu1JvHL3QssM9RZ2zvey7zD3fepu9CagBPuBnrj1PzQw9/OIDvpGAsL0g0QM89xEEPlYmwLvcxIU8mzlGvTwfcjx0E0y6NxyOPbemYjx1qIa8ud7TOwuw/70N6HQ+7gJivZK7Ez3z0m++Te/Fu+RH4Twgys89tzQivQJibLxPoMU9rH5GvTEOzT0akt28+PJAvReicD2CEN09LdrqvK3VCT1yPDC8APtCPVKA5j0qpdw9BD/lPZSvHT2Yf8u7jxAAvczIRz21s828WLAEvo5YHjzk8P092ekWvQvwGz1B8pI8oCPXPGLhcTv86bA97zAtviRX0bzJUi09odtjPV7oXj3q/vy8ErTZPPvMKT17+MK9RtXkPfYEZb3Bcju+6wGWPdtFUr1hbe49iua+vE764D1uiom992v1PO/CFz0aUn49NI+ZPTNjcb3eHok9dswlviNY1zzg4x89KxNTvevtTTzKaLS9eWwPPi4osTyeTvQ9CuHGPVMnMj1h6Yc9hWEbvV0r/LtKPau8uSqkvSDmBL4QLOg9/ZBZvR2dUDxDqA2+KPuYvRG3Uj0kLbi8WFwpvu5DEz7aCnu85VHTvWFK6709U049PkyaPRX2nD2Eajy+2E4lPbL0KD04Oss98NdiPaZ2gjw5Cp48xhz5Pd06pLzfkKu9aVEcPe+7Db4bD7g93rVFvTdNwb0WQIY8g/kUvmvB072ZQQk+47CSPVxEFj1nXLW8ycblPEkQID1SS0i8AXw5vbeXkTxw2Ja9p0cBPldYYz1tuYw9BvS4vcAajr0KxOM9vrDavSeYjL1q6xO6sW8JvmOqzb14jQE+4PAmvkKrDD2I2wC+ITdMPeye1bqvKwy919sRPh1DBb0Mq9+79FsuvL53pj126Cu+EowWPRzOkT1IoCA9/TUivtZsZzwvRrO8GCtBPWiEvb2VNfE9+yS2u97nnb2wvW09kLVyPeu5BL0cJdG98jQjvla8vLtztOS9IqhHPQAWMT38VIu98aa8vcA2nzz//n+8ZCwevZTWkz1E5i69RP+Evagq1r3+Rxg+ZAMNvrTo4j0Ims48cMCBPTHcT72oqiC9DImmvdu/+j2qgoY9Lp5tvZ+gCr68dqE9oX5mPY6/3b3Ieiu9QoiPvG1SwbzG83G8Ik6TvfaBt70yga+9VsQ4ved6473RTLq9np1hvDNsAj7t5Vq8d27CvCvSGj1Ak+M97UEbvVo4mTwyrHS7XJd5u9YQlL3uraS97rvpPIZHvj33z6I9qELFvAn71Ly17OC9MFyZvdKKnr2lmwQ+XKbcvUGltjxLP3o8M6ucPZoSkTzFo369q0WxPGTZ5jxx33u90t1kvfo/173vFcK8zoa+PNbtSz0N/iY8eLtaPc7T+zyjC5I9fZrYPMwuNb2aM3o9z8O2Pf6qjb3ZwPM7sVYHPlxZzz01eJO9VuVIvW07Br0aaxy+L/EOPSGvQryUy4K9PCSFPJ4ZqDy2Ir29AtC0PQnCsD0s3+M8Hf9UvQlqHL0XBJ091bKDPVJXwj3Tw6G8FhpIvexfd70O7uM8guAsPeMmcL2ufsQ9racAvupT1L3InLU9ynDuvDyZAr6iXEk93BcDvu6uOz1Jx9U86bK0O7Zbsj38EWo92BQOvVwXEL4OCTC9FwW5vR3qG72tboE9YU5MvUofmL0Zjow8x3GaPRYMR70HIEY+zHEaPWKioD1OrRU+uzapOyrQhD5TA+48TThovSvhlj0M7d09XotSPTOFrLxne10+AOeKPs/FCT5hhyo+rtsTPrx8vj0d5gI9pUp1vOBppD1Cres96XLpvSzIIj7Lt/87Wbgqvd94SLx4j8K9tt0gPkwEG70GdBA9ID1mvlgRvbyQx0k8qLbIvUCmHLxUtio9FuKyPApy8D1nYXS8QXuJPQMee709mEi+scCkvFnjjT1BMeO7egwIPZ4r7TxjiM283vCjvD4rnL2hLxe+U+wHPuNNj72ImO68oFA5vTZsmj2nX8c80yuVPjUiB7v9Fr+9cTOYPbFOrL3wVMU8ovQcPrKtgT2bpIs+uBOxvLvQ1LyJrRM+0+ahvEbtBr71Bm8+EN8+vBNWCD5Ai+K9NkNWvQQjw73qvxm+b+I1vpnNsT3ybsY92d6avScXCD0w6gU+vhAnPu/ncL0AsAG+pL+zvXxZdL1Fs0Q9bL2zO/nO4L0lEvW9ARJfPnIpYL3kXSy+AUkGPY1iAL2p3JS8CT3rvV2RdLy5vJG9UnS2PREkzD27zQC8IZ5CPUaOBD6oxJq9s1vMvLS5kzyBG7+9v0UMPfcMh73y88W7prHnvTu8qr0NcI49R0J8vbKgpT243qO9nJKUPQXDK71//ri9P3HMu+h2Ab1H93G9pN8HvayPzr1Lnzi9VvaYPOmV8D2ZfQo+eCSiu3FBvTtWZYq9+RqhPcHfJ7yxkUY9ZWObveWLGL4RKLm8JP7AvVTdyTvSf3M8p+BpvKhvrD3QlSW+ognGvVjhPr33lDS9kyu/vX9d1T2hyQw9NEwMPQdMvT3yR5I9YLCOvBIMxLwIpdQ8N5WFPQMVvjxPqm68sP6MvDEFsj2H9ZY9dVYWPSvVQL2ejR49v1QsPXdjBb5OuUW9RrvDvfwO2ry8CLW95goqPfru8D0wjug9Jc5UPdVMNL1G1gI9QKCmPax/g72Jd8+9m4uSvXSfHT7qu9S8ieZ/u+IaAD6R2gy99AeQvem5+DzjZjS+5O4tPTJ6vr24W5E9R4+HvFGTlL15Z646b+i3vMaKwj177Ek96HePPHw09j3qyY69A4zYvFTUbb34Yps9SxmxvWoa5rwcR5o7k1aIPVQOBL4zbXq8cGvLPWQjmT2Zdfy9yOeKvSF6UT1Rjt+95FLvvQUtcL1viza9lcoRvTWa6bvV+Lg9bTSaPVxd7j3bQr49aHOBPQF7lj1n4Cq9pZMePdNuyr0OJ6y9ZKgxPcR22b3rio48O9/YvaDc1TzCSHI9JWJCPEPQbLrQ5MC82F60PeUf9j1Q66g9Tkn5vS+ot70lwu69JQQSvDZnwT2nOoC83IF2ObkQ5T2Q9xI+G2D5PfLXOD2+LoE9y18DPn1AAj6lQZs9hpSWPRH+TLwS2dg9EaI1vfIJfr21CGo8OZpEPThX0D2OChi84Ch2vTzCGz2Z1gU+EdsWPsKfPT0dL3m9jOOYvXevWr3U78C90nSrvRPtN7ynz2G9kyDQPGmgyz1uKuc81x+0PfyQo73+9DE+nltOvQqbDj6NL6a9yhCqPXUkOT6MMDy+z7sRvuk/jr1S/4E9DwbavB+c3b2oqZY9cxTtPVeK7b3NOTo9cLuIvElkiz1Tk509BoKmvYHhvD1IYji8P0yMveXH6L2liG+7WP7zPa7AEr2l6os+Jb9bvIseoj2VLd67wE8+vSa2yz1tS4S9t3slOxSXHb7wMj6+ds7rvdLJPz5xu4O9WFo7PcocsDrf4PA8DmqIPWHrQz21IYq9xNaCvU/OFL4Tt3i+svaTu7RCzz3jNfg9jTPyPaDI5725Ae29zbwrvQH0jb0U57w8ZSI3Pu4mdj1JDuU9/V2cPeAksr1+LLe9PHd+PWFncDzZkCM8KkG0vVBFrb3DLrE7m5j8PCyfVb1xy7u8jXBuPSRGUD6gKrq9PhUSvsz4ZT0DoIc94fHIPVqNXryw3zm9aRBOvWuG6L2cyAI669CcPVi3R70e88G8yNMhPktmrb1xdg4+YhLTPUNU971OjBi+U8sRvTttJb0MZ9I8zCBmvdLQrD3Xt4i7iT/5PcfyjDsO2pY96rwtvancYL0ZqfE8hAi+vTnL3Dzbi0Y8SGtOPVC9yr3+/vq9UA+6vZVxgb0pKpa9FdF2PRmg4ryWplk9wzVYvbP4nT1QCjY872eoPFOqA77+wN+8oY9+vSzdGb57n6w9ceSAvvHW7L0vSD29LjMQvUgJWDrWefu9OrknvSpfe72pTf49r+CavKcGsL3JIxm+WA9rvYgJebxUKIa7o4ivveaR7D34GFM8UO1aPF5BCr5Jhre9BPMCPaAKmD1hvA681Bq5vctBLb5F0jm+eDGcvRjE3T2AUVW8CCSCPflZCj7KDhS9uSYNvYIsAr0ZXSe+PDBuPcySGbpo/bE8swtLvR52nL0cxGe7Uw4XvtU7Ij27c9o8TcOTPN4LFL3bj/U7HfeZvZPYhT1TAga8mD4fvgeAV70ogkO9TnBeOqqTL7166zi+swrxumxA1b0swzu9MIwZvZYqLj2lnII9aHqRvaQEQz3GFjM+H0sOvlfjfDymD9+9B6dnPUHmUL2eVEu+UawmvsQq072U6R09C9f9vQOp+71fnHs4oJFNvYzzTb17c0a9cPMJPVrXF70C4dU8InKCPWfmHz2K0au9DgbjvHqjQr2EvQ69XvxAPYo4a73kTog+culbvV2QAb0xk129wMuUPasAiz7TQtM9OtO8PQOdBb48zCa9ELSivUPjkj2QsyK+7w32PONJ4b2aPgc+P6TRvZYWAj6ffpW9qNIDPf0IN70z18S9Ni26uwkZRz1LCTg+YQPsvQduED37yIO9iEZ1PqHkkj1Hz4Y9UP9Vvebaxz0FEHY9TDW7vNEmjb2HftM6XtNDvgIMyL1yOTK+JWjLveYfSr3RJmO+2yz1u1unsr1dIYa9ZYc0vfZ/OD6/Y7m9k8hVvZa/qLwOhu09ipDVPGrpXrzKgw29834YvTIEHr43qRC+8eO5vaGs2T1iWGK9cVkzPqoODj3j2xq80j8bvFJh8joxDT89TSALvtByJr75Fb2933jbvalIdTyK5Lw9rKIAPRlay707ok+8Y16DvDfrKj4gLPu9J4lXvJRwCj3jBe+9tsEJvidMl7xAmBW+4+OGvZZ2Eb2/jru8lxM0PTxKBzydWaU9orUJPZNHgz0CHKK9Wo2zvRaOrT0GG189u/YfPb1OVL2liNA8vgqLPXmtwT1enKQ9bAPbvWmsUj3y5Iu99p9nPPLGnzwnEuO8H3DUPBQruT1SzAi9wIYPvqSNQTy+d1a8kosDvdqMHT4qyLa80UMRPuuDrz1JFDU9pp9yvebbDj3b4O89sXARvsHAHz3bfRi+bC0LPejxIT3Zvly51ESBPINB1j1gkO4910Q+PWnvJr6N2tu88xKrPHw8Cjxuovc9Z+bvPGiDUz0pLsy6U6fIPX9uoL3oOiI9OnsDPhenq7vY4Yg8TvyrPTrv/j23Bg696oSiPfuZBb0Z0tS9yZeVPRxECD3p2549BrEgPXjVDb1Lj3K9VXT+ulLvJD6surg7hwSuPJ7rND4VFyQ9kLLevQFSLb3JEY68iSunvdqfI727rwG87eBFvSHm5Ty+SEi9gAiAvY2i/70I+/69vHOXPX0YM71+17q8XbBgPTBRMLziozw8wtWSPRPmAzysU/S8rYPUPTHKdDoecay9nkBbPJC3N711pOe9oBn5PeXjKT56Dkc7dDBrPWuxgD1DyaI9A+GYOV0ltr1Eg+s9TAe0u5oacTuKxIe9NECdvUB4d7zXdTs9vTuJPEZDcr0zU9C9TWZlPnMBOb2yV8c9pbwhvbHM8zyP2BG+1GgqvZUd1r0KCsq9WGYoPk4Gyz0Hvso9rIOsvdFAyLvlyZy9WamgvUO1mTu/GDK+QHofvbikrT3rh/g9ZM0RvqKnnb012wa+1u7tPZKRQrhoy4C7AHHpPadjCL6Ekpy9ocOSPPYRjTzoSVU9KXrKvbzJJr7UvTe+5ALDvf4HFLqu5Is8atQovl/CHz38Tmc9egCzPAS2/D0LkXW9vXKXvU/atD2++Rk97907vm3b7b3Khnu9QUcBvjxF2busf5K5g3DMPZDMJz1BJ6g9CBcFvurzu72Q8SY6ES/APKgD6jxeqzA9CtNmvVlPTj15Dmq9PUyWPcyoWb2p4qy9dkJXvXPZNb2Qp2K97TGTPYM1rL2zG248bv1pPYp9ATxzeYm90KPWvLs3wzyDkRk9N79EvmjokjwUW5Y60MsivuWIDrx8BV8910GwO1aJvj09xFE9IKaOPYOhQb1a95w8CKgsOlsphL2aeES9E/8lvmpNELxw5lw8i/kJPR5co71Z2h+9gDp8PYtlgTxHpT09+wrZvQUpHz1Tz7u91247vc1N970hTiC8RXnOPR0SLzxCleM9LzuYO4ViGb3SUBO++FySPaFGPz1Gz3e7B90APZePB7xeDbw7rmGUPEpdCT1BnrY9dZ8evaL2nbztFCc9vx+WvVvmjr3xzYy9IomEPeUw0L3x3CW9OHqwPRSQoL3e2tE8FZkQvnsQ3z2x6bm98oOrvQr/yT1o5CA+8L0WPHavTLxjNwC7BsERPiPbDzz3mzE9h6HZPLVU6Lr3j6A80jNcPf5r2D2uvYy9WTj9PCNVzT1Q92Y8JKEqPLlWFbygm6Q9Q/KTOyGVmz3aY8w9udvJO4ZI2byHmn09El7EPXBfaL3LdSC+MMxKvWKkCL1Rw4g+oIRWvWBw/LxnhJo9e5TPPTg/JD69cfY9Kj4LvnHgJL6xTMs7JWoWvbNpQ70jBpc9eiWxPaSHjz2WYgI+aL/XPQWKSj3TGz49GyCavVc8wD2mSzI8i+7BPFsQDD4qWgU+ZU1RPAhLAj3IP4o9t0bhvcehbb3RaTi9leCIPcky0rymfAY+aFA0PT0s5b2GeIQ9hOHDPczIZr33jmO9MANMvaWJlj2Rk/e86oNqPENAvT2lAUi9bclpPbYuxz3z3yg9JIWmPZXcgTtdkLY9lNSKPH2uEjxVWHY96JOkvHwJqT3p++m9mnEEPunlN75NIUU+BwrXPEzEGL5blQo+lxb8PaFEDj2Cqzi9IcKVPHlzLj5j9fS8mFIwve+3Jr46CVu+lluiPGvM9r3rtk2+BLhWvSn2+r2u6Xu9Frk+PUApqL3hG2S9DV4svnQ/Hr0SUGK89H39vWNTrr2eliq9pbbnvYLWEb4Go0e+OxxQvWG4zr3La5G9OKcFPjL1orwGFwI+3Vk5u6oR6LwFUKK8pD1OPVF0Lz70QOo80gTMPV4tkT3TeF+9Q69FvtJ4072mNzq+SEBSvWYjJb60q+c9R0wBu+3/x738eew85aCEPngKGL7H0TW93ryuO6mvYj1rusO8GKkzvtQJobzEJS080TYcPjECQT2o3hc+8mxtvQCaiD1RLuS919QYvjdUQ71kf/k79Ejeva/UpT2ObnY9GEgXvqFZEr7L5vy9JXqpuxcrML1bM0++JhFjPdgYlr0ET6W8XBHHvcK9dbzGbAY+dHjdPevuHb5gCSe+2IHdPNkC4LvmDWe+5f64vWZ1ST1HxlA+EsVZvMXDGD5I5Rm+xFzvvY8ECj7msh0+/R4hPCiQxL1bsBu+xPlxvRkdPL78pxe+EfgLvvbj77zPrfy8two5vd3m3729+N88WCaFPa1iO75C6vq9vZpBvViWD75WbeW9Uqo/vhX5U71Ks988XD6+vRr4V75ao2G+38KsvcuESb4fZQK+WegkvLFLHD6yoqK9SmwdvtdNhLrpcb+9+wAdPlw7Tj0Nu+A9ui+tPY7NFj4STqU9iCLlvWGh873v3hW+UtYyvsWiCrnqZVc+FP3pPFBEJL1ooW28P1guPkz/C75BO8E92G2NPRTD+D2qRi45O0mIvj44870nojK+o1YoPl4JhTtlup49qIT3OvLEej14qz2+1VFxvsArn71lZ7e9QGNRux9CBDziJ1891rsgvmet2L1hRXa9e2PJveNlSb2jl2q+0PiHPXL+X76hyC07Gq0Jvveq0T1LE409hMsQPbZMWb20H3E5UiPBvSZ3yryE4D2+3u+4vVF1fz6HuT4+xySWPUoZJD6LMo+96bDGvcS4AT06P2Q9+HnKvSSeyTtdux++/ZwEO+N4+b0bR/M9ImuTPeNwxr3RMNQ9amSePGspXD1RwOk8VkLzPXg3bzzvNlQ9T4kjPb5Y8j3ckjY9wzTmvThXMz2FdOM88gUpvfF7qzz0Jzc9tjzmu3QvRT204NG9seELvdHP3jy6vWM9Jg4wvYMKCDzf89c9vHwtvolGZL3hirc9nl39vUqhED2uopo9KpUYvWbxCz2IEby9HNQfPOhDpr1uYhi+K41svRhozTzKRAG8PhgdvjBBGD1U+EM9Cb1gPbmawD3C3lQ8lWusvZsZ/T1WGOu8lRdevT+Rlz2oRuO9wTvZPKoUpzu3ztk80Ylhujcogz2X/Es78wrNPXFNVL0qYhG9LY7XPCwpxry05Nw802pyuwATvL2axwy7EggyvXnBOL1NlUC7qwZfvYDbCL4mCWk9G3Wcu6gtuLxg48g9B5MivVfE+bymp1O9oFISvXPRzL3NRys8ule+PG3AFD09fpS9UIspPQUvV72JD6G9BXGCveqipj1LPGK9b2yYvdaSNT1sKT++QEMuPVBPDT12SgY6v4ULvkyOOL2HZgo9HDyhvYMK+b1CAnQ9omHivDiuFb4GfFM84P+/PU+NsDtVtJ49NaQ5Pb8N97we6HA9HNkuPNG5ljvLmSg9nIGdvSdy+Lywhhy+ETRwPGn6WT1DWNi88PaBvZ6Tzr1Otyu+vJsOPZBjo70I6J+909c7O9jNs71aRQQ+BZohvmbXRb1Ugb09bgNnPAWYqr2Mj6q93O0PPnA9rzxLe+Q8ISWFvVYQG74bjlI76AADvskI7TyJISO+t0Y/PTnUFb3MOa+7dqZcvUmXsz0mz+698pIKPR6ykD1epLy94FGevXSMNr3NzrO9igzCPJJA371aBrO6N4jAPNPFLD2JnpU9UNEfuuk8Jb77Y9a9czKBOxigPL652Mc9DmZ+PepWMr5D3Aa+E982vmwFmD0f9yC9i58/vo0oMT0wLqY9bN2YPcxFn70csvo7FXVXvYNkCr4nlj89VO77vfZJBL5wKIA+G28EPu9fXz71Q7w9k3eIvXrwmD6mOvS8v6T2vYnevj3RFZY+hoyKPJISnLlwi5Q+JHGKPv5CAD6GkJk+6AooPkk4YD7qys85EXbMPHEvrT2bGxo9zh6kvYgqBL3+GPY9IoQKPsa1wb1ObwO8A5Y8PsSHIr5ZsRY98f0Qvl6WULwOmvK7tF18vV7yMb2n81+9n26DPUqaTj49Jo69DbDnPAYHrjsPZ2O+NdQTPgkIST0U4IU9tiCDvBFCxr29ypu+7y8Ovq6Pj76hZ4w94mEzPk2J3ryQEFM5HzqhvTOA8bwqebI8y2yaPiZQCb4wBCO+FYlJPlFwGr7+T+a8F3sBvQi5pTqIbfI9D6havf55Ib3iaCU+wIssPZSUGL7jQF8+5W6cvFeMoT1Mdmq+uaxcvWx/8DwSEoq9pxiHvmmePj59XNU94bj8vNbGgL0PPVg9i8cNPhqppL1MPyi+SHPbvavHGr5H6Ik9lKC5vMXmlr0uTpS+Rl49PjpBNr5EKvW9F2IHPU9ir70wxqk5pN/2O/Q26rz8YZs9aBFVPMA3djspWgs+6AuMvILQPb3CoxW8TddJvf4QvT3FGoI9TPJ9PcUqlj2XzJe9wP69PXYIML1arNq8N3IZumyB2T0ZoQi98/yVvSje8Tti3wi+Hr+nvGauTrzkCuq8xc18vlEY4L24A6W7+hX5vYnF1TvphMQ9NTL5PfYpAD3iOpG7Cuu8PaOsUT2kk/+9t5IcvQ3UyrzDAta9HS2+vDbQKb3Fc7Y7/iBpPYNhsr0HDCk9rB2LPCeclT3c8co9HhLCPFYTRbzEW887yFhzPebf6bu709W9nj25PYhxKjvF6XI9AU+7PBQljrxXZsK8z9+GPPp2iL2MCYA9mTv1PfLFJT3DHhI8fCeqvAy7K71W+oq9+5MtvU4DB76MN4Q8j2QWvvpuvjwTfA+9q6YfvB6wt70RuwE+lkebvQBOHbwbDJC9cBmqPGTGcD1mwOi8fBpXOzC+xLyMCak9q65cPCvLsb1uocS9xf2lPV8Fk72jbVI9tIdVvacTi726zMs9VauWPWPv+72M8pM9X5Ngvde2vT3VgYM9PS5xvTVl5j3Fg4u9LsQXPakTLTy1g4c9rqXcvLVrgT350sK9Le3TvYR/7D3PPAC8JSoQvkTrQ71xhKE7VyhvPdx8u72C8Bo8O1Y6vqu8XDzsZoY8RBZRvfqLfL2gOpG9ClwKPWblXz0QKWY9lyH0vOiKwr2fh9i9fCmRPd37L73g5ro9UcrEvb4kRT0366g9kR+nvFX2uDyjo087OxbHPGFsFb2jJ0i8LdEVviYLO7wPRLi9zlGjvfwuAb5iIZk9vZWFvXGfYL0Dc2e8SyP+PLBTkz05MSK9IrflvHLW8T1u8L87oixBPd2ILLzs4F89T44QviqHNT7uncO9YjrBvakGrLzGkww9PpNbPCeMpLrpyJA9W3YevJT74r1VCZC8i99NPmNw9b0Kgq29j4PwOl/CG70/2AY9Tz7gvQpmNz0Z4YA5aoroPWtrIT3yfVI92i2TveJeNb0OrQI+Vn49vXLhtz2tPY49EVWhvYS7br00zag94y4lPWJfsT1r3eu7ge4rPo6x9Lw8D/g9IAxIvMViAD7/4Pi9Tp2TPW7mUL1+ATY9/k6UvUQDkz3ylqw8EVfsPSwBGb5KMgW+xgWDPaU1t7tJsbQ91VJtvdkD2L02m3Y9vs24PMJpkTx9EEk8JMbFPc32Wj3dUKI9oo+SvFh/c7zpIxe+RasWPFCJsrw/cxW8IOq9vQQPoD15h6i9t1+fvPSdobrYXx8945vOPV1cd7xLqf87lg2gOt+iBL1+lgm9aaroPbJRkr3n+1m9IhSwPVunrT1Qy949fq21PcNSizy98Ps9jVmMPZvqgz3Oj2c9InqAvOTuSD2vpp084kepvUMQdjyJ/zk92W6mO03I071F54m9CBEkvnl9gz32Lq48uFIGO7x2fT2zzg8+9hD5Pb/ADr7y+R27Hq3DPXMwDL1QRH69gdTYPHm4Dr1BzJq9kB/6vMvNC77IyzI+juETvSkOLT4sVGm9RJ6LvY+rfD2iqKE9xm3CvCZilbzM+Zg99jCJur4ELz2FwmQ+NeEVPtocED3nmRw+04rNPQf2OLxzSOs7zumbvaA74zxRSmw9PIvvvLGxCT5ncpa8vS6BPb4mzLzw0/s9JR9KO3GWC76ZL7o8ZhwLvRrFS70l12i9LpsbPCkMGb6hp925Sat/PTUIPT7JqwA9e1GRvBEQvD2IJQO+2pWnPQP0iz1r+Dm9XH0TvsknDztfTIC7bJFaPSoMV73yC8k95PexPT8PCzwBvPu7ehUjvr0wnTx+zns9qV12Pvjj3b1MXeW8y2z/PRrBqL052Ya970fqPfhLAr5QUxU+k8LkPbVh6D3VwC4+U63+vYFuzj3z1jc+fa7gOnHvmz11nSK9wpcVvsZs/zzmH8g8W1BgPG7dkz2j9pY9BJ2XPepflz2CLFA9MJaHPdMSFr72L9M8NumRva9Hsr1bWEs+5Uq8PeHHET2K9mq+X3O7PUYpvTzGbcy9XN4hPVqAWj0qU0e+vzv+PK3oWb0AzKC9GM7qvaKijTwYWXS83kpdPYjeRL7xUTE8ZiFrO43ADby5//y9SKkvvUztLL2mSxC9ru7NPJIPOTxnMgG9DmaxvTgULL60mQK+NknYPdxazj2VnQM+brmHvTscij0cmK29tvggPvZRED6KYyI+7/7mPeuWGL3G8wm+o1QNvijvHL7JSfk8tLTLvbot470FC0s+ZOOfvfV8dj2sYK+8Fv2EPbPB07063se9i8nqO+W9hDv1TYU9WsJGvlOzCb2VwP69JANQPgeujD3Q8lg+pt9wvd6tbr17mcc81ycdvQ8E7zsW3Aw9ka+OveW5qT3HNim92DmMvdcVEr0ULgi+JqmiPeU1PL2L+Ci+YCA/Oww/7byz6gA+ynLUvXMFZjyW1eO7jQPvPen1mb0LOga8XGhbvaDp1Lt44ze+MAURvruGvj2QQLE9dpEnPbeEPT3P45u81+xlPdPdsT1kSps9LlIYvjkpQr1G1/a9AylePSbeNbzDg2E8Pi9MPRkhXztPxxE94emMPcWq8TtcyZ698IGUPGqPlz0g8JS9BlirO5dEVjs27jw8sxPFvTtH0T0zCrO97yJxPKFutLwBa5e743agvTcNoT10tCG8nniMu6Aok728wYW9a3mivYBgDT2aDV+937mIu1+QuLyGqLK9bdrvPNy/HLujNjO9hpO+Pdzrfj01s4W9zTH4PIK+/bo46ba9hvC/vfb6ST35vns8xoPRvY//Yz1+W+G9ilguvJGyOL28Mie9/BzbvEQ+MD33owQ+wnkwvEDCNb31/wq9a+mcvHo4AD1LZQC9VtlbPWs7IT1ukLI8IqlNPdU6gb3yFhm9cFnvPdJG6D2TtI89zilDvXWBLDzx1NI9HonLvRMCcLyVHUI9yAidPa7tzD2fdMi93fxgvYg1XT1dcbS8oAeUvZv1MT3r2zK857iIPXv7Kj10j1s9Wz3cvdWYyD1OwCc7hyMtvQSuvz3Zjdc80mdtPLX0G7yrcr884B/rvZ8f6z0mfBk9XzP4u2JxBD6HQpG9rSHIPEo5iz0vfjE99e8TvVvpk7075rC9ZW9oPWLbsr05Wey9Dh7YvZiKLD20pL08XibtvUPeMr0EG4+8Nkw4vdAb/72ngeQ87WaSu7o8Hz36awW+qktzvQIYzL06xH+9HG+luwIae71FZyg8+dU9PQEQG70Dpt89mKscvaOQnr3ajAo97ktqPM+Olb1JbLo9UxgnvnVFhr0r4Qi+2tFkPfGbWb3iZYQ9EaXpu275jDy6AUU9AfwDvnWSJb2T9iu9eOLePWtAVLy9a1U9JICDvWffWz0qdUO9DHLLPbmaoD1Koyg9QHDLvetTlr2tp589mMaEvc92DL2tGqw90EynO1GSnjxlGL492OtuPejeIb7wE1S9PadNPZRhCb0DHtG9tvacPdwYgr2Eynu9mh/cvY654j0Zluu9xgM4u7LXJz1t1B4+ZXzYvfxieD0rvxk9wMShvTzW+z2tFNI9nknmvOMLM7zikie9h9vOOtNSCz7vGwq8YHuJvdjUvbyYooS78nJMvPX02j0OZRK9ebIfvcmmvzsCSFE9KFsKvc+qnb2geVy9JiiUvPFKrr3NTru9ae4UvRTzlTvWUL287CIgPfdPeL0Mtmw80HfaPWFKir0lUL493V+DveAqPr0fTie9CkZyPZOwWr05g/49qNuoPH4XIz3hUqs89QgCvjgx4r1EVFw90oLRvGrAIz3pHHg9dGY/PYI7ib1Rkti7oa7rPaEHNj0ywOc84xCNPTHFvblvSZu9wc1WPblstb1u0qs98qRtvT1P5byE4mM6twcQPcqGQb2OYis9FW++vWHHZj2wNDw8OX/NvFKdE72cl8A93qlCva3L7b3fRAE96T6VvJ3kurwv82E9jvTcvMUHA742J8c9mtXvvAF+m7yEnl28oaLVPf1WcLyi/Tm9w+vsPNeHAT4/3/y9YhPyvWVPiT2DkxA+VjRqvZ+1nz02u/287Y6hPf/6obcG2oo8w2McPfW05rwhcK0+5fIyvNoeaD6aUJ89yg3NvU9Eiz6ZZ+Y9FeazvfLloT34SCI+hIG6vTKHEj4gPnA+qR5gPmEmsD3nHZM+bfjZOSfrdD7MBN29GDy3vRmXbj1pIC0+iPdPvmtCOjwDMUQ9zG92vVxPAr1W/IC9y8aEPPdQ0b1cgrc9S/cevoF/Br6AbvK944VRvXGVNbzBxaY9oWq5PBfrtj7vdxC97twEPoXHarzo8Om94uBOvW73LT5FQ9o9E/13vraSA75pvy6+xYEUvj9Onr7Iu2M9tQltPvIYsz2RAyY+jzaevocI6b0Qzde9tf+nPg/J0r2CfFi9PgQnPo2gP75fdi4+f2FePTHXLb5k8rE9v0QaPPiqGz6dsx09h76EPWyIPr7/Uoc+GEYqvWsiHj4ERrG9cogpvoX/zr35+ZW+NieHvjQefD6+jfw9F4iuPDUprb0C+xU+5ba2PplesbykJDe+OpWmvCUdNL3FWDM+ruZlPTjEzDtqZHe+3H9BPpQkrTwPeoI98cI/PSWIXD1dgcC9Ej4uur+kBDxytlo95d/yPZry0rwdSW69+boKvFZ48L3wuwg+e7XtO0mAm70hFWg9hqFHvdDmOT17kqY9LpJzvXPA9D1qVN89IBawPafqxr0dnUU9DvYOPkY2dr1h0FY+Xk3+PSdPVTvqvWe9UnX4PUsaqT0/F9c92mHJu2//R7045a09Oq0BPBfk3D3QVQc9CzIKPvd2sT3J+989ZHGWPCHtIT6jDto9eofePbFfub0y10Q91WHlPekWhj2z/BG8U6v0PWNiXLy0R4M9sZeBPZAtvL0Z39o9n4tIPgoY4r2oZhc+16f2PT7R7r2V4AS9NsMWPXcJmr18eAk+2xSTPOae3DwspPI9KoNivacD4D2YAjk99I0YPv2Jvz3WLrG8mlmLPDnHwDxsPgQ7fE1VOnkLEztZXKu9c3sOPUQNpjy1dp+8i1ZLPTyK/rzdcC29ceIJveZv1Dv89zg+i4h3PBYogT1BGx6947vGPVM04jq1g/S9lh+QPZsITr1/fRU9gBp4PeGkqj139Zk8ZWmHOxBI1bsdPZY9cgyrvOhEmT2j5IM7zWBYvYOVYT1d4sm81/7lvdQ5WD1drzQ9DtEWPeJmMbuXziq67piTvfwkXz36vMU7QjIPvLdJ2rzbmZa9kuPnvfqzn7safou99EaivdDK873jI5K66/3Fvb5+bj1fDi4949J5PaNXgTxL9Hm9z3G3vS5tUr3nud08RsL2vcp1Jz1AtkG9MgKZvfmDsLx+l+I9DRQ7PQflJz0tPUM6uUEvPLMq6z0jEE+9CCIGPW5bkD3Jm9684oOLPZjdlb2w83o7j8u1vccH5z2Q0+49v1/RPbaGALxae7c99OjHPcnuBzxJZwM80oeBPcsloD3oQAA+qwy0PFEmxzzMpYQ8LIdvO8yRo73z4Xo8kf8APQ/lLr1eAEs9AnSyvX1+nj1VLV89oQbgPTle+zwEEm48NC/0vfCZXT19lXE7+66zvRD58DzwOcI9++UHPQZuEDxQSwcIiXPehwBgAAAAYAAAUEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAARAEEAZXFfbW9kZWxzL2RhdGEvMTVGQj0AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWkbQxb2b0o09E/YlPo0EXb3XgyI+bf+NvYR9qT2NsQO+AQD+PcWIpT1ptq2901unPS2qND5XlHQ9HSOfvMJ89D3D+hW+L+8JPs6sqr2wws89yBDGPSX4Db6n8L+9bwTIvZE2vb1YNt89XKc3PnXE3b3SR6e9nYQNPsFTEz5lVOE9OF2TvfhyDL1W4GI85fEevoDJar0R78c9YfrzveWaFr4WhhS+2B5OPYTWlLupDTU+f2rXvRhBrj361fy9LaMmPY1GHj4sY6M98gLZvQvR+T1kw3M9gJ46PeJF9L05SLW8N7k7vZayID7Qlvu92o+pPWTbyz2jACK+eke2PCwoEr5QSwcICeJsxgABAAAAAQAAUEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAARAEEAZXFfbW9kZWxzL2RhdGEvMTZGQj0AWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWiPsXr2GJDI+drYzPnXvDr0ZjNY9WPDrPG+43zxZXGa9Ki0HPm+OHTy5IGy8IU6APeMIuD0IEdI8dQKFPbr+bD0AJ0y9fhgcPcTmNL0XHPk8pn90PSD2Gb1MDIK9owwjvSvKJ73CTJ89gEEhPr6bXr1GpEa88UcpPhUwGj5sl889TZ0QvcBT3LxQY389w1FAvfGMUL1KSEk7hWIcveBTZL162WG9fHlqPVzR0Lxe7fU9l/FVvCuRuT39ZBi9PHG4OyUYDz5Nqt49F/yQveaMIz1mZ+K68dEpvIfdYr36HtO81Lx9PMSLAz45xk29rhooPX2zgzzwmU69sisZPUuYIb13oFu9sT4rPhItLD77GgS9uePPPTQ60TxRydo8WzyEvYJaBz4QKCk81MtevBVEgT1/Abw9iDHYPBQIhz1Ium09xw1NvZWpGD0xwTO9pe0EPZbYZz27FRq9DfSDvcTSIr2FiSe9nf2fPfNIGz5tNl69qawhvG2MJT5KPRM+lSbPPZG2Er109tW8LIB8PQPNOb0qBkW9mLHjuZHBH70uj229AO5gvQbhbT3BpaS8g6T1PSrYRrwO2Ls9IlUXvdRhdTu8wwo+odzYPeuykr3Lex89Jq3Wug4pBryXymm9+t7HvJliZjw/s/09tKZQvdZlJz38lYo8q/1OvSE1ET26qhi9VAxdvUUzJz7V2Sg+SAz+vDkByz3OFsE8+efOPCqmkb1HXQk+4FoiPDtoTrwIdII9nIq9PWWdyDynTIg9jstlPdmwTr1TXSY9elc0vU3LCT0bwl09dQoavZnLgr35ZCu9CpklvadQnz3sORk+kDhhvR5ED7xznyQ+c6IOPlwk0D2Qcxy9iEPhvHFocj3Xgje9KRxIvUZ0qLu2fCO9QwV1vXfgYb1XC3I9AFKrvPnE9z1otDq8nz/APdlrG72jf007sS8JPqan1j2ZMJu9YmkiPSL6EDpowQu8lNVivalV07wvaWU8tAP1PQq1Tr1xWyA9oaWFPHSAUb219hM9xCQZveUlWr18HCU+tIUnPhwL47xat8s9woKkPOmkzzxYLJi9PKwIPiVKJjxAJAG8CtSCPe/8vD3Wmrs8OpSPPTwaYj1Ei0u92v4fPbUiLr28Kg09ZztlPcpaH72CHoC9HA8uvfGpH70TjZU9hpYUPtm2YL16yga8OaYiPsnzCz76OdI9QFUivYuy2bwgqWY9ht40ve85S71xeqK76moivRZ5cL1oy1i9Y05tPdcup7wfDfU9FDRAvC2puz21TBe9eG9eO2wHBz5Lf9M90R+gvXWzMj3EeZk6XxwUvHM2V71D/uu8K41CPPw08T1DGUy9vmYWPYiBgzy5/EG9rHEVPRTvB70YYUy9ysUePquYIT6bc+a8I/TEPWBWrDzxrNE8l7iWvT0OBT6rqDw8HU3Ou/HcgD3rja49cKyaPDMZjz3ZBV89GfpDvUCIIj1VVyG966URPYW1aT0G7SO9FGdnvS6YHL3A/RK9GWKHPci5DD5S/1u9bdr1u5n/HD67SQc+55DNPS1MH72jf9C8BA5YPfNZMr3laUq90Jqru4H/G700U2u92cxLvSTPbz1/iJq8ULzrPekIRLwuoqI956sNvQTQxjv2FAA+rwPGPStol7282EI9IQfzOtjdSLzHyUG9LQ8GvbyGGjyV4uo9z28+vSw4Az0AwHE8teI0veygDD3gleG8L/MtvekzCz7WAg4+mKIEva5Ntj1EhNs8cLoAPV6Xcr091uc9YqN8POUAC7y3OXg9+ntwPdN2RTzuA4U9DKxwPeYjK72Zdz09oWIQvSOkET0eH249CX0kvWfjK705qb68gVAAvQ/9bT3XiwM+45JTvQQoDrwClAo++JAHPthkqz0FDhm9m2jHvDdFbT38ICe9Ujk4vXoshLvEER29fb1fvTo0Nr2NmYY95f3QvC623j3ntly8cNVPPbvc+7zQwV08OXndPRqVqj1EMVy9Er9aPUZa7zqAr3K80w8UvXK8JL0XYyY7jwbkPZH4OL29tso8CXs1PE2aLb1ljtQ8GFS4vOvVDr0QxPc9var+PXMeGL3pW689tLEnPX5XIj1cQNa8b+qkPdQf2jybqZy8txWBPeGmCD3LzuA3gzlyPS26ij1stBG9MWNWPV7jBb254g89qPFgPeInG70Pbra8qDEwOxWI57xSnlU9bUHpPVgfO73xyAe8MrfoPTVPFj5Ej149Yrj9vNDbq7yes5E9I2QavZ/XF739OoO7docmvT9vML2icQ+9dUylPUGp/Lz1w9E9P6GKvJOCAzw3CMK815nbPH/0uD0q4YU9/8e8vOf7VT3dXXS6ytR+vBDvprwqREG96tw2uxjF7z20zT69+eTnPI694zvhzCq9ewhoPGF/rbxXNge9U3jkPfwa7j0iiTO9HVyyPRCISj3U+SM92C83vDCkmj1JfRk9Xh3tvKxcgT3DTrk7diUGvIn5gD2h8pE9nqUIvUP4eD2rOQi932cZPaVITz3HhSW9OVZjvPQ+Rzxc2+S8HcArPQWt3T2CqzC9UJTbuxmz3j0Ushw+DxQpPXwA+7wHu4m8kBeqPW4HIr0PBhi92rI+vHZWLb1RcjG9xeP/vET5sz2OIwO9K2DaPdFperyYGpi8j3+0vE7YCz0Za6Q9/vtTPaSQErx6+EU9viTyu4JDobwWH068wxJovb9JjLtfG/I9w1oyvcrpBj2Q5pc7YGUYvbaPOzzBTKe8M3znvJS+xj3I7dI94X9IvZghqj2Sq0o9Cl0XPQajojpnpKE9RX0ePYiYBr0UQmI90hUgu/zWDbyTJlw9s+2GPRLa9rzsQmw9TjoIvYx3Cj1LtB49QfsNvU1mh7yUmkA8C5zdvKJeKD0cytk9S4shvTDho7tLMc89874XPsv7+zw88d+8RX40vO5csT05dRC9LbcCvVt+JbxLpia9TO9BvS6q+LzkzaU9X+Qnveke1D0c2ke8ILHYvKq3yLw8KxQ9+9eXPfz6ND0Z+GO6DuoqPSh/ILw5jmq8yBmNvLI+QL1Lypq7s4ndPRstIr1TZPo828QRO+N1B704Ly47QnGpvA6GyLxaAKM93h67PdQ3JL2f+4493rU0vMsv+TxpuYU8LMBOPRBPNzxXFZu8WNc7PQR0ET1LtUK8t3KXu45Y/zzQCr68T2DCPEQHAr3iyOQ8CKQRPbxej7x5Hc+8yjmPPBhdw7y8n189MAHOPSXPJL2+/QO892OyPT6BFz5vX6I7VZI2vC2pEzxNNko9sCbrvEV0s7yG4wA8VlmPvC68SL1jeuC8n7gqPVBTBb3LkJw9g9y4vN27gLsAq9u8HTOVPMGrgz05eDU9oHegO8VUlD3zOUk8eEFIPJtm+LykFe674AgvvLq7pz0JbP28bWYNPWevdjt7lNu86YadvOGFrLzvGbm8F2x3PUTEbz2/yq28U7NVPRxmhr3wTSU86IE8vO5WkLtoOua88OJQPKBxPz0hTaA9N5gIvCXuq71JZJc7WG8NvBWR0bvD6s+81/qZPDJ1IT2e4GI7A9MevZQomDwxxl+8Au6APd0pwj3fFCq9K6PTuwEggT2kSCI+YnEcvTSpPjwjysA8Jw5lusJcnrwnoY68MnonPC0AxDx3wja9hQ3KvGmIzLktWfC774yaPFwkNr3Afg09LvIEvcBnwbveP3s9c7trPaMXK7oW1+A9MDcwPVLIwTzgHh69cNjHPKrYH7owUhY9RtWBvI6fUT3PagQ8vaB8u00Z+ry4KVy8XZbcvF2J4Dx6jNg8llcTPYVbmTwmn+C9SVk8OwMeu7xbthW9NQxBvfO5uDzOQDk9gxO/PbjFTTx/0qq9gfCcu/xlRTtAARa9lkyivEtJhzvv5w897G0TPQ9yDL02eTY8EsDZuwZvbD2nZIM9DTPsvLc/e7wYyTI9znjVPeRW7LzlEA48bdE9Pd4errwb1vi7J7u7vNHFNz27q6s9T/CnvL6+nrybZKe8UsFtPNi1Db2bC2y9ECF4PbQ80bwVLqG8m11CPVHe/Dxc3HK7sZTnPW7Zpz0n3SU9ZO4XvXZWlD1j4p08V8MIPensxbuglkw9UUtAPL7dTj3kr8C8ywhGu9rq+rx/WWm7XXS6u02hiz3nu4w74pD6veMv8TumUYC8PlyYvbotZ73LZ9M8t5UBPVbAqT18Fgw9np12vTd2gDrGgjQ8RRgcvTwjbbxPOUe6oK8DPRBSgz0av+e8J2VHuzoNoLvvdzg9TQzNPFGtirzcAya9Rqa6PCpK1zy21jK8RVQgPKDUTj1JsEq87mMWPFh+I73grJY9EB4ePg2G5DvIG4W8RqicvDmgRrkGi7u9J75ZvY36qz3fnIa8jAQIvWswvjw3zyw8yAFZvBKLpD1NuAo+swI/PdHhEr1Qtcw9jh4wPVCu+TyyEv67DHz0PPz9WTwK+iM+POWnuomSNrojGPy8OyHiu0h7LLwmJ4492iqtO+IFx73jSo08bMYSvO1ni72BzES9DGrBPPe11DxTOZM9GgAnPRBEIb2WYDI8mNhGPNmL1LySaEO8LIMFu4pgvjyAeoY9GefavDeiOLyYppG7H+YPPagRjTwnHXO815cxvZvDmjw/Zby7B9MrvOl81Dspfzc9txUZPFysgDxwXya9ZSmAPY5bHj6+dT08trKcvNAyEbufmV28/CKtvUdkNb0aIZ89a0NovFohA71NJ888+8IjOj6Kl7xvQUw93z0JPrOuBT3ILQO9knO/PV8EVz1oQPQ8dChYvMvQfzxm4j08RIAxPkpfLzxh+dm7BUbmvHX3CLz/pxO88w0MPcN2iTzdEQS9KUtaPFEoQLlAKO28Q7ezvF58lzqNAY08yroiPK6cKT1G2GY6QaUfPVeMHLrugGE85jSQvFd4PrvrMGA8iws2PX97lryWi4u8pPIwvP0DgTwoBsM7APBDvAIfNr2LTJk8NrCGvHfNJzzUwjm82pq4PHyZgT2VF4s7QdAzvaIAaj1mUPs9HQi3OyLXqLxW1B493c47vZCCjb1DzQG9juwqPWnjkLzgxSC8FndoPBiY/btkI7u8rU2Iu33s+j2Q3Ic8BXHCvP3Ybj0p1GA93IAhPTVZrLx6QLu7YyBzO64pNT5e6QE9fCNovL+ZtrwebwC7DOaOvKb0mzv6RQ09In33PFW+rztUkc+86fsnvBdYiDw1rtu8OZ2QPOxsLL0WFC49t+crPax9rT1Uktu7sHpZPdsXrbxyghY7w30/N5EzzDzt9Za7JtHFvJG1MrxT3FU7oVCtu35eYruT+OS8dwVWPO01E7wvv6Y8uyQFvdpsizy/je09MS1RukTe9rxnuaQ8CF+9PfptTjrSMZG8uHWoPVLalL2f4WS9z52ivHlohjzOiaO83798PCt0gLqMz7s7deSbvPx9aL1DbOA9QJ0JvG9iXrxNnos8tZ+FPYBeIT1y5Ke82WkTvNhF6zpu7i8+O/RFPTe1CrzaNZK8UBRBuymvTbw7WlM6FGAtPcxvHz2u6PM7rOAIvb7Ss7sfDa48X032vCyIfDydslW9JrchPWUMJT05mbo9+7z6u+HNbz3Ie6e8BnwVPJtveLvLj9E85VNXuyk8vrzAcfm7USDpO09qEbwYCt27bvLRvHH7bjy+Ave7AGWHPIsOD70tMLA8oZH0PVstxzlffui8VV9QPKl6vT2Lpxu80lqWvKbzrD0p3Zu9BTE0vU+qiryDZoM7NPWyvHV7oDzwZwa8fjykO0z4tLx7FFa9tBviPURBXbzO3Fy80VaOPGvqhT2yXRM9FpeXvNdVWLzoG+q6r38wPm46Pj05zwy8HNlwvPdH2rsr6zy7MdOwOs51OT0GcgU9fvAqPAMB/bwG9Bw8oeCtPOeN5rxoqwM8hT80vQrCDz3fRw492IayPfq7xbvblWc9erCRvG7HZzxI4Aa85xrePHu4CLzjDLi8nyOPu8PPMzt0nCi8AoUKvKWq5bzO1Ys8hhMgvCJgMzwi/N+8Bhf1PKzb6j1OwZo7bC/YvPqvZTzPa709c49xvCzQXLynXqw95pKbvdRn4ry+Xme8uYaTu8SEzrxwZ7I8py7ru9r5BjkMrre8S7oyvVt/6D3j2B+87K5vvE5ivjxF24c9a3rYPA5lZLwrwZW8k/0huyFsLD79nSk9u0whvK24Yrxr7R68rP2UO0H3vTqxxzw9eG18PDF5gTyzM8+8hA8UPWNmxjy4EwO9u0wcO+rknbwXDeU8aV/6PIaroz08zl27MJxfPW75WbzuApA8/eNkvJ5O7jyz4Gi88HHtvOiuPrq+r1C8ObzQuy0tBbxBQfi81SuIPMP6prvlzGS7ONxEvHAzJT0e8OE9MdI4PGpVv7wUHms89c2+PWhogrwO4Gi7JaG8PTjvkb0PZ/Y4AtEavHrJQrygTu+8wQXNPPcM1LrNAJy7X9V4vFrwMr353vM9k8i2u66PSbyV4OU8EhCRPb7hVzz0H0S8Lz/IvD0VPzrxBiQ+pUonPTFZOrzhCUG8stJevD9hwjvHvoe77ARiPcXEn7uXlK08llDFvInHjT0LYfo85kIivYrIB7vzL2k7AnPPPC3R8Twm+5o9PNiYOYfDaz1X/Rm8A2ibPMw+sLwlXeQ80wSOvKvTEr2xfZY7ZiEgvf0oXzuL+7C7Gz0SvfUBXDwWJG67DnmcvDguwzufCmU9kPTdPQzBsDy3v4a8TDWMPHPFxD2LYIe8c0EJPBzu5T3T/Ji9OY4mPTfzwbt71Iu8MnIRveypGD0mkLY7gm44vDSZkbrO2TO9XhAJPt+2NLqUiBW80czlPJyBmj2Ay487AN4cvNyOHb287N07E5sgPo9MKj34cmy8T/dBvH1+Qbxssg48B0LCu6Thgz1Wb0e813yVPE7kvLzP8cA9fFUjPRJWLL0F9A28Mo6BPBh2rTzNlgY9+aKWPT5OIDkdt3k9c24LvDYrijw43AG9VAXPPHH8Vbzi5zy9gqneOwCuVb0cZLs7Q4tfu7TDC70hrjE80JQBuyqT8LyaVzU88gWLPUnC3D3i/9o8yxe/u7EcUzxtScc9WSiVvC8DQDz+HgM+S1iZvXlMhT2JVjM7g2qpvNeUIb0ctkM9463PO0jdObwwdfc7l59Cvc0GFj4HP/G5a8uVu+Bk1jwtIKg9C8B1uIPd5LuvdkK9GwUWPAtYIj5D1C09pN12vM5IObyU4Ce8UmFwPI6eVryukGw9Y+/Qu6g9mjzuyhm8uLv0PYlYSD2Gnx29LpltvKa1pjwCYeQ7usUvPQTqgD1PxtO5d4R7PfW24rsyQqw8GSkdvZfulDw2cFK8yPFQvRQwBTy+OGG9MWKbOUKX4Lrk87K88ffWO4Z7Izt30xe9TuNjPJflkz2JAr09DeXhPBaQ0jtSOs+7dZ6lPdZzmrxyRYE8K+YBPqfkgb0IzKU96IGdPJFB+Lwmeh29DJJaPef8Rjvjuy289MiFPBP8Wb1Exws+LnW0u5KFnzoXGnc8//WYPcfe/LvJaEC7JHtUvfJt/jusixM+yysSPZWzV7ydt1s6bgQ+u1AonzyzsdW8FZcFPZotFz2vTXA8GugsPIrrDD69AoA9MRYBvdaal7wu4cW6pEZqvGQ/OT38Pww9VwyUOrYpOD2EG7U4MpGhPMeJL72DXGC7jDEWvCTXFb1vRFw8ecx1vULdsrs7LFU6u/6GPApYszuQx5o8oSFSvS3T6DxpWIM9ZPc2PTmalTzvpgw9pT0PvcSMnbtzuIO8dk2qPJd8pD2+Uju84mjgPcAyOT0AZ3O9n0XzvOz1aT2CHZ26kyleu3e1Cj09TXO9h60pPRSQMLzkmj88RbhUvJSNKz3xwPS8CgPjO+kFRr0bJFw7QzpfPICnnzx8ARW84cDYO/Pt3bvmZb88fr8RvdfOXzwiFz898fiJPBqQRD0MBSE+6g+EPQYPDroxL8u8d/QCvIThxbwz7EI9/ZI4PKgrGrvmYNA86RlVO9R+ijx5xbC8kv8SvBJGwrt7dli8jeZNPAUHV73QNRS7TAz4O6wP6zxgKMK7OoOdPPOzRr3xOj49tYNnPYMFJDzth3A8ndf9PJxyVLxJIBO9hn21u4O9FD0s2X09XpKLuwTw/z2Efac9/nOLvf3hnLxwrYI974QyuZTmnjpW2mY9/mUwvQmDDT3Ta3s6CKOBPE/S7bwgRHQ8KzorvbkHbjwctwy9sJYhPGsL1LyJcOE7N7EfPFgCiDzFMzy8+FGYPPpeFb2aHHC7LOcLPa9QNjwVIJk8hwfuPd2rLz0zs7s82XgyvDYZ/LzxzSq84640PZrKMDzcw/E7/y3GPCr2QjxsFF665K+VO15lNDzyR1G7vW2ZPMdWgDyniL281rMLPDpOdzwN21E8JZekO1xDQbvNu4C8KQyDPTlogD2ykII8OhY/PDQBHTvcUFQ89estvUUQczyyoyg9hiQlPaQRAL2Hlds9Ob2NPZyzgL30Kzu83bRhPcDJOzvDOhs8OrQIPRroKb1DXUI8AsssO7pjmDw2m+W81pqmPFniML2mH9U8I+R5vC3A9jsywZy8YA29PDO3sjyRq4M8WgdPu8wRW7tEFwu9LlFovDWS3jxWH6k8iMazPFQMtjzUxv88a7PVPEsekTzidnC98GXvO2+UHT2dr5U82qkkPDgD5zy1m1o8nNquuc857zwJpwA8gnSfOxrALT06UT88V/hru0mveztXAmk8xg7Zuy8jDTzueJq83MqdPNmMjj1spjE9cOsDPXL3zjv/eam8zeUCPKfgGr3Zc748vEDoPPLWqDwhdjy9GEdcPUV8Mz32+wW9xf0wuxJyLT28BKQ6qiG9O8klsDx3UWu9SEslvDQSAbz2mm08Bs0XvQYpmDwKPgi8msA3PAJg2LvNHgs8PIigu2VnLT3d14o8KX+APO2K07tS12W8FIwOvVnZcrzPxyI99HYkPWrcET1qFBu9h3LmPILDET2DMiI9yXa5vdrhzDwWGis9gQ3XPMUUajysCuY8OBVYPDryGzxCuVM9jVYAPNdN0DuKiXY9ArgjPP7vYDz+vkW7siY4PFWh27zsoxU8YfnfvHqQHD2CX6o9nMoZPVhTMj2JKeg6Dkg2vQYAnjqM+g69FZ0MPWNRxTym2kA8SFyBvRQXgjzWWxw9GLWZvIOFGbpJayc9TFWkO1bGWjvrz1M8HMGOve+Q3Lzgdqe8DeZsPHizOb2i6MI81MNKPAH8mzum5rc7WZGFPIKFB7ul2m09WPFXPOwI8Ds+f5m86+ihvAHQP73n9XK8QDN8PcrFhT3pD6Y9mtuRve9CED3Bb2o93iZsPTko7L0KFA49B32xPBWc8Dz0eW48kICePH2CATxgRDQ8ZhOzPf1WuDwiqAy8C5S1Pcm6RLsTsEI9+Zfku0NDCzzLhRK9yGilPI9rDL1riBA9bPbQPR21IT2RV189fsNFvFyZnr1LeJy8ziTYvF8LQT0RX7s8LAUbu7CzWr3IeNi8GXiBPUcVdrzUiuU6lUYrPTdPzjuGvUa7afopPNK8tb1tiVy9RL4qvWi0SbppODu9zw41Pcv2hDx9m6Q8g1xqPabD4DxH5OQ6WliLPedYEzyWLM47sxuBvJaqxrzg2kq9CAVWvJoVkT0xvp89iDzHPcb6pL122yU9ObupPTAWhT2GLgK+YOUpPVHkwzxQzPU8o5Z9PJqJHDwIGsc7ou2UPIyi1z23xts8L+xwvKHN0z24Qp67LfVwPYvQVryGhxw8SPITvfe5gjwn7Ri9u/cvPTkuCD79s3M9lkNMPfgoY7ypILC9tUowvEXO07y7MV49pBPaPOU1GLxfMlO94pYcveFNrj0Mc3m8XcOtOwmxVz3415w6ogDTu3grZjwnWbu9fxRsvUIwOb3uVoy744kyvWGkMz3MKZg8H7TfPAyRoD1m2SY9zFybO160lj2uO4U83IoQPOzPNLx5Qcm8M6w3vZHINbx+k4I9YzaUPaDcqj1il4+9cWUmPX37qT0aPXU9fmjxvYrGLD12C8Q8d1HWPOkseTyyVak7Yr3TO69phzwiL9M9QDnZPN4aPbyQB8s9I7M1u7s8Qz2mKyO8JxgsPLqU97zo4lA89HQEvelsOj2euBY+I1+UPXhrJj2Wg0S8FQ2pvR8gNTserte8S/pLPW+l4TzGMCi8cNcwveQT0LxfybQ9ZBuRvAOQ3Du4VXY9RVEhO1PurrtaqnE85NSuvRuWb70R7iG97HSWu5hMH708wyM93YR0PHIW8jwazYw9mnAyPTPjiTsPAZk9jP6oPJXx5Du/h5460mB+vDCSEb1dRZq7MCyHPQmscz2PB4U9hJd3vTQAGD37W6w9xdpQPYsw0L3iCTs9KDgNPTVOszykX0o8cURzu17vXTvsinE85721PQfo3TzQO1e8oVuqPaldpbvW4P88VrQNvH25Rzy4ZTy8lt8nPEDE07wyCFE9Cf8gPsT0rz173cE8ujBTvHDehr35f4w83qarvPnwRD0RQu48v60MvB/OkLxe40S8oybaPUDrj7xapCU8jVt8PSNyezl+S067nc7UPAHXqL0Dh4K9UG0YvQwHz7t4Ss28S0cYPdWDgDxgjfY8W8JOPZtCSD3X7qs76RWPPeZCwjwG2Wo77CxNPHKlG7w/lQG9UAHGOjU5fT3AmzY9EGFmPXL/P72ohh89NybJPZz3VD2HzaO9ZeVIPRr8MT3hsYw8BVcWPJwrIrxUAxQ6sAVePGwcjz0DKss8NSQTvHLwmT0i6P67cfQyPLYFary67I08xGjEu1/ceTtk4pW8ljpbPX4CKz6wssc9KSU7PLighbzDtGC9gePdPEyAlLy1ekY9nP0QPUlHC7vIblU7lHS0u6xl7j2XKrG8ZLI8PAQMeD08ni+6VBU8vGcrGj3P+Jq9EbCAvZShN7274tS7seS/vHojDD0nKsE8YuD2PHNpDT2xdm09e/MPPM8ydj2W0uw8UEsHCP5Vs+IAIAAAACAAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAEQBBAGVxX21vZGVscy9kYXRhLzE3RkI9AFpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWloXck49OlhLPR7jSz3wNkY9sIo7PSRMJj3JcQc9UYXyPCLj5TwdIQw9rZMhPWt8Fj108PY8oLfCPLIvlTzgrhU82WcFPG4A9Ds3yNI7kch8O/mL+TpXwMW6nykDvJNjX7zXJHC8L1pZvMqDYLxz+TS8U7YsvIcuLLzWsya8bclZvFBLBwjqxpZrgAAAAIAAAABQSwMEAAAICAAAAAAAAAAAAAAAAAAAAAAAABEAQQBlcV9tb2RlbHMvdmVyc2lvbkZCPQBaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaMwpQSwcI0Z5nVQIAAAACAAAAUEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAAgADAAZXFfbW9kZWxzLy5kYXRhL3NlcmlhbGl6YXRpb25faWRGQiwAWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlpaWlowNDk5NzMwNjI3MTUxOTQwNjg3ODA0NjU3MTQ0MDU3NTIyMjQzNjc3UEsHCJu2POIoAAAAKAAAAFBLAQIAAAAACAgAAAAAAAD4RBJIzAgAAMwIAAASAAAAAAAAAAAAAAAAAAAAAABlcV9tb2RlbHMvZGF0YS5wa2xQSwECAAAAAAgIAAAAAAAAt+/cgwEAAAABAAAAGQAAAAAAAAAAAAAAAAAcCQAAZXFfbW9kZWxzLy5mb3JtYXRfdmVyc2lvblBLAQIAAAAACAgAAAAAAAA/d3HpAgAAAAIAAAAcAAAAAAAAAAAAAAAAAJEJAABlcV9tb2RlbHMvLnN0b3JhZ2VfYWxpZ25tZW50UEsBAgAAAAAICAAAAAAAAIU94xkGAAAABgAAABMAAAAAAAAAAAAAAAAAEgoAAGVxX21vZGVscy9ieXRlb3JkZXJQSwECAAAAAAgIAAAAAAAAOBLSB4AZAACAGQAAEAAAAAAAAAAAAAAAAACWCgAAZXFfbW9kZWxzL2RhdGEvMFBLAQIAAAAACAgAAAAAAAC5HqfsgAEAAIABAAAQAAAAAAAAAAAAAAAAAJAkAABlcV9tb2RlbHMvZGF0YS8xUEsBAgAAAAAICAAAAAAAAHPFxHkAYAAAAGAAABAAAAAAAAAAAAAAAAAAkCYAAGVxX21vZGVscy9kYXRhLzJQSwECAAAAAAgIAAAAAAAAtEmNNQABAAAAAQAAEAAAAAAAAAAAAAAAAAAQhwAAZXFfbW9kZWxzL2RhdGEvM1BLAQIAAAAACAgAAAAAAADh51LDABAAAAAQAAAQAAAAAAAAAAAAAAAAAJCIAABlcV9tb2RlbHMvZGF0YS80UEsBAgAAAAAICAAAAAAAAIEKLYVAAAAAQAAAABAAAAAAAAAAAAAAAAAAEJkAAGVxX21vZGVscy9kYXRhLzVQSwECAAAAAAgIAAAAAAAAZooocoAxAACAMQAAEAAAAAAAAAAAAAAAAADQmQAAZXFfbW9kZWxzL2RhdGEvNlBLAQIAAAAACAgAAAAAAAC+vP2RgAEAAIABAAAQAAAAAAAAAAAAAAAAANDLAABlcV9tb2RlbHMvZGF0YS83UEsBAgAAAAAICAAAAAAAAAnEkG0AYAAAAGAAABAAAAAAAAAAAAAAAAAA0M0AAGVxX21vZGVscy9kYXRhLzhQSwECAAAAAAgIAAAAAAAAG3b98gABAAAAAQAAEAAAAAAAAAAAAAAAAABQLgEAZXFfbW9kZWxzL2RhdGEvOVBLAQIAAAAACAgAAAAAAAAgYhDjACAAAAAgAAARAAAAAAAAAAAAAAAAANAvAQBlcV9tb2RlbHMvZGF0YS8xMFBLAQIAAAAACAgAAAAAAACcv965gAAAAIAAAAARAAAAAAAAAAAAAAAAAFBQAQBlcV9tb2RlbHMvZGF0YS8xMVBLAQIAAAAACAgAAAAAAADkihG5gDEAAIAxAAARAAAAAAAAAAAAAAAAAFBRAQBlcV9tb2RlbHMvZGF0YS8xMlBLAQIAAAAACAgAAAAAAAC6TKOxgAEAAIABAAARAAAAAAAAAAAAAAAAAFCDAQBlcV9tb2RlbHMvZGF0YS8xM1BLAQIAAAAACAgAAAAAAACJc96HAGAAAABgAAARAAAAAAAAAAAAAAAAAFCFAQBlcV9tb2RlbHMvZGF0YS8xNFBLAQIAAAAACAgAAAAAAAAJ4mzGAAEAAAABAAARAAAAAAAAAAAAAAAAANDlAQBlcV9tb2RlbHMvZGF0YS8xNVBLAQIAAAAACAgAAAAAAAD+VbPiACAAAAAgAAARAAAAAAAAAAAAAAAAAFDnAQBlcV9tb2RlbHMvZGF0YS8xNlBLAQIAAAAACAgAAAAAAADqxpZrgAAAAIAAAAARAAAAAAAAAAAAAAAAANAHAgBlcV9tb2RlbHMvZGF0YS8xN1BLAQIAAAAACAgAAAAAAADRnmdVAgAAAAIAAAARAAAAAAAAAAAAAAAAANAIAgBlcV9tb2RlbHMvdmVyc2lvblBLAQIAAAAACAgAAAAAAACbtjziKAAAACgAAAAgAAAAAAAAAAAAAAAAAFIJAgBlcV9tb2RlbHMvLmRhdGEvc2VyaWFsaXphdGlvbl9pZFBLBgYsAAAAAAAAAB4DLQAAAAAAAAAAABgAAAAAAAAAGAAAAAAAAAADBgAAAAAAAPgJAgAAAAAAUEsGBwAAAAD7DwIAAAAAAAEAAABQSwUGAAAAABgAGAADBgAA+AkCAAAA'

EQ_blob=base64.b64decode(EQ_CHECKPOINT_B64)
assert hashlib.sha256(EQ_blob).hexdigest()==EQ_CHECKPOINT_SHA
EQ_prior=torch.load(io.BytesIO(EQ_blob),map_location='cpu',weights_only=True)
assert EQ_prior['identity']==EQ_SOURCE_IDENTITY and PH==EQ_SOURCE_BANK and manifest==EQ_SOURCE_MANIFEST
assert set(EQ_SOURCE_SPLIT['fit']+EQ_SOURCE_SPLIT['calibration'])==set(parts['fit']+parts['calibration'])
assert set(EQ_SOURCE_SPLIT['validation'])==set(parts['validation']) and set(EQ_SOURCE_SPLIT['test_reserved'])==set(GROUPS['test'])
M2_SOURCE_IDENTITY='8ec1559dcdff08efe7b94f6d42789d1040dda7a5840404b8ea3919141fc5527b'
M2_SOURCE_BANK='886715785924c333616d6320ce5ec132fed445ba7d037b93326fd770ff116480'
M2_SOURCE_MANIFEST={'numpy_version': '2.1.3', 'scipy_version': '1.16.3', 'dataset': 'Restoration64', 'seed': 20261211, 'source_url': 'https://zenodo.org/records/10072001/files/audio.zip?download=1', 'source_md5': '2126b8facfe9468cf806c6154e09bbe5', 'tracks': 64, 'plan_cases': 384, 'generator_sha256': '851b88705e838fdf165088f4538fbd2fa27381a2cc2defe8b53d839a3cc841c4', 'note': 'MP3-derived reference, not verified pristine master; source-ID and same-offset fingerprint dedup only; test held out from development'}
M2_SOURCE_SPLIT={'fit': ['song_002', 'song_003', 'song_008', 'song_010', 'song_012', 'song_013', 'song_014', 'song_018', 'song_021', 'song_022', 'song_023', 'song_026', 'song_027', 'song_028', 'song_029', 'song_031', 'song_033', 'song_034', 'song_036', 'song_037', 'song_038', 'song_039', 'song_043', 'song_044', 'song_046', 'song_047', 'song_053', 'song_056', 'song_060', 'song_062'], 'calibration': ['song_004', 'song_005', 'song_016', 'song_017', 'song_048', 'song_049', 'song_050', 'song_051', 'song_052', 'song_059'], 'validation': ['song_001', 'song_006', 'song_009', 'song_015', 'song_024', 'song_025', 'song_030', 'song_040', 'song_054', 'song_055', 'song_061', 'song_064'], 'test_reserved': ['song_007', 'song_011', 'song_019', 'song_020', 'song_032', 'song_035', 'song_041', 'song_042', 'song_045', 'song_057', 'song_058', 'song_063']}
M2_CHECKPOINT_SHA='6560acc7339ae91427dbbde98822e93fc9bf328ab1c55cf48ef9cdcf4a4036c8'
M2_CHECKPOINT_B64='UEsDBAAACAgAAAAAAAAAAAAAAAAAAAAAAAAaAAgAbWFzdGVyX2NvbnRyb2xsZXIvZGF0YS5wa2xGQgQAWlpaWoACfXEAKFgIAAAAaWRlbnRpdHlxAVhAAAAAOGVjMTU1OWRjZGZmMDhlZmU3Yjk0ZjZkNDI3ODlkMTA0MGRkYTdhNTg0MDQwNGI4ZWEzOTE5MTQxZmM1NTI3YnECWAUAAABzdGF0ZXEDY2NvbGxlY3Rpb25zCk9yZGVyZWREaWN0CnEEKVJxBShYDAAAAG5ldC4wLndlaWdodHEGY3RvcmNoLl91dGlscwpfcmVidWlsZF90ZW5zb3JfdjIKcQcoKFgHAAAAc3RvcmFnZXEIY3RvcmNoCkZsb2F0U3RvcmFnZQpxCVgBAAAAMHEKWAYAAABjdWRhOjBxC00gJXRxDFFLAEtgS2OGcQ1LY0sBhnEOiWgEKVJxD3RxEFJxEVgKAAAAbmV0LjAuYmlhc3ESaAcoKGgIaAlYAQAAADFxE1gGAAAAY3VkYTowcRRLYHRxFVFLAEtghXEWSwGFcReJaAQpUnEYdHEZUnEaWAwAAABuZXQuMi53ZWlnaHRxG2gHKChoCGgJWAEAAAAycRxYBgAAAGN1ZGE6MHEdTQAYdHEeUUsAS0BLYIZxH0tgSwGGcSCJaAQpUnEhdHEiUnEjWAoAAABuZXQuMi5iaWFzcSRoBygoaAhoCVgBAAAAM3ElWAYAAABjdWRhOjBxJktAdHEnUUsAS0CFcShLAYVxKYloBClScSp0cStScSxYDAAAAG5ldC40LndlaWdodHEtaAcoKGgIaAlYAQAAADRxLlgGAAAAY3VkYTowcS9NwAF0cTBRSwBLB0tAhnExS0BLAYZxMoloBClScTN0cTRScTVYCgAAAG5ldC40LmJpYXNxNmgHKChoCGgJWAEAAAA1cTdYBgAAAGN1ZGE6MHE4Swd0cTlRSwBLB4VxOksBhXE7iWgEKVJxPHRxPVJxPnV9cT9YCQAAAF9tZXRhZGF0YXFAaAQpUnFBKFgAAAAAcUJ9cUNYBwAAAHZlcnNpb25xREsBc1gDAAAAbmV0cUV9cUZoREsBc1gFAAAAbmV0LjBxR31xSGhESwFzWAUAAABuZXQuMXFJfXFKaERLAXNYBQAAAG5ldC4ycUt9cUxoREsBc1gFAAAAbmV0LjNxTX1xTmhESwFzWAUAAABuZXQuNHFPfXFQaERLAXN1c2JYAgAAAG11cVFoBygoaAhoCVgBAAAANnFSWAMAAABjcHVxU0tjdHFUUUsAS2OFcVVLAYVxVoloBClScVd0cVhScVlYAgAAAHNkcVpoBygoaAhoCVgBAAAAN3FbaFNLY3RxXFFLAEtjhXFdSwGFcV6JaAQpUnFfdHFgUnFhWAUAAABhbHBoYXFiRwAAAAAAAAAAWA0AAABmZWF0dXJlX25hbWVzcWNdcWQoWAcAAABsb2dfcm1zcWVYCAAAAGxvZ19wZWFrcWZYBQAAAGNyZXN0cWdYCgAAAHNpZGVfcmF0aW9xaFgNAAAAc2lkZV9mcmFjdGlvbnFpWAsAAABzdGVyZW9fY29ycnFqWAsAAABlbnZfcXVhbnRfMHFrWAsAAABlbnZfcXVhbnRfMXFsWAsAAABlbnZfcXVhbnRfMnFtWAsAAABlbnZfcXVhbnRfM3FuWAsAAABlbnZfcXVhbnRfNHFvWAsAAABlbnZfcXVhbnRfNXFwWAcAAABlbnZfc3RkcXFYCgAAAGVudl9kaWZmXzBxclgKAAAAZW52X2RpZmZfMXFzWAoAAABlbnZfZGlmZl8ycXRYBgAAAGVudl9jdnF1WAsAAABuZWFyX3BlYWtfMHF2WAsAAABuZWFyX3BlYWtfMXF3WAsAAABuZWFyX3BlYWtfMnF4WAsAAABuZWFyX3BlYWtfM3F5WAsAAABuZWFyX3BlYWtfNHF6WA4AAABmbGF0X25lYXJfcGVha3F7WA0AAAB6ZXJvX2ZyYWN0aW9ucXxYBQAAAGJhbmQwcX1YCQAAAGJhbmRfcTBfMHF+WAkAAABiYW5kX3EwXzFxf1gJAAAAYmFuZF9xMF8ycYBYBQAAAGJhbmQxcYFYCQAAAGJhbmRfcTFfMHGCWAkAAABiYW5kX3ExXzFxg1gJAAAAYmFuZF9xMV8ycYRYBQAAAGJhbmQycYVYCQAAAGJhbmRfcTJfMHGGWAkAAABiYW5kX3EyXzFxh1gJAAAAYmFuZF9xMl8ycYhYBQAAAGJhbmQzcYlYCQAAAGJhbmRfcTNfMHGKWAkAAABiYW5kX3EzXzFxi1gJAAAAYmFuZF9xM18ycYxYBQAAAGJhbmQ0cY1YCQAAAGJhbmRfcTRfMHGOWAkAAABiYW5kX3E0XzFxj1gJAAAAYmFuZF9xNF8ycZBYBQAAAGJhbmQ1cZFYCQAAAGJhbmRfcTVfMHGSWAkAAABiYW5kX3E1XzFxk1gJAAAAYmFuZF9xNV8ycZRYBQAAAGJhbmQ2cZVYCQAAAGJhbmRfcTZfMHGWWAkAAABiYW5kX3E2XzFxl1gJAAAAYmFuZF9xNl8ycZhYBQAAAGJhbmQ3cZlYCQAAAGJhbmRfcTdfMHGaWAkAAABiYW5kX3E3XzFxm1gJAAAAYmFuZF9xN18ycZxYBQAAAGJhbmQ4cZ1YCQAAAGJhbmRfcThfMHGeWAkAAABiYW5kX3E4XzFxn1gJAAAAYmFuZF9xOF8ycaBYBQAAAGJhbmQ5caFYCQAAAGJhbmRfcTlfMHGiWAkAAABiYW5kX3E5XzFxo1gJAAAAYmFuZF9xOV8ycaRYBgAAAGJhbmQxMHGlWAoAAABiYW5kX3ExMF8wcaZYCgAAAGJhbmRfcTEwXzFxp1gKAAAAYmFuZF9xMTBfMnGoWAYAAABiYW5kMTFxqVgKAAAAYmFuZF9xMTFfMHGqWAoAAABiYW5kX3ExMV8xcatYCgAAAGJhbmRfcTExXzJxrFgGAAAAYmFuZDEyca1YCgAAAGJhbmRfcTEyXzBxrlgKAAAAYmFuZF9xMTJfMXGvWAoAAABiYW5kX3ExMl8ycbBYBgAAAGJhbmQxM3GxWAoAAABiYW5kX3ExM18wcbJYCgAAAGJhbmRfcTEzXzFxs1gKAAAAYmFuZF9xMTNfMnG0WAYAAABiYW5kMTRxtVgKAAAAYmFuZF9xMTRfMHG2WAoAAABiYW5kX3ExNF8xcbdYCgAAAGJhbmRfcTE0XzJxuFgKAAAAZmxhdG5lc3NfMHG5WAoAAABmbGF0bmVzc18xcbpYCgAAAGZsYXRuZXNzXzJxu1gKAAAAY2VudHJvaWRfMHG8WAoAAABjZW50cm9pZF8xcb1YCgAAAGNlbnRyb2lkXzJxvlgGAAAAZmx1eF8wcb9YBgAAAGZsdXhfMXHAWAYAAABmbHV4XzJxwVgGAAAAZmx1eF8zccJYBAAAAG1vZDBxw1gEAAAAbW9kMXHEWAQAAABtb2QyccVYBAAAAG1vZDNxxlgEAAAAbW9kNHHHZXUuUEsHCFDhWvwNCgAADQoAAFBLAwQAAAgIAAAAAAAAAAAAAAAAAAAAAAAAIQAkAG1hc3Rlcl9jb250cm9sbGVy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'

M2_blob=base64.b64decode(M2_CHECKPOINT_B64)
assert hashlib.sha256(M2_blob).hexdigest()==M2_CHECKPOINT_SHA
M2_prior=torch.load(io.BytesIO(M2_blob),map_location='cpu',weights_only=True)
assert M2_prior['identity']==M2_SOURCE_IDENTITY and PH==M2_SOURCE_BANK and manifest==M2_SOURCE_MANIFEST
assert set(M2_SOURCE_SPLIT['fit']+M2_SOURCE_SPLIT['calibration'])==set(parts['fit']+parts['calibration'])
assert set(M2_SOURCE_SPLIT['validation'])==set(parts['validation']) and set(M2_SOURCE_SPLIT['test_reserved'])==set(GROUPS['test'])

# Frozen EQ architecture and inference copied from the original EQ1 implementation.
NFFT=4096;EHOP=1024;EW=torch.hann_window(NFFT,device=DEVICE)
def interp_weights(b):
 # Partition of unity on log-frequency grid, shared stereo gains.
 f=np.maximum(np.fft.rfftfreq(NFFT,1/SR),40.);c=np.geomspace(40,SR/2,b);w=np.stack([np.interp(np.log(f),np.log(c),np.eye(b)[j]) for j in range(b)],axis=1)
 assert np.allclose(w.sum(1),1.) and w.sum(0).min()>0
 return torch.tensor(w,dtype=torch.float32,device=DEVICE)
def getz(a):return torch.stft(a,NFFT,EHOP,window=EW,return_complex=True)
def band_db(z,w,local):
 p=z.abs().square().mean(0);b=(w.T@p)/w.sum(0)[:,None]
 if local:b=F.avg_pool1d(b[None],9,1,4,count_include_pad=False)[0].T
 else:b=b.mean(1)[None]
 return 10*torch.log10(b.clamp_min(1e-9))
def eqfeat(db):
 level=db.mean(-1,keepdim=True);return torch.cat([(db-level)/30,level/60],-1).clamp(-6,6)
class EQNet(nn.Module):
 def __init__(self,b):
  super().__init__();self.net=nn.Sequential(nn.Linear(b+1,96),nn.SiLU(),nn.Linear(96,64),nn.SiLU(),nn.Linear(64,b));nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
 def forward(self,x):return 12*torch.tanh(self.net(x))
@torch.no_grad()
def eq_predict(net,x,w,local,alpha=1.):
 z=getz(torch.from_numpy(x).to(DEVICE));db=band_db(z,w,local);gain=net(eqfeat(db))*alpha
 # Low-energy bins are not blindly boosted; limit unsupported bands by observed relative energy.
 available=((db-db.max(-1,keepdim=True).values+70)/30).clamp(0,1);gain=torch.where(gain>0,gain*available,gain)
 if local:gain=F.avg_pool1d(gain.T[None],9,1,4,count_include_pad=False)[0].T
 smooth=w@gain.T; y=torch.istft(z*10**(smooth[None]/20),NFFT,EHOP,window=EW,length=x.shape[-1]);return checked(y.cpu().numpy(),x)

# Frozen M1 controller architecture and DSP implementation.
class MasterNet(nn.Module):
 def __init__(self,d):
  super().__init__();self.net=nn.Sequential(nn.Linear(d,96),nn.SiLU(),nn.Linear(96,64),nn.SiLU(),nn.Linear(64,7));nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
 def forward(self,x):return torch.tanh(self.net(x))*torch.tensor([6.,.5,3.,6.,4.,4.,4.],device=x.device)
def envelope(x,win):
 # Pool stereo-linked RMS on 10ms blocks; smooth at frame rate, interpolate later.
 n=x.shape[-1];pad=(-n)%441;v=F.pad(x,(0,pad)).reshape(x.shape[0],2,-1,441).square().mean((1,3)).clamp_min(1e-10).sqrt();return F.avg_pool1d(v[:,None],win,1,win//2,count_include_pad=False)[:,0]
def dsp_controls(x,p):
 n=x.shape[-1];fast=envelope(x,3);slow=envelope(x,31);ref=slow.mean(-1,keepdim=True).clamp_min(1e-5)
 shape=(20*torch.log10(slow/ref)).clamp(-18,18)*p[:,1:2];trans=(20*torch.log10(fast/slow.clamp_min(1e-5))/12).clamp(-1,1)*p[:,2:3];gdb=(shape+trans+p[:,0:1]).clamp(-12,12)
 y=x*10**(F.interpolate(gdb[:,None],size=n,mode='linear',align_corners=False)/20)
 mid=y.mean(1);side=(y[:,0]-y[:,1])*.5*10**(p[:,3:4]/20);y=torch.stack([mid+side,mid-side],1)
 f=torch.fft.rfftfreq(n,1/SR,device=x.device);low=1-torch.sigmoid((torch.log(f.clamp_min(1))-math.log(250))/.4);high=torch.sigmoid((torch.log(f.clamp_min(1))-math.log(4000))/.4);midw=1-low-high
 db=p[:,4:5]*low+p[:,5:6]*midw+p[:,6:7]*high
 return torch.fft.irfft(torch.fft.rfft(y)*10**(db[:,None]/20),n=n)

assert EQ_prior['fft']==NFFT and EQ_prior['hop']==EHOP
D028_EQ={}
for n,b,local in [('EQ32',32,False),('EQ_TF32',32,True)]:
    net=EQNet(b).to(DEVICE);net.load_state_dict(EQ_prior['models'][n],strict=True);net.eval().requires_grad_(False)
    D028_EQ[n]=(net,interp_weights(b),local)
assert M2_prior['feature_names']==FEATURE_NAMES and M2_prior['mu'].shape==M2_prior['sd'].shape==(99,)
assert torch.isfinite(M2_prior['mu']).all() and (M2_prior['sd']>0).all()
MASTER_NET=MasterNet(99).to(DEVICE);MASTER_NET.load_state_dict(M2_prior['state'],strict=True);MASTER_NET.eval().requires_grad_(False)
MASTER_MU=M2_prior['mu'].to(DEVICE);MASTER_SD=M2_prior['sd'].to(DEVICE)
@torch.no_grad()
def d028_eq(x,name,alpha=1.):
    net,w,local=D028_EQ[name]
    return eq_predict(net,x,w,local,alpha)
@torch.no_grad()
def d028_master(x,alpha=1.,group='ALL'):
    f=torch.as_tensor(router_features(x).astype(np.float32)[None],device=DEVICE)
    p=MASTER_NET(((f-MASTER_MU)/MASTER_SD).clamp(-8,8))*alpha
    if group=='LEVEL_DYN':p[:,3:]=0
    elif group!='ALL':raise ValueError(group)
    return checked(dsp_controls(torch.from_numpy(x[None]).to(DEVICE),p)[0].cpu().numpy(),x)
def d028_level(x):
    db=float(np.clip(-18-20*np.log10(max(rms_np(x),EPS)),-24,24))
    return checked(x*10**(db/20),x)
def eq_blend(x,a=1.):
    return checked(.5*d028_eq(x,'EQ32',a)+.5*d028_eq(x,'EQ_TF32',a),x)
def integrated(x,g,c):
    # The API contains only observed audio and audio-derived predictions, never labels, GT, case ID or route selection.
    eq=d028_eq(x,'EQ32');tf=d028_eq(x,'EQ_TF32')
    e=checked(.5*(eq+tf),x)
    raw=d028_master(x+.30*(eq-x)+.20*(tf-x)+.25*(c['WRP_FREQ']-x)+.25*(c['WRP_KVAE_ONLY']-x),.5)
    mid=x+.50*(g['GLOBAL50_GENERIC']-x)+.25*(c['WRP_FREQ']-x)
    spec=x+.35*(g['CLIP_LOCKED']-x)+.35*(g['ROOM_LOCKED']-x)+.30*(e-x)
    return dict(EQ32=eq,EQ_TF32=tf,M2_ALL=d028_master(x),M2_LEVEL_DYN=d028_master(x,group='LEVEL_DYN'),GAIN_EXTENDED=d028_level(x),
        D028_EQ_BLEND=e,D028_EQ_M2=d028_master(e),D028_EQ_M2_HALF=d028_master(x+.5*(e-x),.5),
        D028_WRP_EQ_M2=d028_master(eq_blend(x+.50*(c['WRP_FREQ']-x)+.25*(c['WRP_KVAE_ONLY']-x),.75),.75),
        D028_FLOW_EQ_M2=d028_master(eq_blend(mid,.5),.5),
        D028_STACK_RAW=raw,D028_STACK_SAFE=safe(x,raw),D028_STACK_RELAXED=safe(x,raw,12.,1.5),
        D028_STACK_MILD=x+.5*(raw-x),D028_SPECIALIST_STACK=d028_master(spec,.5),
        D028_STACK_LEVEL=d028_level(raw))
# In-worker GPU canary tests real checkpoint inference, shape, finite output, and identity behavior.
with heartbeat('EQ/M2 integration preflight'):
    _tt=np.arange(2*SR,dtype=np.float32)/SR
    _xx=np.stack([.1*np.sin(2*np.pi*220*_tt),.09*np.sin(2*np.pi*330*_tt)]).astype(np.float32)
    _out=integrated(_xx,{k:_xx for k in ['GLOBAL50_GENERIC','CLIP_LOCKED','ROOM_LOCKED']},{k:_xx for k in ['WRP_FREQ','WRP_KVAE_ONLY']})
    assert len(_out)==16 and all(v.shape==_xx.shape and np.isfinite(v).all() for v in _out.values())
    del _tt,_xx,_out
    print('[EQ/M2 FROZEN INTEGRATION PASS]',EQ_CHECKPOINT_SHA,M2_CHECKPOINT_SHA,flush=True)

def dsp(x,k,strength):
 x=x.copy();a=float(strength)
 if a==0 or k=='clean':return x
 if k=='volume':y=x*10**(a/20)
 elif k=='destereo':
  m=x.mean(0);side=(x[0]-x[1])*.5*(1+a);y=np.stack([m+side,m-side])
 elif k in ('brightness','darkness','clarity','muddiness'):
  typ,hz=('bandpass',[250,700]) if k=='muddiness' else ('highpass',4000);gain= -a if k in ('brightness','muddiness') else a;y=x+(10**(gain/20)-1)*filt(x,typ,hz)
 elif k in ('compression','punch'):
  env=np.sqrt(ndimage.uniform_filter1d(np.mean(x*x,axis=0),size=int(SR*(.025 if k=='compression' else .003))).clip(0)+1e-10);ref=np.quantile(env,.6) if k=='compression' else ndimage.uniform_filter1d(env,size=int(.08*SR));y=x*np.clip((env/np.maximum(ref,1e-5))**a,1,4)
 elif k=='clipping':
  y=x.copy()
  for ch in range(2):
   v=x[ch];peak=np.max(np.abs(v));mask=(np.abs(v)>=peak*(1-1e-6));idx=np.arange(len(v));good=~mask
   if good.sum()>2:y[ch,mask]=np.interp(idx[mask],idx[good],v[good]);y[ch,mask]+=a*(v[mask]-y[ch,mask]) # interpolate conservative; no claim exact recovery
 elif k=='small_room':
  # simple late-tail attenuation proxy, not blind inverse filtering
  env=np.sqrt(ndimage.uniform_filter1d(np.mean(x*x,axis=0),size=int(.02*SR)).clip(0)+1e-10);slow=ndimage.uniform_filter1d(env,size=int(.15*SR));y=x*np.clip((env/np.maximum(slow,1e-5))**a,.5,1)
 elif k=='mono':
  m=x.mean(0);side=a*filt(m,'highpass',1200);side=np.roll(side,53);side[:53]=0;y=np.stack([m+side,m-side])
 elif k=='mixed3':y=dsp(dsp(dsp(x,'volume',a*12),'destereo',a),'clipping',min(a,.75))
 else:raise ValueError(k)
 return (y*min(1.,.999/max(float(np.abs(y).max()),EPS))).astype(np.float32)

DSP_ORIGINAL_STRENGTH={'brightness':6.,'clarity':9.,'clean':0.,'clipping':0.,'compression':1.,'darkness':4.,'destereo':4.,'mixed3':1.,'mono':0.,'muddiness':6.,'punch':1.,'small_room':.6,'volume':36.}
def dsp_task_known_ext(x30,kind,ys):
 x=center(x30)
 if kind in DSP_ORIGINAL_STRENGTH:return checked(center(dsp(x30,kind,DSP_ORIGINAL_STRENGTH[kind])),x)
 if kind in ('airiness','boominess','warmth','vocals'):
  lo,hi=BAND22[kind];return checked(center(x30+(10**(6/20)-1)*smooth_band(x30,lo,hi)),x)
 if kind in ('xband','microphone'):return x.copy() # Unknown response: explicitly conservative bypass.
 if kind in REVERB22:return checked(ys['WPE_LONG25'],x) # Pure WPE 25% correction.
 raise ValueError(kind)

def decide_engine(x30,z=None,generic=None,oof_method=None):
    """Build both endpoints using only the degraded audio. Fit cross-predictions never enter validation."""
    x=center(x30)
    features=router_features(x)[None,:]
    assert FEATURE_NAMES==router['features'] and features.shape==(1,99)
    if oof_method is None:
        ix,b,rr=infer_numeric(router,features)
        pick=router['names'][ix[0]]
    else:
        assert BENCH=='B20' and oof_method in router['names']
        pick=oof_method
    assert pick!='COPY' and 'KNOWN' not in pick and 'SPECIFIC' not in pick
    needed=['E0_GENERIC',DSP,'GLOBAL50_GENERIC','RESIDUAL25','ROOM_LOCKED','CLIP_LOCKED','WPE_LONG25']
    if BENCH=='C1':needed.extend(['CLIP_LOCKED','ROOM_LOCKED'])
    if pick.startswith('SAFE_') and pick not in K_LIST:needed.append(pick[5:])
    g=blind_pool(x30,z,generic,requested=needed)
    c=codec_candidates(x)
    fixed=safe(x,g[DSP]+.25*(g['GLOBAL50_GENERIC']-x))
    wrp=safe(x,g[DSP]+.25*(c['WRP_ADAPT']-x))
    if pick==DSP:anchor=g[DSP]
    elif pick=='HYBRID_FIXED_BLIND':anchor=fixed
    elif pick=='HYBRID_WRP_BLIND25':anchor=wrp
    elif pick=='KVAE_NATIVE4':anchor=c[pick]
    elif pick in K_LIST:anchor=safe(x,c[pick[5:]])
    elif pick.startswith('SAFE_'):anchor=safe(x,g[pick[5:]])
    else:raise AssertionError(pick)
    detail=dict(route=pick,route_mode='fit_cross_prediction' if oof_method is not None else 'frozen')
    out=dict(B19=anchor,HYBRID_WRP_BLIND25=wrp,DSP_ADAPTIVE=g[DSP])
    if BENCH=='B20':
        out.update(E0_GENERIC=g['E0_GENERIC'],HYBRID_FIXED_BLIND=fixed)
        for key,alpha in zip(FUSION[1:3],ALPHAS[1:3]):out[key]=blend(anchor,wrp,alpha)
        j,_,_=infer_numeric(b20['fusion'],features)
        out['B20']=blend(anchor,wrp,ALPHAS[int(j[0])])
        out.update({k:g[k] for k in ['GLOBAL50_GENERIC','RESIDUAL25','ROOM_LOCKED','CLIP_LOCKED','WPE_LONG25']})
        out.update({k:c[k] for k in ['WRP_FREQ','WRP_ADAPT','WRP_KVAE_ONLY']})
        out.update(integrated(x,g,c))
        for k in ('WRP_FREQ','WRP_KVAE_ONLY','GLOBAL50_GENERIC','ROOM_LOCKED'):out['SAFE_'+k]=safe(x,out[k])
    else:
        idx,_,_=infer_numeric(fusion,features)
        alpha=ALPHAS[int(idx[0])]
        detail.update(alpha=alpha)
        out.update(E0_GENERIC_30=g['E0_GENERIC'],HYBRID_FIXED_30=fixed,B20=blend(anchor,wrp,alpha))
        out['HYBRID_SPECIALISTS_30']=safe(x,fixed+.25*(g['CLIP_LOCKED']-x)+.25*(g['ROOM_LOCKED']-x))
        short=x30.copy();short[:,:10*SR]=0;short[:,20*SR:]=0
        t=blind_pool(short,requested=['GLOBAL50_GENERIC',DSP])
        out['HYBRID_FIXED_PAD10']=safe(x,t[DSP]+.25*(t['GLOBAL50_GENERIC']-x))
    return {m:checked(v,x) for m,v in out.items()},features[0],detail

def blend(a,b,w):
    if w==0.:return a
    if w==1.:return b
    return checked((1.-w)*a+w*b,a)

def restore_continuous(x):
    decisions=[]
    def one(start):
        q,_,log=decide_engine(context30(x,start))
        decisions.append(dict(start_s=start,**log))
        return q
    result=ola90(x,one)
    assert len(decisions)==11
    result['COPY']=x
    for m,dest in MASTER_MAP.items():
        if m!='GT':result[dest]=fixed_master(result[m])
    return result,decisions

# A source can be present in both a working directory and a restored input. Accept only the checked generation.
def validate_waveforms(r,g,x):
    h=[waveform_hash(x),waveform_hash(g)]
    assert h==EXPECTED_WAVEFORMS[r['cache_id']],('Reference or input does not match the pinned replay',r['case'],h,EXPECTED_WAVEFORMS[r['cache_id']],'Check AIR member, generator, scipy and data version. No unpaired estimates will be used.')
    return dict(input_sha256=h[0],reference_sha256=h[1])

def get_example(r,latent=True):
    if BENCH=='C1':
        g,x,p=c0_audio(r)
        return g,x,p,None,'MATCHED_C0'
    if r['source']=='BANK':
        if latent:
            g,x,p,a,_,status=cache_case(r)
        else:
            g,x,p,_,_,status=audited_bank_input(r);a=None
    else:
        g,x,p=new_case(r);a=None;status=r['source']
    return g,x,p,a,status


@torch.no_grad()
def master_mask(x,alpha,mask):
    f=torch.as_tensor(router_features(x).astype(np.float32)[None],device=DEVICE)
    p=MASTER_NET(((f-MASTER_MU)/MASTER_SD).clamp(-8,8))*alpha
    p=p*torch.tensor(mask,device=DEVICE,dtype=p.dtype)
    return checked(dsp_controls(torch.from_numpy(x[None]).to(DEVICE),p)[0].cpu().numpy(),x)
def eq_mix(x,e,a): return checked(x+a*(e-x),x)
def mid_delta(y,x): 
    m,s=mid_side(y-x)
    return from_ms(m,np.zeros_like(s))
def side_delta(y,x):
    m,s=mid_side(y-x)
    return from_ms(np.zeros_like(m),s)
def prompt_conditions(kind):
    # Real AIR is an extension, not necessarily in the inherited ResearchBank prompt map.
    correct=PROMPTS.get(kind,'Reduce excessive room reverberation.' if kind=='real_rir' else None)
    assert isinstance(correct,str) and correct
    wrong='Restore the track volume to a natural level.' if kind!='volume' else 'Reduce excessive room reverberation.'
    assert wrong!=correct,(kind,wrong)
    return dict(E0_EMPTY='',E0_CORRECT=correct,E0_WRONG=wrong)
def new_methods(x30,z=None,generic=None,kind=None):
    x=center(x30); e=eq_blend(x); h=eq_mix(x,e,.5); full=d028_master(e); half=d028_master(h,.5)
    gp=blind_pool(x30,z,generic,requested=['E0_GENERIC']+(['RESIDUAL25'] if EXP=='D028C' else ['ROOM_LOCKED','WPE_LONG25','CLIP_LOCKED'] if EXP=='D028D' else []))
    out=dict(COPY=x,E0_GENERIC=gp['E0_GENERIC'],D028_EQ_M2=full,D028_EQ_M2_HALF=half)
    if EXP=='D028B':
        out.update(EQ_BLEND=e,EQ25_M2_75=d028_master(eq_mix(x,e,.25),.75),EQ75_M2_25=d028_master(eq_mix(x,e,.75),.25),EQ75_M2_75=d028_master(eq_mix(x,e,.75),.75),EQ100_LEVEL_DYN=d028_master(e,1.,'LEVEL_DYN'),EQ50_LEVEL_DYN=d028_master(h,1.,'LEVEL_DYN'),EQ50_M2_NODUP=master_mask(h,1.,[1,1,1,1,0,0,0]),M2_FIRST_EQ50=eq_mix((m:=d028_master(x)),eq_blend(m),.5))
    elif EXP=='D028C':
        c=codec_candidates(x);w=c['WRP_FREQ'];v=c['WRP_KVAE_ONLY'];r=gp['RESIDUAL25']
        # Stereo-linked envelope transfer: do not import the donor waveform or phase.
        env=lambda a:np.sqrt(ndimage.uniform_filter1d(np.mean(a*a,axis=0),size=1323).clip(0)+1e-10)
        gain=np.clip(env(w)/env(x),.5,2.)
        out.update(WRP_FREQ=w,WRP_KVAE_ONLY=v,RESIDUAL25=r,
             WRP_EQ_HALF=d028_master(eq_blend(x+.5*(w-x),.5),.5),
             WRP_EQ_MILD=d028_master(eq_blend(x+.25*(w-x)+.25*(v-x),.5),.5),
             WRP_MID_PROJ=checked(half+.35*mid_delta(w,x),x),
             WRP_SIDE_PROJ=checked(half+.50*side_delta(v,x),x),
             WRP_ENVELOPE_PROJ=checked(half*np.sqrt(gain)[None,:],x),
             RESIDUAL_EQ_HALF=checked(half+.5*(r-x),x))
    elif EXP=='D028D':
        r=gp['ROOM_LOCKED'];w=gp['WPE_LONG25'];c=gp['CLIP_LOCKED']
        out.update(ROOM_LOCKED=r,WPE_LONG25=w,CLIP_LOCKED=c,
            ROOM_EQ25=d028_master(eq_blend(x+.25*(r-x),.5),.5),
            ROOM_EQ50=d028_master(eq_blend(x+.5*(r-x),.5),.5),
            ROOM_POST_EQ=checked(half+.5*(r-x),x),
            ROOM_SIDE_PROTECT=checked(half+.5*mid_delta(r,x),x),
            ROOM_CLIP_EQ=checked(half+.35*(r-x)+.35*(c-x),x),
            SIDE_WPE_EQ=checked(half+.5*side_delta(w,x),x),
            SPECIALIST_MILD=checked(half+.25*(w-x)+.25*(c-x),x))
    elif EXP=='D028F':
        assert kind in PAPER19
        if z is None:z=encode_native(x30)
        # Pair each correct instruction to a deterministic instruction from a different family.
        prompts=prompt_conditions(kind)
        for name,prompt in prompts.items():
            out[name]=render_latent(flow(z,duration=30,prompt=prompt,native=True))
    return {k:checked(y,x) for k,y in out.items()}
def new_long(x):
    def one(start):
        x30=context30(x,start);a=center(x30);e=eq_blend(a);h=eq_mix(a,e,.5)
        return dict(E0_GENERIC=blind_pool(x30,requested=['E0_GENERIC'])['E0_GENERIC'],D028_EQ_M2=d028_master(e),D028_EQ_M2_HALF=d028_master(h,.5),eq=e,half=h)
    out=ola90(x,one);e=out.pop('eq');h=out.pop('half')
    raw=eq_blend(x);mid=eq_mix(x,raw,.5)
    out.update(COPY=x,EQ_M2_FULLTRACK=d028_master(raw),EQ_M2_HALF_FULLTRACK=d028_master(mid,.5),EQ_M2_OLA_GLOBAL_M2=d028_master(e),EQ_M2_HALF_OLA_GLOBAL_M2=d028_master(h,.5))
    return out

def generate_example(r):
    if EXP=='D028E':
        g,x,params=c0_audio(r);stamp=dict(input_sha256=waveform_hash(x),reference_sha256=waveform_hash(g))
        ys=new_long(x);status='NEW_90S_VALIDATION'
        features=router_features(x[:,40*SR:50*SR])
    else:
        g0,x0,params,cache,status=get_example(r);stamp=validate_waveforms(r,g0,x0)
        z=generic=None
        if cache is not None:z=cache['initial'].to(DEVICE);generic=cache['final_generic'].to(DEVICE)
        ys=new_methods(x0,z,generic,r['kind'] if EXP=='D028F' else None)
        g=center(g0);x=center(x0);features=router_features(x)
    ys['GT']=g
    assert set(ys)==set(OUTPUTS) and all(v.shape==g.shape and np.isfinite(v).all() for v in ys.values())
    log=dict(start_s=10,route='FIXED_NO_ROUTER')
    if EXP=='D028F':log.update(prompt_conditions(r['kind']),E0_GENERIC=GENERIC_PROMPT)
    return ys,g,x,params,stamp,status,features.tolist(),[log]

def measure(r,ys,g,x,params,stamp,status):
    gf=profile19(g);inputerr=errors19(profile19(x),gf)
    memo={};res=[]
    if False:mg=ys['GT_MASTER_FIXED'];mgf=profile19(mg)
    for name,y in ys.items():
        h=waveform_hash(y)
        if h not in memo:
            profile=profile19(y)
            m=errors19(profile,gf)
            mse=float(np.mean(np.square(y-g,dtype=np.float64)))
            m.update(MSE=mse,NMSE=mse/max(float(np.mean(np.square(g,dtype=np.float64))),EPS))
            k='destereo' if r['kind']=='mono' else r['kind']
            m['paper_task_error']=m.get('p19_'+k,float('nan'))
            m['paper_input_error']=inputerr.get('p19_'+k,float('nan'))
            m['unchanged_audio']=int(np.array_equal(y,x))
            m['sample_peak']=float(np.abs(y).max())
            m['overrange_fraction']=float(np.mean(np.abs(y)>1.))
            m['relative_residual_rms']=float(rms_np(y-x)/max(rms_np(x),EPS))
            if r['partition']=='validation':
                if EXP=='D028E':
                    chunks=[calc(y[:,j:j+10*SR],g[:,j:j+10*SR]) for j in range(0,90*SR,10*SR)]
                    for key in ('MR_STFT','LSD_dB','Mel_SSIM','SI_SDR','SI_SDR_centered'):
                        m[key]=float(np.mean([a[key] for a in chunks]))
                    m.update(seam_metrics(y,g))
                    m.update(additional(y,g,x,r['kind'],params.get(r['kind'],{})))
                    m['Mel_KL']=float(np.mean([mel_kl(y[:,j:j+10*SR],g[:,j:j+10*SR]) for j in range(0,90*SR,10*SR)]))
                else:
                    m.update(calc(y,g));m.update(additional(y,g,x,r['kind'],params));m['Mel_KL']=mel_kl(y,g)
                m.update(extra(y,g))
                m['delivery_lufs_error']=abs(m['LUFS']-TARGET_LUFS)
                m['peak_pass']=float(m['true_peak_dBTP']<=CEILING+.05)
            memo[h]=(m,profile)
        m,profile=memo[h]
        added={}
        if BENCH=='C1' and name.endswith('_MASTER_FIXED'):
            added={'master_ref_NMSE':float(np.mean(np.square(y-mg,dtype=np.float64))/max(np.mean(np.square(mg,dtype=np.float64)),EPS)),**{'master_ref_'+k:v for k,v in errors19(profile,mgf).items()}}
        res.append(dict(cache_id=r['cache_id'],case=r['case'],track=r['track'],kind=r['kind'],partition=r['partition'],source=r['source'],input_provenance=status,method=name,output_sha256=h,**stamp,**m,**added))
    return res

def store_audio(r,ys):
    cid=r['cache_id'];files={};demo=[]
    def put(rel,wave,format_,subtype):
        dest=OUT/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        tmp=dest.with_suffix('.part')
        sf.write(tmp,wave,SR,format=format_,subtype=subtype)
        os.replace(tmp,dest);files[rel]=sha(dest)
    if cid in score_ids:
        for m,y in ys.items():
            a=y[:,40*SR:50*SR] if EXP=='D028E' else y
            assert a.shape==(2,10*SR)
            put('score_audio/'+cid+'__'+m+'.wav',a.mean(0),'WAV','FLOAT')
    if cid in demo_ids:
        # Labeled stereo listening; common attenuation only, no per-method loudness matching.
        clips={m:(ys[m][:,35*SR:55*SR] if EXP=='D028E' else ys[m]) for m in RAW}
        lu={k:loudness(v) for k,v in clips.items()}
        peak={k:float(np.max(np.abs(v))) for k,v in clips.items()}
        common_gain=min(0.,-1.-20*np.log10(max(max(peak.values()),EPS)));target=None
        group=r['track']+'__'+r['kind']+'__'+cid[:8]
        for k,a in clips.items():
            change=common_gain
            q=a*10**(change/20)
            assert np.max(np.abs(q))<=1.
            rel='listening/'+group+'/'+k+'.flac'
            put(rel,q.T,'FLAC','PCM_16')
            demo.append(dict(path=rel,method=k,kind=r['kind'],track=r['track'],cache_id=cid,seconds=('35-55' if EXP=='D028E' else '10-20 of context'),source_lufs=lu[k],gain_db=change,target_lufs=(lu[k]+change if np.isfinite(lu[k]) else None),common_attenuation_db=common_gain,sha256=files[rel]))
    return files,demo

def validate_unit(u,r):
    cid=r['cache_id']
    assert u['identity']==identity_token and u['feature_names']==FEATURE_NAMES==router['features']
    assert len(u['features'])==99 and np.isfinite(u['features']).all()
    assert len(u['decisions'])==1 and u['decisions'][0]['route']=='FIXED_NO_ROUTER'
    assert len(u['rows'])==len(OUTPUTS) and set(x['method'] for x in u['rows'])==set(OUTPUTS)
    for a in u['rows']:
        assert a['cache_id']==cid and a['partition']==r['partition'] and a['kind']==r['kind'] and a['track']==r['track']
        assert all(np.isfinite(a[k]) for k in P19+['MSE','NMSE'])
        if EXP!='D028E':assert [a['input_sha256'],a['reference_sha256']]==EXPECTED_WAVEFORMS[cid]
        else:assert all(len(a[k])==64 and a[k]==u['rows'][0][k] for k in ('input_sha256','reference_sha256'))
        if r['partition']=='validation':assert all(np.isfinite(a[k]) for k in ('MR_STFT','Mel_SSIM','LSD_dB'))
    expected={'score_audio/'+cid+'__'+m+'.wav' for m in OUTPUTS} if cid in score_ids else set()
    if cid in demo_ids:
        assert len(u['demo'])==len(RAW) and {a['method'] for a in u['demo']}==set(RAW)
        expected|={a['path'] for a in u['demo']}
    assert set(u['audio_sha256'])==expected
    for n in expected:
        durable_path(n)
        assert (OUT/n).is_file() and sha(OUT/n)==u['audio_sha256'][n],('Audio mismatch',n)
    return sorted(expected)

def read_unit(path,r):
    a=readj(path)
    assert a['checksum']==digest(a['unit'])
    return a['unit']

def process_unit(r):
    cid=r['cache_id'];path=OUT/'units'/(cid+'.json')
    if path.is_file():
        try:
            u=read_unit(path,r)
            files=validate_unit(u,r)
            if EXP=='D028E':
                g,x,_=c0_audio(r);assert [waveform_hash(x),waveform_hash(g)]==[u['rows'][0]['input_sha256'],u['rows'][0]['reference_sha256']];del g,x
            return u,files,'REUSED'
        except (ValueError,OSError,AssertionError,KeyError,TypeError) as e:
            print('[REDO DAMAGED UNIT ONLY]',cid,repr(e),flush=True)
    ys,g,x,params,stamp,status,feat,log=generate_example(r)
    metrics=measure(r,ys,g,x,params,stamp,status)
    files,demos=store_audio(r,ys)
    u=dict(identity=identity_token,feature_names=FEATURE_NAMES,features=feat,decisions=log,rows=metrics,audio_sha256=files,demo=demos)
    names=validate_unit(u,r)
    js('units/'+cid+'.json',dict(unit=u,checksum=digest(u)))
    assert digest(read_unit(path,r))==digest(u)
    return u,names,'DONE'

assert router['features']==FEATURE_NAMES and len(FEATURE_NAMES)==99
identity=dict(study=BENCH,experiment=EXP,b20_sha=cfg['B20_SHA'],eq_sha=EQ_CHECKPOINT_SHA,m2_sha=M2_CHECKPOINT_SHA,mode=MODE,bank=PH,clip=CL_HASH,room=RN_HASH,code=CODE_SHA,policy_sha=cfg['POLICY_SHA'],worker=WORKER,nworkers=NWORKERS,global_plan=digest(all_rows),cases=[r['cache_id'] for r in rows],score=sorted(score_ids),demos=sorted(demo_ids),pool=OUTPUTS,wrp_hashes={n:EXPECTED_HASH[n] for n in CP_NAMES},wrp_policy=WRP_FROZEN,metric=METRIC_CONTRACT,runtime_versions={k:md.version(k.split('==')[0]) for k in DEPS},pq_sha256=sha(PQ_LOCAL),seed=SEED)
identity_token=digest(identity)
ip=OUT/'run_identity.json'
if ip.exists():assert digest(readj(ip))==identity_token,'Run version or input changed. Choose another LOCAL_TAG to start separately.'
else:js('run_identity.json',identity)
backup=LocalBackup(None,None,None,OUT,identity_token)
backup.restore();js('metric_protocol.json',METRIC_CONTRACT)
(OUT/'units').mkdir(exist_ok=True);(OUT/'score_audio').mkdir(exist_ok=True)
# Real measured IR and non-IR replay before committing to the long benchmark.
for check_case in [next(r for r in ORIGINAL_ROWS if r['kind']=='real_rir'),next(r for r in ORIGINAL_ROWS if r['kind']=='clipping')]:
    check_g,check_x,_,_,_=get_example(check_case,False)
    validate_waveforms(check_case,check_g,check_x)
    del check_g,check_x
print('[MATCHED WAVEFORM PREFLIGHT PASS]',flush=True)
canary=next((r for r in rows if r['kind']=='real_rir' and r['partition']=='validation'),next(r for r in rows if r['partition']=='validation'))
ordered=[canary]+[r for r in rows if r['cache_id']!=canary['cache_id']]
start_clock=time.monotonic()
unit_map={};done_now=0
for i,r in enumerate(ordered,1):
    cid=r['cache_id']
    with heartbeat(BENCH+' '+cid,seconds=45):
        u,files,status_now=process_unit(r)
    unit_map[cid]=u
    backup.add([n for n in files if n.startswith('score_audio/')],1)
    done_now+=int(status_now=='DONE')
    if i%5==0:gc.collect()
    if i==1 or status_now=='DONE' or i%25==0 or i==len(ordered):
        elapsed=time.monotonic()-start_clock
        print('[CASE]',WORKER,i,'/',len(rows),status_now,cid,'elapsed',round(elapsed),'s • new',done_now,flush=True)
units=[unit_map[r['cache_id']] for r in rows]
df=pd.DataFrame([v for u in units for v in u['rows']])
assert not df.duplicated(['cache_id','method']).any()
table('candidate_metrics.csv',df)
table('input_features.csv',[dict(cache_id=r['cache_id'],track=r['track'],kind=r['kind'],partition=r['partition'],**dict(zip(FEATURE_NAMES,u['features']))) for r,u in zip(rows,units)])
table('routes.csv',[dict(cache_id=r['cache_id'],track=r['track'],kind=r['kind'],partition=r['partition'],**a) for r,u in zip(rows,units) for a in u['decisions']])
js('listening_manifest.json',[a for u in units for a in u['demo']])

def valid_score_part(path,wav):
 if not path.is_file():return False
 try:
  it=readj(path)
  if it['identity']!=identity_token or it['audio_sha256']!=sha(wav):return False
  x=it['value']
  if 'pq' in path.parts:return set(x)=={'PQ','CE','PC','CU'} and all(np.isfinite(q) for q in x.values())
  return np.asarray(x).ndim==1 and len(x)>0 and np.isfinite(x).all()
 except (ValueError,KeyError,OSError,TypeError):return False
# Common cohort only; partial method availability is never silently averaged.
for name in ('M','O','K','NETS','CP','CL','RN','emb','shared','encoder_emb','a','b','z','specific','generic','q'):
 globals().pop(name,None)
gc.collect();torch.cuda.empty_cache()
files=sorted(OUT/n for n in backup.seen if n.startswith('score_audio/'));assert {p.stem.split('__')[0] for p in files}==score_ids;cohort=sorted({p.stem.split('__')[0] for p in files});methodsets=[{p.stem.split('__',1)[1] for p in files if p.stem.startswith(cid+'__')} for cid in cohort];common=set.intersection(*methodsets);assert set(OUTPUTS)==common and 'GT' in common
files=[p for p in files if p.stem.split('__',1)[1] in common];print('[PERCEPTUAL COHORT]',len(cohort),len(common),flush=True)
try:
 if RUN_FAD and len(cohort)>1:
  from transformers import ClapModel,AutoProcessor
  MODEL_ID='laion/clap-htsat-unfused';CLAP_REV='8fa0f1c6d0433df6e97c127f64b2a1d6c0dcda8a'
  proc=AutoProcessor.from_pretrained(str(CLAP_LOCAL),local_files_only=True);clap=ClapModel.from_pretrained(str(CLAP_LOCAL),local_files_only=True).to(DEVICE).eval()
  em={}
  for ipart,p in enumerate(files,1):
   if ipart%25==1:print('[PERCEPTUAL]',WORKER,ipart,len(files),flush=True)
   name='score_parts/clap/'+p.stem+'.json';part=OUT/name
   if valid_score_part(part,p):
    item=readj(part);assert item['identity']==identity_token and item['audio_sha256']==sha(p);v=np.asarray(item['value'],dtype=np.float64);assert v.ndim==1 and np.isfinite(v).all();em[p.stem]=v
    backup.add([name],BACKUP_EVERY_SCORES)
    continue
   a,s=sf.read(p,dtype='float32');assert s==SR;np.random.seed(SEED);torch.manual_seed(SEED)
   with torch.inference_mode():
    q=proc(audio=signal.resample_poly(a,160,147),sampling_rate=48000,return_tensors='pt');v=clap.get_audio_features(**{k:t.to(DEVICE) for k,t in q.items()});v=v if torch.is_tensor(v) else v.pooler_output
   v=v.detach().cpu().numpy()[0].astype(np.float64);assert np.isfinite(v).all();em[p.stem]=v
   js(name,dict(identity=identity_token,audio_sha256=sha(p),value=v.tolist()))
   backup.add([name],BACKUP_EVERY_SCORES)
  with heartbeat('flush CLAP checkpoints'):backup.flush()
  np.savez_compressed(OUT/'CLAP_embeddings.npz',**em)
  def fd(a,b):
   x=(a-a.mean(0))/np.sqrt(len(a)-1);y=(b-b.mean(0))/np.sqrt(len(b)-1);return max(0.,float(np.sum((a.mean(0)-b.mean(0))**2)+np.sum(x*x)+np.sum(y*y)-2*np.linalg.svd(x@y.T,compute_uv=False).sum()))
  ref=np.stack([em[c+'__GT'] for c in cohort]);pd.DataFrame([dict(method=m,FAD_CLAP=fd(np.stack([em[c+'__'+m] for c in cohort]),ref),n=len(cohort)) for m in sorted(common)]).to_csv(OUT/'FAD_CLAP.csv',index=False)
  del clap,proc;gc.collect();torch.cuda.empty_cache()
 if RUN_PQ:
  from audiobox_aesthetics.infer import initialize_predictor
  pq_ckpt=PQ_LOCAL
  pred=initialize_predictor(str(pq_ckpt));pr=[]
  for ipart,p in enumerate(files,1):
   if ipart%25==1:print('[PERCEPTUAL]',WORKER,ipart,len(files),flush=True)
   c,m=p.stem.split('__',1);name='score_parts/pq/'+p.stem+'.json';part=OUT/name
   if valid_score_part(part,p):
    item=readj(part);assert item['identity']==identity_token and item['audio_sha256']==sha(p);d=item['value']
   else:
    v=pred.forward([{'path':str(p)}])[0];d={k:float(v[k]) for k in ('PQ','CE','PC','CU')}
    assert set(d)=={'PQ','CE','PC','CU'} and all(np.isfinite(t) for t in d.values());js(name,dict(identity=identity_token,audio_sha256=sha(p),value=d))
   assert set(d)=={'PQ','CE','PC','CU'} and all(np.isfinite(t) for t in d.values());pr.append(dict(cache_id=c,method=m,**d))
   backup.add([name],BACKUP_EVERY_SCORES)
  with heartbeat('flush PQ checkpoints'):backup.flush()
  pd.DataFrame(pr).to_csv(OUT/'PQ.csv',index=False);del pred;gc.collect();torch.cuda.empty_cache()
except (Exception,KeyboardInterrupt):
 if backup.pending:
  with heartbeat('emergency flush score checkpoints'):backup.flush()
 raise



# Separate final local archives per worker; identity and file hashes are checked.
required=['candidate_metrics.csv','input_features.csv','case_plan.json','global_plan.json','split.json','run_identity.json','metric_protocol.json','coverage_audit.json','PQ.csv','CLAP_embeddings.npz','FAD_CLAP.csv','model_assets_audit.json','case_mapping_audit.json','routes.csv','listening_manifest.json','air_audit.json']
required += [a['path'] for u in units for a in u['demo']]
js('WORKER_COMPLETE.json',dict(identity=identity_token,global_plan=digest(all_rows),worker=WORKER,cases=len(rows),metrics=len(df),hashes={n:sha(OUT/n) for n in required}))
final=OUT/'final_candidatebank.zip'
if final.is_file() and 'final_candidatebank.zip' in backup.seen:
 with zipfile.ZipFile(final) as z:
  assert z.testzip() is None and json.loads(z.read('WORKER_COMPLETE.json'))['identity']==identity_token
  for n in required:assert hashlib.sha256(z.read(n)).hexdigest()==sha(OUT/n),n
else:
 export_zip(required+['WORKER_COMPLETE.json'],final);backup.add(['final_candidatebank.zip'],1);backup.flush()
print('[D028 NEXT WORKER COMPLETE LOCAL]',WORKER,flush=True)
