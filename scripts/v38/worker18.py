"""R18. Full-pool FAD for five unconditional outputs for one fixed block of draws."""
import time
import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import PooledFAD, draw_weights
from .worker import OUTPUT, load, save, sha
from .worker07 import check_pack, matrix_hash, positions


def routing():
    spec=load('spec18.json')
    lock=load('lock18.json')
    assert spec['run_id']=='r18' and lock['protocol']==sha('spec18.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    ids=load('ids18.json')
    assert len(ids)==len(set(ids))==560 and ids==sorted(ids)
    src=[s.rsplit('_',1)[0] for s in ids]
    assert set(ids)=={f'{s}_deg{j}' for s in set(src) for j in range(1,8)}
    assert set(lock['arms'])==set(lock['old'])|set(spec['renders'])
    assert len(set(lock['arms']))==len(lock['arms'])==174
    rules={}
    w,n,g=draw_weights(src)
    assert (w.shape,n,g)==((10101,560),80,20)
    return spec,lock,ids,src,rules,w,n,g


def main():
    start=time.monotonic()
    spec,lock,ids,_,rules,w,_,_=routing()
    files=check_pack('waves18.json',lock['manifest'])
    assert set(files)=={'a0.bin'}|{m+'.bin' for m in spec['renders']}
    emb={}
    for k,path in files.items():
        with np.load(path,allow_pickle=False) as rows:
            assert list(rows['ids'])==ids
            for name in (['A0','clean'] if k=='a0.bin' else [k[:-4]]):
                emb[name]=rows[name]
                assert emb[name].shape==(560,512) and np.isfinite(emb[name]).all()
    idx=lock['index']
    where=positions(idx)
    columns={}
    for a in spec['renders']:
        actual=emb[a]
        fad=PooledFAD(emb['clean'],actual)
        columns[a]=np.asarray([fad(w[i]) for i in where])
        assert np.isfinite(columns[a]).all()
    with (OUTPUT/'draws.bin').open('xb') as out:
        np.savez_compressed(out,indices=np.asarray(where),**columns)
    save('proof.json',dict(role=lock['role'],index=idx,protocol=lock['protocol'],build=sha('lock18.json'),
         payload=sha(OUTPUT/'draws.bin'),weights=matrix_hash(w),count=len(where),
         numpy=np.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
