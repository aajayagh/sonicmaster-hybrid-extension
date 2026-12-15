"""One private staging operation per input set. Secondary accounts get no audio or labels."""
import contextlib
import io
import sys

from scripts.v37.remote import PRIMARY, authenticate, check, now

from .common import (CACHE, D, GROUPS, LOCAL, PROOF, R, TRANSFER, digest, log,
                     read, receipt, save, stage, target, validate)


def material(which):
    spec = validate()
    assets = {}
    if which == 'inputs':
        c3 = CACHE/'pull/sc203-v5-c3-score-r1/c3b/embeddings.npz'
        assets['a0.bin'] = (c3, spec['data']['baseline_emb'])
        for i in [0, 2]:
            p = LOCAL/'old'/f'sc203-v37-export{i}-r1'/f'panel{i}/embeddings.npz'
            assets[f'p{i}.bin'] = (p, read(R/f'export{i}/receipt.json')['scores']['embeddings.npz'])
        for i in range(4):
            p = TRANSFER/f'arm{i}_embeddings_npz.bin'
            assets[f'm{i}.bin'] = (p, read(R/f'arm-score{i}/receipt.json')['scores']['embeddings.npz'])
    elif which == 'reduction':
        for i in range(8):
            folder = LOCAL/'collected'/f'part{i}'
            proof = read(folder/'proof.json')
            assert proof['index'] == i and proof['protocol'] == PROOF
            assets[f'part{i}.bin'] = (folder/'draws.bin', proof['draws_sha256'])
    else:
        raise ValueError(which)
    assert all(not p.is_symlink() and digest(p) == h for p, h in assets.values())
    return assets


def check_payload(which):
    folder = stage(which)
    meta = read(folder/'dataset-metadata.json')
    assert meta['id'] == target(which)
    index = read(folder/'r06-index.json')
    assets = material(which)
    assert index['protocol'] == PROOF and index['files'] == {k: v[1] for k, v in assets.items()}
    assert {p.name for p in folder.iterdir()} == {*assets, 'dataset-metadata.json', 'r06-index.json'}
    for name, (_, h) in assets.items():
        p = folder/name
        assert not p.is_symlink() and digest(p) == h
    return dict(target=target(which), manifest=digest(folder/'r06-index.json'), private=True,
                kind=which, owner=PRIMARY, protocol=PROOF)


def prepare(which):
    check()
    assets = material(which)
    folder = stage(which)
    folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    for name, (src, _) in assets.items():
        with (folder/name).open('xb') as out:
            out.write(src.read_bytes())
    save(folder/'r06-index.json', dict(files={k: v[1] for k, v in assets.items()}, protocol=PROOF))
    save(folder/'dataset-metadata.json', dict(id=target(which), title='SC203 V38 R06 '+which.title(),
         licenses=[{'name': 'other'}], description='Private numerical features for source-paired SC203 analysis.'))
    print(check_payload(which))


def upload(which):
    validate(remote=True)
    proof = check_payload(which)
    api = authenticate(PRIMARY)
    assert not any(r.ref == target(which) for r in api.dataset_list(mine=True, search=GROUPS[which]))
    save(LOCAL/f'{which}-intent.json', proof)
    log(D/'ACCESS.jsonl', dict(**proof, time=now(), phase='intent', action='private_stage'))
    check()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = api.dataset_create_new(str(stage(which)), public=False, convert_to_csv=False, quiet=True)
    except Exception as e:
        raise SystemExit('Reconcile before retry: '+type(e).__name__) from None
    assert not getattr(result, 'error', '')
    print('Submitted once', which)


def verify(which):
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    proof = check_payload(which)
    assert read(LOCAL/f'{which}-intent.json') == proof
    api = authenticate(PRIMARY)
    status = str(api.dataset_status(target(which))).rsplit('.', 1)[-1].lower()
    if status != 'ready':
        print(status)
        return
    req = ApiGetDatasetMetadataRequest()
    req.owner_slug, req.dataset_slug = PRIMARY, GROUPS[which]
    with api.build_kaggle_client() as client:
        result = client.datasets.dataset_api_client.get_dataset_metadata(req)
        meta = result.info
        assert not result.error_message and meta.is_private and not meta.collaborators
        assert meta.owner_user == PRIMARY and meta.dataset_slug == GROUPS[which]
        identifier = meta.dataset_id
    items = api.dataset_list_files(target(which), page_size=30).files
    assert {p.name: p.total_bytes for p in items} == {p.name: p.stat().st_size for p in stage(which).iterdir()
                                                    if p.name != 'dataset-metadata.json'}
    record = dict(**proof, dataset_id=identifier, action='private_stage', phase='verified', time=now())
    save(receipt(which), record)
    log(D/'ACCESS.jsonl', record)
    print('Confirmed READY, private and no collaborators', which, identifier)


if __name__ == '__main__':
    import os
    os.umask(0o077)
    assert len(sys.argv) == 3 and sys.argv[2] in GROUPS
    try:
        {'prepare': prepare, 'upload': upload, 'verify': verify}[sys.argv[1]](sys.argv[2])
    except Exception as exc:
        raise SystemExit(f'{type(exc).__name__} at {exc.__traceback__.tb_lineno}, HTTP '+
                         str(getattr(getattr(exc, "response", None), "status_code", None))) from None
