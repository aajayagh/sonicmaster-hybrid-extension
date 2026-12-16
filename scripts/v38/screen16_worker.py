"""Exercise the shared gain, inverse STFT, normalization and PCM24 path on constructed inputs."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import time

import numpy as np
import soundfile as sf
import torch
from threadpoolctl import threadpool_limits
from scripts.extension.v4_models import stft_ms
from .spatial_gain import MODES, apply, audit_bands

OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name,obj):
    with (OUT/name).open('x') as f:
        json.dump(obj,f,indent=2,allow_nan=False)


def fixture(label,n,rng):
    wave=rng.normal(size=(n,2))
    t=np.arange(n)/n
    if label=='silent':
        wave[:]=0.
    elif label=='left':
        wave[:,1]=0.
    elif label=='mono':
        wave[:,1]=wave[:,0]
    elif label=='antiphase':
        wave[:,1]=-wave[:,0]
    elif label=='delayed':
        wave[:,1]=np.roll(wave[:,0],17)
    elif label=='moving':
        wave[:,0]*=np.cos(np.pi*t*.5)
        wave[:,1]*=np.sin(np.pi*t*.5)
    elif label=='bursts':
        wave*=((t%.25)<.03)[:,None]
    elif label=='tones':
        wave[:,0]=np.sin(2*np.pi*311*t)
        wave[:,1]=np.cos(2*np.pi*313*t)
    elif label=='overload':
        wave[0]=[15.,-12.]
    else:
        assert label in ('identity','wide','noise')
    wave=wave/np.max(abs(wave),initial=1.)*.67
    if label=='overload':
        wave[0]=[1.7,-1.4]
    db=np.zeros((1025,n//512+1))
    if label!='identity':
        f=np.linspace(0.,1.,len(db))[:,None]
        a=np.linspace(0.,1.,db.shape[1])[None]
        db=3.9*np.sin(7*np.pi*f+6*np.pi*a)*np.cos(3*np.pi*a)
    return wave.astype(np.float32),db


def spectrum(x):
    return stft_ms(torch.from_numpy(x.T.copy())[None])[0].contiguous().numpy()


def export(wave):
    # Keep the encoded synthetic signal entirely in memory.
    with BytesIO() as stream:
        sf.write(stream,np.clip(wave,-1.,1.),44100,subtype='PCM_24',format='FLAC')
        stream.seek(0)
        restored,rate=sf.read(stream,dtype='float32',always_2d=True)
    assert rate==44100 and restored.shape==wave.shape
    return restored


def case(label,n,rng,spec):
    src,db=fixture(label,n,rng)
    origin=spectrum(src)
    out,details,keep=apply(src,src,db)
    swapped,_,_=apply(src[:,::-1],src[:,::-1],db)
    assert len(keep)==24
    passed=True
    for mode in MODES:
        row=details[mode]
        x=out[mode]
        decoded=export(x)
        row['exchange']=float(np.max(abs(x-swapped[mode][:,::-1])))
        row['identity']=float(np.max(abs(src-x))) if label in ('silent','identity') else None
        row['clip_count']=int(np.sum(abs(x)>1))
        row['pcm_error']=float(np.max(abs(decoded-np.clip(x,-1.,1.))))
        row['after_inverse']=audit_bands(origin,spectrum(x))
        row['after_export']=audit_bands(origin,spectrum(decoded))
        checks=[row['energy']<=spec['pre'],row['peak_db']<=4+spec['pre'],
                row['exchange']<=spec['wave'],row['pcm_error']<=spec['pcm']]
        if row['identity'] is not None:
            checks.append(row['identity']<=spec['wave'])
        if mode!='free':
            checks.append(row['covariance']<=spec['pre'])
        if label=='overload':
            checks.append(row['clip_count']>0)
        if label=='silent':
            checks.append(row['after_export']==0.)
        row['passed']=all(checks)
        passed=passed and row['passed']
    return dict(kind=label,n=n,min_alpha=min(keep),contracted=sum(v<1. for v in keep),
                modes=details,passed=passed)


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/screen16') and OUT.is_dir()
    spec=json.loads(Path('screen.json').read_bytes())
    lock=json.loads(Path('binding.json').read_bytes())
    assert spec['id']=='screen16' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items()) and spec['clean_manifest']==sha('plans.json')
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert json.loads(Path('plans.json').read_bytes())==spec['plans']
    torch.set_num_threads(1)
    rng=np.random.default_rng(spec['seed'])
    cases=[case(k,n,rng,spec) for k,n in spec['plans']]
    result=dict(protocol=lock['protocol'],stage=spec['stage'],cases=cases,constructed_only=True,
                performance_scored=False,proposed=None,passed=all(r['passed'] for r in cases))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         torch=str(torch.__version__),soundfile=sf.__version__,payload=sha(OUT/'result.json'),
         elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
