"""Locked account and inputs for a private offline aggregate check."""
import sys
from . import screen_offline as common,round20 as old
from .common import D,digest,read
from .dispatch import sha
from .screen10_inputs import CODE,payload as dependency_files

NAME='screen10'
OWNER='vyonle'
PROOF='9f401a77ddfd11b94fb0393aeae0a210b35d09c0544e1b4444c73b95fb552e30'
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
    from .screen10_inputs import REV,ROUNDS
    from .make_tables import git
    assert spec['report_commit']==REV and spec['panels'].keys()==ROUNDS.keys()
    for tag,panel in spec['panels'].items():
        assert panel['csv_sha256']==sha(git('show',REV+':docs/v38/paper/generated/'+tag+'_policies.csv'))


def protocol(remote=True):
    return common.protocol(sys.modules[__name__],remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__=='__main__':
    common.main(sys.modules[__name__])
