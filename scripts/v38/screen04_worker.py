"""GPU-only M3 input replay. Never decode, compute a quality score or expose individual activations."""
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import soundfile as sf
from threadpoolctl import threadpool_limits
import torch

from scripts.extension.v4_alignment import align_teacher_to_input
from scripts.extension.v5_core import V5BlindRouteNet
from .activations04 import capture
from . import frozen_routes
from .method07 import route as historical_structure
from .method08 import route as historical_modulation


ROOT=Path('/kaggle/input')
OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def save(name,data):
    with (OUT/name).open('x') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)


def single(name):
    p,=ROOT.rglob(name)
    return p


def get_audio(root,name,digest):
    path=root/name
    assert not Path(name).is_absolute() and '..' not in Path(name).parts and sha(path)==digest
    data,sr=sf.read(path,frames=1320960,dtype='float32',always_2d=True)
    assert sr==44100 and data.shape[0]==1320960 and data.shape[1] in (1,2)
    assert np.isfinite(data).all() and np.any(data)
    return (np.repeat(data,2,axis=1) if data.shape[1]==1 else data).T.copy()


def load_frozen(cfg):
    release=single('verified.json')
    target,=[r for r in read(release)['checkpoints'] if r['arm']=='c4_v3_learned']
    weights=release.parent/target['path']
    assert target['sha256']==cfg['model']['checkpoint_sha256']==sha(weights)
    saved=torch.load(weights,map_location='cpu',weights_only=True)
    c=saved['inference_config']
    assert c['fixed_gamma_one'] is False and (c['u_deadzone_lo'],c['u_deadzone_hi'])==(
        .2557595819234848,.5646280527114867)
    net=V5BlindRouteNet(**{k:c[k] for k in ('hop','gate_bias_init','fixed_gamma_one','u_deadzone_lo','u_deadzone_hi')})
    net.load_state_dict(saved['model'],strict=True)
    net.infer_gamma_override=1.
    return net.cuda().eval()


def evaluate(raw,order,cfg):
    # Fixed structural and modulation cues serve only as auxiliary inputs.
    # Build all masks before inspecting the stored utility, risks or decisions.
    fitted=read('linear.json')['arms']
    trees=read('models.json')
    settings=read('settings.json')
    cues=read('local04.json')
    assert set(cues)=={'d','change'}
    d,change=(np.asarray(cues[k],float) for k in ('d','change'))
    fresh=frozen_routes.decisions(order,raw[:,1],d,change,raw,fitted,trees,settings)
    logits=frozen_routes.linear_inputs(raw,fitted)
    prior=read('reference04.json')
    u=np.asarray(prior['u'],float)
    reference=read('archives.json')
    assert len(reference)==20
    reference.update(historical_structure(u,d,settings['r07']))
    reference.update(historical_modulation(u,change,settings['r08']))
    for key,recipient in cfg['threshold_rules'].items():
        reference[key]=(u<int(key[1:-2])/100,recipient)
    for key,mask in prior['keep'].items():
        for code,recipient in ((0,'M0'),(5,'k05')):
            reference[f'{key}_k{code}']=(mask,recipient)
    assert sorted(reference)==sorted(fresh)==cfg['routes'] and len(fresh)==139
    errors={}
    for key,(actual,recipient) in fresh.items():
        expected,other=reference[key]
        assert recipient==other and actual.shape==(560,) and actual.dtype==np.bool_
        count=int(np.count_nonzero(actual!=np.asarray(expected,bool)))
        if count:
            errors[key]=count
    differences={'utility':float(np.max(np.abs(raw[:,1]-u)))}
    for name in ('R0','R1'):
        differences[name]=float(np.max(np.abs(logits[name][1]-np.asarray(prior['risk'][name]))))
    return differences,errors


def run():
    start=time.monotonic()
    assert OUT.is_dir() and torch.cuda.is_available()
    torch.set_num_threads(3)
    lock,cfg=read('binding.json'),read('screen.json')
    assert cfg['id']=='screen04' and sha('screen.json')==lock['protocol']
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert cfg['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert cfg['clean_manifest']==sha('roster04.json')
    assert torch.__version__==cfg['torch'] and np.__version__==cfg['numpy']
    ref=single('c3b_references.json').parent
    a0,=[p.parent for p in ROOT.rglob('a0_manifest.csv') if sha(p)==cfg['teacher_manifest']]
    net=load_frozen(cfg)
    roster=read('roster04.json')
    smoke=read('check04.json')
    assert len(roster)==560 and len(set(smoke))==8 and set(smoke)<=set(range(560))
    rows=[]
    drift=[]
    cap=cfg['compute']['soft_stop_seconds']
    for j,(xp,xsha,sp,ssha) in enumerate(roster):
        if time.monotonic()-start>=cap:
            break
        x,s=get_audio(ref,xp,xsha),get_audio(a0,sp,ssha)
        s=align_teacher_to_input(x,s,max_lag=512).copy()
        x,s=(torch.from_numpy(v)[None].cuda() for v in (x,s))
        feat,n=capture(net,x,s)
        assert n==9
        if j in smoke:
            serial,count=capture(net,x,s,batched=False)
            assert count==n
            drift.append(float(np.max(np.abs(serial-feat))))
        rows.append(feat)
        if len(rows)%80==0:
            print('M3 vectors',len(rows),flush=True)
    complete=len(rows)==560
    result=dict(stage='activation_parity',seed=cfg['seed'],protocol=lock['protocol'],complete=complete,
                clips=len(rows),sources=80 if complete else None,performance_scored=False,proposed=None,
                channels=30,rules=0,checks=len(drift),passed=False,diagnostics=None)
    if complete:
        assert len(drift)==8
        raw=np.asarray(rows,dtype=np.float64)
        assert raw.shape==(560,30) and np.isfinite(raw).all()
        order=[f'key-{i:04d}' for i in range(560)]
        delta,errors=evaluate(raw,order,cfg)
        delta['serial']=max(drift)
        assert set(delta)==set(cfg['tolerance'])
        ok=not errors and all(v<=cfg['tolerance'][k] for k,v in delta.items())
        result.update(passed=ok,rules=139,diagnostics=dict(max_abs=delta,mismatches=errors,
                      activation_sha256=hashlib.sha256(raw.astype('<f8').tobytes()).hexdigest()))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],role='activation_parity',revision=lock['revision'],
         meta=cfg['clean_manifest'],build=sha('binding.json'),payload=sha(OUT/'result.json'),
         elapsed=time.monotonic()-start,torch=str(torch.__version__),numpy=np.__version__,
         gpu=True,peak_vram=torch.cuda.max_memory_allocated()))


if __name__=='__main__':
    with threadpool_limits(1,user_api='blas'):
        run()
