"""Reconcile the dedicated Val staging area, before and after its temporary lease."""
import json
import sys

from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest

from .pool_contract import CODEC_READER,READER,DATASET
from .remote import CACHE, OWNER, PRIMARY, authenticate, check, now
from .stage_val_pool import JOURNAL, NAME, STAGE, PACKAGE, digest


def verify_owner():
    check()
    assert OWNER==PRIMARY
    api=authenticate(PRIMARY)
    intent=json.loads((STAGE/'intent.json').read_bytes())
    assert intent['owner']+'/'+intent['dataset']==DATASET
    assert intent['manifest_sha256']==digest(PACKAGE/'pool_val560.json')
    if not any(d.ref==DATASET for d in api.dataset_list(mine=True,search=NAME)):
        raise SystemExit('Private dataset not yet in inventory')
    q=ApiGetDatasetMetadataRequest()
    q.owner_slug,q.dataset_slug=PRIMARY,NAME
    with api.build_kaggle_client() as client:
        reply=client.datasets.dataset_api_client.get_dataset_metadata(q)
        m=reply.info
        assert not reply.error_message and m.is_private and m.dataset_id>0
        assert (m.owner_user,m.dataset_slug)==(PRIMARY,NAME)
        assert not m.collaborators
    status=str(api.dataset_status(DATASET)).lower()
    print('Private owner readback',m.dataset_id,status,flush=True)
    if status.rsplit('.',1)[-1]!='ready':
        raise SystemExit('Not ready yet')
    listing=api.dataset_list_files(DATASET,page_size=100)
    names={x.name:x.total_bytes for x in listing.files}
    assert names.get('pool_val560.json')==(PACKAGE/'pool_val560.json').stat().st_size
    for archive in ('val560.tar','val_support.tar'):
        if archive in names:
            assert names[archive]==(PACKAGE/archive).stat().st_size
    record=dict(intent,phase='verified',dataset_id=m.dataset_id,time=now())
    out=STAGE/'verified.json'
    if out.exists():
        assert json.loads(out.read_bytes())['dataset_id']==m.dataset_id
        return
    check()
    with out.open('x') as stream:
        json.dump(record,stream)
    with JOURNAL.open('a') as stream:
        print(json.dumps(record),file=stream)


def verify_reader(scope='val560'):
    check()
    assert OWNER in (READER,CODEC_READER)
    assert scope in ('repval','val560') and (scope!='repval' or OWNER==READER)
    grant=json.loads((CACHE/('grant-'+scope+'-'+OWNER+'.json')).read_bytes())
    assert grant['expected_access'] and not grant['preexisting']
    assert grant['owner']+'/'+grant['dataset']==DATASET
    listing=authenticate(OWNER).dataset_list_files(DATASET,page_size=100)
    assert any(item.name=='pool_val560.json' and item.total_bytes==(PACKAGE/item.name).stat().st_size
               for item in listing.files)
    rec=dict(action='reader_check',time=now(),account=OWNER,ref=DATASET,can_list=True,scope=scope)
    with JOURNAL.open('a') as stream:
        print(json.dumps(rec),file=stream)
    print('Scoped reader verified')


if __name__=='__main__':
    {'owner':verify_owner,'reader':verify_reader,'repval':lambda:verify_reader('repval')}[sys.argv[1]]()
