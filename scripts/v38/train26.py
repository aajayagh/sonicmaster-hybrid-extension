"""One prespecified waveform network. No teacher, quality predictor or degradation tags."""
import os
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
from pathlib import Path
import hashlib
import json
import time

import numpy as np
import torch
from .method26 import StereoResidual,guard,restore,scale

IN=Path('/kaggle/input')
OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def roster(items):
    return hashlib.sha256(('\n'.join(sorted(items))+'\n').encode()).hexdigest()


def data(cfg):
    path,=IN.rglob('clean_meta.json')
    assert sha(path)==cfg['crop_manifest_sha256'] and sha('split.json')==cfg['ids_sha256']
    meta=read(path)
    assert meta['split_sha256']==cfg['split_sha256'] and meta['crop_frames']==220500
    split=read('split.json')
    assert set(split)=={'train_sources','val_sources'}
    train=sorted(split['train_sources'])
    val=set(split['val_sources'])
    assert len(set(train))==len(train)==420 and len(val)==80 and not val.intersection(train)
    ids={x:i for i,x in enumerate(train)}
    rows=sorted(meta['train_rows'],key=lambda r:r['sample_id'])
    keys=[row['sample_id'] for row in rows]
    assert len(keys)==2940 and set(keys)=={s+'_deg'+str(i) for s in train for i in range(1,8)}
    assert roster(train)==cfg['train_sha'] and roster(keys)==cfg['samples_sha']
    inputs=torch.empty((2940,2,220500),dtype=torch.float16)
    targets=torch.empty((420,2,220500),dtype=torch.float16)
    ix=[]
    loaded=set()
    for i,rec in enumerate(rows):
        assert set(rec)=={'sample_id','source_id','sha256'}
        src=rec['source_id']
        assert src in ids and rec['sample_id'].rsplit('_',1)[0]==src
        index=ids[src]
        ix.append(index)
        detail=meta['sources'][src]
        parent=path.parent/('s'+str(detail['shard']))
        pair=parent/'clips'/(rec['sample_id']+'.npz')
        assert sha(pair)==rec['sha256']
        with np.load(pair,allow_pickle=False) as f:
            x=f['x']
        assert x.shape==(2,220500) and x.dtype==np.float16 and np.isfinite(x).all()
        inputs[i].copy_(torch.from_numpy(x))
        if src not in loaded:
            p=parent/'clean'/(src+'.npy')
            assert sha(p)==detail['sha256']
            y=np.load(p,allow_pickle=False)
            assert y.shape==x.shape and y.dtype==x.dtype and np.isfinite(y).all()
            targets[index].copy_(torch.from_numpy(y))
            loaded.add(src)
    assert loaded==set(train)
    return inputs.cuda(),targets.cuda(),torch.tensor(ix,device='cuda')


def objective(y,c):
    loss=(y-c).abs().mean()
    for width in (512,2048,8192):
        win=torch.hann_window(width,device=y.device)
        def magnitude(v):
            a,b=v.unbind(1)
            z=torch.stack([a,b,.5*(a+b),.5*(a-b)],dim=1)
            frames=z.unfold(-1,width,width//2)
            return (torch.fft.rfft(frames*win).abs()/(width**.5)).clamp_min(1.e-5)
        u,v=magnitude(y),magnitude(c)
        num=torch.linalg.vector_norm(u-v,dim=(-2,-1))
        den=torch.linalg.vector_norm(v,dim=(-2,-1)).clamp_min(.1)
        loss=loss+((num/den).mean()+(u.log()-v.log()).abs().mean())/3
    return loss


def train():
    guard()
    begin=time.monotonic()
    cfg=read('spec26.json')
    lock=read('lock26.json')
    assert lock['protocol']==sha('spec26.json') and cfg['run_id']=='r26' and lock['role']=='fit'
    assert all(sha(name)==v for name,v in lock['files'].items())
    p=cfg['train']
    assert (p['epochs'],p['batch'],p['seed'],p['lr'],p['steps'])==(16,7,42,.001,6720)
    assert torch.cuda.is_available()
    assert cfg['fit_software']==dict(torch=str(torch.__version__),numpy=np.__version__)
    torch.manual_seed(42)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    inputs,targets,mapping=data(p)
    net=StereoResidual().cuda()
    n=sum(v.numel() for v in net.parameters())
    assert n==p['parameters']
    with torch.no_grad():
        sample=inputs[:7].float()
        sample=sample/scale(sample)
        assert torch.equal(sample,net(sample))
        assert float(objective(sample,sample))==0.
    opt=torch.optim.AdamW(net.parameters(),lr=p['lr'],weight_decay=.0001,foreach=False)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=p['steps'],eta_min=.0001)
    rng=torch.Generator(device='cpu').manual_seed(42)
    history=[]
    order=hashlib.sha256()
    step=0
    for epoch in range(p['epochs']):
        perm=torch.randperm(2940,generator=rng)
        order.update(perm.numpy().astype('<i4').tobytes())
        total=torch.zeros((),device='cuda')
        for idx in perm.cuda().split(p['batch']):
            x=inputs.index_select(0,idx).float()
            c=targets.index_select(0,mapping.index_select(0,idx)).float()
            if step%2:
                x,c=x.flip(1),c.flip(1)
            level=scale(x)
            opt.zero_grad(set_to_none=True)
            loss=objective(net(x/level),c/level)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True,foreach=False)
            opt.step()
            schedule.step()
            total.add_(loss.detach())
            step+=1
        history.append(float(total/420))
        assert np.isfinite(history[-1]) and history[-1]>=0
        assert time.monotonic()-begin<cfg['compute']['gpu_hours_max']*3600
        print('Finished epoch',epoch+1,flush=True)
    assert step==p['steps']
    dest=OUT/'network.npz'
    with dest.open('xb') as f:
        np.savez_compressed(f,**{k:v.detach().cpu().numpy() for k,v in net.state_dict().items()})
    reloaded=restore(dest)
    assert all(torch.equal(v.cpu(),reloaded.state_dict()[k]) for k,v in net.state_dict().items())
    proof=dict(role='fit',protocol=lock['protocol'],revision=lock['revision'],build=sha('lock26.json'),
               payload=sha(dest),gpu=True,torch=str(torch.__version__),numpy=np.__version__,
               parameters=n,epochs=p['epochs'],steps=step,seed=p['seed'],sources=420,clips=2940,
               train_sha=p['train_sha'],samples_sha=p['samples_sha'],initial_identity=True,
               exact_reload=True,permutation_sha=order.hexdigest(),history=history,
               peak_vram=torch.cuda.max_memory_allocated(),elapsed=time.monotonic()-begin)
    with (OUT/'proof.json').open('x') as f:
        json.dump(proof,f,allow_nan=False)


if __name__=='__main__':
    train()
