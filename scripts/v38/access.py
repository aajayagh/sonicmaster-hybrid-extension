"""Minimal, audited, temporary access. Default to the pinned embedding data. Other mounts require a validated private record."""
import hashlib
import json
import os
import sys

from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest, ApiUpdateDatasetMetadataRequest
from kagglesdk.datasets.types.dataset_types import DatasetCollaborator, DatasetSettings
from kagglesdk.users.types.users_enums import CollaboratorType

from scripts.v37.remote import PRIMARY, authenticate, check, now
from .common import D, GROUPS, LOCAL, PROFILES, checked_index, log, read, receipt, save, target, validate


def marker(user, event):
    return LOCAL/'access'/f'{user}-{event}.json'


def record(user, event, **items):
    entry = dict(action=event, reader=user, role='READER', resource=target('inputs'), private=True,
                 manifest=checked_index('inputs'), time=now(), **items)
    save(marker(user, event), entry)
    log(D/'ACCESS.jsonl', entry)


def reader(user, want, *, marker=marker, record=record):
    api = authenticate(user)
    try:
        files = api.dataset_list_files(target('inputs'), page_size=20).files
    except Exception as e:
        code = getattr(getattr(e, 'response', None), 'status_code', None)
        if want or code not in (403, 404):
            raise
        record(user, 'denied', http=code, can_read=False)
        print(user, 'read denied', code)
        return
    assert want and marker(user, 'grant').exists()
    assert {x.name for x in files} == {'r06-index.json', 'a0.bin', 'p0.bin', 'p2.bin',
                                         'm0.bin', 'm1.bin', 'm2.bin', 'm3.bin'}
    record(user, 'readback', can_read=True)
    print(user, '8 registered files visible')


def change(user, grant, *, marker=marker, record=record, validation=False, wave11=False, wave12=False):
    op = 'grant' if grant else 'revoke'
    assert not marker(user, op).exists()
    assert marker(user, 'grant').exists() is (not grant)
    assert not marker(user, 'revoke').exists()
    api = authenticate(PRIMARY)
    meta = read(receipt('inputs'))
    dataset = GROUPS['inputs']
    if wave12:
        from .round12 import LOCAL as CACHE12, PROOF as PIN12, WAVES as DATA12, PROFILES as OWNERS12
        assert not validation and not wave11 and user in OWNERS12[1:]
        meta=read(CACHE12/'waves-verified.json')
        assert meta['target']==DATA12 and DATA12==PRIMARY+'/sc203-v38-r12-emb-v1'
        assert meta['protocol']==PIN12 and meta['private'] and meta['phase']=='verified'
        dataset=DATA12.split('/')[1]
    if wave11:
        assert not validation and user in PROFILES[1:]
        from .round11 import LOCAL as WAVE_CACHE, PROOF, WAVES
        meta=read(WAVE_CACHE/'waves-verified.json')
        assert meta['target']==WAVES and WAVES==PRIMARY+'/sc203-v38-r11-emb-v1'
        assert meta['protocol']==PROOF and meta['private'] and meta['phase']=='verified'
        dataset=WAVES.split('/')[1]
    if validation:
        from scripts.v37.pool_contract import READER, DATASET
        from .common import CACHE
        assert user==READER and DATASET==PRIMARY+'/sc203-v37-val560-r1'
        meta=read(CACHE/'val560-transfer/verified.json')
        dataset=DATASET.split('/')[1]
        assert meta['owner']==PRIMARY and meta['dataset']==dataset and meta['private']
    req = ApiGetDatasetMetadataRequest()
    req.owner_slug, req.dataset_slug = PRIMARY, dataset
    with api.build_kaggle_client() as client:
        svc = client.datasets.dataset_api_client

        def inspect():
            response = svc.get_dataset_metadata(req)
            m = response.info
            assert not response.error_message and m.is_private and m.dataset_id == meta['dataset_id']
            assert (m.owner_user, m.dataset_slug) == (PRIMARY, dataset)
            people = list(m.collaborators or [])
            settings = DatasetSettings.from_dict(m.to_dict())
            settings.is_private = True
            info = settings.to_dict()
            info.pop('collaborators', None)
            h = hashlib.sha256(json.dumps(info, sort_keys=True).encode()).hexdigest()
            return settings, people, {p.username: str(p.role) for p in people}, h

        config, people, previous, signature = inspect()
        assert len(people) == len(previous)
        role = str(CollaboratorType.READER)
        expected = previous.copy()
        if grant:
            assert user not in previous
            access = DatasetCollaborator()
            access.username, access.role = user, CollaboratorType.READER
            config.collaborators = [*people, access]
            expected[user] = role
        else:
            assert previous.get(user) == role
            assert read(marker(user, 'grant'))['signature'] == signature
            config.collaborators = [p for p in people if p.username != user]
            del expected[user]
        update = ApiUpdateDatasetMetadataRequest()
        update.owner_slug, update.dataset_slug, update.settings = PRIMARY, dataset, config
        assert config.is_private
        record(user, op+'-intent', signature=signature, before=len(previous), after=len(expected))
        check()
        answer = svc.update_dataset_metadata(update)
        assert not answer.errors
        _, _, after, h = inspect()
        assert after == expected and h == signature
        record(user, op, signature=h, verified=True, readers=len(after))
        print(user, op, 'verified', len(after), flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    action, account = sys.argv[1:]
    assert account in PROFILES[1:]
    check()
    if action in ('grant', 'readback'):
        validate(remote=True)
    try:
        if action in ('grant', 'revoke'):
            change(account, action == 'grant')
        else:
            assert action in ('readback', 'denied')
            if action == 'denied':
                assert marker(account, 'revoke').exists()
            reader(account, action == 'readback')
    except Exception as e:
        import traceback
        print(type(e).__name__, 'lines', [x.lineno for x in traceback.extract_tb(e.__traceback__) if x.filename == __file__],
              'http', getattr(getattr(e, 'response', None), 'status_code', None))
        sys.exit(1)
