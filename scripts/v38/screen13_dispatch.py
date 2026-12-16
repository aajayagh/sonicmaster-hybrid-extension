"""Validate a single synthetic R26 attribute test with no data attachments."""
import sys
from . import screen_offline as common,round26 as base
from .common import LOCAL as CACHE,R,read,digest
from .screen13_inputs import CODE,payload as dependency_files,plan
from .panel_join import digest as panel_digest

NAME='screen13'
OWNER=base.TRAINER
PROOF='61254597dfc21751cc7f4f3ca780bc35a1ac66c33eccc6089767c1dd3f020102'
RUN=R.parent/NAME
LOCAL=CACHE.parent/NAME
SLUG='sc203-v38-'+NAME+'-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
FAULTS=sorted(['decision','tags','missing','nan','negative','bool','changed','inactive','zero_denominator',
               'legacy','missing_input','duplicate_input','substitute_input','input_as_candidate','input_as_recipient'])


def verify_sources(spec):
    cfg=plan()
    assert cfg['protocol']==base.PROOF==spec['registration']==digest(base.RUN/'protocol.json')
    assert spec['stage']=='input_guard_parity' and spec['split']=='constructed'
    assert spec['panel_digests']=={'blend26':panel_digest(cfg)}
    assert spec['invalid_cases']==FAULTS and spec['sizes']==[12,40,80] and spec['tolerance']==1e-10
    assert spec['paired_route']=='R1_train_k0' and spec['paired_route'] in cfg['routes']
    assert spec['seed']==42 and spec['draws']==10000
    assert spec['compute']==dict(owners=[OWNER],ref=REF,private=True,internet=False,jobs=1,
                                  gpu_hours_max=0,cpu_hours_max=1,dataset_sources=[],kernel_sources=[])
    base.closed()


def protocol(remote=True):
    return common.protocol(sys.modules[__name__],remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__=='__main__':
    common.main(sys.modules[__name__])
