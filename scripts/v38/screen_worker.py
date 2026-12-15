"""Kaggle-only detector validation on existing clean development crops, no external queries."""
import hashlib
import io
import json
from pathlib import Path
import time

import numpy as np
import scipy
from scipy.signal import resample_poly
from scipy.stats import beta
import soundfile as sf
from threadpoolctl import threadpool_limits

ROOT = Path('/kaggle/input')
DEST = Path('/kaggle/working')
RATE = 44100
LENGTH = RATE*5
SIZES = (78,40)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_bytes())


def put(p,data):
    with (DEST/p).open('x') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)


def down(x):
    return resample_poly(x.mean(1),1,10)


def features(low,phase):
    frames=np.lib.stride_tricks.sliding_window_view(low[phase:],441)[::220]
    bands=np.abs(np.fft.rfft(frames*np.hanning(441)))[:,3:219]
    value=np.log(np.maximum(bands.reshape(len(frames),36,6).mean(2),1e-6))
    return np.diff(value,axis=0).astype('float32')


def patches(z,size):
    blocks=np.lib.stride_tricks.sliding_window_view(z,size,axis=0)
    out=np.ascontiguousarray(blocks.reshape(len(blocks),-1))
    norm=np.linalg.norm(out,axis=1)[:,None]
    return out/np.maximum(norm,1e-8)


def match(audio,bank):
    # All variants use the same rate and phase grid, without the transform identity.
    low=down(audio)
    base=patches(features(low,0),78)
    standard=(base@bank[78]).max(axis=0)
    extended={}
    spectra=[]
    for r in (100,97,103):
        y=low if r==100 else resample_poly(low,r,100)
        spectra.extend(features(y,k) for k in (0,55,110,165))
    for size in SIZES:
        batch=np.concatenate([patches(z,size) for z in spectra],axis=0)
        extended[size]=(batch@bank[size]).max(axis=0)
    return {'center78':standard,'grid78':np.maximum(standard,extended[78]),
            'union40':np.maximum.reduce((standard,extended[78],extended[40]))}


def transform(x):
    def shifted(y):
        return np.pad(y,((18213,23791),(0,0)))
    yield 'copy',x
    yield 'delay',shifted(x)
    yield 'swap_gain',shifted(.3*x[:,::-1])
    stream=io.BytesIO()
    sf.write(stream,x,RATE,format='OGG',subtype='VORBIS')
    stream.seek(0)
    y,sr=sf.read(stream,dtype='float32',always_2d=True)
    assert sr==RATE and y.shape==x.shape
    yield 'vorbis',shifted(y)
    yield 'slow',shifted(resample_poly(x,100,97,axis=0))
    yield 'fast',shifted(resample_poly(x,100,103,axis=0))
    yield 'offgrid',shifted(resample_poly(x,200,203,axis=0))
    yield 'partial',shifted(np.pad(x[RATE:4*RATE],((RATE,RATE),(0,0))))
    # A deliberately impossible match is an integrity check, not a music example.
    yield 'silence',np.zeros_like(x)


def rates(bits,w):
    n=len(bits)
    count=int(bits.sum())
    average=count/n
    boot=(w@bits)/n
    loo=(count-bits)/(n-1)
    return dict(count=count,n=n,rate=average,percentile95=np.quantile(boot,[.025,.975]).tolist(),
                leave_one_range=[float(loo.min()),float(loo.max())],
                lower95_one_sided=float(beta.ppf(.05,count,n-count+1)) if count else 0.,
                upper95_one_sided=float(beta.ppf(.95,count+1,n-count)) if count<n else 1.)


def run():
    assert DEST.is_dir() and ROOT.is_dir()
    started=time.monotonic()
    cfg=read('screen.json')
    build=read('binding.json')
    assert cfg['id']=='screen01' and build['protocol']==sha('screen.json')
    assert all(sha(k)==h for k,h in build['files'].items())
    assert (cfg['draws'],cfg['seed'],cfg['threshold'])==(10000,42,.8)
    meta,=ROOT.rglob('clean_meta.json')
    assert sha(meta)==cfg['clean_manifest']
    doc=read(meta)
    split=read('ids.json')
    assert doc['split_sha256']==cfg['split'] and doc['sample_rate']==RATE and doc['crop_frames']==LENGTH
    names=sorted(doc['sources'])
    query=split['validation']
    assert len(query)==len(set(query))==80 and len(names)==500 and set(query)<set(names)
    assert {v['source_id'] for v in doc['val_rows']}==set(query)
    assert not ({v['source_id'] for v in doc['train_rows']}&set(query))
    raw={}
    refs={k:[] for k in SIZES}
    for sid in names:
        row=doc['sources'][sid]
        path=meta.parent/('s'+str(row['shard']))/'clean'/(sid+'.npy')
        assert sha(path)==row['sha256']
        x=np.load(path,allow_pickle=False).astype('float32').T
        assert x.shape==(LENGTH,2) and np.isfinite(x).all()
        if sid in query:
            raw[sid]=x
        f=features(down(x),0)
        for size in SIZES:
            p=patches(f,size)
            refs[size].append(p[len(p)//2])
    bank={k:np.ascontiguousarray(np.stack(v).T) for k,v in refs.items()}
    assert sf.check_format('OGG','VORBIS')
    trials={k:{m:[] for m in cfg['detectors']} for k in cfg['transforms']}
    for i,sid in enumerate(query):
        pos=names.index(sid)
        for label,sound in transform(raw[sid]):
            values=match(sound,bank)
            assert set(values)==set(cfg['detectors'])
            for mode,scores in values.items():
                assert scores.shape==(500,) and np.isfinite(scores).all()
                score=float(scores[pos])
                other=float(np.delete(scores,pos).max())
                trials[label][mode].append((score,other))
        if (i+1)%20==0:
            print('Checked',i+1,'internal queries',flush=True)
    draws=np.random.default_rng(42).integers(80,size=(10000,80))
    w=np.stack([np.bincount(row,minlength=80) for row in draws])
    records={}
    for label,models in trials.items():
        records[label]={}
        baseline=np.asarray(models['center78'])[:,0]>=cfg['threshold']
        for mode,pairs in models.items():
            own,other=np.asarray(pairs).T
            found=own>=cfg['threshold']
            collisions=other>=cfg['threshold']
            change=found.astype(int)-baseline.astype(int)
            assert mode=='center78' or (change>=0).all()
            records[label][mode]=dict(hit=rates(found,w),other_id=rates(collisions,w),
                delta_hit=float(change.mean()),paired95=np.quantile(w@change/80,[.025,.975]).tolist(),
                minimum_own=float(own.min()),maximum_other=float(other.max()))
    chosen=cfg['primary']
    eligible=all(records[label][chosen]['hit']['lower95_one_sided']>=.95 and
                 records[label][chosen]['other_id']['upper95_one_sided']<=.05 for label in cfg['required'])
    integrity=all(v['hit']['count']==v['other_id']['count']==0 for v in records['silence'].values())
    integrity=integrity and all(v['hit']['count']==80 for v in records['copy'].values())
    result=dict(protocol=build['protocol'],reference_count=len(names),query_count=len(query),
                transforms=records,draws=len(w),seed=42,primary=chosen,integrity=integrity,technical_target_met=bool(integrity and eligible),
                scope='Known 5 s development crops only. No guarantee on unseen recordings or shorter overlaps.')
    put('result.json',result)
    put('proof.json',dict(protocol=build['protocol'],revision=build['revision'],build=sha('binding.json'),
        payload=sha(DEST/'result.json'),meta=sha(meta),elapsed=time.monotonic()-started,
        packages=dict(numpy=np.__version__,scipy=scipy.__version__,soundfile=sf.__version__,
                      sndfile=sf.__libsndfile_version__),weights=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()))


if __name__=='__main__':
    with threadpool_limits(limits=2):
        run()
