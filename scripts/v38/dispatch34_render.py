"""Mac render dispatch only. No changes to the four registered programs or the scientific protocol."""
import contextlib
import fcntl
import inspect
import io
import os
from pathlib import Path
import sys
import traceback
import requests

from . import round34
from .round34 import (D, LOCAL, PRIMARY, GROUPS, assignment, audit, authenticate, check, digest, inventory,
                      now, paths, primary_summary, protocol, read, round32, save, service21, store,
                      validate, verify_unassigned)

ORIGINAL='168d65d602d1509ab804b8e528770bbe563e852b7e39075c17253ce7c347b1cf'
RECORD=round34.RUN/'render_preflight.json'


def verified(role):
    check()
    assert __debug__ and role in GROUPS and digest(round34.__file__)==ORIGINAL
    published=inspect.getsource(round34.submit)
    assert published.count('_,key,lease,ack,_=round32.paths(k)')==1
    assert published.count("read(lease)['job_sha']==read(ack)['job_sha']")==1
    expected=published.replace('_,key,lease,ack,_=round32.paths(k)',
                               '_,key,lease,earlier_ack,_=round32.paths(k)').replace(
        "read(lease)['job_sha']==read(ack)['job_sha']","read(lease)['job_sha']==read(earlier_ack)['job_sha']")
    assert expected==inspect.getsource(submit)
    note=read(RECORD)
    assert note['registration']==round34.PROOF and note['host_before']==ORIGINAL
    assert note['host_after']==digest(__file__) and note['push_called'] is False
    assert note['lease_written'] is False and note['status']=='preflight_stopped'
    assert note['worker_sha'][role]==digest(paths(role)[0]/'kernel.py')==read(paths(role)[1])['sha']
    assert not any(p.exists() for p in paths(role)[2:])
    assert assignment(role)['ref'] not in (D/'LEASE.md').read_text()


def submit(role):
    rev,spec=protocol(True)
    folder,pin,ticket,ack,out=paths(role)
    plan=assignment(role)
    owner=plan['owner']
    record=audit(role)
    assert owner==PRIMARY and not any(p.exists() for p in (ticket,ack,out)) and plan['ref'] not in (D/'LEASE.md').read_text()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
            (D/(name+'.md')).read_text()
        api=authenticate(owner)
        if role=='summary':
            assert sum(validate(k)['elapsed'] for k in GROUPS)<spec['compute']['cpu_hours_max']*3600
            for tag in ('r25','r32'):
                proof=store.verified(tag,api)
                assert proof['target'] in plan['datasets']
                assert proof['manifest']==(spec['inputs']['r25_manifest'] if tag=='r25' else
                                            record['source']['r32']['manifest'])
            for k in GROUPS:
                service21.remote(api,assignment(k),read(paths(k)[1])['sha'])
                assert state(api,assignment(k)['ref'])=='COMPLETE'
        current,live,snap=inventory(api,owner,folder=LOCAL)
        assert plan['ref'] not in current
        verify_unassigned(api,plan)
        if role in GROUPS:
            for k in round32.GROUPS:
                earlier=round32.assignment(k)
                _,key,lease,earlier_ack,_=round32.paths(k)
                h=read(key)['sha']
                assert h==read(lease)['job_sha']==read(earlier_ack)['job_sha']
                assert current[earlier['ref']][1] in ('RUNNING','COMPLETE')
                service21.remote(api,earlier,h)
        cpu,gpu=primary_summary.capacity(api,live,snap)
        assert (folder,pin,ticket,ack,out)==paths(role)
        assert not any(p.exists() for p in (ticket,ack,out))
        assert digest(folder/'kernel.py')==record['sha'] and plan['ref']==read(folder/'kernel-metadata.json')['id']
        assert plan['ref'] not in (D/'LEASE.md').read_text() and snap['quota']['available_hours']>=0
        data=dict(**snap,ref=plan['ref'],job_sha=record['sha'],cpu_active=cpu,gpu_active=gpu,gpu=False)
        save(ticket,data)
        check()
        with (D/'LEASE.md').open('a') as f:
            f.write(f"\n- {data['time']} {plan['ref']} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                    f"Quota API còn {data['quota']['available_hours']:.5f} giờ GPU. SHA-256 {data['job_sha']}.\n")
        check()
        try:
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                reply=api.kernels_push(str(folder))
        except requests.HTTPError as exc:
            if exc.response.status_code==429:
                save(LOCAL/'denied'/role,dict(ref=plan['ref'],http=429,time=now(),job_sha=data['job_sha'],
                                             retry_after=exc.response.headers.get('Retry-After')))
            raise
        assert not getattr(reply,'error','')
        save(ack,dict(**data,acknowledged=now()))
        print('Submitted',plan['ref'])


if __name__=='__main__':
    os.umask(0o077)
    try:
        role,=sys.argv[1:]
        verified(role)
        submit(role)
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno) for f in
              traceback.extract_tb(exc.__traceback__)[-6:]],getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)
