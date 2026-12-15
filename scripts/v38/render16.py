"""One CPU arm on the original owner. Use the released scorer after the render manifest is frozen."""
from pathlib import Path
from zipfile import ZipFile
import time

from scripts.v37.worker import (ENV, M0, OUT, TMP, install, read, read_pair, save, score,
                                sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .method13 import render
from .method16 import correct, network, USE


def run():
    started=time.monotonic()
    lock=read(Path('lock16.json'))
    spec=read(Path('spec16.json'))
    assert spec['run_id']=='r16' and sha(Path('spec16.json'))==lock['protocol']
    assert all(sha(Path(k))==h for k,h in lock['files'].items())
    kind=lock['role']
    assert kind in spec['renders']
    assert sha(Path('residual.json'))==lock['model_sha']
    model=read(Path('residual.json'))
    assert sorted(model)==['intercept','paired','single']
    assert sha(Path('network.npz'))==lock['network_sha']
    assert sha(Path('paired.json'))==spec['inputs']['paired_exports']
    prior=read(Path('paired.json'))
    net=network(Path('network.npz'))
    assert lock['predictor']==USE[kind]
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
    paths,checks,exports,previous_checks={},{},{},{}
    with ZipFile(single('float0.zip')) as bundle:
        for j,(sid,path,xsha,ssha) in enumerate(take):
            raw=float_wave(bundle,records,M0,sid)
            x,s=read_pair(ref/(sid+'_input.flac'),a0/path,xsha,ssha)
            base=envelope(raw,s.T,.5)
            paired,old_gap=render(x.T,s.T,base,model,'paired',sid in smoke)
            # Verify the original encoded artifact without replacing the unquantized signal.
            probe=TMP/'r16'/kind/'raw'/(sid+'.flac')
            wave24(probe,paired)
            assert sha(probe)==prior[sid]
            waveform,gap=correct(x.T,s.T,paired,net,kind,sid in smoke)
            if old_gap is not None:
                previous_checks[sid]=old_gap
            if gap is not None:
                checks[sid]=gap
            dest=TMP/'r16'/kind/(sid+'.flac')
            wave24(dest,waveform)
            paths[sid]={kind:dest}
            exports[sid]=sha(dest)
            if (j+1)%70==0:
                print('New render',kind,j+1,flush=True)
    assert set(previous_checks)==set(checks)==smoke and sorted(exports)==ids
    save(OUT/'exports.json',exports)
    bind=sha(OUT/'exports.json')
    render_elapsed=time.monotonic()-started
    where=OUT/('wave16-'+kind)
    score(rows,ref,paths,[kind],assets,where,True)
    assert read(where/'pq.json')['ids']==ids and sorted(read(where/'spectral.json'))==ids
    payload={k:sha(where/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    assert sha(OUT/'exports.json')==bind
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role=kind,build=sha(Path('lock16.json')),
        revision=lock['revision'],payload=payload,exports=bind,clips=560,sources=80,
        predictor=USE[kind],network_sha=lock['network_sha'],prior_sha=sha(Path('paired.json')),
        prior_identity=previous_checks,versions=versions,model_sha=lock['model_sha'],identity=checks,render_elapsed=render_elapsed,elapsed=time.monotonic()-started))


if __name__=='__main__':
    run()
