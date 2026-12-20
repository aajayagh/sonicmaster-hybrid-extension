"""Shared FIT-only teacher pack. Per-feature acceptance, no blended waveform targets."""
import numpy as np,torch,json,hashlib
import teacher31 as T
import replay as r
from common import checkpoint_read
from plan32 import SR,WARM_SHA
from objective32 import feature
from worker31 import get,context,center8,save_npz
from net31 import model,predict
from pathlib import Path
WARM_TOKEN='1d87c4275c0ea8ad16189b94e08aeaf2c6805bf89284524c5aaed5997deef0d7'
def arrayhash(x):
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def init(cfg,dev):
    T.init(cfg['root'],cfg['bank'],dev)
    net=model('C').to(dev);st=checkpoint_read(cfg['root']/'weights/D031_C_TRAIN.bin',WARM_TOKEN)
    assert st['step']==6000;net.load_state_dict(st['model'],strict=True);net.eval().requires_grad_(False)
    return net
@torch.no_grad()
def one(row,cfg,irs,net,dev):
    g,x,p,stamp,ops,kinds=get(row,irs);a=r.anchor(x);c=context(x)
    outputs=T.render(row,x,a,c)
    def ten(v):return torch.from_numpy(v[None]).to(dev)
    outputs['D031_C']=predict(net,ten(r.center(x)),ten(r.center(a)),ten(c),'C')[0].cpu().numpy()
    assert 'E0_GENERIC' in outputs
    outputs={name:np.ascontiguousarray(v[:,SR:9*SR],dtype=np.float32) for name,v in outputs.items()}
    gg,xx,aa=map(center8,(g,x,a));sm=outputs['E0_GENERIC'];assert sm.shape==gg.shape
    names=sorted(set(outputs)-{'E0_GENERIC'})
    # All eligible teachers compete feature-by-feature, not by degradation label.
    # A frame must preserve waveform NMSE and peak vs original anchor and improve the feature vs
    # all of Input, SM and anchor by >= 2%. No teacher waveform is stored except the SM reference.
    ft={j:[] for j in range(4)};wt={j:[] for j in range(4)};audit={name:0 for name in names}
    for start in range(3):
        sl=slice(start*SR,(start+6)*SR)
        def crop(v):return torch.from_numpy(np.ascontiguousarray(v[None,:,sl]))
        G,X,A,S=map(crop,(gg,xx,aa,sm))
        scale=G.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
        target=feature(G,scale);base=[feature(v,scale) for v in (X,A,S)]
        err=[torch.stack([(q[j]-target[j]).abs() for q in base]).amin(0) for j in range(4)]
        anchor_nm=(A-G).reshape(1,2,6,SR).square().mean((1,3))
        anchor_peak=A.reshape(1,2,6,SR).abs().amax((1,3))
        chosen=[q.clone() for q in target];best=[v.clone() for v in err]
        weights=[torch.zeros_like(q) for q in target];which=[torch.full_like(q,-1,dtype=torch.int64) for q in target]
        if row['kind']!='clean':
            for k,name in enumerate(names):
                Y=crop(outputs[name])
                nm=(Y-G).reshape(1,2,6,SR).square().mean((1,3))
                peak=Y.reshape(1,2,6,SR).abs().amax((1,3))
                guard=((nm<=anchor_nm*1.01+1e-9)&(peak<=torch.maximum(anchor_peak,torch.ones_like(peak))+1e-5))[...,None]
                f=feature(Y,scale)
                for j in range(4):
                    er=(f[j]-target[j]).abs()
                    accept=guard&(err[j]>=.01)&(er<.98*err[j])&(er<best[j])
                    chosen[j]=torch.where(accept,f[j],chosen[j]);best[j]=torch.where(accept,er,best[j])
                    weights[j]=torch.where(accept,((err[j]-er)/err[j].clamp_min(.01)).clamp(0,1),weights[j])
                    which[j]=torch.where(accept,k,which[j])
        for j in range(4):
            ft[j].append(chosen[j][0].numpy());wt[j].append(weights[j][0].numpy())
            for k,name in enumerate(names):audit[name]+=int((which[j]==k).sum())
    arrays={**{f'f{j}':np.stack(ft[j]).astype(np.float32) for j in range(4)},**{f'w{j}':np.stack(wt[j]).astype(np.float32) for j in range(4)}}
    info=dict(cache_id=row['cache_id'],stamp=stamp,xsha=arrayhash(xx),gsha=arrayhash(gg),asha=arrayhash(aa),geometry='center8; starts 0,1,2 sec; crop6; frames1s',counts=audit,sources=names)
    save_npz(cfg['out']/'teacher'/(row['cache_id']+'.npz'),cfg['token'],sm=sm,meta=np.array(json.dumps(info)),**arrays)
    print('[TEACHER FEATURE COVERAGE]',row['cache_id'],audit,flush=True)
