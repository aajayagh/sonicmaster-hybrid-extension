"""One fixed GPU training run. Use the R16 train-only loader, optimizer, schedule and batch order."""
import os
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import hashlib
import json
import time
import numpy as np
import torch
from .train16 import read,sha,training_data,OUT
from .method31 import guard,LevelEdges,network,fields


def main():
    start=time.monotonic()
    guard()
    lock=read('lock31.json')
    cfg=read('spec31.json')
    assert cfg['run_id']=='r31' and lock['protocol']==sha('spec31.json') and lock['role']=='fit'
    assert all(sha(p)==v for p,v in lock['files'].items())
    assert torch.cuda.is_available() and cfg['fit_software']=={'torch':str(torch.__version__),'numpy':np.__version__}
    spec=cfg['train']
    assert (spec['epochs'],spec['batch'],spec['steps'],spec['seed'],spec['lr'])==(10,14,2100,42,.001)
    assert spec['quantiles']==[.25,.5,.75]
    torch.manual_seed(42)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    rows=training_data(spec)
    net=LevelEdges().cuda()
    count=sum(v.numel() for v in net.parameters())
    assert count==spec['parameters']==26457
    levels_q=rows.new_tensor(spec['quantiles'])[None,:,None,None]
    opt=torch.optim.AdamW(net.parameters(),lr=.001,weight_decay=.0001,foreach=False)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=2100,eta_min=.0001)
    sampler=torch.Generator(device='cpu').manual_seed(42)
    fingerprint=hashlib.sha256()
    losses=[]
    step=0
    for epoch in range(10):
        perm=torch.randperm(2940,generator=sampler)
        fingerprint.update(perm.numpy().astype('<i4').tobytes())
        running=rows.new_zeros(3)
        for idx in perm.cuda().split(14):
            a,b,c,d,target=rows.index_select(0,idx).unbind(1)
            opt.zero_grad(set_to_none=True)
            q=net((a,b),(c,d))
            components=[]
            for prediction,truth in zip(q,fields(target),strict=True):
                assert prediction.shape==(14,3,*truth.shape[-2:])
                delta=truth[:,None]-prediction
                components.append(torch.maximum(levels_q*delta,(levels_q-1)*delta).mean())
            terms=torch.stack(components)
            terms.mean().backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True,foreach=False)
            opt.step()
            schedule.step()
            running.add_(terms.detach())
            step+=1
        losses.append((running/210.).cpu().tolist())
        assert np.isfinite(losses[-1]).all() and min(losses[-1])>=0.
        print('R31 epoch',epoch+1,flush=True)
    assert step==2100 and fingerprint.hexdigest()==spec['permutation_sha']
    out=OUT/'network.npz'
    with out.open('xb') as sink:
        np.savez_compressed(sink,**{k:v.detach().cpu().numpy() for k,v in net.state_dict().items()})
    back=network(out)
    assert all(torch.equal(v.cpu(),back.state_dict()[k]) for k,v in net.state_dict().items())
    info=dict(protocol=lock['protocol'],build=sha('lock31.json'),role='fit',revision=lock['revision'],
              payload=sha(out),gpu=True,torch=str(torch.__version__),numpy=np.__version__,exact_reload=True,
              parameters=count,epochs=10,seed=42,steps=step,sources=420,clips=2940,
              train_sha=spec['train_sha'],samples_sha=spec['samples_sha'],
              permutation_sha=fingerprint.hexdigest(),history=losses,peak_vram=torch.cuda.max_memory_allocated(),
              elapsed=time.monotonic()-start)
    with (OUT/'proof.json').open('x') as f:
        json.dump(info,f,indent=2,allow_nan=False)


if __name__=='__main__':
    main()
