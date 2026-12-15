"""Locked account and inputs for a private offline constructed check."""
import sys
from . import screen_offline as common,round20 as old
from .common import D,digest,read
from .dispatch import sha
from .screen08_inputs import CODE,payload as dependency_files

NAME='screen08'
OWNER='gianghuongtruong'
PROOF='80a362050b55a459bb93f5968a4a17097fd897b9c380b945d249831de6172968'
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
    assert spec['r21_protocol']==digest(RUN.parent/'r21/protocol.json')
    assert spec['prior_panel']==digest(RUN.parent/'screen07/result.json')
    assert read(RUN.parent/'r21/protocol.json')['inputs']['modules']['matrix21.py']==spec['payload']['scripts/v38/matrix21.py']


def protocol(remote=True):
    return common.protocol(sys.modules[__name__],remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__=='__main__':
    common.main(sys.modules[__name__])
