"""Kaggle only. Fold GPU exports a Gram matrix. CPU fit uses just the five matrices."""
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from threadpoolctl import threadpool_limits

IN = Path('/kaggle/input')
OUT = Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def save(name,value):
    with (OUT/name).open('x') as dest:
        json.dump(value,dest,indent=2,allow_nan=False)


def roster(ids):
    return hashlib.sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()


def fold_run(cfg, lock):
    import torch
    from scripts.extension.v5_core import V5BlindRouteNet
    from .method13 import NCOLS, features, describe, spectrum
    from .static13 import envelope

    assert torch.cuda.is_available() and NCOLS==13
    torch.manual_seed(42)
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    i=lock['index']
    job=cfg['jobs'][i]
    assert job['fold']==i and lock['role']=='fold'+str(i)
    meta_path,=IN.rglob('clean_meta.json')
    receipt,=(p for p in IN.rglob('receipt.json') if sha(p)==job['receipt_sha256'])
    assert sha(meta_path)==cfg['crop_manifest_sha256'] and sha(receipt)==job['receipt_sha256']
    record,meta=read(receipt),read(meta_path)
    assert record['manifest_sha256']==cfg['crop_manifest_sha256']
    assert cfg['split_sha256']==record['split_sha256']==meta['split_sha256']
    assert sha('split.json')==cfg['ids_sha256'] and set(read('split.json'))=={'train_sources','val_sources'}
    tr,va=[set(read('split.json')[s+'_sources']) for s in ('train','val')]
    held=set(record['fold']['held_out_sources'])
    tune=set(record['fold']['inner_validation_sources'])
    training=set(record['fold']['inner_fit_sources'])
    assert len(tr)==420 and len(va)==80 and tr.isdisjoint(va)
    assert len(held)==84 and len(tune)==48 and len(training)==288 and held|tune|training==tr
    assert roster(held)==job['held_sha256']
    assert dict(train_rows=roster(training),val_rows=roster(tune))==job['inner']==record['groups']
    assert record['job']==record['fold']['fold']==i
    folder=receipt.parent/'out'
    best=folder/'c3e_stage2/best.pt'
    assert sha(best)==record['checkpoint_sha256']==job['checkpoint']
    assert sha(folder/'v5_stage1_u/standalone_u.pt')==record['radar']['checkpoint_sha256']==job['radar']
    saved=torch.load(best,map_location='cpu',weights_only=True)
    assert saved['epoch']==job['epoch']
    conf=saved['inference_config']
    model=V5BlindRouteNet(**{k:conf[k] for k in
           ('hop','gate_bias_init','fixed_gamma_one','u_deadzone_lo','u_deadzone_hi')})
    model.load_state_dict(saved['model'],strict=True)
    model.infer_gamma_override=1.
    model.cuda().eval()
    rows=sorted((r for r in meta['train_rows'] if r['source_id'] in held),
                key=lambda r:r['sample_id'])
    ids=[r['sample_id'] for r in rows]
    assert len(rows)==588 and set(ids)=={s+'_deg'+str(j) for s in held for j in range(1,8)}
    assert all(set(row)=={'sample_id','source_id','sha256'} for row in rows)
    gram=torch.zeros((24,NCOLS+2,NCOLS+2),dtype=torch.float64)
    frames=0
    with torch.inference_mode():
        for idx,row in enumerate(rows):
            source,sid=row['source_id'],row['sample_id']
            assert sid.rsplit('_',1)[0]==source
            record=meta['sources'][source]
            base=meta_path.parent/('s'+str(record['shard']))
            path=base/'clips'/(sid+'.npz')
            assert sha(path)==row['sha256']
            with np.load(path,allow_pickle=False) as z:
                x,s=(torch.from_numpy(z[name].astype('float32'))[None] for name in ('x','s'))
            assert x.shape==s.shape==(1,2,meta['crop_frames']) and x.size(-1)==220500
            y,_=model.forward_track(x.cuda(),s.cuda())
            y=y[0].T.contiguous().cpu().numpy()
            e=torch.from_numpy(envelope(y,s[0].T.numpy(),.5).T.copy())[None]
            phi,base_db=features(spectrum(x),spectrum(s),spectrum(e))
            # Only the target reads a clean training crop. Never pass it to features or to a model.
            clean=base/'clean'/(source+'.npy')
            assert sha(clean)==record['sha256']
            target=torch.from_numpy(np.load(clean,allow_pickle=False).astype('float32'))[None]
            assert target.shape==x.shape
            label=(describe(spectrum(target))[0]-base_db).clamp(-6,6)
            matrix=torch.cat((torch.ones_like(label)[...,None],phi,label[...,None]),dim=-1).double()
            assert torch.isfinite(matrix).all()
            gram+=matrix.transpose(1,2).bmm(matrix)/matrix.size(1)
            frames+=matrix.size(1)
            if (idx+1)%84==0:
                print('Fold progress',i,idx+1,flush=True)
    assert torch.isfinite(gram).all() and (gram[:,0,0]==588).all()
    with (OUT/'gram.bin').open('xb') as f:
        f.write(gram.numpy().astype('<f8').tobytes())
    return dict(payload=sha(OUT/'gram.bin'),checkpoint=job['checkpoint'],radar=job['radar'],
                receipt=job['receipt_sha256'],sources=84,clips=588,frames=frames,source_hash=roster(held),
                ids=roster(ids),epoch=job['epoch'],gpu=True,torch=str(torch.__version__))


def fit(cfg,lock):
    total=np.zeros((24,15,15),dtype=np.float64)
    assert len(lock['folds'])==5 and lock['role']=='fit'
    for i,item in enumerate(lock['folds']):
        f='gram'+str(i)+'.bin'
        assert sha(f)==item['payload'] and item['source_hash']==cfg['jobs'][i]['held_sha256']
        g=np.fromfile(f,dtype='<f8').reshape(total.shape)
        assert np.isfinite(g).all() and np.all(g[:,0,0]==588)
        assert np.allclose(g,g.transpose(0,2,1),rtol=1e-12,atol=1e-12)
        total+=g
    total/=2940
    lam=cfg['penalty']
    assert lam==0.02
    solutions={}
    errors=[]
    for name,d in (('paired',13),('single',4),('intercept',0)):
        table=np.zeros((24,14))
        for k,m in enumerate(total):
            table[k,0]=m[0,-1]
            if d==0:
                continue
            sl=slice(1,d+1)
            mu=m[0,sl]
            cov=m[sl,sl]-np.outer(mu,mu)
            cross=m[sl,-1]-m[0,-1]*mu
            sd=np.sqrt(np.maximum(np.diag(cov),1e-8))
            p=cov/np.outer(sd,sd)+lam*np.eye(d)
            w=np.linalg.solve(p,cross/sd)/sd
            table[k,1:d+1]=w
            table[k,0]-=w@mu
            # Independent normal equation in original coordinates, unpenalized intercept.
            lhs=m[:d+1,:d+1]+lam*np.diag(np.r_[0.,sd**2])
            direct=np.linalg.solve(lhs,m[:d+1,-1])
            errors.append(float(np.max(np.abs(direct-table[k,:d+1]))))
        assert np.isfinite(table).all() and np.all(table[:,d+1:]==0)
        solutions[name]=table.tolist()
    assert max(errors)<1e-5
    save('residual.json',solutions)
    return dict(payload=sha(OUT/'residual.json'),sources=420,clips=2940,gpu=False,
                folds=lock['folds'],penalty=lam,max_solver_drift=max(errors))


def main():
    start=time.monotonic()
    assert OUT.is_dir() and IN.is_dir()
    spec,lock=read('spec13.json'),read('lock13.json')
    assert spec['run_id']=='r13' and lock['protocol']==sha('spec13.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    fun=fit if lock['role']=='fit' else fold_run
    report=fun(spec['train'],lock)
    save('proof.json',dict(**report,protocol=lock['protocol'],revision=lock['revision'],
         role=lock['role'],index=lock['index'],build=sha('lock13.json'),
         elapsed=time.monotonic()-start,numpy=np.__version__))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
