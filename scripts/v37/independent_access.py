"""Lease read-only inputs for the frozen external study and the separate Medley sample."""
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
MEDLEY_LEASE=CACHE/'medley-access'
MEDLEY_JOB='sc203-v37-medley-r1'
MEDLEY_SOURCES={
    'sc203-v36-medley-stage-r1':(150192724,'450f00f7b14f2df50b0d31019eb043b96a5bf99d572a913cd64299b0c2ab338e'),
    'sc203-v36-medley-cpu-s0-r1':(150288283,'abd8438d954dafc618e768b10cb8d39bf9c666d16587a2bd7206f4ebe91d3cad'),
    'sc203-v36-medley-cpu-s1-r1':(150288745,'6601bc83bc4ff49a21877ab86d86471f0a2957f7ebb8984f848661f14ca66060'),
}
COMMON=('sc203-v37-assets-r1','sc203-v5-c3d-public-wheels-v1')
MEDLEY_REFS=[PRIMARY+'/'+s for s in (*MEDLEY_SOURCES,*COMMON)]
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
    if slug in MEDLEY_SOURCES:
        identifier,expected=MEDLEY_SOURCES[slug]
        return dict(ref=PRIMARY+'/'+slug,private=True,id=identifier,version=1,source_sha256=expected)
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
               kernel=slug,role='VIEWER',scope='T6.3 Medley only' if slug in MEDLEY_SOURCES else 'T6.2 independent only',private=True,**extra)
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
    lease=MEDLEY_LEASE if slug in MEDLEY_SOURCES else LEASE
    marker=lease/(op+'-'+slug+'.json')
    intent=lease/(op+'-intent-'+slug+'.json')
    if not grant:
        require((lease/('grant-'+slug+'.json')).is_file(),'No verified temporary grant')
    else:
        require(not (lease/('revoke-intent-'+slug+'.json')).exists(),'This grant was retired')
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


def readback(api,allowed,lease,sources,partial):
    from account_pool import metadata
    for slug in sources:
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
    marker=lease/('audio-closed.json' if partial else ('reader.json' if allowed else 'closed.json'))
    if not marker.exists():
        write_once(marker,dict(time=now(),reader=CONFIRM_READER,can_read=allowed,inputs=[pin(s) for s in sources]))


def main(op,scope='independent'):
    check()
    require(scope in ('independent','medley','audio'),'Unknown lease scope')
    partial=scope=='audio'
    require(not partial or op in ('revoke','closed'),'Partial lease is for clean-up only')
    lease=MEDLEY_LEASE if scope=='medley' else LEASE
    sources=list(MEDLEY_SOURCES if scope=='medley' else SOURCES)
    if partial:
        sources=[s for s in sources if s not in COMMON]
    if scope=='independent' and op=='revoke':
        require(not (MEDLEY_LEASE/'reader.json').exists() or (MEDLEY_LEASE/'closed.json').exists(),
                'Release independent audio first while the Medley job needs shared model files')
    require(op in ('grant','verify','revoke','closed'),'Bad operation')
    require(OWNER==(PRIMARY if op in ('grant','revoke') else CONFIRM_READER),'Wrong account')
    if op in ('grant','verify'):
        verify_pool()
    else:
        sys.path.insert(0,str(BASE.parent/'sc203/.worktrees/research-v5-panel/scripts/v25'))
    lease.mkdir(exist_ok=True,mode=0o700)
    api=authenticate(OWNER)
    with (CACHE/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if op=='grant':
            if scope=='medley':
                require(not list((CACHE/'receipts').glob('sc203-v37-medley-*')),'Medley already attempted')
                require((LEASE/'reader.json').exists() and not (LEASE/'closed.json').exists(),'Shared assets unavailable')
                manifest=read(ROOT_DATA/'medley_route.json')
                require(manifest['inputs']==MEDLEY_REFS and manifest['candidate']==digest(ROOT_DATA/'candidate.json'),
                        'Unexpected Medley scope')
            else:
                require(not list((CACHE/'receipts').glob('sc203-v37-independent-*')),'Already attempted')
            require(not (lease/'closed.json').exists(),'Lease already closed')
        if op in ('grant','revoke'):
            for slug in sources:
                if op=='revoke' and not (lease/('grant-'+slug+'.json')).exists():
                    continue
                access(api,slug,op=='grant')
        else:
            readback(api,op=='verify',lease,sources,partial)


if __name__=='__main__':
    try:
        main(*sys.argv[1:])
    except Exception as exc:
        print('Lease stopped',type(exc).__name__,getattr(getattr(exc,'response',None),'status_code',None))
        if isinstance(exc,(RuntimeError,ValueError)):
            print(str(exc)[:130] if 'http' not in str(exc).lower() else 'Readback required')
        raise SystemExit(1) from None
