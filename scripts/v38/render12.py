"""One CPU arm on the original owner. Use the released scorer after the render manifest is frozen."""
from pathlib import Path
from zipfile import ZipFile
import time

from scripts.v37.worker import (ENV, M0, OUT, TMP, install, read, read_pair, save, score,
                                sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .structure_transfer import check_masks, render


def run():
    started=time.monotonic()
    lock=read(Path('lock12.json'))
    spec=read(Path('spec12.json'))
    assert spec['run_id']=='r12' and sha(Path('spec12.json'))==lock['protocol']
    assert all(sha(Path(k))==h for k,h in lock['files'].items())
    kind=lock['role']
    assert kind in spec['renders']
    gates()
    versions=install()
    for k,v in spec['software'].items():
        assert versions[k]==v,(k,versions[k],v)
    rows,ref,a0,assets,_=verify()
    parity=single('parity0.json')
    assert sha(parity)==spec['data']['inputs']['parity0.json']
    records=read(parity)['records']
    ids=[row['sample_id'] for row in rows]
    assert sorted(records)==ids and len(ids)==560
    # Isolate the allowlist of paths and digests before rendering. Never supply tags to render().
    take=[(row['sample_id'],row['a0_path'],row['input_sha256'],row['a0_sha256']) for row in rows]
    smoke=set(ENV['smoke_ids'])
    assert len(smoke)==8 and smoke<=set(ids)
    tests=check_masks()
    paths,checks,exports,mass={},{},{},{}
    with ZipFile(single('float0.zip')) as bundle:
        for j,(sid,path,xsha,ssha) in enumerate(take):
            raw=float_wave(bundle,records,M0,sid)
            x,s=read_pair(ref/(sid+'_input.flac'),a0/path,xsha,ssha)
            base=envelope(raw,s.T,.5)
            waveform,diag=render(x.T,base,s.T,kind)
            mass[sid]=diag
            if sid in smoke:
                identity,_=render(x.T,base,base,kind)
                gap=float(abs(identity-base).max())
                assert gap<=1e-5
                checks[sid]=gap
            dest=TMP/'r12'/kind/(sid+'.flac')
            wave24(dest,waveform)
            paths[sid]={kind:dest}
            exports[sid]=sha(dest)
            if (j+1)%70==0:
                print('New render',kind,j+1,flush=True)
    assert set(checks)==smoke and sorted(exports)==ids
    assert sorted(mass)==ids
    save(OUT/'exports.json',exports)
    save(OUT/'mass.json',mass)
    mass_sha=sha(OUT/'mass.json')
    bind=sha(OUT/'exports.json')
    render_elapsed=time.monotonic()-started
    where=OUT/('wave12-'+kind)
    score(rows,ref,paths,[kind],assets,where,True)
    assert read(where/'pq.json')['ids']==ids and sorted(read(where/'spectral.json'))==ids
    payload={k:sha(where/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    assert sha(OUT/'exports.json')==bind
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role=kind,build=sha(Path('lock12.json')),
        revision=lock['revision'],payload=payload,exports=bind,clips=560,sources=80,
        tests=tests,mass=mass_sha,versions=versions,identity=checks,render_elapsed=render_elapsed,elapsed=time.monotonic()-started))


if __name__=='__main__':
    run()
