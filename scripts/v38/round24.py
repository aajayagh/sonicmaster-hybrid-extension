"""Register a single unscored diagnostic on previously measured, anonymous R17 records."""
import sys
from . import screen_offline as common, round20 as old
from .r24_inputs import CODE, PAIR, inputs, payload as dependency_files

NAME = 'r24'
OWNER = 'gianghuongtruong'
PROOF = '7a4862e17b2672c331cefe0c757dad882e5d745b33ad754cf5786ff4ba06fba7'
RUN = old.RUN.parent / NAME
LOCAL = old.LOCAL.parent / NAME
SLUG = 'sc203-v38-r24-r1'
REF = OWNER + '/' + SLUG
PKG = LOCAL / 'packages' / SLUG
OUT = LOCAL / 'collected'
PIN = LOCAL / 'pins.json'
TICKET = LOCAL / 'intent.json'
ACK = LOCAL / 'ack.json'


def verify_sources(spec):
    cfg,parent,anchors,w = inputs()
    assert spec['parent']==parent and spec['r17']==cfg['parent_hashes']
    assert spec['pair']==PAIR and spec['margins']==[0.0,1e-5]
    assert spec['weights']==w and spec['anchors']==anchors
    assert spec['metrics']==cfg['metrics'] and spec['control_names']==cfg['control_names']
    assert spec['model']==cfg['model'] and spec['alternatives']==[]
    assert spec['data'].keys()==cfg['data'].keys()
    assert all(spec['data'][k]==v for k,v in cfg['data'].items() if k!='unit')
    assert spec['stats']['draws']==10000 and spec['stats']['seed']==42
    assert spec['stats']['unit']=='source_id' and spec['stats']['confidence']==.95
    assert spec['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
    assert spec['compute']==dict(owners=[OWNER],ref=REF,gpu_hours_max=0,cpu_hours_max=1,
                                  dataset_sources=[],kernel_sources=[],private=True,internet=False,jobs=1)


def protocol(remote=True):
    return common.protocol(sys.modules[__name__],remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__=='__main__':
    common.main(sys.modules[__name__])
