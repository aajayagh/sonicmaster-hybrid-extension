"""Kaggle CPU tests with generated signals only. No datasets, credentials or models."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import hashlib
import json

import numpy as np
from . import transfer as wire
from . import worker
from .worker import N, OUT, sha, wave24
from .summary import panel


def rejects(call, reason):
    try:
        call()
    except (AssertionError, ValueError, KeyError):
        return reason
    raise AssertionError(f'Accepted invalid input: {reason}')


def main():
    rng = np.random.default_rng(42)
    ids = [f'qa_{i:03}' for i in range(560)]
    results = []
    with TemporaryDirectory() as temp:
        root = Path(temp)
        # One real-size signal includes negative full scale and values that require clamping.
        y = rng.standard_normal((N, 2), dtype=np.float32) * .1
        y[:4] = [[1.3, -1.2], [1., -1.], [0., 0.], [1e-7, -1e-7]]
        wave24(root/'reference.flac', y)
        with patch.object(wire,'OUT',root):
            pack = wire.AudioExport('qa', ['r'], ids)
            with pack:
                pack.put('r', ids[0], y)
                assert pack.hashes['r'][ids[0]] == sha(root/'reference.flac')
                results.append('byte_identical_flac_1320960_frames')
                results.append(rejects(lambda:pack.put('r',ids[0],y),'reject_duplicate'))
                results.append(rejects(lambda:pack.put('r',ids[1],y[:-1]),'reject_short'))
                y[2,0] = np.nan
                results.append(rejects(lambda:pack.put('r',ids[1],y),'reject_nan'))
                with patch.object(wire,'N',320):
                    for sid in ids[1:]:
                        pack.put('r',sid,rng.standard_normal((320,2),dtype=np.float32))
            pack.finish(dict(synthetic=True))
            manifest=json.loads((root/'qa_manifest.json').read_bytes())
            assert len(manifest['files']['r'])==560
            results.append('complete_560_id_manifest')
        # Uniform small inputs for roster/order and content validation.
        with patch.object(wire,'OUT',root), patch.object(wire,'TMP',root/'tmp'), \
             patch.object(worker,'IN',root), patch.object(wire,'N',320):
            with wire.AudioExport('small',['a','b'],ids) as pack:
                for sid in ids:
                    x=rng.standard_normal((320,2),dtype=np.float32)
                    pack.put('a',sid,x)
                    pack.put('b',sid,.5*x)
            pack.finish(dict(synthetic=True))
            manifest=json.loads((root/'small_manifest.json').read_bytes())
            restored=wire.restore('small',manifest,ids,['a','b'])
            assert list(restored)==ids
            for sid, paths in restored.items():
                for a in ['a','b']:
                    assert sha(paths[a])==manifest['files'][a][sid]
            results.append('two_arm_round_trip')
            results.append(rejects(lambda:wire.restore('small',manifest,ids[::-1],['a']),'reject_reordered_ids'))
            with patch.object(wire,'TMP',root/'corrupt'):
                manifest['files']['b'][ids[0]]='0'*64
                results.append(rejects(lambda:wire.restore('small',manifest,ids,['b']),'reject_checksum_change'))
        # A synthetic score must survive the same file layout as a parallel CPU branch.
        folder=root/'simulated'
        folder.mkdir()
        expected=np.array([i/560 for i in range(560)])
        (folder/'pq.json').write_text(json.dumps({'ids':ids,'scores':{'r1':expected.tolist()}}))
        (folder/'spectral.json').write_text(json.dumps({sid:{'r1':{'kl1000':1,'ssim':.5,'guard_errors':{}}} for sid in ids}))
        np.savez_compressed(folder/'embeddings.npz',ids=ids,r1=np.zeros((560,512)))
        receipt={'arms':['r1'],'scores':{p.name:sha(p) for p in folder.iterdir()}}
        (folder/'receipt.json').write_text(json.dumps(receipt))
        merged=panel(folder,ids,['r1'])
        assert np.array_equal(merged['r1']['pq'],expected)
        results.append('ordered_metric_panel')
        (folder/'pq.json').write_text('{}')
        results.append(rejects(lambda:panel(folder,ids,['r1']),'reject_changed_metric'))
    code={n:sha(Path('scripts/v37')/n) for n in ('transfer.py','worker.py','summary.py','transferqa.py')}
    (OUT/'transferqa.json').write_text(json.dumps(dict(scope='synthetic tests only',code=code,passed=results),indent=2))

if __name__=='__main__':main()
