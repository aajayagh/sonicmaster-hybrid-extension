"""Bind the missing reference field after (and separately from) the frozen R29 history."""
import math
import subprocess
from .common import ROOT, R, check, digest, git, read
from .dispatch import encode, sha
from .history29 import prior

ADDENDUM = R.parent/'r29/x_reference.json'
SUPPORT = ('round29', 'stage29', 'audit29', 'x_reference29', 'test_x_reference29')


def complete(points, reference):
    """Only one new scalar is permitted. Never edit the hashed mapping in place."""
    original = points['X']
    assert set(original) == {'pq', 'ssim', 'kl1000'}
    assert set(reference) == {*original, 'fad_clap'}
    assert all(original[k] == reference[k] for k in original)
    fad = reference['fad_clap']
    assert type(fad) is float and math.isfinite(fad) and fad >= 0
    return {**points, 'X': dict(original, fad_clap=fad)}


def reference(spec):
    folder = R.parent/'r25'
    parent = spec['parent']['r25']
    assert set(parent) == {'protocol', 'receipt', 'result'}
    assert all(digest(folder/(k+'.json')) == v for k, v in parent.items())
    result = read(folder/'result.json')
    proof = read(folder/'receipt.json')['proof']
    assert proof['payload'] == parent['result']
    assert result['protocol'] == proof['protocol'] == parent['protocol']
    assert result['weights'] == proof['weights'] == spec['weights']
    assert result['passed'] is True
    assert (result['sources'], result['clips'], result['draws'], result['seed']) == (80, 560, 10000, 42)
    return result['systems']['X']


def complete_history(spec):
    check()
    data, files, history = prior(spec['inputs']['history'])
    assert sha(encode(data['points'])) == history['points']
    points = complete(data['points'], reference(spec))
    assert len(points) == 190
    for name in ('A0', 'M0', 'X', 'b100k5', 'h100k5'):
        assert set(points[name]) == {'pq', 'ssim', 'kl1000', 'fad_clap'}
    return dict(data, points=points), files, history


def verified_prior(spec):
    data, files, history = complete_history(spec)
    receipt = read(ADDENDUM)
    assert receipt['registration'] == digest(R.parent/'r29/protocol.json')
    assert receipt['r25'] == spec['parent']['r25'] and receipt['weights'] == spec['weights']
    assert receipt['before'] == history['points']
    assert receipt['after'] == sha(encode(data['points']))
    return data, files, history


def verify_release(rev, spec, tip):
    """Verify both versions. Only the local packaging and validation paths use the addendum."""
    check()
    rel = str(ADDENDUM.relative_to(ROOT))
    amend = git('log', '--diff-filter=A', '--format=%H', '--', rel)
    assert len(amend) == 40 and rev != amend
    subprocess.run(['git', 'merge-base', '--is-ancestor', rev, amend], check=True)
    if tip:
        subprocess.run(['git', 'merge-base', '--is-ancestor', amend, tip], check=True)
    rec = read(ADDENDUM)
    assert rec['protocol_commit'] == rev and rec['registration'] == digest(R.parent/'r29/protocol.json')
    assert rec['before'] == spec['inputs']['history']['points'] and rec['r25'] == spec['parent']['r25']
    assert rec['weights'] == spec['weights']
    changed = {'scripts/v38/'+name+'.py' for name in SUPPORT[:3]}
    assert set(rec['original']) == changed
    assert set(rec['implementation']) == {'scripts/v38/'+name+'.py' for name in SUPPORT}
    for key, expected in rec['original'].items():
        assert sha(subprocess.check_output(['git', 'show', rev+':'+key])) == expected
    for key, expected in rec['implementation'].items():
        assert digest(ROOT/key) == expected
    for key in [rel, *rec['implementation'], 'docs/v38/SELF_REVIEW_R29_REFERENCE.md']:
        actual = git('hash-object', key)
        assert git('rev-parse', amend+':'+key) == actual
        if tip:
            assert git('rev-parse', tip+':'+key) == actual
    return changed
