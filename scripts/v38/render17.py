"""Private Kaggle CPU. Freeze the crossed stereo exports before measuring any reference errors."""
from contextlib import ExitStack
import hashlib
from pathlib import Path
import time
from zipfile import ZipFile

import numpy as np

from scripts.v37.worker import (M0,N,OUT,TMP,ENV,read,read_pair,install,save,score,sha,single,verify,wave24)
from scripts.v37.export import envelope,float_wave,gates
from .method13 import render
from .views15 import VIEWS
from .method17 import COMPONENTS, intervene
from .spatial17 import cancellation, measure


def restore(bundle,sid,expected):
    raw=bundle.read(sid+'.f32')
    assert len(raw)==N*8 and hashlib.sha256(raw).hexdigest()==expected
    wave=np.frombuffer(raw,dtype='<f4').reshape(N,2)
    assert np.isfinite(wave).all() and np.any(wave)
    return wave


def main():
    t=time.monotonic()
    lock=read(Path('lock17.json'))
    spec=read(Path('spec17.json'))
    assert OUT.is_dir() and spec['run_id']=='r17' and sha(Path('spec17.json'))==lock['protocol']
    assert all(sha(Path(k))==v for k,v in lock['files'].items())
    role=lock['role']
    assert role in spec['renders'] and tuple(spec['views'])==VIEWS
    assert {k:list(v) for k,v in COMPONENTS.items()}==spec['components']
    assert sha(Path('residual.json'))==lock['model_sha']==spec['inputs']['residual']
    model=read(Path('residual.json'))
    gates()
    versions=install()
    assert versions==spec['software']
    rows,ref,a0,assets,_=verify()
    parity=single('parity0.json')
    assert sha(parity)==spec['data']['inputs']['parity0.json']
    records=read(parity)['records']
    manifest=single('views15.json')
    assert sha(manifest)==lock['views_sha']
    meta=read(manifest)
    assert meta['protocol']==spec['inputs']['r15_protocol'] and meta['checkpoint']==spec['model']['checkpoint_sha256']
    ids=[r['sample_id'] for r in rows]
    assert ids==meta['ids']==sorted(records) and len(ids)==560
    subset=VIEWS
    whitelisted=[(r["sample_id"],r["a0_path"],r["input_sha256"],r["a0_sha256"]) for r in rows]
    diagnostic={}
    timing=dict(cross=0.,postprocess=0.)
    paths,exports,smoke={},{},{}
    with ExitStack() as stack:
        raw=stack.enter_context(ZipFile(single('float0.zip')))
        handles={g:stack.enter_context(ZipFile(single('view15-'+g+'.zip'))) for g in subset}
        assert all(h.namelist()==[sid+'.f32' for sid in ids] for h in handles.values())
        for i,(sid,teacher,xsha,ssha) in enumerate(whitelisted):
            original=float_wave(raw,records,M0,sid)
            views={g:restore(handles[g],sid,meta['files'][g][sid]) for g in subset}
            x,s=read_pair(ref/(sid+'_input.flac'),a0/teacher,xsha,ssha)
            smoke_id=sid in ENV['smoke_ids']
            t0=time.monotonic()
            combined,cross,raw_pair=intervene(original,views['neg'],views['lr'],views['neglr'],s.T,role,smoke_id)
            t1=time.monotonic()
            corrected=envelope(combined,s.T,.5)
            wave,gap=render(x.T,s.T,corrected,model,'paired',smoke_id)
            if not smoke_id:
                timing['cross']+=t1-t0
                timing['postprocess']+=time.monotonic()-t1
            if cross is not None:
                smoke[sid]=max(cross,gap)
            if role=='reverse17':
                diagnostic[sid]=cancellation(*raw_pair)
            path=TMP/'r17'/role/(sid+'.flac')
            wave24(path,wave)
            paths[sid]={role:path}
            exports[sid]=sha(path)
            if (i+1)%70==0:
                print('New render',role,i+1,flush=True)
    assert len(smoke)==8 and set(smoke)==set(ENV['smoke_ids'])
    save(OUT/'exports.json',exports)
    seal=sha(OUT/'exports.json')
    elapsed=time.monotonic()-t
    folder=OUT/('wave17-'+role)
    score_start=time.monotonic()
    score(rows,ref,paths,[role],assets,folder,True)
    scoring_seconds=time.monotonic()-score_start
    assert read(folder/'pq.json')['ids']==ids==sorted(read(folder/'spectral.json'))
    assert sha(OUT/'exports.json')==seal
    # The original scorer output remains untouched. Retain its digest to
    # check the score-only portion of the annotated file on collection.
    scored=read(folder/'spectral.json')
    diagnostic_start=time.monotonic()
    measure(rows,ref,a0,paths,role,scored,diagnostic)
    diagnostic_seconds=time.monotonic()-diagnostic_start
    save(OUT/'measured17.json',scored)
    assert all(sha(paths[sid][role])==exports[sid] for sid in ids)
    payload={k:sha(folder/k) for k in ('pq.json','embeddings.npz')}
    payload['spectral.json']=sha(OUT/'measured17.json')
    save(OUT/'proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],build=sha(Path('lock17.json')),
        role=role,model_sha=lock['model_sha'],views_sha=lock['views_sha'],identity=smoke,versions=versions,
        exports=seal,payload=payload,scorer_sha=sha(folder/'spectral.json'),
        scoring_seconds=scoring_seconds,diagnostic_seconds=diagnostic_seconds,
        timing=timing,timed_clips=552,clips=560,sources=80,render_elapsed=elapsed,elapsed=time.monotonic()-t))


if __name__=='__main__':
    main()
