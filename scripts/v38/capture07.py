"""Kaggle only. Read registered X/S and float M0 by exact path, never reference audio."""
import hashlib
import io
import json
import tarfile
import time
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

from importlib import metadata
import subprocess
import sys
import numpy as np
import skimage
import soundfile as sf
from threadpoolctl import threadpool_limits

from .method07 import measure

N = 1320960
ROOT = Path('/kaggle/input')
OUT = Path('/kaggle/working')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def audio(raw):
    with sf.SoundFile(io.BytesIO(raw)) as f:
        assert f.channels in (1,2) and f.samplerate == 44100 and f.frames >= N
        value = f.read(N, dtype='float32', always_2d=True)
    if value.shape == (N,1):
        value = np.repeat(value,2,axis=1)
    assert value.shape == (N, 2) and np.all(np.isfinite(value)) and np.any(value)
    return value


def feature_dependencies(build):
    want=build['versions']
    try:
        ready=metadata.version('librosa')==want['librosa']
    except metadata.PackageNotFoundError:
        ready=False
    if not ready:
        name, signature=build['wheel']
        assert name.startswith('support/wheels/librosa-') and name.endswith('.whl')
        found=list(ROOT.rglob(name))
        if found:
            path,=found
            data=path.read_bytes()
        else:
            bundle,=ROOT.rglob('val_support.tar')
            with tarfile.open(bundle,'r') as f, f.extractfile(name) as stream:
                data=stream.read()
        assert sha(data)==signature
        wheel=Path(name).name
        with open(wheel,'xb') as f:
            f.write(data)
        subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','-q',wheel],check=True)
    import librosa
    actual=dict(numpy=np.__version__,soundfile=sf.__version__,librosa=librosa.__version__,skimage=skimage.__version__)
    assert actual==want, actual
    return actual


def run():
    start = time.monotonic()
    build = json.loads(Path('build.json').read_bytes())
    assert all(sha(Path(k).read_bytes()) == h for k,h in build['files'].items())
    spec = json.loads(Path('protocol.json').read_bytes())
    assert spec['run_id']=='r07' and sha(Path('protocol.json').read_bytes()) == build['protocol']
    versions=feature_dependencies(build)
    shard = build['index']
    rows = json.loads(Path('records.json').read_bytes())
    assert len(rows) == len({v['id'] for v in rows}) == 140
    manifest, = ROOT.rglob('pool_val560.json')
    assert sha(manifest.read_bytes()) == spec['inputs']['val560']
    data = json.loads(manifest.read_bytes())
    assert data['sources']==80 and data['clips']==560
    records = []
    with ExitStack() as scope:
        path = manifest.parent/'val560.tar'
        archive = scope.enter_context(tarfile.open(path, 'r')) if path.is_file() else None
        first = rows[0]['x']
        base = None
        if archive is None:
            found, = manifest.parent.rglob(first)
            base = found.parent.parent
        floats, = ROOT.rglob('float0.zip')
        raw_y = scope.enter_context(ZipFile(floats, 'r'))

        def read_file(name):
            if archive is None:
                path = base/name
                assert path.resolve().is_relative_to(base.resolve())
                raw = path.read_bytes()
            else:
                item = archive.getmember(name)
                assert item.isfile()
                with archive.extractfile(item) as f:
                    raw = f.read()
            assert sha(raw)==data['files'][name]
            return audio(raw)

        for row in rows:
            sid = row['id']
            assert row['x'] == f'references/{sid}_input.flac'
            assert row['s'].startswith('a0_gt_s') and row['s'].endswith('/'+sid+'.flac')
            assert data['files'][row['x']] == row['x_sha'] and data['files'][row['s']] == row['s_sha']
            x = read_file(row['x'])
            s = read_file(row['s'])
            raw = raw_y.read(spec['model']['arm']+'/'+sid+'.f32')
            assert sha(raw) == row['m0_sha']
            m0 = np.frombuffer(raw,dtype='<f4').reshape(N,2)
            assert np.isfinite(m0).all()
            stream=io.BytesIO()
            sf.write(stream,np.clip(m0,-1,1),44100,subtype='PCM_24',format='FLAC')
            m = audio(stream.getvalue())
            values = measure(x,s,m)
            assert np.isfinite(values).all()
            records.append([sid,*values])
            if len(records)%35==0:
                print('Structural features',len(records),flush=True)
    with (OUT/'features.json').open('x') as f:
        json.dump(records,f,allow_nan=False)
    with (OUT/'proof.json').open('x') as f:
        json.dump(dict(index=shard,protocol=build['protocol'],build=sha(Path('build.json').read_bytes()),
             payload=sha((OUT/'features.json').read_bytes()),items=len(records),
             versions=versions,elapsed=time.monotonic()-start),f,indent=2,allow_nan=False)


if __name__=='__main__':
    with threadpool_limits(1):
        run()
