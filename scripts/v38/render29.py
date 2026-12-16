"""Private R29. Reconstruct the exact R17 anchor before rendering the three fixed corrections."""
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile
import time

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v37.worker import (ENV, M0, N, OUT, TMP, install, read, read_pair, save,
                                score, sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .method13 import render
from .method16 import network
from .method17 import intervene
from .method29 import ARMS, restore
from .render17 import restore as raw_view
from .spatial17 import distance, ratio, spatial_matrix
from .views15 import VIEWS


def after_export(rows,ref,paths,prior,observations):
    from scripts.extension.a1_followup_score import audio
    evidence={}
    for row in rows:
        sid=row['sample_id']
        reference=audio(ref/(row['source_id']+'_clean.flac'),N)
        truth=spatial_matrix(reference)
        anchor=audio(prior[sid],N)
        baseline=spatial_matrix(anchor)
        width=ratio(reference)
        data={'b100k5':dict(covariance=distance(truth,anchor),width=abs(ratio(anchor)-width))}
        for arm in ARMS:
            wave=audio(paths[sid][arm],N)
            data[arm]=dict(covariance=distance(truth,wave),width=abs(ratio(wave)-width),
                           drift=distance(baseline,wave),**observations[sid][arm])
        evidence[sid]=data
    return evidence


def run():
    start=time.monotonic()
    spec=read(Path('spec29.json'))
    lock=read(Path('lock29.json'))
    assert spec['run_id']=='r29' and lock['protocol']==sha(Path('spec29.json'))
    assert lock['role']=='render' and all(sha(Path(k))==h for k,h in lock['files'].items())
    assert spec['renders']==list(ARMS)
    assert sha(Path('residual.json'))==lock['model_sha']==spec['inputs']['residual']
    assert sha(Path('network.npz'))==lock['network']==spec['inputs']['fitboth']
    assert sha(Path('anchor.json'))==spec['inputs']['anchor']
    model=read(Path('residual.json'))
    expected=read(Path('anchor.json'))
    net=network(Path('network.npz'))
    gates()
    versions=install()
    assert versions==spec['software']
    rows,ref,a0,assets,_=verify()
    parity=single('parity0.json')
    assert sha(parity)==spec['data']['inputs']['parity0.json']
    records=read(parity)['records']
    manifest=single('views15.json')
    assert sha(manifest)==lock['views_sha']==spec['inputs']['views']
    views=read(manifest)
    assert views['protocol']==spec['parent']['r15']['protocol'] and views['checkpoint']==spec['model']['checkpoint_sha256']
    ids=[row['sample_id'] for row in rows]
    assert ids==sorted(expected)==sorted(records)==views['ids'] and len(ids)==560
    take=[(r['sample_id'],r['a0_path'],r['input_sha256'],r['a0_sha256']) for r in rows]
    smoke=set(ENV['smoke_ids'])
    assert len(smoke)==8 and smoke<=set(ids)
    paths,anchors,checks,exports,obs={},{},{},{},{}
    elapsed=0.
    with ExitStack() as stack:
        raw=stack.enter_context(ZipFile(single('float0.zip')))
        handles={g:stack.enter_context(ZipFile(single('view15-'+g+'.zip'))) for g in VIEWS}
        assert all(h.namelist()==[sid+'.f32' for sid in ids] for h in handles.values())
        for i,(sid,path,xsha,ssha) in enumerate(take):
            original=float_wave(raw,records,M0,sid)
            extra={g:raw_view(handles[g],sid,views['files'][g][sid]) for g in VIEWS}
            x,s=read_pair(ref/(sid+'_input.flac'),a0/path,xsha,ssha)
            check=sid in smoke
            z,g0,_=intervene(original,extra['neg'],extra['lr'],extra['neglr'],s.T,'b100k5',check)
            base,g1=render(x.T,s.T,envelope(z,s.T,.5),model,'paired',check)
            anchor=TMP/'r29'/'b100k5'/(sid+'.flac')
            wave24(anchor,base)
            if sha(anchor)!=expected[sid]:
                import hashlib
                import torch
                import soundfile as sf
                print('ANCHOR_HASH',i,sha(anchor),expected[sid],flush=True)
                print('ANCHOR_ENV',torch.backends.cpu.get_cpu_capability(),torch.get_num_threads(),
                      torch.get_num_interop_threads(),sf.__libsndfile_version__,flush=True)
                print('ANCHOR_ARRAY',i,*(hashlib.sha256(v.tobytes()).hexdigest()
                      for v in (original,z,base)),flush=True)
                raise ValueError(f'Pre-score anchor mismatch at index {i}')
            anchors[sid]=anchor
            tick=time.monotonic()
            with threadpool_limits(1,user_api='blas'):
                values,g2,diag,keep=restore(x.T,s.T,base,net,check)
            if check:
                checks[sid]=max(g0,g1,g2)
            else:
                elapsed+=time.monotonic()-tick
            paths[sid],exports[sid],obs[sid]={},{},{}
            for arm in ARMS:
                dest=TMP/'r29'/arm/(sid+'.flac')
                wave24(dest,values[arm])
                paths[sid][arm]=dest
                exports[sid][arm]=sha(dest)
                info=diag[arm]
                obs[sid][arm]=dict(before=info['covariance'],power=info['energy'],peak_db=info['peak_db'],
                                    clipped=int(np.sum(abs(values[arm])>1)))
            obs[sid]['project29']['retained']=keep
            if (i+1)%70==0:
                print('R29 rendered',i+1,flush=True)
    assert set(checks)==smoke and sorted(exports)==ids and sorted(anchors)==ids
    assert all(sha(anchors[sid])==expected[sid] for sid in ids)
    assert all(sha(paths[sid][k])==exports[sid][k] for sid in ids for k in ARMS)
    save(OUT/'exports.json',exports)
    seal=sha(OUT/'exports.json')
    rendered=time.monotonic()-start
    dest=OUT/'wave29'
    tick=time.monotonic()
    score(rows,ref,paths,list(ARMS),assets,dest,True)
    timing=time.monotonic()-tick
    assert read(dest/'pq.json')['ids']==ids==sorted(read(dest/'spectral.json'))
    with np.load(dest/'embeddings.npz',allow_pickle=False) as z:
        assert list(z['ids'])==ids and all(z[k].shape==(560,512) for k in ARMS)
    save(OUT/'spatial.json',after_export(rows,ref,paths,anchors,obs))
    assert sha(OUT/'exports.json')==seal
    assert all(sha(paths[sid][k])==exports[sid][k] for sid in ids for k in ARMS)
    payload={k:sha(dest/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    payload['spatial.json']=sha(OUT/'spatial.json')
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role='render',build=sha(Path('lock29.json')),
         revision=lock['revision'],payload=payload,exports=seal,clips=560,sources=80,arms=list(ARMS),
         anchor=sha(Path('anchor.json')),network_sha=lock['network'],model_sha=lock['model_sha'],
         views_sha=lock['views_sha'],smoke=checks,gpu=False,timed_clips=552,filter_seconds=elapsed,
         render_elapsed=rendered,score_seconds=timing,elapsed=time.monotonic()-start,versions=versions))


if __name__=='__main__':
    run()
