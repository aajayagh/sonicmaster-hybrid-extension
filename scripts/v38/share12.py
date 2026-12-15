"""R12 private numerical transport. Recipients can read only the scoped embedding set."""
import contextlib
import io
import os
import sys
import traceback
import requests

from scripts.v37.remote import authenticate, check, now, PRIMARY
from . import access
from .r12_inputs import effective
from .common import D, digest, log, read, save, stage, checked_index
from .round12 import LOCAL, PROFILES, PREV, PROOF, RENDERS, TRANSFER, WAVES, collected, protocol


def permission(action, user):
    protocol(True)
    assert user in PROFILES[1:]
    if (PREV/'access'/(user+'-grant-intent.json')).exists():
        closed=read(PREV/'access'/(user+'-denied.json'))
        assert not closed['can_read'] and closed['http'] in (403,404)
    else:
        assert user=='hngnguynqucc'
    verified=read(LOCAL/'waves-verified.json')
    manifest=LOCAL/'stage'/WAVES.split('/')[1]/'waves12.json'
    assert verified['manifest']==digest(manifest) and verified['target']==WAVES
    def marker(reader,op):
        return LOCAL/'access'/(reader+'-'+op+'.json')
    def record(reader,op,**details):
        entry=dict(action=op,reader=reader,role='READER',resource=WAVES,private=True,
                   manifest=verified['manifest'],time=now(),run_id='r12',protocol=PROOF,**details)
        save(marker(reader,op),entry)
        log(D/'ACCESS.jsonl',entry)
    if action in ('grant','revoke'):
        if action=='grant':
            for name in RENDERS:
                effective(name)
        access.change(user,action=='grant',marker=marker,record=record,wave12=True)
        return
    assert action in ('readback','denied')
    assert marker(user,'grant' if action=='readback' else 'revoke').is_file()
    try:
        files=authenticate(user).dataset_list_files(WAVES,page_size=20).files
    except requests.HTTPError as e:
        code=e.response.status_code
        assert action=='denied' and code in (403,404)
        record(user,'denied',can_read=False,http=code)
        print(user,'reader denied',code)
        return
    assert action=='readback'
    assert {v.name for v in files}=={'waves12.json','a0.bin'}|{v+'.bin' for v in RENDERS}
    assert all(v.total_bytes==(manifest.parent/v.name).stat().st_size for v in files)
    record(user,'readback',can_read=True)
    print(user,'embedding manifest verified')


def transfer(prefix,action):
    protocol(True)
    assert prefix in ('waves','stage') and action in ('prepare','upload','verify')
    if prefix=='waves':
        target,index,title=WAVES,'waves12.json','SC203 V38 R12 EMB V1'
        checked_index('inputs')
        src={'a0.bin':stage('inputs')/'a0.bin'}
        assert digest(src['a0.bin'])==read(stage('inputs')/'r06-index.json')['files']['a0.bin']
        for kind in RENDERS:
            _,folder=effective(kind)
            src[kind+'.bin']=folder/'embeddings.npz'
    else:
        target,index,title=TRANSFER,'r12-index.json','SC203 V38 R12 FAD V1'
        src={}
        for i in range(8):
            p=collected(f'part{i}')
            d=read(p/'proof.json')
            assert d['protocol']==PROOF and d['index']==i and d['payload']==digest(p/'draws.bin')
            src[f'part{i}.bin']=p/'draws.bin'
    folder=LOCAL/'stage'/target.split('/')[1]
    hashes={name:digest(p) for name,p in src.items()}
    if action=='prepare':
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
    record=dict(target=target,owner=PRIMARY,run_id='r12',manifest=digest(folder/index),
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
    print('Verified r12 private stage',identifier)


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
