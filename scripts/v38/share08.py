"""Scope the existing private embedding inputs to r08 and upload new draw arrays only."""
import contextlib
import io
import os
import sys
import traceback

from scripts.v37.remote import authenticate, check, now, PRIMARY
from . import access
from .common import D, PROFILES, digest, log, read, save
from .round07 import LOCAL as PREV
from .round08 import LOCAL, PROOF, TRANSFER, collected, protocol


def permission(action, user):
    protocol(True)
    assert user in PROFILES[1:]
    assert (PREV/'access'/(user+'-denied.json')).is_file()

    def marker(reader, op):
        return LOCAL/'access'/(reader+'-'+op+'.json')

    def record(reader, op, **details):
        entry=dict(action=op, reader=reader, role='READER', resource=access.target('inputs'), private=True,
                   manifest=access.checked_index('inputs'), time=now(), run_id='r08', protocol=PROOF, **details)
        save(marker(reader,op),entry)
        log(D/'ACCESS.jsonl',entry)

    # Separate markers and journal scope. The external resource, owner and single-reader checks stay fixed.
    if action in ('grant','revoke'):
        if action=='grant':
            for j in range(4):
                assert (collected(f'capture{j}')/'proof.json').is_file()
        access.change(user,action=='grant',marker=marker,record=record)
    elif action in ('readback','denied'):
        if action=='denied':
            assert marker(user,'revoke').is_file()
        access.reader(user,action=='readback',marker=marker,record=record)
    else:
        raise ValueError(action)


def transfer(action):
    protocol(True)
    folder=LOCAL/'stage'/TRANSFER.split('/')[1]
    hashes={}
    for i in range(8):
        src=collected(f'part{i}')
        d=read(src/'proof.json')
        assert d['protocol']==PROOF and d['index']==i and d['payload']==digest(src/'draws.bin')
        hashes[f'part{i}.bin']=d['payload']
    if action=='prepare':
        folder.mkdir(parents=True,exist_ok=False,mode=0o700)
        for i in range(8):
            check()
            with (folder/f'part{i}.bin').open('xb') as f:
                f.write((collected(f'part{i}')/'draws.bin').read_bytes())
        save(folder/'r08-index.json',dict(files=hashes,protocol=PROOF))
        save(folder/'dataset-metadata.json',dict(id=TRANSFER,title='SC203 V38 R08 FAD V1',
             licenses=[{'name':'other'}],description='Private paired numerical measurements only.'))
    assert read(folder/'r08-index.json')==dict(files=hashes,protocol=PROOF)
    assert read(folder/'dataset-metadata.json')['id']==TRANSFER
    assert {p.name for p in folder.iterdir()}=={*hashes,'r08-index.json','dataset-metadata.json'}
    assert all(digest(folder/k)==h and not (folder/k).is_symlink() for k,h in hashes.items())
    record=dict(target=TRANSFER,owner=PRIMARY,run_id='r08',manifest=digest(folder/'r08-index.json'),
                private=True,action='private_stage',protocol=PROOF)
    if action=='prepare':
        print('Prepared r08 paired measurements')
        return
    api=authenticate(PRIMARY)
    if action=='upload':
        assert not any(r.ref==TRANSFER for r in api.dataset_list(mine=True,search=folder.name))
        save(LOCAL/'stage-intent.json',record)
        log(D/'ACCESS.jsonl',dict(**record,time=now(),phase='intent'))
        check()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            r=api.dataset_create_new(str(folder),public=False,convert_to_csv=False,quiet=True)
        assert not getattr(r,'error','')
        print('Submitted once',TRANSFER)
        return
    assert action=='verify' and read(LOCAL/'stage-intent.json')==record
    status=str(api.dataset_status(TRANSFER)).rsplit('.',1)[-1].lower()
    if status!='ready':
        print(status)
        return
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    req=ApiGetDatasetMetadataRequest()
    req.owner_slug,req.dataset_slug=TRANSFER.split('/')
    with api.build_kaggle_client() as client:
        ans=client.datasets.dataset_api_client.get_dataset_metadata(req)
        m=ans.info
        assert not ans.error_message and m.is_private and not m.collaborators
        assert m.owner_user==PRIMARY and m.dataset_slug==folder.name
        identifier=m.dataset_id
    files=api.dataset_list_files(TRANSFER,page_size=20).files
    assert {i.name:i.total_bytes for i in files}=={p.name:p.stat().st_size for p in folder.iterdir()
                                                  if p.name!='dataset-metadata.json'}
    verified=dict(**record,phase='verified',dataset_id=identifier,time=now())
    save(LOCAL/'stage-verified.json',verified)
    log(D/'ACCESS.jsonl',verified)
    print('Verified r08 private stage',identifier)


if __name__=='__main__':
    os.umask(0o077)
    check()
    try:
        if len(sys.argv)==3:
            permission(*sys.argv[1:])
        else:
            transfer(sys.argv[1])
    except Exception as e:
        print(type(e).__name__,[(os.path.basename(f.filename),f.lineno) for f in traceback.extract_tb(e.__traceback__)][-6:],
              getattr(getattr(e,'response',None),'status_code',None))
        sys.exit(1)
