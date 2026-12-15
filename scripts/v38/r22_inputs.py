"""Extract anonymized R17 diagnostic fields. Never compute contrasts or reveal individual rows."""
from collections import Counter
from scripts.v37.build_recovery import stats
from .common import ROOT, CACHE, digest, read
from .dispatch import encode
from .make_tables import committed, SOURCES
from . import round17 as previous

PARENT = '64d62990cd22cbe39716514b3363adb0ecc0bb64'
CODE = ('scripts/v38/r22_worker.py', 'scripts/v36/summarize_scores.py')
PAIRS = (('e100k5', 'power17'), ('b100k5', 'teacher17'), ('e100k5', 'b100k5'))
ARMS = tuple(sorted({name for pair in PAIRS for name in pair}))


def evidence():
    config, result, receipts = (committed('r17', key) for key in ('protocol', 'result', 'receipts'))
    assert SOURCES['r17', 'result'][1] == SOURCES['r17', 'receipts'][1] == PARENT
    assert SOURCES['r17', 'protocol'][2] == previous.PROOF == receipts['protocol'] == result['protocol']
    assert receipts['jobs'][-1]['proof']['payload'] == SOURCES['r17', 'result'][2]
    assert result['technical']['passed'] and result['decision']['eligible'] == []
    assert config['alternatives'] == ['b100k5', 'e100k5'] and len(config['control_names']) == 167
    assert {'A0', 'M0'} <= set(config['control_names'])
    return config, result, receipts


def anchors(result):
    markers = {}
    for scope, rows in result['spatial'].items():
        names = [a + '_minus_' + b + '_' + metric for a, b in PAIRS
                 for metric in ('absolute', 'covariance')]
        if scope == 'stereo':
            names.append('side_at_power')
        markers[scope] = {key: {f: rows['summaries'][key][f] for f in ('estimate', 'omit_min', 'omit_max')}
                          for key in names}
    return markers


def table():
    config, _, receipts = evidence()
    registry = CACHE / 'registry.json'
    assert digest(registry) == config['data']['metadata_registry']
    manifest = read(registry)['val_manifest.csv']['rows']
    ids = sorted(t['sample_id'] for t in manifest)
    keys = {t['sample_id']: str(t['source_id']) for t in manifest}
    assert len(manifest) == len(keys) == 560
    assert all(s.rsplit('_', 1)[0] == keys[s] for s in ids)
    sources = sorted(set(keys.values()))
    assert len(sources) == 80 and set(Counter(keys.values()).values()) == {7}
    tagged = {t['sample_id'] for t in manifest if 'stereo' in t['degradations_specifics'].split(';')}
    assert len(tagged) == 81 and len({keys[k] for k in tagged}) == 47
    selected = {}
    for arm in ARMS:
        path = previous.collected(arm) / 'spectral.json'
        card, = [j for j in receipts['jobs'] if j['proof']['role'] == arm]
        assert digest(path) == card['proof']['payload']['spectral.json']
        original = read(path)
        assert sorted(original) == ids and all(list(v) == [arm] for v in original.values())
        values = [original[s][arm] for s in ids]
        assert {s for s, v in zip(ids, values) if 'stereo' in v['guard_errors']} == tagged
        selected[arm] = dict(absolute=[v['spatial17']['absolute'] for v in values],
                             covariance=[v['spatial17']['covariance'] for v in values])
        if arm in PAIRS[0]:
            selected[arm]['tagged_guard'] = [original[s][arm]['guard_errors']['stereo'] for s in ids if s in tagged]
    # Preserve the exact pairing and order. No track or sample names are transferred.
    raw = encode(dict(groups=[sources.index(keys[k]) for k in ids],
                      stereo=[i for i, k in enumerate(ids) if k in tagged], columns=selected))
    assert all(encode(k) not in raw for k in [*ids, *sources])
    return raw


def payload():
    files = stats()
    files['plans.json'] = table()
    for name in CODE:
        files[name] = (ROOT / name).read_bytes()
        compile(files[name], name, 'exec')
    return files
