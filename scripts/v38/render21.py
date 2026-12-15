"""One CPU arm on the original owner. Use the released scorer after the render manifest is frozen."""
from pathlib import Path
from zipfile import ZipFile
import time

from scripts.v37.worker import (ENV, M0, OUT, TMP, install, read, read_pair, save, score,
                                sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .method13 import render
from .method21 import correct, USE
from .method16 import network
from .matrix21 import constructed


def run():
    started=time.monotonic()
    lock=read(Path('lock21.json'))
    spec=read(Path('spec21.json'))
    assert spec['run_id']=='r21' and sha(Path('spec21.json'))==lock['protocol']
    assert all(sha(Path(k))==h for k,h in lock['files'].items())
    kind=lock['role']
    assert kind in spec['renders']
    assert sha(Path('residual.json'))==lock['model_sha']
    model=read(Path('residual.json'))
    assert sorted(model)==['intercept','paired','single']
    if USE[kind] is None:
        assert lock['network_sha'] is None and not Path('network.npz').exists()
    else:
        assert sha(Path('network.npz'))==lock['network_sha']==spec['inputs']['fitboth']
    assert sha(Path('paired.json'))==spec['inputs']['paired_exports']
    prior=read(Path('paired.json'))
    net=network(Path('network.npz')) if USE[kind] else None
    assert lock['predictor']==USE[kind]
    gates()
    assert constructed()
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
    extra_seconds=0.
    drifts=[]
    paths,checks,exports,previous_checks={},{},{},{}
    with ZipFile(single('float0.zip')) as bundle:
        for j,(sid,path,xsha,ssha) in enumerate(take):
            x,s=read_pair(ref/(sid+'_input.flac'),a0/path,xsha,ssha)
            raw=float_wave(bundle,records,M0,sid)
            base=envelope(raw,s.T,.5)
            paired,old_gap=render(x.T,s.T,base,model,'paired',sid in smoke)
            probe=TMP/'r21'/kind/'raw'/(sid+'.flac')
            wave24(probe,paired)
            if sha(probe)!=prior[sid]:
                print('BASE_HASH',j,sha(probe),prior[sid],flush=True)
                raise ValueError('Paired export changed before scoring')
            if old_gap is not None:
                previous_checks[sid]=old_gap
            tick=time.monotonic()
            waveform,gap,drift=correct(x.T,s.T,paired,net,kind,sid in smoke)
            drifts.append(drift)
            if sid not in smoke:
                extra_seconds+=time.monotonic()-tick
            if gap is not None:
                checks[sid]=gap
            dest=TMP/'r21'/kind/(sid+'.flac')
            wave24(dest,waveform)
            paths[sid]={kind:dest}
            exports[sid]=sha(dest)
            if (j+1)%70==0:
                print('New render',kind,j+1,flush=True)
    assert set(previous_checks)==smoke
    assert len(drifts)==560 and max(d['required'] for d in drifts)<=1e-6
    assert set(checks)==smoke and sorted(exports)==ids
    save(OUT/'exports.json',exports)
    bind=sha(OUT/'exports.json')
    render_elapsed=time.monotonic()-started
    where=OUT/('wave21-'+kind)
    tick=time.monotonic()
    score(rows,ref,paths,[kind],assets,where,True)
    score_seconds=time.monotonic()-tick
    assert read(where/'pq.json')['ids']==ids and sorted(read(where/'spectral.json'))==ids
    payload={k:sha(where/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    assert sha(OUT/'exports.json')==bind
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role=kind,build=sha(Path('lock21.json')),
        revision=lock['revision'],payload=payload,exports=bind,clips=560,sources=80,
        predictor=USE[kind],network_sha=lock['network_sha'],prior_sha=sha(Path('paired.json')),
        conservation_max=max(d['required'] for d in drifts),conservation_n=len(drifts),
        peak_iterations=max(d['iterations'] for d in drifts),min_gain=min(d['gain_min'] for d in drifts),
        max_gain=max(d['gain_max'] for d in drifts),solver_error=max(d['internal'] for d in drifts),
        frequency_l1=max(d['frequency'] for d in drifts),frame_l1=max(d['frame'] for d in drifts),
        constructed_checks=True,
        filter_seconds=extra_seconds,score_seconds=score_seconds,timed_clips=552,
        prior_identity=previous_checks,versions=versions,model_sha=lock['model_sha'],identity=checks,render_elapsed=render_elapsed,elapsed=time.monotonic()-started))


if __name__=='__main__':
    run()
