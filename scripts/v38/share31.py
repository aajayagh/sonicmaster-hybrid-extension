"""One time-limited training reader. Verify the existing owner ACL before and after the change."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import requests
from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest,ApiUpdateDatasetMetadataRequest
from kagglesdk.datasets.types.dataset_types import DatasetCollaborator,DatasetSettings
from kagglesdk.users.types.users_enums import CollaboratorType
from scripts.v37.remote import authenticate,check,now,PRIMARY
from .common import D,log,read,save
from .round31 import CROPS,LOCAL,TRAINER,PROOF,marker,protocol,paths,assignment,audit
from .dispatch import inventory
from .round21 import verify_unassigned


def access(action):
    check()
    assert action in ('grant','readback','revoke','denied')
    # A remote Git outage may not impede revocation of a granted permission.
    cfg=protocol(True)[1] if action in ('grant','readback') else None
    from .round31 import RUN
    if cfg is None:
        cfg=read(RUN/'protocol.json')
    assert cfg['train']['dataset']==CROPS and cfg['train']['owner']==TRAINER
    who=TRAINER
    role=CollaboratorType.READER
    def record(event,**values):
        item=dict(action=event,protocol=PROOF,resource=CROPS,private=True,role='READER',run_id='r31',
                  manifest=cfg['train']['crop_manifest_sha256'],scope='crops',reader=who,time=now(),**values)
        save(marker(event),item)
        log(D/'ACCESS.jsonl',item)
    def allowed():
        try:
            files=authenticate(who).dataset_list_files(CROPS,page_size=20).files
        except requests.HTTPError as error:
            if error.response.status_code!=403:
                raise
            return False
        assert files
        return True
    if action in ('readback','denied'):
        want=action=='readback'
        assert marker('grant' if want else 'revoke').exists() and not marker(action).exists()
        assert allowed() is want
        record(action,can_read=want,**({} if want else {'http':403}))
        print(action,'verified')
        return
    grant=action=='grant'
    assert not marker(action+'-intent').exists()
    assert marker('grant').exists() is (not grant)
    if grant:
        assert not marker('revoke-intent').exists() and not marker('denied').exists()
        assert not any(v.exists() for v in paths('fit')[2:])
        prior=read(LOCAL.parent/'r26/crops'/(who+'-denied.json'))
        assert prior['http']==403 and prior['resource']==CROPS and not prior['can_read']
        audit('fit')
        a=authenticate(who)
        current,live,snap=inventory(a,who,folder=LOCAL)
        plan=assignment('fit')
        assert not live and plan['ref'] not in current and snap['quota']['available_hours']>=cfg['compute']['gpu_hours_max']
        verify_unassigned(a,plan)
        assert not allowed()
    request=ApiGetDatasetMetadataRequest()
    request.owner_slug,request.dataset_slug=CROPS.split('/')
    with authenticate(PRIMARY).build_kaggle_client() as client:
        api=client.datasets.dataset_api_client
        def current_acl():
            result=api.get_dataset_metadata(request)
            d=result.info
            assert not result.error_message and d.is_private and d.dataset_id==cfg['train']['dataset_id']==14232926
            assert d.owner_user==PRIMARY and d.dataset_slug==request.dataset_slug
            people=list(d.collaborators or [])
            acl={p.username:str(p.role) for p in people}
            assert len(acl)==len(people)
            settings=DatasetSettings.from_dict(d.to_dict())
            settings.is_private=True
            data=settings.to_dict()
            data.pop('collaborators',None)
            signature=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
            return settings,people,acl,signature
        settings,people,acl,signature=current_acl()
        expected=acl.copy()
        if grant:
            assert not acl
            person=DatasetCollaborator()
            person.username,person.role=who,role
            settings.collaborators=[person]
            expected[who]=str(role)
        else:
            assert acl.get(who)==str(role)
            settings.collaborators=[p for p in people if p.username!=who]
            del expected[who]
        command=ApiUpdateDatasetMetadataRequest()
        command.owner_slug,command.dataset_slug=PRIMARY,request.dataset_slug
        command.settings=settings
        record(action+'-intent',signature=signature,before=len(acl),after=len(expected))
        check()
        reply=api.update_dataset_metadata(command)
        assert not reply.errors
        _,_,actual,final_signature=current_acl()
        assert expected==actual and final_signature==signature
        record(action,signature=signature,verified=True,readers=len(actual))
        print(action,'verified',len(actual))


if __name__=='__main__':
    os.umask(0o077)
    check()
    try:
        with (LOCAL.parent/'control.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            access(sys.argv[1])
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno)
              for f in traceback.extract_tb(exc.__traceback__)[-6:]],
              getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)
