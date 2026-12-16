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
RESERVE=3600


def verify_fix(require_origin=False):
    from . import round23 as j
    check()
    path=j.RUN/'repair_sum23.json'
    failure=j.RUN/'failure_sum23.json'
    hold=j.RUN/'dispatch_hold.json'
    diag=ROOT/'scripts/v38/diagnostic23.py'
    assert digest(path)==FIX
    plan=read(path)
    prior=read(failure)
    assert plan['parent']==prior['protocol']==j.PROOF and plan['failure']==digest(failure)
    assert plan['registration']==prior['revision'] and plan['attempt']==1
    assert plan['diagnostic']==digest(diag) and plan['reserve_seconds']==RESERVE
    assert plan['role']==prior['role']==ROLE and plan['hold']==digest(hold)
    assert plan['old_ref']==prior['remote']['ref']==j.PRIMARY+'/sc203-v38-r23-sum23-r1'
    assert plan['ref']==plan['old_ref'][:-1]+'2'==j.job(ROLE)['ref']
    assert prior['scored']==prior['output_files']==prior['first_index']==0 and prior['status']=='ERROR'
    assert prior['worker_seconds'] is None
    failed=j.LOCAL/'failed'/ROLE
    assert read(failed/'proof.json')==prior and digest(failed/'log.json')==prior['log']
    master=j.previous.collected('paired')/'exports.json'
    assert prior['expected_manifest']==digest(master)
    assert prior['expected']==read(master)[read(j.R/'c3b/pq.json')['ids'][0]]
    precedent=read(j.prior_round.RUN/'failure_mean21.json')
    assert all(prior[k]==precedent[k] for k in ('observed','expected','first_index','expected_manifest'))
    assert prior['observed']!=prior['expected']
    pin=read(j.LOCAL/'pins/sum23.json')
    assert plan['network']==prior['network']==pin['source']['network_sha']==read(j.RUN/'protocol.json')['inputs']['fitboth']
    assert pin['build']==plan['build']==prior['build']
    slug=plan['old_ref'].split('/')[1]
    directory=j.LOCAL/'packages'/slug
    assert digest(directory/'kernel-metadata.json')==prior['metadata']==pin['meta']
    old=(directory/'kernel.py').read_bytes()
    assert sha(old)==plan['old_hash']==prior['remote']['sha256']==pin['sha']
    assert sha(wrap(old.decode()).encode())==plan['new_hash']
    ticket,ack=(read(j.LOCAL/k/slug) for k in ('jobs','submitted'))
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


def old_session(api,current):
    from . import round23 as j
    plan=verify_fix(True)
    old=plan['old_ref']
    assert current[old][1]=='ERROR' and state(api,old)=='ERROR'
    assert verify_remote(api,old,plan['old_hash'],cpu=True)==read(j.RUN/'failure_sum23.json')['remote']
    assert not any(page.files for page in output_pages(api,old))
    assert not j.collected(ROLE).exists()
    verify_unassigned(api,j.job(ROLE))


def pending():
    from . import round23 as j
    return j.LOCAL/'capacity'/j.job(REFUSED)['slug']


def denials():
    from . import round23 as j
    plan=read(j.RUN/'repair_sum23.json')
    path=j.RUN/'dispatch_hold.json'
    assert digest(j.RUN/'repair_sum23.json')==FIX and digest(path)==plan['hold']
    event=read(path)
    spec=j.job(REFUSED)
    assert event['role']==REFUSED and event['ref']==spec['ref'] and event['protocol']==j.PROOF
    assert event['job_sha']==j.audit(REFUSED)['sha']
    lease=(D/'LEASE.md').read_text().splitlines()
    previous=None
    for index,kind in enumerate(('rate-limited','rate-limited-again')):
        ticket=read(j.recovered(REFUSED) if index else j.receipt(REFUSED))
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
    spec=j.job(REFUSED)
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
