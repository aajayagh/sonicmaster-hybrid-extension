"""Verify existing fold membership and provenance from Git. No training or audio access."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = 'bffa58874e887d649e992192a2d9537150a7adc9'
V5 = 'artifacts/10_extension/v5'
CROPS = V5 + '/clean_retrain'
OOF = V5 + '/post_c3b/r05/c3e/oof'
OWNERS = ('maitvng', 'maitvng', 'doanemily', 'doanemily', 'hoangan269')


def git_file(name):
    raw = subprocess.check_output(['git', '-C', str(ROOT), 'show', BASE+':'+name])
    path = ROOT / name
    if path.is_symlink() or raw != path.read_bytes():
        raise ValueError('Changed historical evidence: '+name)
    return raw


def source_hash(ids):
    return sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()


def partition(fold, train, held_before):
    def unique(name, size):
        ids = fold[name+'_sources']
        if len(ids) != size or sorted(set(ids)) != ids:
            raise ValueError(name+' roster')
        return set(ids)
    fit = unique('fit', 336)
    held = unique('held_out', 84)
    inner = unique('inner_fit', 288)
    tune = unique('inner_validation', 48)
    if held & fit or held & held_before or held | fit != train:
        raise ValueError('Outer partition overlap or missing source')
    if inner & tune or inner | tune != fit:
        raise ValueError('Inner fit or epoch selection leakage')
    if source_hash(fit) != fold['fit_sha256'] or source_hash(held) != fold['held_out_sha256']:
        raise ValueError('Outer roster digests')
    return held, dict(train_rows=source_hash(inner), val_rows=source_hash(tune))


def inventory():
    lease = git_file('docs/v37/LEASE.md').decode().splitlines()
    splits, crops = [git_file(CROPS+'/'+s+'.json') for s in ('clean_splits', 'clean_meta')]
    split, meta = json.loads(splits), json.loads(crops)
    sha = sha256(splits).hexdigest()
    manifest = sha256(crops).hexdigest()
    if meta['split_sha256'] != sha:
        raise ValueError('Split mismatch')
    train, val = [set(split[k+'_sources']) for k in ('train', 'val')]
    if train & val or len(train) != 420 or len(val) != 80:
        raise ValueError('Validation overlap or size')
    for name, group in [('train', train), ('val', val)]:
        rows = meta[name+'_rows']
        expected = {(s, s+'_deg'+str(i)) for s in group for i in range(1,8)}
        if {(r['source_id'], r['sample_id']) for r in rows} != expected or len(rows) != len(expected):
            raise ValueError(name+' clips')
    visited, jobs = set(), []
    for i, owner in enumerate(OWNERS):
        path = f'{OOF}/fold_{i}/receipt.json'
        raw = git_file(path)
        receipt = json.loads(raw)
        fold = receipt['fold']
        ref = f'{owner}/sc203-v37-fold{i}-r1'
        line, = [s for s in lease if ' '+ref+' · GPU · ' in s]
        kernel, = re.findall(r'SHA-256 ([0-9a-f]{64})\.', line)
        held, groups = partition(fold, train, visited)
        if (i != receipt['job'] or i != fold['fold'] or groups != receipt['groups'] or
                receipt['split_sha256'] != sha or receipt['manifest_sha256'] != manifest or
                receipt['clips'] != len(held)*7 or receipt['radar']['n_train'] != 2016 or
                receipt['radar']['n_val'] != 336 or not 6 <= receipt['epoch'] <= 20):
            raise ValueError('Fold receipt '+str(i))
        visited.update(held)
        jobs.append(dict(fold=i, ref=ref, kernel=kernel, receipt_path=path,
                         receipt_sha256=sha256(raw).hexdigest(), epoch=receipt['epoch'],
                         checkpoint=receipt['checkpoint_sha256'], radar=receipt['radar']['checkpoint_sha256'],
                         held_sha256=source_hash(held), inner=groups))
    if visited != train or any(len({r[k] for r in jobs}) != 5 for k in ('kernel', 'checkpoint', 'radar')):
        raise ValueError('Missing source or repeated model')
    return dict(revision=BASE, split_sha256=sha, crop_manifest_sha256=manifest,
                train_sources=len(visited), val_sources=len(val), jobs=jobs)


if __name__ == '__main__':
    print(json.dumps(inventory(), indent=2))
