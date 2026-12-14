"""Kaggle-only private delivery for the registered 560. Never enumerate any other cohort."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import shutil
import tarfile

MOUNT=Path('/kaggle/input')
TEMP=Path('/kaggle/temp/val560')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def unpack(mount, temp, bundle, index):
    files=index['files']
    for name,h in files.items():
        if Path(name).is_absolute() or '..' in Path(name).parts or len(h)!=64:
            raise ValueError('Invalid private index')
    archive=mount/bundle
    first=next(iter(files))
    if archive.exists():
        if sha(archive)!=index['archive_sha256']:
            raise ValueError('Archive changed')
        with tarfile.open(archive,'r') as stream:
            if stream.getnames()!=sorted(files):
                raise ValueError('Archive does not match the original roster')
            for item in stream.getmembers():
                if not item.isfile():
                    raise ValueError('Unexpected link or directory')
                dst=temp/item.name
                dst.parent.mkdir(parents=True,exist_ok=True)
                with stream.extractfile(item) as src,dst.open('xb') as output:
                    shutil.copyfileobj(src,output)
        root=temp
    else:
        # Kaggle may unpack a tar at mount time.
        path,=mount.rglob(first)
        root=path.parents[len(Path(first).parts)-1]
    for name,h in files.items():
        if sha(root/name)!=h:
            raise ValueError('Registered input changed')
    return root


@lru_cache(maxsize=1)
def mount():
    lock=json.loads(Path('pool.json').read_bytes())
    manifest,=MOUNT.rglob('pool_val560.json')
    if sha(manifest)!=lock['manifest_sha256']:
        raise ValueError('Unexpected private index')
    meta=json.loads(manifest.read_bytes())
    if len(meta['files'])!=1200 or meta['archive_sha256']!=lock['archive_sha256']:
        raise ValueError('Unexpected private cohort')
    support=unpack(manifest.parent,TEMP/'aux','val_support.tar',lock['support'])
    audio=unpack(manifest.parent,TEMP/'audio','val560.tar',meta)
    print('Verified 1200 Val files and all score dependencies',flush=True)
    return audio,support


def validate_rows(rows,refs):
    audio,_=mount()
    if len(rows)!=560 or len(refs)!=640:
        raise ValueError('Unexpected development roster')
    for r in rows:
        sid=r['sample_id']
        assert refs[sid+'_input.flac']==r['input_sha256']
        assert sha(audio/r['a0_path'])==r['a0_sha256']
    for name,h in refs.items():
        assert sha(audio/'references'/name)==h
    return audio/'references',audio


def preflight():
    from .worker import P,OUT,save,c3,read,install
    from .export import gates
    from .assets import main as stage_public_models
    rows=c3.validation_rows()
    validate_rows(rows,read(Path('original_refs.json'))['files'])
    checks=gates()
    versions=install()
    stage_public_models()
    assert read(OUT/'checkpoints/verified.json')==P['release']
    for name,h in P['scorers'].items():
        assert sha(OUT/'scorers'/name)==h
    save(OUT/'pool_ready.json',dict(versions=versions,parity=checks,clips=len(rows),
         sources=len({r['source_id'] for r in rows}),protocol=sha(Path('A1.json')),
         pool=read(Path('pool.json')),build=read(Path('build.json'))))


if __name__=='__main__':
    # worker.single imports the canonical module. Share one extraction and its cache.
    from scripts.v37.pool_mount import preflight as run
    run()
