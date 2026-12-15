"""One anonymous table, no network or audio in the private BCa rank check."""
import sys
from . import screen_offline as common, round20 as old
from .make_tables import committed, SOURCES
from .screen11_inputs import CODE, payload as dependency_files

NAME = 'screen11'
OWNER = 'vyonle'
PROOF = '223d4e81eb7605c0a5f79d48ed01dcf42e588c64f4e516c7b279aa881525da1e'
RUN = old.RUN.parent / NAME
LOCAL = old.LOCAL.parent / NAME
SLUG = 'sc203-v38-screen11-r1'
REF = OWNER + '/' + SLUG
PKG = LOCAL / 'packages' / SLUG
OUT = LOCAL / 'collected'
PIN = LOCAL / 'pins.json'
TICKET = LOCAL / 'intent.json'
ACK = LOCAL / 'ack.json'


def verify_sources(spec):
    for key in ('protocol', 'receipt', 'result'):
        committed('r22', key)
        assert SOURCES['r22', key][2] == spec['parent'][key]
    assert spec['seed'] == 42 and spec['draws'] == 10000 and spec['tolerance'] == 1e-12
    assert spec['compute']['jobs'] == 1 and spec['compute']['gpu_hours_max'] == 0
    assert spec['stage'] == 'fraction_rank_audit'


def protocol(remote=True):
    return common.protocol(sys.modules[__name__], remote)


if __name__ == '__main__':
    common.main(sys.modules[__name__])
