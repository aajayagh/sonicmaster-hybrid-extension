"""One private CPU job for a diagnostic on paired, previously measured R17 errors."""
import sys
from . import screen_offline as common, round20 as old
from .common import read
from .r22_inputs import CODE, PARENT, PAIRS, SOURCES, anchors, evidence, payload as dependency_files

NAME = 'r22'
OWNER = 'gianghuongtruong'
PROOF = '6f7ea75835fa6ac45dd5275d46c7c899261751fd3f23bb3b8e3ab075ddfed628'
RUN = old.RUN.parent / NAME
LOCAL = old.LOCAL.parent / NAME
SLUG = 'sc203-v38-r22-r1'
REF = OWNER + '/' + SLUG
PKG = LOCAL / 'packages' / SLUG
OUT = LOCAL / 'collected'
PIN = LOCAL / 'pins.json'
TICKET = LOCAL / 'intent.json'
ACK = LOCAL / 'ack.json'


def verify_sources(spec):
    config, result, _ = evidence()
    assert spec['parent_commit'] == PARENT
    assert spec['parent_hashes'] == {k: SOURCES['r17', k][2] for k in ('protocol', 'result', 'receipts')}
    assert spec['anchors'] == anchors(result) and spec['pairs'] == list(map(list, PAIRS))
    assert spec['metrics'] == config['metrics'] and spec['model'] == config['model']
    assert spec['control_names'] == config['control_names'] and spec['alternatives'] == []
    assert spec['stats']['draws'] == 10000 and spec['stats']['seed'] == 42
    assert spec['decision'] == dict(status='diagnostic_only', eligible=[], proposed=None)
    assert spec['data']['split_sha'] == config['data']['split_sha']
    assert spec['data']['metadata_registry'] == config['data']['metadata_registry']
    assert spec['compute']['jobs'] == 1 and spec['compute']['gpu_hours_max'] == 0


def protocol(remote=True):
    return common.protocol(sys.modules[__name__], remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__ == '__main__':
    common.main(sys.modules[__name__])
