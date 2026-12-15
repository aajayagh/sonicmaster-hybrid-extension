"""One CPU arm on the original owner. Use the released scorer after the render manifest is frozen."""
from pathlib import Path
from zipfile import ZipFile
import time

from scripts.v37.worker import (ENV, M0, OUT, TMP, install, read, read_pair, save, score,
                                sha, single, verify, wave24)
from scripts.v37.export import envelope, float_wave, gates
from .method13 import render
from .method23 import correct, USE
from .method16 import network
from .method23 import gains
import numpy as np


def constructed(kind):
    power = np.array([[1., 0., 1.], [0., 0., 0.], [1., 3., 4.]], dtype=np.float64)
    power = np.pad(power, ((0, 0), (0, 1022)))
    g = np.zeros_like(power)
    g[:, 1] = .3
    g[:, 2] = -.2
    out, counts = gains(power, g, kind)
    assert not np.any(out[power == 0]) and sum(counts.values()) == 3
    assert np.isfinite(out).all() and np.max(np.abs(out)) <= 8*np.log(10.)/10.
    assert np.max(np.abs(gains(power, np.zeros_like(g), kind)[0])) < 1e-8
    return True


def run():
    started=time.monotonic()
    lock=read(Path('lock23.json'))
    spec=read(Path('spec23.json'))
    assert spec['run_id']=='r23' and sha(Path('spec23.json'))==lock['protocol']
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
    assert constructed(kind)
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
            probe=TMP/'r23'/kind/'raw'/(sid+'.flac')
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
            dest=TMP/'r23'/kind/(sid+'.flac')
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
    where=OUT/('wave23-'+kind)
    tick=time.monotonic()
    score(rows,ref,paths,[kind],assets,where,True)
    score_seconds=time.monotonic()-tick
    assert read(where/'pq.json')['ids']==ids and sorted(read(where/'spectral.json'))==ids
    payload={k:sha(where/k) for k in ('spectral.json','pq.json','embeddings.npz')}
    assert sha(OUT/'exports.json')==bind
    save(OUT/'proof.json',dict(protocol=lock['protocol'],role=kind,build=sha(Path('lock23.json')),
        revision=lock['revision'],payload=payload,exports=bind,clips=560,sources=80,
        predictor=USE[kind],network_sha=lock['network_sha'],prior_sha=sha(Path('paired.json')),
        conservation_max=max(d['required'] for d in drifts),conservation_n=len(drifts),
        frame_count=sum(d['frames'] for d in drifts), frame_counts={name:sum(d['counts'][name] for d in drifts)
            for name in ('solved','degenerate','out_of_range')}, min_gain=min(d['gain_min'] for d in drifts),
        max_gain=max(d['gain_max'] for d in drifts),solver_error=max(d['internal'] for d in drifts),
        energy_gap=max(d['relative_energy'] for d in drifts),log_gap=max(d['mean_log'] for d in drifts),
        constructed_checks=True,
        filter_seconds=extra_seconds,score_seconds=score_seconds,timed_clips=552,
        prior_identity=previous_checks,versions=versions,model_sha=lock['model_sha'],identity=checks,render_elapsed=render_elapsed,elapsed=time.monotonic()-started))


if __name__=='__main__':
    run()
