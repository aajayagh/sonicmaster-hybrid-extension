"""Shared validation I/O on Kaggle. The model sees only X and S."""
import csv, hashlib, os, sys, json, time, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scripts.v36.inference import array,sha,write_audio
from scripts.extension import v5_c3_validation as c3
from scripts.extension.v4_alignment import align_teacher_to_input

IN=Path('/kaggle/input')
OUT=Path('/kaggle/working')
TMP=Path('/kaggle/temp/v37-audio')
M0=c3.OVERRIDE
BASE='base_ctf'
N=c3.FRAMES
P=json.loads(Path('A1.json').read_bytes())
ENV=json.loads(Path('env.json').read_bytes())
def read(p):return json.loads(p.read_bytes())
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.partial')
    tmp.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    tmp.replace(p)
def single(pattern,slug=None):
    if Path('pool.json').is_file():
        from .pool_mount import mount
        _,support=mount()
        scoped=[p for p in support.rglob(pattern) if not slug or slug in p.parts]
        if scoped:
            hit,=scoped
            return hit
    hits=[p for p in IN.rglob(pattern) if not slug or slug in p.parts]
    if len(hits)!=1:raise ValueError((pattern,slug,len(hits)))
    return hits[0]
def install():
    os.environ['USE_TF']='0'
    path=single('c3d-wheel-lock.json')
    subprocess.run([sys.executable,'-m','pip','install','-q','--no-index','--no-deps','--find-links',str(path.parent),
        *read(Path('wheels.json'))],check=True)
    import torch,importlib.metadata as meta
    torch.set_num_threads(3)
    return {k:meta.version(k) for k in ['torch','numpy','audiobox-aesthetics','laion-clap','librosa','soundfile','scikit-image']}
def verify():
    pooled=Path('pool.json').is_file()
    if not pooled:
        receipt=single('c3b_references.json')
        assert read(receipt)==read(Path('original_refs.json'))
        ref=receipt.parent
    ck=single('verified.json')
    assert read(ck)==P['release']
    checks={}
    for m in P['release']['checkpoints']:
        p=ck.parent/m['path']
        if sha(p)!=m['sha256']:raise ValueError('checkpoint '+m['arm'])
        checks[m['arm']]=p
    assets=single('v36_scorers.json').parent
    for name,digest in P['scorers'].items():
        if sha(assets/name)!=digest:raise ValueError('scorer '+name)
    assert sha(Path('SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py'))==P['evaluator']
    if not pooled:
        a0,=[p for p in IN.rglob('a0_manifest.csv') if sha(p)==P['a0_manifest']]
    assert sha(Path(c3.VAL)/'c3b_registered.json')==read(Path('build.json'))['registry']
    # Rebuild rows in C3b order; the labels stay in the scorer.
    rows=c3.validation_rows()
    assert len(rows)==len(set(r['sample_id'] for r in rows))==560
    assert len(set(r['source_id'] for r in rows))==80
    if pooled:
        from .pool_mount import validate_rows
        verified=read(single('pool_ready.json'))
        assert verified['pool']==read(Path('pool.json')) and verified['protocol']==sha(Path('A1.json'))
        assert verified['clips']==560 and verified['sources']==80
        ref,teacher=validate_rows(rows,read(Path('original_refs.json'))['files'])
        return rows,ref,teacher,assets,checks
    files=read(receipt)['files']
    for name,digest in files.items():
        if sha(ref/name)!=digest:raise ValueError('reference '+name)
    print('Verified all C3 hashes and 640 references',flush=True)
    return rows,ref,a0.parent,assets,checks

def load_model(path,arm):
    import torch
    from scripts.extension.v5_core import V5BlindRouteNet,V5BaseCTFNet
    saved=torch.load(path,map_location='cpu',weights_only=True)
    cfg=saved['inference_config']
    args={k:cfg[k] for k in ('hop','gate_bias_init')}
    if arm==BASE:model=V5BaseCTFNet(**args)
    else:
        assert cfg['fixed_gamma_one']==(arm==c3.FIXED)
        assert (cfg['u_deadzone_lo'],cfg['u_deadzone_hi'])==(.2557595819234848,.5646280527114867)
        model=V5BlindRouteNet(**args,**{k:cfg[k] for k in ('fixed_gamma_one','u_deadzone_lo','u_deadzone_hi')})
    model.load_state_dict(saved['model'],strict=True)
    model.infer_gamma_override=1. if arm==M0 else None
    return model.cuda().eval()

def read_pair(xp,sp,xsha,ssha):
    if sha(xp)!=xsha or sha(sp)!=ssha:raise ValueError('input/A0 mismatch')
    x=array(xp,N).T.copy()
    s=array(sp,N).T.copy()
    return x,align_teacher_to_input(x,s,max_lag=512).copy()
def rms(y,s):
    import torch
    rs=(s.float().square().mean()+1e-12).sqrt()
    ry=(y.float().square().mean()+1e-12).sqrt()
    return y*(rs/ry) if rs>1e-6 and ry>1e-6 else y
def wave24(p,y):
    assert y.shape==(N,2) and np.isfinite(y).all() and np.any(y)
    p.parent.mkdir(exist_ok=True,parents=True)
    sf.write(p,np.clip(y,-1,1),44100,subtype='PCM_24',format='FLAC')
    assert sf.info(p).subtype=='PCM_24' and sf.info(p).frames==N
def listing(rows,ref,paths):
    return [(r,N,ref/(r['sample_id']+'_input.flac'),ref/(r['source_id']+'_clean.flac'),paths[r['sample_id']]) for r in rows]
def score(rows,ref,paths,arms,assets,out,clap):
    import torch
    from threadpoolctl import threadpool_limits
    from scripts.extension import a1_followup_score as spec, v4_rescore_perceptual as perc
    out.mkdir(parents=True,exist_ok=True)
    items=listing(rows,ref,paths)
    ids=[r['sample_id'] for r in rows]
    perc.CHECKPOINTS=assets
    with threadpool_limits(1):
        spec.spectrum(items,out)
    pq_rows=[{**r,'paths':{k:str(v) for k,v in ps.items()},'sha256':{k:sha(v) for k,v in ps.items()}} for r,_,_,_,ps in items]
    perc.score_pq(pq_rows,ids,torch,out=out,arms=arms)
    if clap:
        em=c3.embed(items,assets,arms)
        assert all(a.shape==(len(ids),512) and np.isfinite(a).all() for a in em.values())
        np.savez_compressed(out/'embeddings.npz',ids=ids,**em)
def reference():
    path=single('summary.json','sc203-v5-c3-score-r1').parent
    for name,h in P['scores'].items():assert sha(path/name)==h
    return path
def parity(rows,arms,out):
    src=reference()
    old=read(src/'summary.json')
    baseline=read(src/'spectral.json')
    actual=read(out/'spectral.json')
    pq=read(out/'pq.json')
    assert pq['ids']==[r['sample_id'] for r in rows]==sorted(actual)==sorted(baseline)
    report={}
    for arm in arms:
        diff={}
        for tag,record in old['guards'][arm]['attributes'].items():
            ids=[r['sample_id'] for r in rows if tag in r['degradations']]
            assert len(ids)==record['n']
            if not record['eligible']:continue
            def err(s,k):return (actual if k==arm else baseline)[s][k]['guard_errors'][tag]
            value=sum(err(i,arm)-err(i,'A0') for i in ids)/sum(err(i,'input') for i in ids)
            diff[tag]=value-record['normalized_vs_A0']
        assert len(diff)==15
        pqdiff=float(np.mean(pq['scores'][arm]))-old['groups']['all']['systems'][arm]['pq']
        report[arm]=dict(guard_delta=diff,mean_pq_delta=pqdiff,passed=bool(max(map(abs,diff.values()))<=1e-6 and abs(pqdiff)<=.01))
    return report
