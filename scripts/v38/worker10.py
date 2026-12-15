"""R10 pooled measurements for decisions previously frozen by the training job."""
import time
import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import PooledFAD, draw_weights
from .worker import M0, OUTPUT, load, save, sha
from .worker07 import check_pack, matrix_hash, positions


def planned():
    spec=load('spec10.json')
    build=load('lock10.json')
    assert spec['run_id']=='r10' and build['protocol']==sha('spec10.json')
    assert all(sha(k)==v for k,v in build['files'].items())
    assert build['routes']==sha('routes.json')
    data=load('routes.json')
    ids=data['ids']
    assert len(set(ids))==len(ids)==560
    src=[sid.rsplit('_',1)[0] for sid in ids]
    assert set(ids)=={f'{s}_deg{i}' for s in set(src) for i in range(1,8)}
    rules={}
    for name,(mask,keep) in data['routes'].items():
        assert len(mask)==560 and all(type(v) is bool for v in mask)
        assert keep in ('M0','k05')
        rules[name]=(np.asarray(mask,dtype=bool),keep)
    assert set(rules)==set(spec['ablation']+spec['alternatives'])
    assert set(rules).isdisjoint(build['old'])
    assert set(build['arms'])==set(rules)|set(build['old'])
    assert set(spec['control_names']).isdisjoint(spec['alternatives'])
    weights,n,g=draw_weights(src)
    assert (n,g,weights.shape)==(80,20,(10101,560))
    return spec,build,ids,src,rules,weights,n,g


def run():
    start=time.monotonic()
    spec,build,ids,src,rules,w,n,g=planned()
    files=check_pack('r06-index.json',build['manifest'])
    emb={}
    for key, mapping in [('a0.bin',{'A0':'A0','clean':'clean'}),('p0.bin',{'M0':M0}),('p2.bin',{'k05':'k05'})]:
        with np.load(files[key],allow_pickle=False) as arr:
            assert list(arr['ids'])==ids
            for label,name in mapping.items():
                emb[label]=arr[name]
                assert emb[label].shape==(560,512) and np.isfinite(emb[label]).all()
    idx=build['index']
    indices=positions(idx)
    selected=[a for a in build['arms'] if a not in build['old']]
    assert len(selected)==spec['counting']['columns_added']
    results={}
    for a in selected:
        mask,keep=rules[a]
        y=np.where(mask[:,None],emb[keep],emb['A0'])
        f=PooledFAD(emb['clean'],y)
        results[a]=np.asarray([f(w[i]) for i in indices])
        assert np.isfinite(results[a]).all()
        if len(results)%6==0:
            print('Risk policies',len(results),flush=True)
    with (OUTPUT/'draws.bin').open('xb') as f:
        np.savez_compressed(f,indices=np.asarray(indices),**results)
    save('proof.json',dict(index=idx,protocol=build['protocol'],build=sha('lock10.json'),count=len(indices),
        payload=sha(OUTPUT/'draws.bin'),weights=matrix_hash(w),numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
