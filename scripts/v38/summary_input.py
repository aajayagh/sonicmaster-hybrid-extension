"""Compile immutable bindings for the r06 CPU reducer on the original owner."""
import json

from scripts.v37.remote import PRIMARY
from .common import CACHE, LOCAL, R, SOURCE, TRANSFER, digest, read, validate


def encode(obj):
    return json.dumps(obj, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()


def add_summary(paths, extra, datasets, kernels):
    p = validate()
    paths.extend(['scripts/v37/paired.py', 'scripts/v38/summary.py'])
    datasets.append(PRIMARY+'/'+SOURCE)
    kernels.append(PRIMARY+'/sc203-v5-c3-score-r1')
    kernels.extend(PRIMARY+f'/sc203-v37-export{i}-r1' for i in (0, 2, 3))
    users = read(CACHE/'registry.json')['val_manifest.csv']['rows']
    ids = read(R/'c3b/pq.json')['ids']
    assert len(users) == len(ids) == 560 and sorted(r['sample_id'] for r in users) == ids
    extra['tags_for_scoring_only.json'] = encode({r['sample_id']: r['degradations_specifics'].split(';') for r in users})
    anchors = read(R/'env_result.json')
    expected = dict(systems=anchors['groups']['all']['systems'], guards={
        name: {k: row['guard'] for k, row in data['attributes'].items()} for name, data in anchors['guards'].items()
    })
    extra['anchors.json'] = encode(expected)
    assert p['data']['inputs']['env_result.json'] == digest(R/'env_result.json')
    m1 = digest(TRANSFER/'m1_score_files.json')
    assert m1 == read(CACHE/'m1-return/verified.json')['manifest_sha256']
    parts = [read(LOCAL/'collected'/f'part{i}'/'proof.json') for i in range(8)]
    assert len({i['weights'] for i in parts}) == 1 and len({i['numpy'] for i in parts}) == 1
    assert [r['index'] for r in parts] == list(range(8))
    extra['receipts.json'] = encode(dict(m1=m1, scores=[digest(R/f'arm-score{i}/receipt.json') for i in range(4)],
        parts=[r['draws_sha256'] for r in parts], weights=parts[0]['weights'],
        panel={str(i): digest(R/f'export{i}/receipt.json') for i in (0, 2, 3)},
        archives=p['data']['inputs'], numpy=parts[0]['numpy']))
