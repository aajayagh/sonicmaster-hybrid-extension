"""Technical follow-up on internal recordings only. Search without knowing the corruption."""
import hashlib
import io
import itertools
import time

import numpy as np
import scipy
import soundfile as sf
from scipy.signal import resample_poly
from threadpoolctl import threadpool_limits

from .screen_worker import ROOT, DEST, LENGTH, RATE, down, features, patches, put, rates, read, sha


def templates(audio):
    z=features(down(audio),0)
    full,short=(patches(z,k) for k in (78,40))
    return full[len(full)//2], short[[0,len(short)//2,-1]]


def detect(query, long_bank, short_bank):
    """Rate, offset and query windows are identical across all source comparisons."""
    coarse = {194,200,206}
    short_score=np.full((500,3),-np.inf)
    g=np.full(500,-np.inf)
    u=np.full(500,-np.inf)
    low=down(query)
    for stretch in range(192,209):
        y=low if stretch==200 else resample_poly(low,stretch,200)
        blocks=[features(y,offset) for offset in (0,55,110,165)]
        windows=np.concatenate([patches(b,40) for b in blocks],axis=0)
        scores=(windows@short_bank).max(axis=0).reshape(500,3)
        short_score=np.maximum(short_score,scores)
        if stretch in coarse:
            windows=np.concatenate([patches(b,78) for b in blocks],axis=0)
            g=np.maximum(g,(windows@long_bank).max(axis=0))
            u=np.maximum(u,scores[:,1])
    return dict(grid78=g,union40=np.maximum(g,u),dense_mid=np.maximum(g,short_score[:,1]),
                dense_multi=np.maximum(g,short_score.max(axis=1)))


def variants(audio,sid):
    raw=hashlib.sha256(('screen02-delay/'+sid).encode()).digest()
    offset=16537+int.from_bytes(raw[:4],'big')%4093
    def surround(y):
        return np.pad(y,((offset,44100-offset),(0,0)))
    def short(start):
        end=start+3*RATE
        return np.pad(audio[start:end],((start,LENGTH-end),(0,0)))
    yield 'copy',audio
    yield 'delay',surround(audio)
    yield 'fast_between',surround(resample_poly(audio,400,407,axis=0))
    yield 'slow_between',surround(resample_poly(audio,400,389,axis=0))
    yield 'prefix',surround(short(0))
    yield 'middle',surround(short(RATE))
    yield 'suffix',surround(short(2*RATE))
    stream=io.BytesIO()
    sf.write(stream,.5*short(RATE)[:,::-1],RATE,format='OGG',subtype='VORBIS')
    stream.seek(0)
    y,sr=sf.read(stream,dtype='float32',always_2d=True)
    assert sr==RATE and y.shape==audio.shape
    yield 'compound',surround(resample_poly(y,400,407,axis=0))
    yield 'silence',np.zeros_like(audio)


def run():
    assert ROOT.is_dir() and DEST.is_dir()
    start=time.monotonic()
    cfg=read('screen.json')
    build=read('binding.json')
    assert cfg['id']=='screen02' and build['protocol']==sha('screen.json')
    assert all(sha(k)==h for k,h in build['files'].items())
    assert (cfg['threshold'],cfg['draws'],cfg['seed'])==(.8,10000,42)
    meta,=ROOT.rglob('clean_meta.json')
    assert sha(meta)==cfg['clean_manifest']
    doc=read(meta)
    assert doc['split_sha256']==cfg['split'] and doc['sample_rate']==RATE and doc['crop_frames']==LENGTH
    names=sorted(doc['sources'])
    train={r['source_id'] for r in doc['train_rows']}
    val={r['source_id'] for r in doc['val_rows']}
    assert not train&val and train|val==set(names) and len(train)==420 and len(val)==80
    queries=sorted(train,key=lambda sid:hashlib.sha256(('screen02/'+sid).encode()).hexdigest())[:120]
    assert len(set(queries))==120 and queries==read('ids.json')['queries']
    audio={}
    long,short=[],[]
    for sid in names:
        record=doc['sources'][sid]
        f=meta.parent/('s'+str(record['shard']))/'clean'/(sid+'.npy')
        assert sha(f)==record['sha256']
        x=np.load(f,allow_pickle=False).astype('float32').T
        assert x.shape==(LENGTH,2) and np.isfinite(x).all()
        if sid in queries:
            audio[sid]=x
        a,b=templates(x)
        long.append(a)
        short.extend(b)
    big=np.ascontiguousarray(np.stack(long).T)
    little=np.ascontiguousarray(np.stack(short).T)
    counts={label:{k:[] for k in cfg['detectors']} for label in cfg['transforms']}
    for i,sid in enumerate(queries):
        idx=names.index(sid)
        for case,x in variants(audio[sid],sid):
            scores=detect(x,big,little)
            assert list(scores)==cfg['detectors']
            for a,b in itertools.pairwise(scores.values()):
                assert np.all(b>=a)
            for key,v in scores.items():
                assert v.shape==(500,) and np.isfinite(v).all()
                if case=='silence':
                    assert np.count_nonzero(v)==0
                counts[case][key].append([float(v[idx]),float(np.delete(v,idx).max())])
        if (i+1)%10==0:
            print('Development-only transform groups',i+1,flush=True)
    picks=np.random.default_rng(42).integers(120,size=(10000,120))
    w=np.stack([np.bincount(row,minlength=120) for row in picks])
    results={}
    for case,views in counts.items():
        baseline=np.asarray(views['grid78'])[:,0]>=.8
        results[case]={}
        for key,rows in views.items():
            own,other=np.asarray(rows).T
            hit=own>=.8
            cross=other>=.8
            delta=hit.astype(int)-baseline.astype(int)
            results[case][key]=dict(hit=rates(hit,w),other_id=rates(cross,w),
                delta_hit=float(delta.mean()),paired95=np.quantile(w@delta/120,[.025,.975]).tolist(),
                minimum_own=float(own.min()),maximum_other=float(other.max()))
    selected=cfg['primary']
    clear=all(v['hit']['count']==120 for v in results['copy'].values())
    clear=clear and all(v['hit']['count']==v['other_id']['count']==0 for v in results['silence'].values())
    ok=all(results[name][selected]['hit']['lower95_one_sided']>=.95 and
           results[name][selected]['other_id']['upper95_one_sided']<=.05 for name in cfg['required'])
    put('result.json',dict(protocol=build['protocol'],reference_count=len(names),query_count=len(queries),
        transforms=results,draws=len(w),seed=42,primary=selected,integrity=clear,
        technical_target_met=bool(clear and ok),scope=cfg['stage']))
    put('proof.json',dict(protocol=build['protocol'],revision=build['revision'],build=sha('binding.json'),
        payload=sha(DEST/'result.json'),meta=sha(meta),elapsed=time.monotonic()-start,
        packages=dict(numpy=np.__version__,scipy=scipy.__version__,soundfile=sf.__version__,
                      sndfile=sf.__libsndfile_version__),weights=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()))


if __name__=='__main__':
    with threadpool_limits(limits=2):
        run()
