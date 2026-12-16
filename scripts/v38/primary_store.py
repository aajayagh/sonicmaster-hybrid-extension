"""Published, single-owner transport for the pending R29–32 CPU reductions.

Do not amend a worker, its lock, an original lease or an R25 artifact. The local
packet in each study is a reference only. Upload a distinct owner-only directory.
"""
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

from scripts.v37.remote import PRIMARY, authenticate, now
from . import primary_phase, round25, round29, round30, round31, round32, stage29, stage31
from .audit import require
from .common import D, R, ROOT, check, digest, git, log, read, save

LOCAL = round29.LOCAL.parent / 'primary-reduction'
RECORD = R.parent / 'primary_reduction' / 'transport.json'
TRIALS = {'r29': round29, 'r30': round30, 'r31': round31, 'r32': round32}
STAGES = {'r29': stage29, 'r31': stage31, 'r32': primary_phase}
REVIEW = D / 'SELF_REVIEW_PRIMARY_REDUCTION.md'
SCRIPTS = ('primary_store', 'primary_summary', 'primary_diagnostic', 'primary_phase', 'test_primary_reduction')


def destination(ref):
    owner, slug = ref.split('/')
    require(owner == round25.OWNER and owner != PRIMARY and PRIMARY != 'aajayagh', 'owner')
    require(slug.startswith('sc203-v38-') and slug and all(c.isalnum() or c == '-' for c in slug),
            'unexpected slug')
    return PRIMARY + '/' + slug


def plan(tag):
    trial = TRIALS[tag]
    cfg = read(trial.RUN/'protocol.json')
    require(digest(trial.RUN/'protocol.json') == trial.PROOF, 'protocol')
    if trial is round30:
        job = cfg['compute']
        require(job['ref'] == trial.REF and not job['kernel_sources'] and job['jobs'] == 1,
                'R30 standalone job')
        ref, datasets = job['ref'], job['dataset_sources']
        require(datasets == [round25.DATASET], 'R30 store')
    else:
        job = trial.assignment('summary')
        require(job == cfg['compute']['jobs'][-1] and job['role'] == 'summary' and
                not job['gpu'] and not job['kernels'], 'only the CPU reduction may move')
        ref, datasets = job['ref'], job['datasets']
        require(datasets == [round25.DATASET, trial.TRANSFER], 'mounted arrays')
    return dict(protocol=trial.PROOF, old_ref=ref, ref=destination(ref),
                original_datasets=datasets, datasets=[destination(k) for k in datasets])


def declaration():
    check()
    first = round25.validate_stage()
    old = read(round25.RUN/'receipt.json')['stage']
    require(old == read(round25.VERIFIED) and old['files'] == 30 and not old['collaborators']
            and all(old[k] == v for k, v in first.items()), 'R25 local copy differs')
    return dict(version=1, primary=PRIMARY, prior=old, plans={t: plan(t) for t in TRIALS},
                reason='One active account. Only local copies of previously pinned numerical inputs.',
                scope='Unsubmitted CPU jobs only. Original code, roles, order, budgets, controls, '
                      'statistics, data splits, decision rules and historical evidence stay fixed.',
                private=True, internet=False, readers=0, gpu=False, repeat=False,
                terms='https://www.kaggle.com/terms', effective='2025-06-22',
                original_x_reference=digest(round29.RUN/'x_reference.json'),
                scripts={k: digest(ROOT/'scripts/v38'/(k+'.py')) for k in SCRIPTS},
                review=digest(REVIEW))


def register():
    require(not RECORD.exists() and not LOCAL.exists(), 'transport already exists')
    doc = declaration()
    leases = (D/'LEASE.md').read_text()
    for tag, trial in TRIALS.items():
        old = doc['plans'][tag]
        require(all(ref not in leases for ref in (old['old_ref'], old['ref'])), 'already leased')
        if trial is round30:
            require(not trial.LOCAL.exists() and not trial.BIND.exists(), 'R30 has started')
        else:
            require(not any(p.exists() for p in trial.paths('summary')), 'summary already started')
            require(not (trial.LOCAL/'values-intent.json').exists(), 'previous upload')
            require(not (trial.RUN/'result.json').exists(), 'previous result')
    save(RECORD, dict(doc, registered_vn=now()))
    print('Pending CPU jobs only', digest(RECORD))


def released():
    check()
    doc = read(RECORD)
    require(doc == dict(declaration(), registered_vn=doc['registered_vn']), 'transport changed')
    tip = git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
    rev = round30.revision(RECORD)
    for path in (RECORD, REVIEW, *(ROOT/'scripts/v38'/(k+'.py') for k in SCRIPTS)):
        rel = str(path.relative_to(ROOT))
        require(git('rev-parse',rev+':'+rel) == git('hash-object',str(path)) ==
                git('rev-parse',tip+':'+rel), 'unpublished transport')
    subprocess.run(['git','merge-base','--is-ancestor',rev,tip], check=True)
    return rev


def reference(tag):
    check()
    if tag == 'r25':
        round25.validate_stage()
        src, key, protocol = round25.FOLDER, round25.DATASET, round25.PROOF
    else:
        stage = STAGES[tag]
        src, key, protocol = stage.FOLDER, stage.TRANSFER, stage.PROOF
        require(not stage.INTENT.exists() and not stage.VERIFIED.exists(), 'retired endpoint in use')
        require(stage.checked() == (src/(tag+'-index.json')).read_bytes(), 'packet drift')
    info = read(src/'dataset-metadata.json')
    require(info['id'] == key, 'reference metadata')
    return src, dict(info, id=destination(key)), protocol


def paths(tag):
    key = destination(round25.DATASET if tag == 'r25' else TRIALS[tag].TRANSFER)
    return (LOCAL/'packets'/key.split('/')[1], LOCAL/(tag+'-intent.json'), LOCAL/(tag+'-verified.json'))


def files(src, tag):
    index = src/(tag+'-index.json')
    hashes = read(index)['files']
    require(len(hashes) == {'r25':29,'r29':7,'r31':8,'r32':8}[tag], 'number of fields')
    for name, expected in hashes.items():
        require(Path(name).name == name and name.endswith('.bin') and
                not (src/name).is_symlink() and digest(src/name) == expected, 'array digest')
    return {**hashes, index.name: digest(index)}


def local(tag, create=False):
    check()
    if tag != 'r25':
        TRIALS[tag].protocol(True)
        if create:
            STAGES[tag].prepare()
    src, info, protocol = reference(tag)
    data = files(src, tag)
    folder, _, _ = paths(tag)
    if create:
        check()
        folder.mkdir(parents=True, exist_ok=False, mode=0o700)
        for name in data:
            with (folder/name).open('xb') as stream:
                stream.write((src/name).read_bytes())
        save(folder/'dataset-metadata.json',info)
    require(not folder.is_symlink() and {p.name for p in folder.iterdir()} ==
            {*data,'dataset-metadata.json'} and all(p.is_file() and not p.is_symlink()
            for p in folder.iterdir()), 'unexpected packet files')
    require(read(folder/'dataset-metadata.json') == info and files(folder,tag) == data, 'copy mismatch')
    return dict(owner=PRIMARY, target=info['id'], private=True, action='private_stage', run_id=tag,
                manifest=data[tag+'-index.json'], protocol=protocol, transport=digest(RECORD))


def upload(tag, api):
    folder, intent, done = paths(tag)
    proof = local(tag)
    require(not intent.exists() and not done.exists(), 'already attempted')
    require(not any(row.ref == proof['target'] for row in api.dataset_list(mine=True,search=folder.name)),
            'already present')
    require(proof['target'] not in (D/'ACCESS.jsonl').read_text(), 'previous access event')
    entry = dict(proof, time=now(), phase='intent')
    save(intent,entry)
    log(D/'ACCESS.jsonl',entry)
    check()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        reply = api.dataset_create_new(str(folder), public=False, convert_to_csv=False, quiet=True)
    require(not getattr(reply,'error',''), 'create failed')
    print('Created once', proof['target'])


def verified(tag, api, create=False):
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    folder, intent, done = paths(tag)
    data = local(tag)
    before = read(intent)
    ref = data['target']
    require(before == dict(data,time=before['time'],phase='intent') and
            read(RECORD)['registered_vn'] <= before['time'], 'intent')
    require(str(api.dataset_status(ref)).rsplit('.',1)[-1].lower() == 'ready', 'not ready')
    req = ApiGetDatasetMetadataRequest()
    req.owner_slug, req.dataset_slug = ref.split('/')
    with api.build_kaggle_client() as client:
        reply = client.datasets.dataset_api_client.get_dataset_metadata(req)
        meta = reply.info
        require(not reply.error_message and meta.is_private and not meta.collaborators and
                meta.owner_user == PRIMARY and meta.dataset_slug == folder.name and meta.dataset_id,
                'owner-only access')
        dataset_id = meta.dataset_id
    listing = api.dataset_list_files(ref,page_size=100)
    expected = {p.name:p.stat().st_size for p in folder.iterdir() if p.name!='dataset-metadata.json'}
    require(not getattr(listing,'next_page_token',None) and len(listing.files) == len(expected) and
            {v.name:v.total_bytes for v in listing.files} == expected, 'dataset inventory')
    proof = dict(data,dataset_id=dataset_id,files=len(expected),collaborators=0,phase='verified')
    if create and not done.exists():
        after = dict(proof,time=now())
        save(done,after)
        log(D/'ACCESS.jsonl',after)
    after = read(done)
    require(after == dict(proof,time=after['time']) and before['time'] <= after['time'], 'stage receipt')
    require([json.loads(row) for row in (D/'ACCESS.jsonl').read_text().splitlines()
             if ref in row] == [before,after], 'access history')
    return after


@contextlib.contextmanager
def control():
    check()
    require(__debug__, 'assertions required')
    os.umask(0o077)
    with (round29.LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def main(action, tag):
    with control():
        if (action,tag)==('register','all'):
            register()
            return
        require(tag in ('r25',*STAGES), 'unsupported store')
        rev = released()
        if action=='prepare':
            print(rev,local(tag,True)['manifest'])
        elif action=='upload':
            upload(tag,authenticate(PRIMARY))
        elif action=='verify':
            print(rev,verified(tag,authenticate(PRIMARY),True))
        else:
            raise ValueError('operation')


def run(fn):
    try:
        fn(*sys.argv[1:])
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno)
            for f in traceback.extract_tb(exc.__traceback__)[-6:]],
            getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)


if __name__=='__main__':
    run(main)
