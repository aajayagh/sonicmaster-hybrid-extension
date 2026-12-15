"""Private Kaggle CPU. Combine restored views, then apply the same k05 and R13 correction."""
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


def restore(bundle,sid,expected):
    raw=bundle.read(sid+'.f32')
    assert len(raw)==N*8 and hashlib.sha256(raw).hexdigest()==expected
    wave=np.frombuffer(raw,dtype='<f4').reshape(N,2)
    assert np.isfinite(wave).all() and np.any(wave)
    return wave


def mix(original,views,role):
    value=original.astype(np.float64)
    if role in VIEWS:
        return ((value+views[role])*.5).astype(np.float32)
    assert role in ('anchor','g100k5')
    for g in VIEWS:
        value+=views[g]
    value*=.25
    if role=='anchor':
        value=(value+original)*.5
    return value.astype(np.float32)


def main():
    t=time.monotonic()
    lock=read(Path('lock15.json'))
    spec=read(Path('spec15.json'))
    assert OUT.is_dir() and spec['run_id']=='r15' and sha(Path('spec15.json'))==lock['protocol']
    assert all(sha(Path(k))==v for k,v in lock['files'].items())
    role=lock['role']
    assert role in spec['renders'] and tuple(spec['views'])==VIEWS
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
    assert meta['protocol']==lock['protocol'] and meta['checkpoint']==spec['model']['checkpoint_sha256']
    ids=[r['sample_id'] for r in rows]
    assert ids==meta['ids']==sorted(records) and len(ids)==560
    subset=(role,) if role in VIEWS else VIEWS
    paths,exports,smoke={},{},{}
    with ExitStack() as stack:
        raw=stack.enter_context(ZipFile(single('float0.zip')))
        handles={g:stack.enter_context(ZipFile(single('view15-'+g+'.zip'))) for g in subset}
        assert all(h.namelist()==[sid+'.f32' for sid in ids] for h in handles.values())
        for i,row in enumerate(rows):
            sid=row['sample_id']
            original=float_wave(raw,records,M0,sid)
            views={g:restore(handles[g],sid,meta['files'][g][sid]) for g in subset}
            combined=mix(original,views,role)
            x,s=read_pair(ref/(sid+'_input.flac'),a0/row['a0_path'],row['input_sha256'],row['a0_sha256'])
            corrected=envelope(combined,s.T,.5)
            wave,gap=render(x.T,s.T,corrected,model,'paired',sid in ENV['smoke_ids'])
            if gap is not None:
                assert np.array_equal(mix(original,{g:original for g in subset},role),original)
                if role=='g100k5':
                    order=[views['lr'],original,views['neglr'],views['neg']]
                    independent=np.mean(np.stack(order),axis=0,dtype=np.float64).astype(np.float32)
                    assert float(np.max(np.abs(independent-combined)))<=1e-6
                smoke[sid]=gap
            path=TMP/'r15'/role/(sid+'.flac')
            wave24(path,wave)
            paths[sid]={role:path}
            exports[sid]=sha(path)
            if (i+1)%70==0:
                print('New render',role,i+1,flush=True)
    assert len(smoke)==8 and set(smoke)==set(ENV['smoke_ids'])
    save(OUT/'exports.json',exports)
    seal=sha(OUT/'exports.json')
    elapsed=time.monotonic()-t
    folder=OUT/('wave15-'+role)
    score(rows,ref,paths,[role],assets,folder,True)
    assert read(folder/'pq.json')['ids']==ids==sorted(read(folder/'spectral.json'))
    assert sha(OUT/'exports.json')==seal
    payload={k:sha(folder/k) for k in ('pq.json','spectral.json','embeddings.npz')}
    save(OUT/'proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],build=sha(Path('lock15.json')),
        role=role,model_sha=lock['model_sha'],views_sha=lock['views_sha'],identity=smoke,versions=versions,
        exports=seal,payload=payload,clips=560,sources=80,render_elapsed=elapsed,elapsed=time.monotonic()-t))


if __name__=='__main__':
    main()
