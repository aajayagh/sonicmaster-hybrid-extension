"""Run two frozen corrections per CPU, checking every PCM24 anchor before scoring."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import time

import numpy as np
import torch
import soundfile as sf
from threadpoolctl import threadpool_limits
from scripts.v37.worker import (ENV,M0,OUT,TMP,install,read,read_pair,save,score,sha,single,verify,wave24)
from scripts.v37.export import envelope,float_wave,gates
from .method13 import render
from .gradient31 import constructed
from .method31 import network,correct,GROUPS


def run():
    started=time.monotonic()
    lock=read(Path('lock31.json'))
    cfg=read(Path('spec31.json'))
    assert cfg['run_id']=='r31' and sha(Path('spec31.json'))==lock['protocol']
    assert all(sha(Path(k))==h for k,h in lock['files'].items())
    role=lock['role']
    arms=GROUPS[role]
    assert list(arms)==cfg['groups'][role]
    assert sha(Path('residual.json'))==cfg['inputs']['residual']
    assert sha(Path('paired.json'))==cfg['inputs']['paired_exports']
    assert sha(Path('network.npz'))==lock['network']
    prior=read(Path('paired.json'))
    model=read(Path('residual.json'))
    assert sorted(model)==['intercept','paired','single']
    net=network(Path('network.npz'))
    gates()
    versions=install()
    for k,v in cfg['software'].items():
        assert versions[k]==v,(k,versions[k],v)
    with threadpool_limits(1,user_api='blas'):
        direct_error=constructed()
    rows,ref,a0,assets,_=verify()
    parity=single('parity0.json')
    assert sha(parity)==cfg['data']['inputs']['parity0.json']
    records=read(parity)['records']
    ids=[r['sample_id'] for r in rows]
    assert sorted(records)==ids==sorted(prior) and len(ids)==560
    take=[(r['sample_id'],r['a0_path'],r['input_sha256'],r['a0_sha256']) for r in rows]
    smoke=set(ENV['smoke_ids'])
    assert len(smoke)==8 and smoke<=set(ids)
    elapsed=0.
    paths,anchors,checks,exports,diagnostics={},{},{},{},{}
    with ZipFile(single('float0.zip')) as bundle:
        for i,(sid,path,xsha,ssha) in enumerate(take):
            x,s=read_pair(ref/(sid+'_input.flac'),a0/path,xsha,ssha)
            raw=float_wave(bundle,records,M0,sid)
            base=envelope(raw,s.T,.5)
            paired,old=render(x.T,s.T,base,model,'paired',sid in smoke)
            probe=TMP/'r31'/role/'base'/(sid+'.flac')
            wave24(probe,paired)
            if sha(probe)!=prior[sid]:
                print('BASE_HASH',i,sha(probe),prior[sid],flush=True)
                print('BASE_ENV',torch.backends.cpu.get_cpu_capability(),torch.get_num_threads(),
                      torch.get_num_interop_threads(),sf.__libsndfile_version__,flush=True)
                print('BASE_ARRAY',i,*(hashlib.sha256(v.tobytes()).hexdigest()
                      for v in (raw,base,paired)),flush=True)
                raise ValueError('Paired export changed before scoring')
            anchors[sid]=probe
            start=time.monotonic()
            values,gap,diag=correct(x.T,s.T,paired,net,role,sid in smoke)
            if sid in smoke:
                checks[sid]=max(old,gap)
            else:
                elapsed+=time.monotonic()-start
            paths[sid],exports[sid],diagnostics[sid]={},{},diag
            for arm in arms:
                path=TMP/'r31'/arm/(sid+'.flac')
                wave24(path,values[arm])
                exports[sid][arm]=sha(path)
                paths[sid][arm]=path
            if (i+1)%70==0:
                print('R31 rendered',role,i+1,flush=True)
    assert set(checks)==smoke and sorted(exports)==ids
    assert all(sha(anchors[sid])==prior[sid] for sid in ids)
    assert all(sha(paths[sid][k])==exports[sid][k] for sid in ids for k in arms)
    save(OUT/'exports.json',exports)
    save(OUT/'diagnostics.json',diagnostics)
    sealed=sha(OUT/'exports.json')
    rendered=time.monotonic()-started
    where=OUT/'wave31'
    start=time.monotonic()
    score(rows,ref,paths,list(arms),assets,where,True)
    scoring=time.monotonic()-start
    assert read(where/'pq.json')['ids']==ids==sorted(read(where/'spectral.json'))
    with np.load(where/'embeddings.npz',allow_pickle=False) as data:
        assert list(data['ids'])==ids and all(data[k].shape==(560,512) for k in arms)
    assert sha(OUT/'exports.json')==sealed
    assert all(sha(paths[sid][k])==exports[sid][k] for sid in ids for k in arms)
    payload={k:sha(where/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    payload['diagnostics.json']=sha(OUT/'diagnostics.json')
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role=role,build=sha(Path('lock31.json')),
         revision=lock['revision'],payload=payload,exports=sealed,clips=560,sources=80,arms=list(arms),
         prior_sha=sha(Path('paired.json')),network_sha=lock['network'],model_sha=sha(Path('residual.json')),
         identity=checks,gpu=False,timed_clips=552,filter_seconds=elapsed,dense_error=direct_error,
         render_elapsed=rendered,score_seconds=scoring,elapsed=time.monotonic()-started,versions=versions))


if __name__=='__main__':
    run()
