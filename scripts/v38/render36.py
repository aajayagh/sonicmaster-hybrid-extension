"""R36. One private CPU per role. Never score the fixed reference again."""
import hashlib
import json
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile
import time

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.v37.worker import (ENV, M0, N, OUT, TMP, install, read, read_pair, save,
                                score, sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .method13 import render as baseline
from .method16 import network
from .method17 import intervene
from .method36 import ARMS, guard, mix, probes
import torch
from .render17 import restore as raw_view
from .spatial17 import ratio
from .views15 import VIEWS

FIXED = "free29"


@torch.inference_mode()
def render(x,teacher,base,net,views,arm,smoke):
    guard()
    from .method32 import target, synth, spectrum
    from .phase_step import inverse
    z=target(x,teacher,base,net)
    rms=(torch.from_numpy(teacher.T.copy()).square().mean()+1.e-12).sqrt()
    fixed=synth(z,rms)
    out,diag=mix(teacher,fixed,views,arm,smoke)
    gap=None
    if smoke:
        same,_=mix(teacher,teacher,views,arm,True)
        gap=float(max(abs(base-inverse(spectrum(base),len(base))).max(),abs(same-teacher).max()))
        assert gap<=1.e-5
    assert diag['knots']==2581 and fixed.shape==teacher.shape==(N,2)
    values={FIXED:fixed,arm:out}
    records={FIXED:dict(clipped=int((abs(fixed)>1.).sum()),peak_change=0.),arm:diag}
    return values,gap,records


def after_export(rows,ref,paths,fixed,observations):
    from scripts.extension.a1_followup_score import audio
    with threadpool_limits(1,user_api='blas'):
        for row in rows:
            sid=row['sample_id']
            truth=audio(ref/(row['source_id']+'_clean.flac'),N)
            scale=np.sqrt(np.mean(np.square(truth,dtype=np.float64))+1.e-12)
            width=ratio(truth)
            for arm,p in {FIXED:fixed[sid],**paths[sid]}.items():
                wave=audio(p,N)
                error=np.sqrt(np.mean(np.square(wave.astype(np.float64)-truth)))/scale
                observations[sid][arm].update(nrmse=float(error),width=abs(ratio(wave)-width))
    return observations


def run():
    start=time.monotonic()
    spec=read(Path('spec36.json'))
    lock=read(Path('lock36.json'))
    assert spec['run_id']=='r36' and lock['protocol']==sha(Path('spec36.json'))
    role=lock['role']
    assert role in ('uniform','agree') and all(sha(Path(k))==h for k,h in lock['files'].items())
    arms=tuple(spec['groups'][role])
    assert arms==(role+'36',)
    assert sha(Path('residual.json'))==lock['model_sha']==spec['inputs']['residual']
    assert sha(Path('network.npz'))==lock['network']==spec['inputs']['fitboth']
    assert sha(Path('anchor.json'))==spec['inputs']['anchor']
    model=read(Path('residual.json'))
    expected=read(Path('anchor.json'))
    net=network(Path('network.npz'))
    assert arms[0] in ARMS and N==1320960 and VIEWS==('neg','lr','neglr')
    gates()
    versions=install()
    assert versions==spec['software']
    rows,ref,a0,assets,_=verify()
    assert probes()
    parity=single('parity0.json')
    assert sha(parity)==spec['data']['inputs']['parity0.json']
    records=read(parity)['records']
    manifest=single('views15.json')
    assert sha(manifest)==lock['views_sha']==spec['inputs']['views']
    views=read(manifest)
    assert views['protocol']==spec['parent']['r15']['protocol'] and views['checkpoint']==spec['model']['checkpoint_sha256']
    assert views['roles']==list(VIEWS) and set(views['files'])==set(VIEWS)
    ids=[row['sample_id'] for row in rows]
    assert ids==sorted(expected)==sorted(records)==views['ids'] and len(ids)==560
    take=[(r['sample_id'],r['a0_path'],r['input_sha256'],r['a0_sha256']) for r in rows]
    smoke=set(ENV['smoke_ids'])
    assert len(smoke)==8 and smoke<=set(ids)
    paths,anchors,checks,exports,obs={},{},{},{},{}
    fixed={}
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
            base,g1=baseline(x.T,s.T,envelope(z,s.T,.5),model,'paired',check)
            anchor=TMP/'r36'/'b100k5'/(sid+'.flac')
            wave24(anchor,base)
            if sha(anchor)!=expected[sid]:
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
                values,g2,diag=render(x.T,s.T,base,net,(original,extra['neg'],extra['lr'],extra['neglr']),arms[0],check)
            if check:
                checks[sid]=max(g0,g1,g2)
            else:
                elapsed+=time.monotonic()-tick
            paths[sid],exports[sid],obs[sid]={},{},diag
            for arm in (FIXED,*arms):
                dest=TMP/'r36'/arm/(sid+'.flac')
                wave24(dest,values[arm])
                if arm==FIXED:
                    fixed[sid]=dest
                else:
                    paths[sid][arm]=dest
                exports[sid][arm]=sha(dest)
            if (i+1)%70==0:
                print('R36 rendered',role,i+1,flush=True)
    assert set(checks)==smoke and sorted(exports)==ids and sorted(anchors)==ids
    assert all(sha(anchors[sid])==expected[sid] for sid in ids)
    assert all(sha(fixed[sid])==exports[sid][FIXED] for sid in ids)
    assert all(sha(paths[sid][k])==exports[sid][k] for sid in ids for k in arms)
    fixed_table={i:row[FIXED] for i,row in exports.items()}
    raw=json.dumps(fixed_table,sort_keys=True,separators=(',',':')).encode()
    assert hashlib.sha256(raw).hexdigest()==spec['inputs']['fixed_exports']
    save(OUT/'exports.json',exports)
    seal=sha(OUT/'exports.json')
    rendered=time.monotonic()-start
    dest=OUT/'wave36'
    tick=time.monotonic()
    score(rows,ref,paths,list(arms),assets,dest,True)
    timing=time.monotonic()-tick
    assert read(dest/'pq.json')['ids']==ids==sorted(read(dest/'spectral.json'))
    with np.load(dest/'embeddings.npz',allow_pickle=False) as z:
        assert list(z['ids'])==ids and all(z[k].shape==(560,512) for k in arms)
    save(OUT/'diagnostics.json',after_export(rows,ref,paths,fixed,obs))
    assert sha(OUT/'exports.json')==seal
    assert all(sha(fixed[sid])==exports[sid][FIXED] for sid in ids)
    assert all(sha(paths[sid][k])==exports[sid][k] for sid in ids for k in arms)
    payload={k:sha(dest/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    payload['diagnostics.json']=sha(OUT/'diagnostics.json')
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role=role,probes=True,build=sha(Path('lock36.json')),
         revision=lock['revision'],payload=payload,exports=seal,clips=560,sources=80,arms=list(arms),
         anchor=sha(Path('anchor.json')),network_sha=lock['network'],model_sha=lock['model_sha'],
         views_sha=lock['views_sha'],smoke=checks,gpu=False,timed_clips=552,filter_seconds=elapsed,
         render_elapsed=rendered,score_seconds=timing,elapsed=time.monotonic()-start,versions=versions))


if __name__=='__main__':
    run()
