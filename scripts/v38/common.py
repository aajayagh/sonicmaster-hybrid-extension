"""Workstation-only checks for the score-only V38 development round."""
import hashlib
import json
import subprocess
from pathlib import Path

from scripts.v37.remote import BASE, CACHE, PRIMARY, ROOT, check

D = ROOT/'docs/v38'
R = ROOT/'artifacts/10_extension/v5/post_c3b/r05'
RUN = R.parent/'r06'
LOCAL = BASE/'.git/v38/r06'
PAPER = '320ae3217b1050abc7a8288b086d5acb14f1adcf'
PROOF = '518da48e170ba0b95b93cc338a91fa3e3204a567f7015c594c035ec0453bd0e2'
PROFILES = (PRIMARY, 'hoangan269', 'doanemily', 'nthkhanh')
PANEL = BASE.parent/'sc203/.worktrees/research-v5-panel'
GROUPS = {'inputs': 'sc203-v38-r06-emb-v1', 'reduction': 'sc203-v38-r06-fad-v1'}
SOURCE = 'sc203-v37-m1scores-r1'
TRANSFER = CACHE/'m1-return'/SOURCE
COLS = ['A0', 'M0', 'r0.25', 'r0.5', 'r0.75', 'r1', 'k05', 'k1']
ARMS = COLS + [f't{t}k{k}' for t in (35, 50, 65) for k in (0, 5, 10)]


def digest(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()


def read(f):
    return json.loads(Path(f).read_bytes())


def save(f, data):
    check()
    f.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with f.open('x') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')


def log(f, data):
    check()
    with f.open('a') as stream:
        print(json.dumps(data, ensure_ascii=False), file=stream)


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def validate(remote=False):
    check()
    assert digest(RUN/'protocol.json') == PROOF
    assert git('rev-parse', PAPER+':'+str((RUN/'protocol.json').relative_to(ROOT))) == git('hash-object', str(RUN/'protocol.json'))
    if remote:
        remote_sha = git('ls-remote', 'origin', 'refs/heads/codex/v5-plan').split()[0]
        subprocess.run(['git', 'merge-base', '--is-ancestor', PAPER, remote_sha], check=True)
    spec = read(RUN/'protocol.json')
    assert spec['run_id'] == 'r06' and tuple(spec['compute']['owners']) == PROFILES
    assert set(ARMS) == set(spec['control_names']+spec['alternatives'])
    assert all(digest(R/key) == h for key, h in spec['data']['inputs'].items())
    assert digest(CACHE/'registry.json') == spec['data']['metadata_registry']
    assert digest(R.parents[1]/'clean_retrain/clean_splits.json') == spec['data']['split_sha']
    pool = read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts']
    assert all(pool[a]['status'] == 'READY' and pool[a]['bootstrap_pass'] is True for a in PROFILES)
    return spec


def stage(which):
    return LOCAL/'stage'/GROUPS[which]


def target(which):
    return PRIMARY+'/'+GROUPS[which]


def receipt(which):
    return LOCAL/f'{which}-verified.json'


def checked_index(which):
    proof = read(receipt(which))
    assert proof['target'] == target(which) and proof['private'] and proof['phase'] == 'verified'
    assert proof['manifest'] == digest(stage(which)/'r06-index.json')
    return proof['manifest']


def descriptor(index):
    assert 0 <= index < 8
    return dict(index=index, owner=PROFILES[index % 4], start=1250*index, stop=1250*(index+1),
                first=index == 0, last=index == 7)
