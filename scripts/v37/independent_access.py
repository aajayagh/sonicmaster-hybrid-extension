"""Lease read-only access to the five existing private inputs of the frozen external study."""
from hashlib import sha256
import fcntl
import json
import sys

from .remote import BASE, CACHE, OWNER, PRIMARY, CONFIRM_READER, ROOT, authenticate, check, now
from .confirm_contract import digest, read, validate_lock
from .roster import require

ROOT_DATA=ROOT/'artifacts/10_extension/v5/post_c3b/r05'
JOURNAL=ROOT/'docs/v37/ACCESS.jsonl'
LEASE=CACHE/'external-access'
ROLE='CANONICAL_ROLE_VIEWER'
SOURCES={
    'sc203-v37-degrade-r2':151979620,
    'sc203-v37-teacher-r1':152003362,
    'sc203-v37-maestro-r1':151977502,
    'sc203-v37-assets-r1':151974920,
    'sc203-v5-c3d-public-wheels-v1':151701549,
}
REFS=[PRIMARY+'/'+s for s in SOURCES]
WHEELS='8b7c2515e218a3fc6462cb30b1f9d1717ca00c33692c3af154dc2e0d935bdf0a'


def verify_pool():
    check()
    sys.path.insert(0,str(BASE.parent/'sc203/.worktrees/research-v5-panel/scripts/v25'))
    from account_pool import ready_accounts
    require(CONFIRM_READER in ready_accounts(),'No SC203 capacity assigned to this account')
    cfg=read(ROOT_DATA/'independent_render_package.json')
    require(REFS==cfg['inputs'] and cfg['candidate']==digest(ROOT_DATA/'candidate.json'),'Cohort or inputs changed')
    validate_lock(ROOT_DATA)


def pin(slug):
    require(slug in SOURCES,'Unexpected input')
    expected=read(CACHE/'receipts'/slug)['job_sha'] if slug.startswith('sc203-v37-') else WHEELS
    return dict(ref=PRIMARY+'/'+slug,private=True,id=SOURCES[slug],version=1,source_sha256=expected)


def identify(entry):
    user=entry.get('user',{})
    return user.get('userName') or user.get('avatar',{}).get('userName')


def read_binding(policy):
    entries=policy.to_dict().get('bindings',[])
    viewers=[b.get('members',[]) for b in entries if b['role']==ROLE]
    require(len(viewers)<=1,'Unexpected role layout')
    nonview=[b for b in entries if b['role']!=ROLE]
    return viewers[0] if viewers else [],sha256(json.dumps(nonview,sort_keys=True).encode()).hexdigest()


def log(op,phase,slug,**extra):
    check()
    value=dict(action=op,phase=phase,time=now(),owner=PRIMARY,reader=CONFIRM_READER,
               kernel=slug,role='VIEWER',scope='T6.2 independent only',private=True,**extra)
    with JOURNAL.open('a') as stream:
        print(json.dumps(value),file=stream)
    return value


def write_once(path,obj):
    check()
    with path.open('x') as stream:
        json.dump(obj,stream)


def access(api,slug,grant):
    from account_pool import metadata
    from kagglesdk.security.types.iam_service import GetIamPolicyRequest,SetIamPolicyRequest,IamPolicy
    from kagglesdk.security.types.security_types import KaggleResourceId,KaggleResourceType
    expected=pin(slug)
    op='grant' if grant else 'revoke'
    require(metadata(api,'kernel',expected['ref'])==expected,'Unexpected primary kernel metadata')
    marker=LEASE/(op+'-'+slug+'.json')
    intent=LEASE/(op+'-intent-'+slug+'.json')
    if not grant:
        require((LEASE/('grant-'+slug+'.json')).is_file(),'No verified temporary grant')
    else:
        require(not (LEASE/('revoke-intent-'+slug+'.json')).exists(),'This grant was retired')
    rid=KaggleResourceId()
    rid.id=expected['id']
    rid.type=KaggleResourceType.KAGGLE_RESOURCE_TYPE_KERNELS
    get=GetIamPolicyRequest()
    get.resource_id=rid
    with api.build_kaggle_client() as client:
        service=client.security.iam_client
        before=service.get_iam_policy(get)
        require(before.owner.user.avatar.user_name==PRIMARY,'Wrong kernel owner')
        viewers,other_hash=read_binding(before)
        names=[identify(x) for x in viewers]
        already=(CONFIRM_READER in names)==grant
        if already:
            require(intent.exists(),'No local intent for this access state')
        elif intent.exists():
            raise RuntimeError('Unexpected access after prior intent, do not repeat the write')
        else:
            require(not marker.exists(),'Access changed after verification')
            if grant:
                require(not viewers,'Unexpected existing viewers')
                desired=[dict(user=dict(userName=CONFIRM_READER))]
            else:
                require(names.count(CONFIRM_READER)==1,'Missing temporary viewer')
                desired=[item for item in viewers if identify(item)!=CONFIRM_READER]
            write_once(intent,log(op,'intent',slug,resource=expected['id'],version=1,source_sha256=expected['source_sha256'],
                                   other_bindings=other_hash,expected_access=grant))
            change=SetIamPolicyRequest()
            change.resource_id=rid
            change.policy=IamPolicy.from_dict(dict(bindings=[dict(role=ROLE,members=desired)]))
            check()
            service.set_iam_policy(change)
        after=service.get_iam_policy(get)
        updated,other_after=read_binding(after)
        require(after.owner.user.id==before.owner.user.id and other_after==other_hash,'Other grants changed')
        require(sum(identify(v)==CONFIRM_READER for v in updated)==int(grant),'Viewer readback mismatch')
        require([v for v in updated if identify(v)!=CONFIRM_READER]==[v for v in viewers if identify(v)!=CONFIRM_READER],
                'Other viewers changed')
    require(metadata(api,'kernel',expected['ref'])==expected,'Version changed after viewer update')
    if not marker.exists():
        write_once(marker,log(op,'verified',slug,resource=expected['id'],version=1,source_sha256=expected['source_sha256'],
                              other_bindings=other_hash,expected_access=grant))
    print('Verified',op,slug,flush=True)


def readback(api,allowed):
    from account_pool import metadata
    for slug in SOURCES:
        expected=pin(slug)
        try:
            observed=metadata(api,'kernel',expected['ref'])
        except Exception as e:
            status=getattr(getattr(e,'response',None),'status_code',None)
            if allowed or status not in (403,404):
                raise RuntimeError('Unexpected reader response '+str(status)) from None
        else:
            require(allowed and observed==expected,'Unexpected access or changed source')
            status=200
        log('reader_check','verified',slug,can_read=allowed,http=status)
        print(slug,'reader HTTP',status,flush=True)
    marker=LEASE/('reader.json' if allowed else 'closed.json')
    if not marker.exists():
        write_once(marker,dict(time=now(),reader=CONFIRM_READER,can_read=allowed,inputs=[pin(s) for s in SOURCES]))


def main(op):
    check()
    require(op in ('grant','verify','revoke','closed'),'Bad operation')
    require(OWNER==(PRIMARY if op in ('grant','revoke') else CONFIRM_READER),'Wrong account')
    if op in ('grant','verify'):
        verify_pool()
    else:
        sys.path.insert(0,str(BASE.parent/'sc203/.worktrees/research-v5-panel/scripts/v25'))
    LEASE.mkdir(exist_ok=True,mode=0o700)
    api=authenticate(OWNER)
    with (CACHE/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if op=='grant':
            require(not list((CACHE/'receipts').glob('sc203-v37-independent-*')),'Already attempted')
            require(not (LEASE/'closed.json').exists(),'Lease already closed')
        if op in ('grant','revoke'):
            for slug in SOURCES:
                if op=='revoke' and not (LEASE/('grant-'+slug+'.json')).exists():
                    continue
                access(api,slug,op=='grant')
        else:
            readback(api,op=='verify')


if __name__=='__main__':
    try:
        main(sys.argv[1])
    except Exception as exc:
        print('Lease stopped',type(exc).__name__,getattr(getattr(exc,'response',None),'status_code',None))
        if isinstance(exc,(RuntimeError,ValueError)):
            print(str(exc)[:130] if 'http' not in str(exc).lower() else 'Readback required')
        raise SystemExit(1) from None
