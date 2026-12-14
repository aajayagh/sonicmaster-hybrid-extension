"""Immutable private FLAC handoff between inference and scoring on Kaggle."""
from contextlib import ExitStack
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

import numpy as np
import soundfile as sf

from .worker import N, OUT, TMP, read, save, single, sha


def validate_audio(payload):
    with sf.SoundFile(io.BytesIO(payload)) as f:
        if (f.frames, f.channels, f.samplerate, f.format, f.subtype) != (N, 2, 44100, 'FLAC', 'PCM_24'):
            raise ValueError('Unexpected transfer audio format')


def expected_count(stage):
    return 420 if stage=='independent' else 560


class AudioExport:
    """One archive per arm. Only the manifest can be imported into the repository."""

    def __init__(self, stage, arms, ids):
        self.stage, self.arms, self.ids = stage, list(arms), list(ids)
        assert len(self.ids) == len(set(self.ids)) == expected_count(stage)
        self.hashes = {a:{} for a in arms}
        self.stack = ExitStack()

    def __enter__(self):
        self.files = {a:self.stack.enter_context(ZipFile(OUT / f'{self.stage}_{a}.zip',
                    mode='x', compression=ZIP_STORED, allowZip64=True)) for a in self.arms}
        return self

    def put(self, arm, sid, wave):
        assert sid in self.ids and sid not in self.hashes[arm]
        assert wave.shape==(N,2) and np.isfinite(wave).all() and np.any(wave)
        stream = io.BytesIO()
        sf.write(stream, np.clip(wave,-1,1), 44100, subtype='PCM_24', format='FLAC')
        payload = stream.getvalue()
        validate_audio(payload)
        self.files[arm].writestr(sid + '.flac', payload)
        self.hashes[arm][sid] = hashlib.sha256(payload).hexdigest()

    def __exit__(self, kind, value, tb):
        self.stack.close()
        if kind is None:
            for arm in self.arms:
                assert list(self.hashes[arm])==self.ids

    def finish(self, metadata):
        assert all(archive.fp is None for archive in self.files.values())
        save(OUT / f'{self.stage}_manifest.json', dict(**metadata, ids=self.ids,
             arms=self.arms, files=self.hashes, build=read(Path('build.json')),
             protocol=sha(Path('env.json')), a1=sha(Path('A1.json'))))


def restore(stage, manifest, ids, arms):
    assert manifest['ids']==ids and len(ids)==len(set(ids))==expected_count(stage)
    assert manifest['protocol']==sha(Path('env.json')) and manifest['a1']==sha(Path('A1.json'))
    paths={sid:{} for sid in ids}
    for arm in arms:
        expected = manifest['files'][arm]
        assert set(expected)==set(ids)
        folder=TMP/'scoring'/arm
        folder.mkdir(parents=True,exist_ok=False)
        with ZipFile(single(f'{stage}_{arm}.zip')) as z:
            assert sorted(z.namelist())==sorted(sid+'.flac' for sid in ids)
            for sid in ids:
                audio=z.read(sid+'.flac')
                if hashlib.sha256(audio).hexdigest()!=expected[sid]:
                    raise ValueError(f'Corrupt handoff {arm}/{sid}')
                validate_audio(audio)
                path=folder/(sid+'.flac')
                path.write_bytes(audio)
                paths[sid][arm]=path
    return paths
