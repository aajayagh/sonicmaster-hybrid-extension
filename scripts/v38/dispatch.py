"""One foreground, receipt-bound dispatcher for the private r06 CPU jobs."""
import base64
import contextlib
import fcntl
import hashlib
import io
import json
import os
import re
import sys
import traceback
import zlib
from datetime import datetime
from pathlib import Path

import requests

from scripts.v37.build_recovery import stats
from scripts.v37.remote import PRIMARY, authenticate, check, listing, now, output_pages, quota, state

from .access import marker
from .common import (ARMS, D, LOCAL, PAPER, PROFILES, PROOF, R, RUN,
                     checked_index, descriptor, digest, read, save, target, validate)

TERMINAL = {'COMPLETE', 'CANCELLED', 'CANCELED', 'CANCEL_ACKNOWLEDGED', 'ERROR'}
BUDGET = 12 * 3600


def plan(key):
    if key == 'summary':
        return PRIMARY, 'reduction', 'scripts.v38.summary'
    assert re.fullmatch('part[0-7]', key)
    return descriptor(int(key[-1]))['owner'], 'inputs', 'scripts.v38.worker'


def slug(key):
    plan(key)
    return 'sc203-v38-r06-'+key+'-r1'


def rec(key):
    return LOCAL/'jobs'/slug(key)


def pkg(key):
    return LOCAL/'packages'/slug(key)


def outputs(key):
    return LOCAL/'collected'/key


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(item):
    return json.dumps(item, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def pack(key):
    spec = validate()
    owner, which, module = plan(key)
    if owner != PRIMARY:
        assert read(marker(owner, 'readback'))['can_read'] and not marker(owner, 'revoke-intent').exists()
    assert not pkg(key).exists() and not rec(key).exists()
    paths = ['scripts/v38/worker.py', 'scripts/v36/summarize_scores.py']
    extra = stats()
    ids = read(R/'c3b/pq.json')['ids']
    records = read(R/'parity0.json')['records']
    assert sorted(records) == ids
    extra['routing.json'] = encode([ids, [records[s][spec['model']['arm']]['u'] for s in ids]])
    extra['protocol.json'] = (RUN/'protocol.json').read_bytes()
    datasets = [target(which)]
    kernels = []
    if key == 'summary':
        from .summary_input import add_summary
        add_summary(paths, extra, datasets, kernels)
        part = None
    else:
        part = descriptor(int(key[-1]))
    files = {k: Path(k).read_bytes() for k in paths} | extra
    for name, raw in files.items():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        assert name.endswith(('.py', '.json'))
        if name.endswith('.py'):
            compile(raw, name, 'exec')
    build = dict(protocol=PROOF, revision=PAPER, part=part, arms=ARMS, manifest=checked_index(which),
                 files={k: sha(v) for k, v in files.items()})
    files['build.json'] = encode(build)
    packed = base64.b64encode(zlib.compress(encode({k: base64.b64encode(v).decode() for k, v in files.items()}), 9))
    code = f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
root=Path('/kaggle/temp/v38_r06')
root.mkdir(parents=True,exist_ok=False)
for k,v in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=root/k
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(v))
os.chdir(root)
sys.path.insert(0,str(root))
runpy.run_module({module!r},run_name='__main__')
"""
    assert len(code.encode()) < 900000, len(code.encode())
    compile(code, 'kernel.py', 'exec')
    meta = dict(id=owner+'/'+slug(key), title=slug(key), code_file='kernel.py', language='python',
                kernel_type='script', is_private=True, enable_internet=False, enable_gpu=False,
                enable_tpu=False, dataset_sources=datasets, kernel_sources=kernels, competition_sources=[])
    folder = pkg(key)
    folder.mkdir(parents=True, exist_ok=False)
    with (folder/'kernel.py').open('x') as f:
        f.write(code)
    save(folder/'kernel-metadata.json', meta)
    save(LOCAL/'pins'/(key+'.json'), dict(job=slug(key), owner=owner, sha=digest(folder/'kernel.py'),
         meta=digest(folder/'kernel-metadata.json'), build=sha(files['build.json']), part=part, source=build))
    print(key, owner, len(code), digest(folder/'kernel.py'), flush=True)


def last_inventory(owner):
    """Last complete listing only. Failed checks and leases are never snapshots."""
    snapshots = list(LOCAL.parent.glob('*/inventory/'+owner+'-*.json'))
    if snapshots:
        latest = read(max(snapshots, key=lambda p: p.stat().st_mtime_ns))
        meta = latest['summary']
        assert meta['owner'] == owner and meta['count'] == len(latest['jobs'])
        return latest['jobs']
    originals = sorted(LOCAL.parent.glob('inventory-*-'+owner+'.json'))
    return read(originals[-1])['jobs'] if originals else {}


def verified_terminal(ref):
    # The catalog sometimes omits numeric IDs. In that case insist on our
    # exact immutable private v1 receipt as well as an unchanged run timestamp.
    match = re.fullmatch(r'[^/]+/sc203-v38-(r\d+)-([a-z0-9]+)-r[12]', ref)
    single = re.fullmatch(r'[^/]+/sc203-v38-(screen\d+|r09|r14|r22|r24|r25)(?:-[a-z0-9]+)?-r1', ref)
    if single:
        root = LOCAL.parent/single[1]
        folder, ack = root/'collected', root/'ack.json'
    elif match:
        run, key = match.groups()
        root = LOCAL.parent/run
        folder = root/'collected'/key
        ack = root/'submitted'/ref.split('/')[-1]
    else:
        return False
    if not all(p.is_file() for p in (ack, folder/'remote.json', folder/'proof.json')):
        return False
    remote, ticket = read(folder/'remote.json'), read(ack)
    return (remote.get('ref') == ref == ticket.get('ref') and remote.get('version') == 1
            and remote.get('private') is True and remote.get('internet') is False
            and bool(ticket.get('job_sha')) and remote.get('sha256') == ticket['job_sha'])


def reusable(ref, version, cache):
    previous = cache.get(ref)
    if not previous or previous[0] != version or previous[1] not in TERMINAL:
        return False
    if not version[2] or version[2] in ('2010-04-01 00:00:00', 'None'):
        return False
    if version[2][:10] < '2026-12-15':
        return True
    return previous[1] == 'COMPLETE' and '/sc203-v38-' in ref and verified_terminal(ref)


def inventory(api, owner, *, folder=LOCAL):
    check()
    catalog = listing(api)
    cache = last_inventory(owner)
    current = {}
    live = {}
    for ref, version in catalog.items():
        if reusable(ref, version, cache):
            status = cache[ref][1]
        else:
            status = state(api, ref)
        current[ref] = [version, status]
        if status not in TERMINAL:
            live[ref] = status
    snapshot = dict(time=now(), owner=owner, count=len(current), quota=quota(api), active=len(live))
    print(snapshot, flush=True)
    save(folder/'inventory'/(owner+'-'+str(datetime.now().timestamp())+'.json'), dict(summary=snapshot, jobs=current))
    return current, live, snapshot


def audit(key):
    owner, which, module = plan(key)
    folder = pkg(key)
    proof = read(LOCAL/'pins'/(key+'.json'))
    meta = read(folder/'kernel-metadata.json')
    assert proof['sha'] == digest(folder/'kernel.py') and proof['meta'] == digest(folder/'kernel-metadata.json')
    assert proof['owner'] == owner and meta['id'] == owner+'/'+slug(key) and meta['is_private']
    assert proof['source']['protocol'] == PROOF and proof['source']['manifest'] == checked_index(which)
    assert not any(meta.get(k) for k in ['enable_gpu', 'enable_tpu', 'enable_internet', 'competition_sources', 'model_sources'])
    if key != 'summary':
        assert not meta['kernel_sources'] and meta['dataset_sources'] == [target('inputs')]
    else:
        assert owner == PRIMARY and meta['dataset_sources'] == [target('reduction'), PRIMARY+'/sc203-v37-m1scores-r1']
        assert set(meta['kernel_sources']) == {PRIMARY+'/sc203-v5-c3-score-r1',
            *(PRIMARY+f'/sc203-v37-export{i}-r1' for i in (0, 2, 3))}
    return proof


def submit(key):
    check()
    validate(remote=True)
    owner, which, _ = plan(key)
    ref = owner+'/'+slug(key)
    assert owner in PROFILES and owner != 'aajayagh'
    assert not rec(key).exists()
    if owner != PRIMARY:
        assert read(marker(owner, 'readback'))['can_read'] and not marker(owner, 'revoke-intent').exists()
    if key == 'summary':
        assert all((outputs('part'+str(i))/'proof.json').exists() for i in range(8))
    proof = audit(key)
    with (LOCAL.parent/'control.lock').open('a') as mutex:
        fcntl.flock(mutex, fcntl.LOCK_NB | fcntl.LOCK_EX)
        for name in ('WAKE_READS', 'STATE', 'NEXT_ACTIONS', 'PLAN_V38', 'LEASE', 'OWNERSHIP'):
            (D/(name+'.md')).read_text()
        api = authenticate(owner)
        current, live, snap = inventory(api, owner)
        assert ref not in current and not rec(key).exists()
        for p in (LOCAL/'jobs').glob('sc203-*'):
            prior = read(p)
            if prior['owner'] == owner:
                assert prior['ref'] in current
        cpu = gpu = 0
        for name, status in live.items():
            assert status in {'RUNNING','QUEUED','PENDING','SUBMITTED','STARTING'}
            path = LOCAL/'jobs'/name.split('/')[-1]
            if path.is_file():
                assert read(path)['ref'] == name
                uses_gpu = read(path)['gpu']
            else:
                from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
                assert name.startswith(owner+'/sc203-') and not name.startswith(owner+'/sc203-v38-')
                request = ApiGetKernelRequest()
                request.user_name, request.kernel_slug = name.split('/')
                with api.build_kaggle_client() as client:
                    info = client.kernels.kernels_api_client.get_kernel(request).metadata
                assert not info.enable_tpu and info.current_version_number >= 1
                uses_gpu = bool(info.enable_gpu)
            if uses_gpu:
                gpu += 1
            else:
                cpu += 1
        assert gpu <= 2 and cpu < 5
        # One CPU hour reserved per planned part and two for the final reducer.
        assert len(list((LOCAL/'jobs').glob('sc203-*'))) < 9
        assert sum(read(f)['elapsed'] for f in (LOCAL/'collected').glob('*/proof.json')) < BUDGET
        lease = dict(**snap, ref=ref, job_sha=proof['sha'], gpu=False, ncpu=cpu, ngpu=gpu, stage='intent')
        check()
        save(rec(key), lease)
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {lease['time']} {ref} · CPU · {cpu} CPU và {gpu} GPU hoạt động, gồm hàng đợi. "
                    f"Quota API còn {snap['quota']['available_hours']:.5f} giờ GPU. SHA-256 {proof['sha']}.\n")
        check()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = api.kernels_push(str(pkg(key)))
        assert not getattr(result, 'error', '')
        save(LOCAL/'submitted'/slug(key), dict(**lease, acknowledged=now()))
        print('SUBMITTED', ref, flush=True)


def inspect(key, download=False):
    entry = read(rec(key))
    owner = plan(key)[0]
    proof = audit(key)
    assert entry['ref'] == owner+'/'+slug(key) and entry['job_sha'] == proof['sha']
    api = authenticate(owner)
    st = state(api, entry['ref'])
    print(entry['ref'], st, flush=True)
    if st == 'ERROR':
        page = next(output_pages(api, entry['ref']))
        logtext = '\n'.join(item.get('data','') for item in json.loads(page.log))
        for line in logtext.splitlines():
            if re.search(r'File ".+py", line|^\w+(?:Error|Exception):|^AssertionError',line) and not re.search(
                    r'cred|kaggle_access|[Tt]oken|secret|[Kk]ey=|https?:|KGAT|password',line):
                print(line[:160])
    if st != 'COMPLETE' or not download:
        return
    check()
    wanted = {'result.json','proof.json'} if key == 'summary' else {'draws.bin','proof.json'}
    dest = outputs(key)
    dest.mkdir(parents=True, exist_ok=True, mode=0o700)
    seen = set()
    for page in output_pages(api, entry['ref']):
        for obj in page.files:
            name = obj.file_name
            if name not in wanted:
                continue
            path = dest/name
            if not path.exists():
                check()
                response = requests.get(obj.url, timeout=90)
                assert response.ok
                if name.endswith('.json'):
                    json.loads(response.content)
                with path.open('xb') as f:
                    f.write(response.content)
            seen.add(name)
    assert seen == wanted
    d = read(dest/'proof.json')
    assert d['build'] == proof['build'] and d['protocol'] == PROOF and d['manifest'] == proof['source']['manifest']
    assert 0 < d['elapsed'] < BUDGET
    if key == 'summary':
        assert d['result_sha256'] == digest(dest/'result.json')
    else:
        i = int(key[-1])
        assert d['index'] == i and d['draws_sha256'] == digest(dest/'draws.bin')
        assert d['count'] == 1250+int(i == 0)+100*int(i == 7)
    print('VERIFIED', key, d['elapsed'], digest(dest/'proof.json'), flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    check()
    command, arg = sys.argv[1:]
    try:
        if command == 'inventory':
            assert arg in PROFILES
            inventory(authenticate(arg), arg)
        elif command == 'build':
            pack(arg)
        elif command == 'submit':
            submit(arg)
        elif command in ('status','collect'):
            inspect(arg, command == 'collect')
        else:
            raise ValueError('Unknown action')
    except Exception as error:
        print(type(error).__name__, 'lines', [x.lineno for x in traceback.extract_tb(error.__traceback__)],
              'http', getattr(getattr(error, 'response', None), 'status_code', None), flush=True)
        sys.exit(1)
