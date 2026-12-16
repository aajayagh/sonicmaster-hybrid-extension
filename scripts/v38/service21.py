"""Verify a later, admitted private CPU render with the same owner and input bindings as R21."""
import os
import sys

from . import round21 as p,round26 as wave
from .common import D,ROOT,check,read,digest,save,git
from scripts.v37.remote import authenticate,now,state
from .dispatch import sha

HOLD='c30e86f0338b6876b316e86a4591477afead60a479c8e83510b03aa0ac7a0e4d'
RECORD=p.RUN/'service_evidence.json'
ORDER=('mean21','inverse21')
LABEL=' · sau kiểm nguồn Val cùng chủ · CPU'


def scope(meta,ref,code,expected):
    if (meta.ref!=ref or not meta.is_private or meta.current_version_number!=1 or
            meta.enable_gpu or meta.enable_tpu or meta.enable_internet or
            meta.model_data_sources or meta.competition_data_sources or sha(code)!=expected):
        raise ValueError('wrong owner, version, job, visibility, accelerator or extra source')
    return dict(datasets=sorted(meta.dataset_data_sources),kernels=sorted(meta.kernel_data_sources))


def registered(job):
    assert job['owner']==p.PRIMARY and not job['gpu']
    return dict(datasets=sorted(job['datasets']),kernels=sorted(job['kernels']))


def remote(api,job,h):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    request=ApiGetKernelRequest()
    request.user_name,request.kernel_slug=job['owner'],job['slug']
    with api.build_kaggle_client() as client:
        answer=client.kernels.kernels_api_client.get_kernel(request)
        actual=scope(answer.metadata,job['ref'],answer.blob.source.encode(),h)
    assert actual==registered(job)
    return actual


def receipt():
    job=wave.assignment('render')
    folder,pin_path,ticket_path,ack_path,_=wave.paths('render')
    pin=wave.audit('render')
    ticket,ack=read(ticket_path),read(ack_path)
    assert all(ack[k]==v for k,v in ticket.items())
    assert ack['ref']==job['ref'] and ack['owner']==p.PRIMARY and not ack['gpu']
    assert ack['job_sha']==pin['sha']==digest(folder/'kernel.py')
    assert sum(job['ref']+' · CPU' in l and ack['time'] in l and pin['sha'] in l
               for l in (D/'LEASE.md').read_text().splitlines())==1
    return dict(ref=job['ref'],sha256=pin['sha'],version=1,private=True,gpu=False,internet=False,
                time=ack['time'],acknowledged=ack['acknowledged'],bytes=(folder/'kernel.py').stat().st_size)


def historical(key):
    path=p.RUN/'dispatch_hold.json'
    assert key in ORDER and digest(path)==HOLD
    stored=read(path)
    assert stored['parent']==p.PROOF and stored['amendment']==p.RECOVERY_HASH
    job=p.job(key)
    pin=p.audit(key)
    prior=stored[key]
    assert prior['remote']==dict(ref=job['ref'],sha256=pin['sha']) and prior['ack'] is None
    keys=['rejected','rejected_again','rejected_third']
    folders=['rate-limited','rate-limited-again','renewal-denied']
    dates=list(prior['prior_leases'])
    if key=='mean21':
        keys.append('rejected_fourth')
        folders.append('capacity-denied')
        dates.append(prior['time'])
    assert len(dates)==len(keys)
    end=dates[1:]+[stored['checked']]
    lease=(D/'LEASE.md').read_text().splitlines()
    for i,(field,folder,start,stop) in enumerate(zip(keys,folders,dates,end,strict=True)):
        event=read(p.LOCAL/folder/job['slug'])
        assert event==prior[field] and event['attempt']==i+1 and event['http']==429
        assert event['ref']==job['ref'] and event['job_sha']==pin['sha']
        assert event['retry_after'] is None and start<=event['time']<=stop
        assert sum(job['ref']+' · ' in line and start in line and pin['sha'] in line for line in lease)==1
    return dict(ref=job['ref'],sha256=pin['sha'],denials=len(keys),
                bytes=(p.LOCAL/'packages'/job['slug']/'kernel.py').stat().st_size)


def evidence(api):
    check()
    accepted=receipt()
    hold=read(p.RUN/'dispatch_hold.json')
    assert hold['checked']<accepted['time']<=accepted['acknowledged']
    original=p.job('band21')
    band_hash=p.audit('band21')['sha']
    base=remote(api,original,band_hash)
    later=remote(api,wave.assignment('render'),accepted['sha256'])
    assert base==later and len(base['datasets'])==1 and len(base['kernels'])==6
    assert state(api,original['ref'])=='COMPLETE'
    assert state(api,accepted['ref']) in ('RUNNING','COMPLETE')
    pending={key:historical(key) for key in ORDER}
    for key in ORDER:
        assert registered(p.job(key))==later and pending[key]['bytes']<accepted['bytes']
    return dict(hold=HOLD,owner=p.PRIMARY,scope=base,previous=dict(ref=original['ref'],sha256=band_hash),
                later=accepted,unchanged=pending,registration=wave.PROOF)


def verify(key):
    check()
    rel=str(RECORD.relative_to(ROOT))
    assert git('rev-parse','HEAD:'+rel)==git('hash-object',str(RECORD))
    data=read(RECORD)
    assert data['hold']==HOLD and data['owner']==p.PRIMARY and data['registration']==wave.PROOF
    assert data['later']==receipt() and data['unchanged'][key]==historical(key)
    assert data['scope']==registered(p.job(key))==registered(wave.assignment('render'))
    assert data['later']['acknowledged']<=data['observed']
    return dict(service_evidence=digest(RECORD),denial_history=HOLD,
                previous_requests=data['unchanged'][key]['denials'],same_inputs=data['later'])


def next_lease(api,key,current):
    """One new allocation per still-empty name. Stop the entire batch on a new denial."""
    check()
    assert key in ORDER
    binding=verify(key)
    rev=git('log','-1','--format=%H','--',str(RECORD.relative_to(ROOT)))
    tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
    assert git('merge-base',rev,tip)==rev
    assert not list((p.LOCAL/'service-denied').glob('*'))
    job=p.job(key)
    assert not p.restored(key).exists() and not p.collected(key).exists()
    assert job['ref'] not in current and not (p.LOCAL/'submitted'/job['slug']).exists()
    assert job['ref']+LABEL not in (D/'LEASE.md').read_text()
    accepted=binding['same_inputs']
    assert current[accepted['ref']][1] in ('RUNNING','COMPLETE')
    assert remote(api,wave.assignment('render'),accepted['sha256'])==registered(job)
    for name in p.RENDERS[:3]:
        assert current[p.job(name)['ref']][1]=='COMPLETE'
        p.check_wave(name)
    if key=='mean21':
        assert not p.restored('inverse21').exists()
    else:
        first=p.job('mean21')
        ticket=read(p.restored('mean21'))
        ack=read(p.LOCAL/'submitted'/first['slug'])
        assert all(ack[k]==v for k,v in ticket.items())
        assert ticket['ref']==first['ref'] and ticket['job_sha']==p.audit('mean21')['sha']
        assert current[first['ref']][1] in ('RUNNING','COMPLETE')
        assert remote(api,first,ticket['job_sha'])==registered(job)
    p.verify_unassigned(api,job)
    return binding


if __name__=='__main__':
    check()
    os.umask(0o077)
    if sys.argv[1:]==['record']:
        assert not RECORD.exists()
        info=evidence(authenticate(p.PRIMARY))
        save(RECORD,dict(**info,observed=now()))
        print('Verified private render, identical sources and earlier denials',digest(RECORD))
    elif sys.argv[1:]==['check']:
        print([verify(key)['previous_requests'] for key in ORDER])
    else:
        raise SystemExit('record or check')
