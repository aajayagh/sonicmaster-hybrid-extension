"""Private CPU dispatcher. The R33 two-column attachment is bound in the registration."""
import subprocess
import sys

from . import r33_lock as design, screen_offline as offline
from .common import D, git
from .dispatch import sha

NAME, OWNER, REF, SLUG = design.NAME, design.OWNER, design.REF, design.SLUG
RUN, LOCAL, CODE = design.RUN, design.LOCAL, design.CODE
PROOF = '0ff3c9f99483e1ea6e9e7a9d5975ff516957066d1f71258e219ee880d9bdc365'
PKG = LOCAL/'packages'/SLUG
OUT = LOCAL/'collected'
PIN = LOCAL/'pins.json'
TICKET = LOCAL/'intent.json'
ACK = LOCAL/'ack.json'
VERIFIED = design.base.VERIFIED
check_record = design.base.check_record
inspect_store = design.base.inspect_store
verify_sources = design.verify_sources
dependency_files = design.dependency_files


def verified_attachment(spec, remote):
    tip = git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0] if remote else 'HEAD'
    if remote:
        assert design.source.committed(RUN/'protocol.json',tip) == PROOF
        assert design.source.committed(D/'SELF_REVIEW_R33_DESIGN.md',tip)
        for tag, inputs in spec['parent'].items():
            for k, h in inputs.items():
                assert design.source.committed(RUN.parent/tag/(k+'.json'),tip) == h
            review = D/('SELF_REVIEW_'+tag.upper()+'.md')
            assert design.source.committed(review,tip) == spec['reviews'][tag]
    raw, rec, outputs, order = design.attachment(spec['parent'])
    assert order == spec['order'] and rec == spec['attachment'] and outputs == spec['extra_outputs']
    assert sha(raw) == rec['sha'] and len(raw) == rec['size']
    return raw


def protocol(remote=True):
    return offline.protocol(sys.modules[__name__],remote)


def audit():
    return offline.audit(sys.modules[__name__])


def before_lease(api, current):
    from .round21 import verify_unassigned
    assert REF not in current and not any(p.exists() for p in (TICKET,ACK,OUT))
    verify_unassigned(api, dict(ref=REF,owner=OWNER,slug=SLUG))
    check_record(inspect_store(api))
    check_priority()


def check_priority():
    from . import round29
    # Do not occupy the owner's prepared-store slot when the R29 reducer is ready.
    _, _, _, ack, collected = round29.paths('render')
    assert ack.is_file()
    if not (round29.RUN/'result.json').exists():
        assert not (collected/'proof.json').exists()
        job = round29.assignment('render')
        probe = ("from scripts.v37.remote import authenticate, check, state; import sys; "
                 "check(); assert state(authenticate(sys.argv[1]), sys.argv[2]) == 'RUNNING'")
        subprocess.run([sys.executable, '-B', '-c', probe, job['owner'], job['ref']],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=60)


if __name__ == '__main__':
    offline.main(sys.modules[__name__])
