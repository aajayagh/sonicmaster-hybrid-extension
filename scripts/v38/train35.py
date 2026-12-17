"""CPU fit using only official training crops in the registered private dataset."""
import json
from importlib.metadata import version
import time

import numpy as np
from threadpoolctl import threadpool_limits
import torch
from .train16 import OUT, read, sha, get_rows
from .method35 import guard, design, observe, predict, probes, DIMS, PRICE


def fit(gram,cross,n):
    guard()
    weights,errors={},{}
    for arm,d in DIMS.items():
        lhs=gram[:,:d,:d]/n+PRICE*np.diag([0.]+[1.]*(d-1))[None]
        rhs=cross[:,:d]/n
        beta=np.linalg.solve(lhs,rhs[:,:,None])[:,:,0]
        err=float(np.max(abs((lhs@beta[:,:,None])[:,:,0]-rhs)))
        assert np.isfinite(beta).all() and err<=1.e-9
        errors[arm]=err
        weights[arm]=beta.tolist()
    return weights,errors


@torch.inference_mode()
def run():
    start=time.monotonic()
    guard()
    cfg=read('spec35.json')
    spec=cfg['train']
    lock=read('lock35.json')
    assert cfg['run_id']=='r35' and lock['protocol']==sha('spec35.json') and lock['role']=='fit'
    assert all(sha(p)==v for p,v in lock['files'].items())
    assert not torch.cuda.is_available()
    versions={k:version(k) for k in ('torch','numpy')}
    assert versions==cfg['fit_software'] and spec['dimensions']==DIMS and spec['penalty']==PRICE
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    assert all(probes().values())
    folder,meta,rows=get_rows(spec)
    gram=np.zeros((64,25,25))
    cross=np.zeros((64,25))
    n=0
    for i in range(0,len(rows),14):
        x,s,y=[],[],[]
        for r in rows[i:i+14]:
            record=meta['sources'][r['source_id']]
            root=folder/('s'+str(record['shard']))
            pair=root/'clips'/(r['sample_id']+'.npz')
            clean=root/'clean'/(r['source_id']+'.npy')
            assert sha(pair)==r['sha256'] and sha(clean)==record['sha256']
            with np.load(pair,allow_pickle=False) as z:
                x.append(z['x'].astype('float32'))
                s.append(z['s'].astype('float32'))
            y.append(np.load(clean,allow_pickle=False).astype('float32'))
        def features(items):
            a=torch.from_numpy(np.stack(items))
            assert a.shape==(14,2,220500)
            return observe(a)
        left,right=features(x),features(s)
        design_matrix=design(left,right).numpy()
        residual=features(y)[0]-.5*(left[0]+right[0])
        target=residual.transpose(0,1).reshape(64,-1,1).double().numpy()
        assert design_matrix.shape==(64,14*431,25) and np.isfinite(target).all()
        trans=design_matrix.transpose(0,2,1)
        gram+=trans@design_matrix
        cross+=(trans@target)[:,:,0]
        n+=target.shape[1]
        if (i+14)%588==0:
            print('Verified crop pairs',i+14,flush=True)
    assert n==2940*431 and (gram[:,0,0]==n).all()
    # Check observation order and the nested model on actual training features only.
    assert torch.equal(predict(left,right,{},'mean35'),.5*(left[0]+right[0]))
    columns=[left[0],right[0],left[1],right[1],left[2],right[2],left[3],right[3]]
    flat=torch.from_numpy(design_matrix).reshape(64,14,431,25).transpose(0,1)
    assert all(torch.equal(flat[...,j+1],u.double()) for j,u in enumerate(columns))
    for j,u in enumerate(columns[:4]):
        for k,v in enumerate(columns[4:]):
            assert torch.equal(flat[...,9+4*j+k],(u*v).double())
    assert torch.equal(torch.from_numpy(target).reshape(64,14,431).transpose(0,1),residual.double())
    weights,errors=fit(gram,cross,n)
    dest=OUT/'balance35.json'
    with dest.open('x') as f:
        json.dump(weights,f,sort_keys=True,separators=(',',':'),allow_nan=False)
    replica=read(dest)
    nested={'linear35':replica['linear35'],'share35':[v+[0.]*16 for v in replica['linear35']]}
    assert torch.allclose(predict(left,right,nested,'share35'),predict(left,right,nested,'linear35'),
                          atol=1.e-6,rtol=0)
    for arm in DIMS:
        assert torch.equal(predict(left,right,weights,arm),predict(left,right,replica,arm))
    proof=dict(protocol=lock['protocol'],build=sha('lock35.json'),role='fit',revision=lock['revision'],
               payload=sha(dest),gpu=False,versions=versions,exact_reload=True,probes=True,design_check=True,
               dimensions=DIMS,penalty=PRICE,observations_per_band=n,normal_error=errors,
               sources=420,clips=2940,train_sha=spec['train_sha'],samples_sha=spec['samples_sha'],
               elapsed=time.monotonic()-start)
    with (OUT/'proof.json').open('x') as f:
        json.dump(proof,f,indent=2,allow_nan=False)


if __name__=='__main__':
    with threadpool_limits(1,user_api='blas'):
        run()
