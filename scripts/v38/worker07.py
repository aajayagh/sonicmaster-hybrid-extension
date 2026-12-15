"""R07. Compute only new policy FAD draws, then reuse pinned old draws for paired contrasts."""
import hashlib
import time
import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v37.frozen_stats import PooledFAD, draw_weights
from .method07 import route
from .worker import M0, ROOT, OUTPUT, load, save, sha


def inputs():
    spec=load('protocol.json')
    build=load('build.json')
    assert spec['run_id']=='r07' and build['protocol']==sha('protocol.json')
    assert all(sha(k)==v for k,v in build['files'].items())
    ids,u,d=load('routing.json')
    assert len(set(ids))==len(ids)==len(u)==len(d)==560
    src=[sid.rsplit('_',1)[0] for sid in ids]
    assert set(ids)=={f'{s}_deg{i}' for s in set(src) for i in range(1,8)}
    rules=route(np.asarray(u),np.asarray(d),spec)
    assert set(build['arms'])==set(rules)|{'A0','M0','k05','k1','r0.25','r0.5','r0.75','r1'}
    assert set(spec['control_names']).isdisjoint(spec['alternatives'])
    weights,n,g=draw_weights(src)
    assert (n,g,weights.shape)==(80,20,(10101,560))
    return spec,build,ids,src,rules,weights,n,g


def matrix_hash(weights):
    return hashlib.sha256(weights.astype('<i4').tobytes()).hexdigest()


def check_pack(index, expected):
    file, = ROOT.rglob(index)
    assert sha(file)==expected
    paths={k:file.parent/k for k in load(file)['files']}
    assert all(sha(path)==load(file)['files'][k] for k,path in paths.items())
    return paths


def positions(i):
    return ([0] if i==0 else [])+list(range(i*1250+1,(i+1)*1250+1))+(list(range(10001,10101)) if i==7 else [])


def run():
    start=time.monotonic()
    spec,build,ids,src,rules,w,n,g=inputs()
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
    assert len(selected)==spec['counting']['new_variants']
    results={}
    for a in selected:
        mask,keep=rules[a]
        y=np.where(mask[:,None],emb[keep],emb['A0'])
        f=PooledFAD(emb['clean'],y)
        results[a]=np.asarray([f(w[i]) for i in indices])
        assert np.isfinite(results[a]).all()
        if len(results)%6==0:
            print('New FAD columns',len(results),flush=True)
    with (OUTPUT/'draws.bin').open('xb') as f:
        np.savez_compressed(f,indices=np.asarray(indices),**results)
    save('proof.json',dict(index=idx,protocol=build['protocol'],build=sha('build.json'),count=len(indices),
        payload=sha(OUTPUT/'draws.bin'),weights=matrix_hash(w),numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
