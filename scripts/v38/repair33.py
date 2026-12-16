"""One R33 repair: select the PQ coordinate of the full-sample frozen mixture."""
from datetime import datetime
import json
import sys

from scripts.v37.remote import now, state
from . import round33 as original, screen_offline as offline
from .common import D, check, digest, git, read, save
from .dispatch import sha

NAME, OWNER, RUN = original.NAME, original.OWNER, original.RUN
CODE, VERIFIED = original.CODE, original.VERIFIED
SLUG = 'sc203-v38-r33-r2'
REF = OWNER+'/'+SLUG
LOCAL = original.LOCAL.parent/'r33-repair1'
PKG = LOCAL/'packages'/SLUG
OUT = LOCAL/'collected'
PIN = LOCAL/'pins.json'
TICKET = LOCAL/'intent.json'
ACK = LOCAL/'ack.json'
REGISTRATION = RUN/'repair.json'
FAILURE = RUN/'failure.json'
PROOF = '002f1f7a40adb744e603dd8ae8852ba428776d1a451765f05eca85d2c75f1e00'
WORKER = original.design.WORKER
OLD = b'abs(x[0]-anchor[0])) <= TOL'
NEW = b'abs(x[0]-anchor[0, 0])) <= TOL'
BUDGET = 3600
RESERVE = 180
check_record, inspect_store = original.check_record, original.inspect_store


def corrected(payload):
    assert payload.count(OLD) == 1 and NEW not in payload
    assert sha(payload) == read(RUN/'protocol.json')['payload'][WORKER]
    compiled = payload.replace(OLD,NEW)
    assert compiled.replace(NEW,OLD) == payload
    compile(compiled,WORKER,'exec')
    return compiled


def dependency_files():
    items = original.dependency_files()
    items[WORKER] = corrected(items[WORKER])
    return items


def failure():
    check()
    proof = read(FAILURE)
    private = original.LOCAL/'failed'
    assert proof == read(private/'proof.json') and digest(private/'log.json') == proof['log']
    lines = '\n'.join(row.get('data','') for row in read(private/'log.json'))
    assert 'r33_worker.py", line 181, in run' in lines
    assert 'ValueError: The truth value of an array with more than one element is ambiguous' in lines
    pin = read(original.PIN)
    intent, ack = read(original.TICKET), read(original.ACK)
    assert all(ack[k] == v for k,v in intent.items())
    assert proof['remote'] == dict(ref=original.REF,version=1,private=True,gpu=False,internet=False,
                                   sha256=pin['kernel'])
    assert proof['owner'] == OWNER and ack['ref'] == original.REF and ack['job_sha'] == pin['kernel']
    assert proof['metadata'] == pin['metadata'] == digest(original.PKG/'kernel-metadata.json')
    assert digest(original.PKG/'kernel.py') == pin['kernel'] and proof['build'] == pin['build']
    assert original.PROOF == proof['protocol'] == pin['binding']['protocol'] == digest(RUN/'protocol.json')
    assert proof['revision'] == pin['binding']['revision'] == original.design.source.revision(RUN/'protocol.json')
    assert proof['status'] == 'ERROR' and proof['output_files'] == 0 and proof['worker_seconds'] is None
    assert ack['time'] == proof['lease'] <= ack['acknowledged'] == proof['acknowledged'] <= proof['checked']
    elapsed = datetime.fromisoformat(proof['checked']) - datetime.fromisoformat(proof['lease'])
    assert 0 < elapsed.total_seconds() < RESERVE
    assert sum(original.REF in row and proof['lease'] in row and pin['kernel'] in row
               for row in (D/'LEASE.md').read_text().splitlines()) == 1
    return proof


def definition():
    failed = failure()
    spec = read(RUN/'protocol.json')
    original.verify_sources(spec)
    data = dependency_files()
    payload = {k:sha(v) for k,v in data.items()}
    assert set(payload) == set(spec['payload'])
    assert [k for k in data if payload[k] != spec['payload'][k]] == [WORKER]
    assert BUDGET == spec['compute']['cpu_hours_max']*3600
    repair = dict(attempt=1, original=original.PROOF, registration=failed['revision'],
                  old_ref=original.REF, old_kernel=failed['remote']['sha256'], failure=digest(FAILURE),
                  module=WORKER, original_worker=spec['payload'][WORKER],
                  original_expression=OLD.decode(), corrected_expression=NEW.decode(),
                  reserved_seconds=RESERVE, max_combined_seconds=BUDGET,
                  scope='Post-estimation scalar check only. Original execution failed before any output. One same-owner corrective execution, no second repair or additional variant.')
    compute = dict(spec['compute'], ref=REF, cpu_hours_max=(BUDGET-RESERVE)/3600)
    return dict(spec, payload=payload, compute=compute, repair=repair)


def verify_sources(spec):
    assert spec == dict(definition(),registered_vn=spec['registered_vn'])
    assert spec['registered_vn'] >= read(FAILURE)['checked']


def verified_attachment(spec, remote):
    if remote:
        tip = git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
        recorded = original.design.source.committed
        assert recorded(REGISTRATION,tip) == PROOF and recorded(FAILURE,tip) == spec['repair']['failure']
        assert recorded(D/'SELF_REVIEW_R33_REPAIR.md',tip)
    return original.verified_attachment(spec,remote)


def protocol(remote=True):
    return offline.protocol(sys.modules[__name__],remote)


def audit():
    return offline.audit(sys.modules[__name__])


def before_lease(api,current):
    from .round21 import verify_unassigned
    assert original.REF in current and current[original.REF][1] == 'ERROR'
    assert state(api,original.REF) == 'ERROR' and failure()['remote'] == offline.verify_remote(
        api,original.REF,read(original.PIN)['kernel'],cpu=True)
    assert REF not in current and not any(p.exists() for p in (TICKET,ACK,OUT))
    verify_unassigned(api,dict(ref=REF,owner=OWNER,slug=SLUG))
    check_record(inspect_store(api))
    original.check_priority()


if __name__ == '__main__':
    if sys.argv[1:] == ['register']:
        check()
        assert not REGISTRATION.exists() and not LOCAL.exists() and not (RUN/'result.json').exists()
        assert original.audit()['kernel'] == failure()['remote']['sha256']
        spec = dict(definition(), registered_vn=now())
        verify_sources(spec)
        save(REGISTRATION,spec)
        print(digest(REGISTRATION))
    else:
        offline.main(sys.modules[__name__])
