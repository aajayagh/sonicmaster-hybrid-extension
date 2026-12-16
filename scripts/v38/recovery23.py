"""Verify a terminal pre-score error and reconcile same-owner HTTP refusals for R23."""
import subprocess
from .common import ROOT,D,check,read,digest,git
from .diagnostic23 import wrap
from .dispatch import sha
from .round07 import verify_remote
from .round21 import verify_unassigned
from .service21 import remote,registered
from scripts.v37.remote import state,output_pages

ROLE='sum23'
REFUSED='log23'
FIX='b58d19a07f895e813850e0245b52bf5b88bdcc65a2b4ba9cebb689771ed7fb57'
LOG_FIX='9863f05150f905847909e73856e0f81dece9816a59664216a2f4e38d489bb25c'
FIXES={ROLE:FIX,REFUSED:LOG_FIX}
RESERVE=3600*len(FIXES)
ORIGINAL_LOG='sc203-v38-r23-log23-r1'


def verify_fix(require_origin=False,role=ROLE):
    from . import round23 as j
    check()
    assert role in FIXES
    path=j.RUN/f'repair_{role}.json'
    failure=j.RUN/f'failure_{role}.json'
    hold=j.RUN/'dispatch_hold.json'
    diag=ROOT/'scripts/v38/diagnostic23.py'
    assert digest(path)==FIXES[role]
    plan=read(path)
    prior=read(failure)
    assert plan['parent']==prior['protocol']==j.PROOF and plan['failure']==digest(failure)
    assert plan['registration']==prior['revision'] and plan['attempt']==1
    assert plan['diagnostic']==digest(diag) and plan['reserve_seconds']==3600
    assert plan['role']==prior['role']==role and plan['hold']==digest(hold)
    assert plan['old_ref']==prior['remote']['ref']==j.PRIMARY+f'/sc203-v38-r23-{role}-r1'
    assert plan['ref']==plan['old_ref'][:-1]+'2'==j.job(role)['ref']
    assert prior['scored']==prior['output_files']==prior['first_index']==0 and prior['status']=='ERROR'
    assert prior['worker_seconds'] is None
    failed=j.LOCAL/'failed'/role
    assert read(failed/'proof.json')==prior and digest(failed/'log.json')==prior['log']
    master=j.previous.collected('paired')/'exports.json'
    assert prior['expected_manifest']==digest(master)
    assert prior['expected']==read(master)[read(j.R/'c3b/pq.json')['ids'][0]]
    precedent=read(j.prior_round.RUN/'failure_mean21.json')
    assert all(prior[k]==precedent[k] for k in ('observed','expected','first_index','expected_manifest'))
    assert prior['observed']!=prior['expected']
    pin=read(j.LOCAL/'pins'/(role+'.json'))
    assert plan['network']==prior['network']==pin['source']['network_sha']==read(j.RUN/'protocol.json')['inputs']['fitboth']
    assert pin['build']==plan['build']==prior['build']
    slug=plan['old_ref'].split('/')[1]
    directory=j.LOCAL/'packages'/slug
    assert digest(directory/'kernel-metadata.json')==prior['metadata']==pin['meta']
    old=(directory/'kernel.py').read_bytes()
    assert sha(old)==plan['old_hash']==prior['remote']['sha256']==pin['sha']
    assert sha(wrap(old.decode()).encode())==plan['new_hash']
    assert prior['remote']==dict(ref=plan['old_ref'],version=1,sha256=pin['sha'],private=True,gpu=False,internet=False)
    assert prior['owner']==j.PRIMARY and pin['source']['revision']==plan['registration']
    assert pin['source']['protocol']==j.PROOF and pin['source']['role']==role
    ack=read(j.LOCAL/'submitted'/slug)
    if role==REFUSED:
        assert plan['earlier_repair']==FIX and slug==ORIGINAL_LOG
        earlier=verify_fix(require_origin,ROLE)
        admitted=read(j.LOCAL/'submitted'/earlier['ref'].split('/')[1])
        trail=denials()
        ticket=read(pending())
        assert trail['ref']==ticket['ref'] and trail['job_sha']==ticket['job_sha']
        assert ticket['denials']==plan['hold'] and ticket['prior_requests']==len(trail['requests'])==2
        assert ticket['basis']=='admitted_identical_inputs'
        assert ticket['admission']==earlier['ref']==admitted['ref'] and admitted['job_sha']==earlier['new_hash']
        assert trail['checked']<admitted['acknowledged']==ticket['admitted_at']<=ticket['time']
        assert prior['capacity']=={k:ticket[k] for k in ('denials','basis','prior_requests','cpu_active','admission','admitted_at')}
        assert all(j.check_wave(k)['role']==k for k in j.RENDERS if k!=role)
    else:
        ticket=read(j.LOCAL/'jobs'/slug)
    assert ticket['owner']==j.PRIMARY and ticket['gpu'] is False
    assert 0<=ticket['cpu_active']==prior['cpu_active']<5 and 0<=ticket['gpu_active']==prior['gpu_active']<=2
    assert ticket['ref']==plan['old_ref'] and ticket['job_sha']==plan['old_hash']
    assert all(ack[k]==v for k,v in ticket.items())
    assert prior['lease']==ticket['time']<=ack['acknowledged']==prior['acknowledged']<=prior['checked']<=plan['registered_vn']
    assert sum(plan['old_ref'] in x and prior['lease'] in x and plan['old_hash'] in x
               for x in (D/'LEASE.md').read_text().splitlines())==1
    if require_origin:
        tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        for p in (path,failure,hold,diag,ROOT/'scripts/v38/recovery23.py',ROOT/'scripts/v38/round23.py'):
            name=str(p.relative_to(ROOT))
            assert git('rev-parse',tip+':'+name)==git('hash-object',str(p))
        subprocess.run(['git','merge-base','--is-ancestor',plan['registration'],tip],check=True)
    return plan


def old_session(api,current,role):
    from . import round23 as j
    plan=verify_fix(True,role)
    old=plan['old_ref']
    assert current[old][1]=='ERROR' and state(api,old)=='ERROR'
    assert verify_remote(api,old,plan['old_hash'],cpu=True)==read(j.RUN/f'failure_{role}.json')['remote']
    assert not any(page.files for page in output_pages(api,old))
    assert not j.collected(role).exists()
    assert j.job(role)['ref'] not in current
    verify_unassigned(api,j.job(role))


def pending():
    from . import round23 as j
    return j.LOCAL/'capacity'/ORIGINAL_LOG


def denials():
    from . import round23 as j
    plan=read(j.RUN/'repair_sum23.json')
    path=j.RUN/'dispatch_hold.json'
    assert digest(j.RUN/'repair_sum23.json')==FIX and digest(path)==plan['hold']
    event=read(path)
    spec=read(j.LOCAL/'pins/log23.json')['job']
    assert spec['slug']==ORIGINAL_LOG
    assert event['role']==REFUSED and event['ref']==spec['ref'] and event['protocol']==j.PROOF
    assert event['job_sha']==read(j.LOCAL/'pins/log23.json')['sha']
    lease=(D/'LEASE.md').read_text().splitlines()
    previous=None
    for index,kind in enumerate(('rate-limited','rate-limited-again')):
        ticket=read(j.LOCAL/('retry' if index else 'jobs')/ORIGINAL_LOG)
        refusal=read(j.LOCAL/kind/spec['slug'])
        row=event['requests'][index]
        assert ticket['ref']==event['ref']==refusal['ref'] and ticket['owner']==j.PRIMARY
        assert row==dict(lease=ticket['time'],cpu=ticket['cpu_active'],gpu=ticket['gpu_active'],refused=refusal)
        assert ticket['job_sha']==refusal['job_sha']==event['job_sha']
        assert refusal['http']==429 and refusal['attempt']==index+1 and refusal['retry_after'] is None
        assert (previous is None or previous<=ticket['time']) and ticket['time']<=refusal['time']<=event['checked']
        assert sum(event['ref'] in x and ticket['time'] in x and event['job_sha'] in x for x in lease)==1
        previous=refusal['time']
    assert len(event['requests'])==2 and event['checked']<=plan['registered_vn']
    return event


def verify_pending(api,current):
    from . import round23 as j
    detail=denials()
    spec=read(j.LOCAL/'pins/log23.json')['job']
    assert detail['ref'] not in current and not (j.LOCAL/'submitted'/spec['slug']).exists()
    assert not j.collected(REFUSED).exists() and not pending().exists()
    verify_unassigned(api,spec)
    return detail


def verify_control_refusal(api,current,role):
    """Only an explicit, fully bound refusal can release a separate control's reservation."""
    from . import round23 as j
    assert role in ('median23','plain23')
    spec=j.job(role)
    ref,slug=spec['ref'],spec['slug']
    assert spec['owner']==j.PRIMARY and not spec['gpu'] and ref not in current
    assert not (j.LOCAL/'submitted'/slug).exists() and not j.collected(role).exists()
    assert not (j.LOCAL/'capacity'/slug).exists() and not (j.LOCAL/'capacity-denied'/slug).exists()
    second=j.recovered(role)
    again=j.LOCAL/'rate-limited-again'/slug
    assert second.exists()==again.exists()
    requests=[(j.receipt(role),j.LOCAL/'rate-limited'/slug)]
    if second.exists():
        requests.append((second,again))
    expected=j.audit(role)['sha']
    lines=(D/'LEASE.md').read_text().splitlines()
    previous=None
    for attempt,(intent,denied) in enumerate(requests,1):
        ticket,reply=read(intent),read(denied)
        assert ticket['ref']==ref==reply['ref'] and ticket['job_sha']==expected==reply['job_sha']
        assert ticket['owner']==spec['owner'] and ticket['gpu'] is False and 'acknowledged' not in ticket
        assert reply['http']==429 and reply['attempt']==attempt and reply['retry_after'] is None
        assert (previous is None or previous<=ticket['time']) and ticket['time']<=reply['time']
        assert sum(ref+' · ' in l and ticket['time'] in l and expected in l for l in lines)==1
        previous=reply['time']
    verify_unassigned(api,spec)
    return len(requests)


def basis(api,current,cpu):
    from . import round23 as j
    plan=verify_fix(True)
    record=verify_pending(api,current)
    if cpu<min(row['cpu'] for row in record['requests']):
        return dict(denials=plan['hold'],basis='reduced_occupancy',prior_requests=2)
    assert cpu<5
    for role in j.RENDERS:
        ref=j.job(role)
        ack=j.LOCAL/'submitted'/ref['slug']
        if not ack.exists() or read(ack)['acknowledged']<=record['checked']:
            continue
        assert ref['ref'] in current and state(api,ref['ref']) in ('RUNNING','COMPLETE')
        assert remote(api,ref,j.audit(role)['sha'])==registered(j.job(REFUSED))
        return dict(denials=plan['hold'],basis='admitted_identical_inputs',prior_requests=2,
                    admission=ref['ref'],admitted_at=read(ack)['acknowledged'])
    raise ValueError('No new capacity evidence for log23')
