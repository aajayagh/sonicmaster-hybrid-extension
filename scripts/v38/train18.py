"""One frozen training job for R18. Only split-verified SonicMaster crop triples."""
import os
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import torch

from .method18 import TRAIN, SharedFilter, analyze, apply_spectrum, cross, guard, network, observe

IN=Path('/kaggle/input')
OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def roster(ids):
    return hashlib.sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()


def get_rows(cfg):
    meta_path,=IN.rglob('clean_meta.json')
    assert sha(meta_path)==cfg['crop_manifest_sha256'] and sha('split.json')==cfg['ids_sha256']
    meta=read(meta_path)
    assert meta['split_sha256']==cfg['split_sha256'] and meta['crop_frames']==220500
    split=read('split.json')
    assert set(split)=={'train_sources','val_sources'}
    train,val=[set(split[k+'_sources']) for k in ('train','val')]
    assert len(train)==420 and len(val)==80 and train.isdisjoint(val)
    rows=sorted(meta['train_rows'],key=lambda v:v['sample_id'])
    ids=[r['sample_id'] for r in rows]
    assert len(ids)==2940 and set(ids)=={s+'_deg'+str(i) for s in train for i in range(1,8)}
    assert all(set(r)=={'sample_id','source_id','sha256'} and r['source_id'] in train and
               r['source_id']==r['sample_id'].rsplit('_',1)[0] for r in rows)
    assert roster(train)==cfg['train_sha'] and roster(ids)==cfg['samples_sha']
    return meta_path.parent,meta,rows



def grams(x,s,c):
    obs=observe(x,s)
    xc,sc=cross(x,c),cross(s,c)
    truth=torch.stack((cross(c,c).real.clamp_min(0),xc.real,xc.imag,sc.real,sc.imag),1)
    return torch.cat((obs,truth),1)


def moments(record,coef):
    x,s,r,i,c,u,v,w,z=record.unbind(1)
    ar,ai,br,bi=coef
    # Re(conj(a) b Gxs) and Re(conj(a) Gxc + conj(b) Gsc)
    h=(ar.square()+ai.square())*x+(br.square()+bi.square())*s
    h=h+2*((ar*br+ai*bi)*r-(ar*bi-ai*br)*i)
    e=h+c-2*(ar*u+ai*v+br*w+bi*z)
    return h,e


def criterion(record,coef):
    power,residual=moments(record,coef)
    x,s,_,_,c=record[:,:5].unbind(1)
    phase_error=residual.clamp_min(0)/(x+s+c+1e-5)
    log_error=(torch.log(power.clamp_min(0)+1e-5)-torch.log(c+1e-5)).abs()
    return (phase_error+.25*log_error).mean()


def identity_check(x,s,c,record):
    constants=[torch.full_like(record[:,0],v) for v in (.23,.08,.69,-.10)]
    h,e=moments(record,constants)
    direct=apply_spectrum(x,s,constants)
    gap=0.
    for estimate,actual in [(h,direct),(e,direct-c)]:
        reference=cross(actual,actual).real
        gap=max(gap,float((estimate-reference).abs().max()/(1+reference.abs().max())))
    assert gap<=1e-5
    return gap


@torch.no_grad()
def training_data(cfg):
    parent,meta,rows=get_rows(cfg)
    store=torch.empty((2940,9,64,431),device='cuda',dtype=torch.float32)
    def transform(mb):
        t=torch.from_numpy(np.stack(mb)).cuda()
        assert t.shape==(14,2,220500)
        return analyze(t)
    for i in range(0,len(rows),14):
        x,s,c=[],[],[]
        for r in rows[i:i+14]:
            record=meta['sources'][r['source_id']]
            root=parent/('s'+str(record['shard']))
            pair=root/'clips'/(r['sample_id']+'.npz')
            clean=root/'clean'/(r['source_id']+'.npy')
            assert sha(pair)==r['sha256'] and sha(clean)==record['sha256']
            with np.load(pair,allow_pickle=False) as z:
                x.append(z['x'].astype('float32'))
                s.append(z['s'].astype('float32'))
            c.append(np.load(clean,allow_pickle=False).astype('float32'))

        zx,zs,zc=map(transform,(x,s,c))
        record=grams(zx,zs,zc)
        if i==0:
            gap=identity_check(zx,zs,zc,record)
        store[i:i+14]=record
        if (i+14)%588==0:
            print('Training inputs verified',i+14,flush=True)
    assert torch.isfinite(store).all()
    return store,gap


def main():
    started=time.monotonic()
    guard()
    lock=read('lock18.json')
    spec=read('spec18.json')
    assert lock['role'] in TRAIN and lock['protocol']==sha('spec18.json')
    assert spec['run_id']=='r18' and torch.cuda.is_available()
    assert all(sha(f)==v for f,v in lock['files'].items())
    train=spec['train']
    role=lock['role']
    assert train['seed']==42 and train['epochs']==10 and train['batch']==14
    assert train['lr']==.001
    torch.manual_seed(42)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    all_rows,gap=training_data(train)
    net=SharedFilter().cuda()
    count=sum(v.numel() for v in net.parameters())
    assert count==train['parameters']
    opt=torch.optim.AdamW(net.parameters(),lr=.001,weight_decay=.0001,foreach=False)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=2100,eta_min=.0001)
    sampler=torch.Generator(device='cpu').manual_seed(42)
    losses=[]
    order=hashlib.sha256()
    step=0
    for epoch in range(10):
        perm=torch.randperm(2940,generator=sampler)
        order.update(perm.numpy().astype('<i4').tobytes())
        running=all_rows.new_zeros(())
        for idx in perm.cuda().split(14):
            record=all_rows.index_select(0,idx)
            opt.zero_grad(set_to_none=True)
            # Only the two observed powers and their cross moment enter the network.
            coef=net(record[:,:4],role)
            loss=criterion(record,coef)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True,foreach=False)
            opt.step()
            schedule.step()
            running.add_(loss.detach())
            step+=1
        losses.append(float(running/210))
        assert np.isfinite(losses[-1]) and losses[-1]>=0
        print('Epoch finished',epoch+1,flush=True)
    assert step==2100
    out=OUT/'network.npz'
    params={k:v.detach().cpu().numpy() for k,v in net.state_dict().items()}
    with out.open('xb') as f:
        np.savez_compressed(f,**params)
    stored=network(out)
    assert all(torch.equal(v.cpu(),stored.state_dict()[k]) for k,v in net.state_dict().items())
    info=dict(protocol=lock['protocol'],build=sha('lock18.json'),role=role,revision=lock['revision'],
              payload=sha(out),gpu=True,torch=str(torch.__version__),numpy=np.__version__,
              identity=gap,parameters=count,epochs=10,seed=42,steps=step,sources=420,clips=2940,
              train_sha=train['train_sha'],samples_sha=train['samples_sha'],
              permutation_sha=order.hexdigest(),history=losses,peak_vram=torch.cuda.max_memory_allocated(),
              elapsed=time.monotonic()-started)
    with (OUT/'proof.json').open('x') as f:
        json.dump(info,f,indent=2,allow_nan=False)


if __name__=='__main__':
    main()
