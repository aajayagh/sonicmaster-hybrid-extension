"""Register an offline check of mixed column transport, with no recorded feature or score."""
import sys

from . import screen_offline as common, screen17_dispatch as prior
from .common import LOCAL as CACHE, ROOT, R, digest, read
from .dispatch import encode, sha
from .fresh_panel31 import from_git, check_plan, TRIAL
from .panel_join import digest as seal


NAME = 'screen19'
OWNER = 'vyonle'
PROOF = '40843c83f980d487b9706789cb8935da3e407d24a1a6fa0e0ff76e5fa66cb0cb'
RUN = R.parent/NAME
LOCAL = CACHE.parent/NAME
SLUG = 'sc203-v38-screen19-r1'
REF = OWNER+'/'+SLUG
PKG = LOCAL/'packages'/SLUG
OUT = LOCAL/'collected'
PIN = LOCAL/'pins.json'
TICKET = LOCAL/'intent.json'
ACK = LOCAL/'ack.json'
CODE = prior.CODE + tuple('scripts/v38/'+s+'.py' for s in ('fresh_panel31','sealed_outputs','screen19_worker'))
PLAN = '9291c46541b817f735c455a386e9ca1939276518d56a49cb712cb1ce03e9ac6a'
FIXTURES = [[11,2],[81,18],[19,512]]
FAULTS = sorted('old_signature old_roster reversed_fields wrong_dtype old_manifest absent_direct stale_arm same_keys_wrong_arm moved_payload duplicate_key changed_precision rehash wrong_lookup unknown modified_after_export'.split())


def dependency_files():
    plan = from_git()
    check_plan(plan, PLAN)
    files = {'plans.json':encode(plan)}
    for path in CODE:
        files[path] = (ROOT/path).read_bytes()
        compile(files[path],path,'exec')
    return files


def definition():
    parent = {k:digest(prior.RUN/(k+'.json')) for k in ('protocol','receipt','result')}
    assert parent['protocol']==prior.PROOF and read(prior.RUN/'result.json')['passed']
    assert read(prior.RUN/'receipt.json')['proof']['payload']==parent['result']
    old = read(prior.RUN/'protocol.json')['payload']
    hashes = {k:sha(v) for k,v in dependency_files().items()}
    assert all(old[k]==hashes[k] for k in prior.CODE)
    assert digest(R.parent/'r31/protocol.json')==TRIAL
    assert seal(from_git())==PLAN
    return dict(id=NAME,stage='output_binding',split='constructed',seed=42,parent=parent,
        plan=PLAN,trial=TRIAL,payload=hashes,clean_manifest=hashes['plans.json'],
        fixtures=FIXTURES,invalid_cases=FAULTS,
        purpose='Check all 202 R31 policies including nine additional direct outputs against an independently retained column receipt. Validate that changed values can be detected even if every key and the number of rows remain valid.',
        design='Seven artificial keys per source. Three odd source counts, two scalar fields, eighteen fields and 512 fields respectively. Shuffle the roster and permute each direct output independently. Encode arm, canonical index and field by unique exactly representable floats. Fixed tied R1 scores with low utilities in the final two thirds rounded up. Verify both switches including signed zeros and all legacy assignments.',
        decision='Require exact agreement for every returned field, distinct R29 and R31 signatures, rejection of all fifteen invalid actions and an unchanged lookup after transport mutation. Stop use on any discrepancy. No measurement, recording, model, selection or confirmation.',
        compute=dict(owners=[OWNER],ref=REF,jobs=1,cpu_hours_max=1,gpu_hours_max=0,
                     private=True,internet=False,kernel_sources=[],dataset_sources=[]))


def verify_sources(spec):
    assert spec==dict(**definition(),registered_vn=spec['registered_vn'])


if __name__=='__main__':
    common.main(sys.modules[__name__])
