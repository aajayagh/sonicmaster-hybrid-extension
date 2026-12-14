"""Temporary, auditable READER grants for the OOF folds, registered replicates and Val."""
from .remote import check,now,OWNER,PRIMARY,FOLD_READERS,CACHE,ROOT,authenticate
import json,sys,hashlib
from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest,ApiUpdateDatasetMetadataRequest
from kagglesdk.datasets.types.dataset_types import DatasetCollaborator,DatasetSettings
from kagglesdk.users.types.users_enums import CollaboratorType

def membership(user,action,scope="crop"):
    check()
    assert OWNER==PRIMARY and user in FOLD_READERS and action in ['grant','revoke','read']
    api=authenticate(PRIMARY)
    get=ApiGetDatasetMetadataRequest()
    if scope=='crop':
        slug,identifier,suffix='sc203-v5-c3-clean-5s',14232926,user
        purpose=dict(folds=FOLD_READERS[user])
    elif scope=='seed':
        from .pool_contract import READER
        from .seed_contract import SEEDS,allow_replication
        assert user==READER
        slug,identifier,suffix='sc203-v5-c3-clean-5s',14232926,'seed-'+user
        if action=='grant':
            for seed in SEEDS:
                allow_replication(ROOT/'artifacts/10_extension/v5/post_c3b/r05',CACHE,f'sc203-v37-seed{seed}-r1')
            assert not (CACHE/('revoked-'+suffix+'.json')).exists()
        purpose=dict(scope='T6.1 fixed learned schedule',seeds=SEEDS)
    elif scope=='repval':
        from .pool_contract import READER,DATASET
        assert user==READER
        proof=json.loads((CACHE/'val560-transfer/verified.json').read_bytes())
        assert proof['private'] and proof['phase']=='verified' and proof['owner']+'/'+proof['dataset']==DATASET
        slug,identifier,suffix=proof['dataset'],proof['dataset_id'],'repval-'+user
        if action=='grant':
            assert (CACHE/('revoked-val560-'+user+'.json')).is_file() and not (CACHE/('revoked-'+suffix+'.json')).exists()
            from .seed_contract import allow_replication
            allow_replication(ROOT/'artifacts/10_extension/v5/post_c3b/r05',CACHE,'sc203-v37-seedeval11-r2')
        purpose=dict(scope='T6.1 Val scoring only',manifest_sha256=proof['manifest_sha256'])
    elif scope=='val560':
        from .pool_contract import CODEC_READER,READER,DATASET
        assert user in (READER,CODEC_READER)
        proof=json.loads((CACHE/'val560-transfer/verified.json').read_bytes())
        assert proof['private'] is True and proof['phase']=='verified'
        assert proof['owner']+'/'+proof['dataset']==DATASET
        slug,identifier,suffix=proof['dataset'],proof['dataset_id'],'val560-'+user
        purpose=dict(scope='Val 80x7 only',manifest_sha256=proof['manifest_sha256'])
    else:
        raise ValueError('Unknown grant')
    get.owner_slug,get.dataset_slug=PRIMARY,slug
    marker=CACHE/('grant-'+suffix+'.json')
    with api.build_kaggle_client() as client:
        svc=client.datasets.dataset_api_client
        def inspect():
            response=svc.get_dataset_metadata(get)
            m=response.info
            assert not response.error_message and m.is_private and m.dataset_id==identifier
            assert (m.owner_user,m.dataset_slug)==(get.owner_slug,get.dataset_slug)
            items=m.collaborators or []
            settings=DatasetSettings.from_dict(m.to_dict())
            settings.is_private=True
            snapshot=settings.to_dict()
            snapshot.pop('collaborators',None)
            return settings,items,{c.username:str(c.role) for c in items},hashlib.sha256(json.dumps(snapshot,sort_keys=True).encode()).hexdigest()
        config,readers,before,h=inspect()
        if action=='read':
            print('private',user,before.get(user,'none'))
            return
        if action=='grant':
            assert user not in before and not marker.exists()
            item=DatasetCollaborator()
            item.username=user
            item.role=CollaboratorType.READER
            config.collaborators=[*readers,item]
            expected={**before,user:str(item.role)}
        else:
            assert marker.is_file() and json.loads(marker.read_text())['action']=='grant'
            assert before.get(user)==str(CollaboratorType.READER)
            config.collaborators=[c for c in readers if c.username!=user]
            expected={k:v for k,v in before.items() if k!=user}
        update=ApiUpdateDatasetMetadataRequest()
        update.owner_slug,update.dataset_slug,update.settings=PRIMARY,get.dataset_slug,config
        assert config.is_private
        check()
        journal=ROOT/'docs/v37/ACCESS.jsonl'
        def record(phase):
            obj=dict(action=action,phase=phase,time=now(),reader=user,owner=PRIMARY,dataset=get.dataset_slug,
              role='READER',private=True,metadata_sha256=h,**purpose,
              preexisting=user in before,expected_access=user in expected)
            with journal.open('a') as f:print(json.dumps(obj),file=f)
            return obj
        record('intent')
        reply=svc.update_dataset_metadata(update)
        if reply.errors:raise RuntimeError('Reader change rejected')
        _,_,after,h2=inspect()
        assert after==expected and h==h2
        obj=record('verified')
        if action=='grant':marker.write_text(json.dumps(obj))
        else:marker.rename(CACHE/('revoked-'+suffix+'.json'))
        print('VERIFIED',action,user,'private, unchanged settings')

if __name__=='__main__':membership(*sys.argv[1:])
