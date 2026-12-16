"""Render the three frozen systems in a single private CPU process before reading any scores."""
from pathlib import Path
import time
from scripts.v37.worker import ENV, OUT, TMP, install, read, read_pair, save, score, sha, verify, wave24


def run():
    started=time.monotonic()
    lock=read(Path('lock26.json'))
    spec=read(Path('spec26.json'))
    assert spec['run_id']=='r26' and lock['protocol']==sha(Path('spec26.json'))
    assert lock['role']=='render' and all(sha(Path(k))==h for k,h in lock['files'].items())
    versions=install()
    for k,v in spec['software'].items():
        assert versions[k]==v
    from .method26 import ARMS, predict, restore
    assert list(ARMS)==spec['renders']
    net=restore(Path('network.npz'))
    assert sum(v.numel() for v in net.parameters())==spec['train']['parameters']
    rows,ref,a0,assets,_=verify()
    ids=[row['sample_id'] for row in rows]
    assert ids==sorted(set(ids)) and len(ids)==560
    take=[(r['sample_id'],r['a0_path'],r['input_sha256'],r['a0_sha256']) for r in rows]
    smoke=set(ENV['smoke_ids'])
    assert len(smoke)==8 and smoke<=set(ids)
    paths,checks,exports={},{},{}
    elapsed=0.
    for i,(sid,path,xsha,ssha) in enumerate(take):
        x,s=read_pair(ref/(sid+'_input.flac'),a0/path,xsha,ssha)
        tick=time.monotonic()
        values,gap=predict(net,x,s,sid in smoke)
        if gap is None:
            elapsed+=time.monotonic()-tick
        else:
            checks[sid]=gap
        paths[sid]={}
        exports[sid]={}
        for arm in ARMS:
            dest=TMP/'r26'/arm/(sid+'.flac')
            wave24(dest,values[arm])
            paths[sid][arm]=dest
            exports[sid][arm]=sha(dest)
        if (i+1)%70==0:
            print('Rendered',i+1,flush=True)
    assert set(checks)==smoke and sorted(exports)==ids
    save(OUT/'exports.json',exports)
    bind=sha(OUT/'exports.json')
    render=time.monotonic()-started
    where=OUT/'wave26'
    tick=time.monotonic()
    score(rows,ref,paths,list(ARMS),assets,where,True)
    timing=time.monotonic()-tick
    assert read(where/'pq.json')['ids']==ids and sorted(read(where/'spectral.json'))==ids
    import numpy as np
    with np.load(where/'embeddings.npz',allow_pickle=False) as z:
        assert list(z['ids'])==ids and all(z[k].shape==(560,512) for k in ARMS)
    payload={k:sha(where/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    assert sha(OUT/'exports.json')==bind
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role='render',build=sha(Path('lock26.json')),
        revision=lock['revision'],payload=payload,exports=bind,clips=560,sources=80,arms=list(ARMS),
        network_sha=sha(Path('network.npz')),smoke_swaps=checks,gpu=False,timed_clips=552,
        filter_seconds=elapsed,render_elapsed=render,score_seconds=timing,
        elapsed=time.monotonic()-started,versions=versions))


if __name__=='__main__':
    run()
