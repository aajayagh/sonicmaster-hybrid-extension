"""Prepare a private numerical test using constructed spectra only."""
import sys
from . import screen_offline as common, round20 as old
from .screen12_inputs import CODE, PLANS, payload as dependency_files

NAME = 'screen12'
OWNER = 'gianghuongtruong'
PROOF = 'd571d953f35f4014eadde8312fce4f74ad63d49b4ea4fbdaa3a97d08c57788f4'
RUN = old.RUN.parent / NAME
LOCAL = old.LOCAL.parent / NAME
SLUG = 'sc203-v38-screen12-r1'
REF = OWNER + '/' + SLUG
PKG = LOCAL / 'packages' / SLUG
OUT = LOCAL / 'collected'
PIN = LOCAL / 'pins.json'
TICKET = LOCAL / 'intent.json'
ACK = LOCAL / 'ack.json'


def verify_sources(spec):
    assert spec['plans'] == PLANS and spec['split'] == 'constructed'
    assert spec['stage'] == 'flatness_parity' and spec['seed'] == 42
    assert spec['tolerance'] == 1e-8 and spec['cast_tolerance'] == 1e-6
    assert spec['compute']['jobs'] == 1 and spec['compute']['gpu_hours_max'] == 0


def protocol(remote=True):
    return common.protocol(sys.modules[__name__], remote)


if __name__ == '__main__':
    common.main(sys.modules[__name__])
