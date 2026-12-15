"""Locked account and inputs for a private offline constructed check."""
import sys
from . import screen_offline as common,round20 as old
from .common import D,digest,read
from .dispatch import sha
from .screen09_inputs import CODE,payload as dependency_files

NAME='screen09'
OWNER='vyonle'
PROOF='343accb5359b257d15f7ca5785954d69c88f14c52772faa032ed7b1e4ab04d6f'
RUN=old.RUN.parent/NAME
LOCAL=old.LOCAL.parent/NAME
SLUG='sc203-v38-'+NAME+'-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'


def verify_sources(spec):
    assert set(spec['registrations'])=={'r18','r20','r21'}
    assert all(digest(RUN.parent/run/'protocol.json')==value for run,value in spec['registrations'].items())


def protocol(remote=True):
    return common.protocol(sys.modules[__name__],remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__=='__main__':
    common.main(sys.modules[__name__])
