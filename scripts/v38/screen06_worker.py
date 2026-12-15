"""Replay two signal-derived routing cues without clean references or performance scoring."""
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import tarfile
import time
from zipfile import ZipFile

import numpy as np
import soundfile as sf
from threadpoolctl import threadpool_limits
from .capture07 import audio,feature_dependencies,sha
from .observed06 import measure,N
from .frozen_routes import local_rules

ROOT=Path('/kaggle/input')
OUT=Path('/kaggle/working')


def read(path):
    return json.loads(Path(path).read_bytes())


def save(name,record):
    with (OUT/name).open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)


def extract(cfg):
    rows=read('roster06.json')
    assert len(rows)==560 and [x['id'] for x in rows]==sorted(set(x['id'] for x in rows))
    manifest,=ROOT.rglob('pool_val560.json')
    assert sha(manifest.read_bytes())==cfg['pool_manifest']
    files=read(manifest)['files']
    floats,=ROOT.rglob('float0.zip')
    observed=[]
    with ExitStack() as scope:
        archive=scope.enter_context(ZipFile(floats,'r'))
        path=manifest.parent/'val560.tar'
        bundle=scope.enter_context(tarfile.open(path,'r')) if path.is_file() else None
        if bundle is None:
            first,=manifest.parent.rglob(rows[0]['x'])
            base=first.parent.parent

        def load(name,expected):
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            if bundle is None:
                p=base/name
                assert p.resolve().is_relative_to(base.resolve())
                raw=p.read_bytes()
            else:
                entry=bundle.getmember(name)
                assert entry.isfile()
                with bundle.extractfile(entry) as f:
                    raw=f.read()
            assert sha(raw)==files[name]==expected
            return audio(raw)

        for row in rows:
            sid=row['id']
            assert row['x']==f'references/{sid}_input.flac'
            assert row['s'].startswith('a0_gt_s') and row['s'].endswith('/'+sid+'.flac')
            x=load(row['x'],row['x_sha'])
            s=load(row['s'],row['s_sha'])
            raw=archive.read(cfg['model']['arm']+'/'+sid+'.f32')
            assert sha(raw)==row['m0_sha']
            m=np.frombuffer(raw,dtype='<f4').reshape(N,2)
            assert np.isfinite(m).all()
            buf=io.BytesIO()
            sf.write(buf,np.clip(m,-1,1),44100,subtype='PCM_24',format='FLAC')
            observed.append(measure(x,s,audio(buf.getvalue())))
    return np.asarray(observed,dtype=np.float64)


def evaluate(fresh):
    assert fresh.shape==(560,6) and np.isfinite(fresh).all()
    frozen=read('conditioning.json')
    u,p0,p1=(np.asarray(frozen[k],dtype=float) for k in ('u','p0','p1'))
    settings=read('settings.json')
    trees=read('models.json')
    def assign(matrix):
        return local_rules(u,matrix[:,2],matrix[:,5],p0,p1,trees,settings)
    actual=assign(fresh)
    # The archive participates only after all fresh measurements and decisions exist.
    prior=np.asarray(read('archived06.json'),dtype=np.float64)
    assert prior.shape==fresh.shape and np.isfinite(prior).all()
    expected=assign(prior)
    assert set(actual)==set(expected) and len(actual)==133
    changed={}
    for key,(mask,arm) in actual.items():
        original,other=expected[key]
        assert mask.shape==original.shape==(560,) and other==arm
        if not np.array_equal(mask,original):
            changed[key]=int(np.count_nonzero(mask!=original))
    return np.abs(fresh-prior).max(axis=0).tolist(),changed


def run():
    start=time.monotonic()
    assert OUT.is_dir()
    cfg=read('screen.json')
    lock=read('binding.json')
    assert cfg['id']=='screen06' and sha(Path('screen.json').read_bytes())==lock['protocol']
    assert all(sha(Path(k).read_bytes())==v for k,v in lock['files'].items())
    assert cfg['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert cfg['clean_manifest']==sha(Path('roster06.json').read_bytes())
    versions=feature_dependencies(read('runtime.json'))
    fresh=extract(cfg)
    delta,changed=evaluate(fresh)
    ok=not changed and all(x<=t for x,t in zip(delta,cfg['tolerance'],strict=True))
    result=dict(stage='spectral_parity',protocol=lock['protocol'],seed=cfg['seed'],performance_scored=False,
                proposed=None,passed=ok,recordings=80,clips=560,local_rules=133,mel_transforms=3,
                max_abs=delta,mismatches=changed,versions=versions,
                matrix_sha256=hashlib.sha256(fresh.astype('<f8').tobytes()).hexdigest())
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
        build=sha(Path('binding.json').read_bytes()),meta=cfg['clean_manifest'],gpu=False,
        payload=sha((OUT/'result.json').read_bytes()),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
