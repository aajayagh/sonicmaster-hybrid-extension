"""Kaggle CPU. Describe both MedleyDB songs from measurements already recorded in the single pass."""
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .frozen_stats import PooledFAD
from .paired import paired


def read(name):
    return json.loads(Path(name).read_bytes())


def main():
    start = time.monotonic()
    hashes = read('report_inputs.json')
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    spec = read('protocol_medley_report.json')
    assert hashes['result.json'] == spec['result']
    ids, sources = map(list, zip(*spec['sample'], strict=True))
    arms = spec['arms']
    raw = read('result.json')
    pq = read('pq.json')
    spectral = read('spectral.json')
    assert sorted(spectral) == pq['ids'] == ids == [d['id'] for d in raw['diagnostics']]
    assert len(set(ids)) == len(ids) == 16 and len(set(sources)) == 2
    assert sorted(sources.count(name) for name in set(sources)) == [8, 8]
    scores = {a: {'pq': np.asarray(pq['scores'][a], dtype=float),
                  **{k: np.array([spectral[i][a][k] for i in ids]) for k in ['ssim', 'kl1000']}}
              for a in arms}
    with np.load('embeddings.npz', allow_pickle=False) as z:
        assert list(z['ids']) == ids
        clean = z['clean']
        emb = {a: z[a] for a in arms}
    assert all(x.shape == (16, 512) and np.isfinite(x).all() for x in [clean, *emb.values()])
    pooled = paired(sources, scores, clean, emb, spec['contrasts'])
    for arm in arms:
        for field, value in raw['systems'][arm].items():
            assert np.isclose(pooled['systems'][arm][field], value, rtol=0, atol=1e-6)
    songs = {}
    for src in sorted(set(sources)):
        idx = np.flatnonzero(np.asarray(sources) == src)
        means = {a: {k: float(np.mean(x[idx])) for k, x in scores[a].items()} for a in arms}
        for arm in arms:
            means[arm]['fad_clap'] = PooledFAD(clean[idx], emb[arm][idx])(np.ones(len(idx)))
        songs[src] = {'clips': len(idx), 'systems': means, 'candidate_minus_A0': {
            k: means['candidate'][k] - means['A0'][k] for k in spec['metrics']}}
    payload = {'scope': spec['limitations'], 'inputs': hashes, 'pooled': pooled, 'songs': songs,
               'seconds': time.monotonic() - start}
    with Path('/kaggle/working/medley_descriptive.json').open('x') as stream:
        json.dump(payload, stream, indent=2, allow_nan=False)


if __name__ == '__main__':
    with threadpool_limits(1):
        main()
