"""R13. Two separate temporary READER scopes and private numerical transfers."""
import contextlib
import hashlib
import io
import json
import os
import sys
import traceback

import requests
from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest, ApiUpdateDatasetMetadataRequest
from kagglesdk.datasets.types.dataset_types import DatasetCollaborator, DatasetSettings
from kagglesdk.users.types.users_enums import CollaboratorType

from scripts.v37.remote import authenticate, check, now, PRIMARY
from .common import D, digest, log, read, save, stage, checked_index
from .round13 import (LOCAL, PROFILES, OWNERS, PROOF, RENDERS, TRANSFER, WAVES, CROPS,
                      check_wave, collected, protocol, job, KEYS)


def permission(scope, action, user):
    assert scope in ('crops','access') and action in ('grant','readback','revoke','denied')
    _,spec=protocol(action in ('grant','readback'))
    crop=scope=='crops'
    assert user in (set(OWNERS)-{PRIMARY} if crop else PROFILES[1:])
    if crop:
        target=CROPS
        identifier=spec['train']['dataset_id']
        manifest=spec['train']['crop_manifest_sha256']
        assert target==PRIMARY+'/sc203-v5-c3-clean-5s' and identifier==14232926
    else:
        target=WAVES
        previous=read(LOCAL/'waves-verified.json')
        assert previous['private'] and previous['target']==target and previous['protocol']==PROOF
        identifier=previous['dataset_id']
        where=LOCAL/'stage'/WAVES.split('/')[1]
        manifest=digest(where/'waves13.json')
        assert manifest==previous['manifest']
    def marker(op):
        return LOCAL/scope/(user+'-'+op+'.json')
    def record(op, **kwargs):
        entry=dict(scope=scope,action=op,reader=user,role='READER',resource=target,
                   private=True,manifest=manifest,time=now(),run_id='r13',protocol=PROOF,**kwargs)
        save(marker(op),entry)
        log(D/'ACCESS.jsonl',entry)
    if action in ('denied','readback'):
        assert marker('revoke' if action=='denied' else 'grant').is_file()
        try:
            files=authenticate(user).dataset_list_files(target,page_size=20).files
        except requests.HTTPError as e:
            code=e.response.status_code
            assert action=='denied' and code in (403,404)
            record('denied',can_read=False,http=code)
            print(user,scope,'read denied',code)
            return
        assert action=='readback' and files
        if not crop:
            assert {v.name for v in files}=={'waves13.json','a0.bin'}|{v+'.bin' for v in RENDERS}
            assert all(v.total_bytes==(where/v.name).stat().st_size for v in files)
        record('readback',can_read=True)
        print(user,scope,'readback verified')
        return
    grant=action=='grant'
    assert not marker('revoke-intent').exists() and not marker(action+'-intent').exists()
    assert marker('grant').exists() is (not grant)
    if grant:
        plans=[k for k in KEYS if k.startswith('fold' if crop else 'part') and job(k)['owner']==user]
        assert plans and all(not (LOCAL/'jobs'/job(k)['slug']).exists() for k in plans)
        if crop:
            v37=[json.loads(s) for s in (D.parent/'v37/ACCESS.jsonl').read_text().splitlines()]
            assert any(e.get('account')==user and e.get('ref')==target and not e.get('can_list',True)
                       and e.get('http') in (403,404) for e in v37)
        else:
            for mode in RENDERS:
                check_wave(mode)
    req=ApiGetDatasetMetadataRequest()
    req.owner_slug,req.dataset_slug=target.split('/')
    with authenticate(PRIMARY).build_kaggle_client() as client:
        api=client.datasets.dataset_api_client
        def inspect():
            reply=api.get_dataset_metadata(req)
            m=reply.info
            assert not reply.error_message and m.is_private and m.dataset_id==identifier
            assert m.owner_user==PRIMARY and m.dataset_slug==req.dataset_slug
            people=list(m.collaborators or [])
            state={p.username:str(p.role) for p in people}
            assert len(people)==len(state)
            settings=DatasetSettings.from_dict(m.to_dict())
            settings.is_private=True
            content=settings.to_dict()
            content.pop('collaborators',None)
            fingerprint=hashlib.sha256(json.dumps(content,sort_keys=True).encode()).hexdigest()
            return people,state,settings,fingerprint
        people,before,settings,signature=inspect()
        expected=before.copy()
        role=CollaboratorType.READER
        if grant:
            assert user not in before
            collab=DatasetCollaborator()
            collab.username,collab.role=user,role
            settings.collaborators=people+[collab]
            expected[user]=str(role)
        else:
            assert read(marker('grant'))['signature']==signature and before.get(user)==str(role)
            settings.collaborators=[p for p in people if p.username!=user]
            del expected[user]
        update=ApiUpdateDatasetMetadataRequest()
        update.owner_slug,update.dataset_slug,update.settings=PRIMARY,req.dataset_slug,settings
        record(action+'-intent',signature=signature,before=len(before),after=len(expected))
        check()
        resp=api.update_dataset_metadata(update)
        assert not resp.errors
        _,after,_,fp=inspect()
        assert expected==after and signature==fp
        record(action,signature=signature,verified=True,readers=len(after))
        print(user,scope,action,'verified',len(after),flush=True)


def transfer(prefix,action):
    protocol(True)
    assert prefix in ('waves','stage') and action in ('prepare','upload','verify')
    if prefix=='waves':
        target,index,title=WAVES,'waves13.json','SC203 V38 R13 EMB V1'
        checked_index('inputs')
        src={'a0.bin':stage('inputs')/'a0.bin'}
        assert digest(src['a0.bin'])==read(stage('inputs')/'r06-index.json')['files']['a0.bin']
        for kind in RENDERS:
            check_wave(kind)
            folder=collected(kind)
            src[kind+'.bin']=folder/'embeddings.npz'
    else:
        target,index,title=TRANSFER,'r13-index.json','SC203 V38 R13 FAD V1'
        src={}
        for i in range(8):
            p=collected(f'part{i}')
            d=read(p/'proof.json')
            assert d['protocol']==PROOF and d['index']==i and d['payload']==digest(p/'draws.bin')
            src[f'part{i}.bin']=p/'draws.bin'
    folder=LOCAL/'stage'/target.split('/')[1]
    hashes={name:digest(p) for name,p in src.items()}
    if action=='prepare':
        if prefix=='waves':
            for who in set(OWNERS)-{PRIMARY}:
                assert read(LOCAL/'crops'/(who+'-denied.json'))['can_read'] is False
        else:
            for who in PROFILES[1:]:
                assert read(LOCAL/'access'/(who+'-denied.json'))['can_read'] is False
        folder.mkdir(parents=True,exist_ok=False,mode=0o700)
        for name,path in src.items():
            check()
            assert not path.is_symlink()
            with (folder/name).open('xb') as f:
                f.write(path.read_bytes())
        save(folder/index,dict(files=hashes,protocol=PROOF))
        save(folder/'dataset-metadata.json',dict(id=target,title=title,
             licenses=[{'name':'other'}],description='Private numerical measurements only.'))
    assert read(folder/index)==dict(files=hashes,protocol=PROOF)
    assert read(folder/'dataset-metadata.json')['id']==target
    assert {p.name for p in folder.iterdir()}=={*hashes,index,'dataset-metadata.json'}
    assert all(digest(folder/k)==h and not (folder/k).is_symlink() for k,h in hashes.items())
    record=dict(target=target,owner=PRIMARY,run_id='r13',manifest=digest(folder/index),
                private=True,action='private_stage',protocol=PROOF)
    if action=='prepare':
        print('Prepared',prefix)
        return
    api=authenticate(PRIMARY)
    if action=='upload':
        assert not any(r.ref==target for r in api.dataset_list(mine=True,search=folder.name))
        save(LOCAL/(prefix+'-intent.json'),record)
        log(D/'ACCESS.jsonl',dict(**record,time=now(),phase='intent'))
        check()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            r=api.dataset_create_new(str(folder),public=False,convert_to_csv=False,quiet=True)
        assert not getattr(r,'error','')
        print('Submitted once',target)
        return
    assert action=='verify' and read(LOCAL/(prefix+'-intent.json'))==record
    status=str(api.dataset_status(target)).rsplit('.',1)[-1].lower()
    if status!='ready':
        print(status)
        return
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    req=ApiGetDatasetMetadataRequest()
    req.owner_slug,req.dataset_slug=target.split('/')
    with api.build_kaggle_client() as client:
        ans=client.datasets.dataset_api_client.get_dataset_metadata(req)
        m=ans.info
        assert not ans.error_message and m.is_private and not m.collaborators
        assert m.owner_user==PRIMARY and m.dataset_slug==folder.name
        identifier=m.dataset_id
    files=api.dataset_list_files(target,page_size=20).files
    assert {i.name:i.total_bytes for i in files}=={p.name:p.stat().st_size for p in folder.iterdir()
                                                  if p.name!='dataset-metadata.json'}
    verified=dict(**record,phase='verified',dataset_id=identifier,time=now())
    save(LOCAL/(prefix+'-verified.json'),verified)
    log(D/'ACCESS.jsonl',verified)
    print('Verified r13 private stage',identifier)


if __name__=='__main__':
    os.umask(0o077)
    check()
    try:
        if sys.argv[1] in ('waves','stage'):
            transfer(*sys.argv[1:])
        else:
            permission(*sys.argv[1:])
    except Exception as e:
        print(type(e).__name__,[(os.path.basename(f.filename),f.lineno) for f in traceback.extract_tb(e.__traceback__)][-6:],
              getattr(getattr(e,'response',None),'status_code',None))
        sys.exit(1)
