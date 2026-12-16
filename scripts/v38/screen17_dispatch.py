"""Bind the unscored cross-shard check to both prospective comparison rosters."""
import sys
from . import screen_offline as common, screen16_dispatch as prior
from .common import LOCAL as CACHE, ROOT, R, digest, read
from .control_roster import registry, committed, SOURCES
from .dispatch import encode, sha
from .fresh_panel import scope
from .panel_join import digest as seal

NAME='screen17'
OWNER=prior.OWNER
PROOF='aee143c5c609ec5e34033403dea8f8796982e29dc30af9c34854978a5fff29af'
RUN=R.parent/NAME
LOCAL=CACHE.parent/NAME
SLUG='sc203-v38-screen17-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
CODE=tuple('scripts/v38/'+name+'.py' for name in
           ('method07','method10','frozen_routes','method28','panel_join','fresh_panel','screen17_worker'))
FAULTS=sorted('wrong_roster partial duplicate label boolean nonfinite moved_features mask foreign_parameters candidate foreign_binding missing_direct unknown mutation'.split())


def plans():
    settings={}
    for tag,keys in (('r07',('new_utility_threshold_percent','cutoffs_milli')),('r08',('risk_cutoffs_percent',)),
                     ('r10',('utility_cap','coverages')), *((t,('modes','cutoffs')) for t in ('r11','r13','r15'))):
        spec=committed(tag,'protocol')
        settings[tag]={k:spec[k] for k in keys}
    assert sha(encode(settings))==read(R.parent/'screen03/repair.json')['payload']['settings.json']
    result=[]
    for tag in ('r23','r29'):
        direct,routes,spec=registry(tag)
        old={k:v[1] for k,v in routes.items() if len(v)==2}
        switches=[k for k,v in routes.items() if len(v)==3]
        if switches:
            # The registry swaps endpoints. method28.choose uses the complementary mask.
            assert routes['rise28']==('modulation_rise','n100k5','h100k5')
            assert routes['reverse28']==('modulation_rise','h100k5','n100k5')
        p=dict(run=tag,protocol=SOURCES[tag,'protocol'][2],arms=spec['control_names']+spec['alternatives'],
               direct=sorted(direct),legacy=old,switches=switches,settings=settings)
        scope(p,seal(p))
        result.append(p)
    assert result[0]['legacy']==result[1]['legacy']
    return result


def dependency_files():
    files={'plans.json':encode(plans())}
    for path in CODE:
        files[path]=(ROOT/path).read_bytes()
        compile(files[path],path,'exec')
    return files


def definition():
    payload={k:sha(v) for k,v in dependency_files().items()}
    first=read(R.parent/'screen03/repair.json')
    other=read(R.parent/'screen14/protocol.json')
    assert all(first['payload'][k]==payload[k] for k in CODE[:3])
    assert all(other['payload'][k]==payload[k] for k in CODE[3:5])
    panels=plans()
    return dict(id=NAME,stage='cohort_routing',split='constructed',seed=42,sizes=[12,80,114],
        registration={p['run']:p['protocol'] for p in panels},panels={p['run']:seal(p) for p in panels},
        payload=payload,clean_manifest=payload['plans.json'],invalid_cases=FAULTS,
        purpose='Test fresh feature binding and global rank ties on the distinct R23 and R29 policy sets. No score, real model, music, input identity, previous decision or confirmation.',
        design='Seven artificial observations per source. The first half has utility at least 0.5, the other half below 0.5. Dummy R1 scores tie. Bind the complete roster before score shards. Verify the full set twice, after input and per-output permutations. Compare a deliberately incorrect per-half rank to the whole-roster calculation.',
        pass_rule='Exact keyed assignment in each cell. Only R1_matched_k0 and R1_matched_k5 must disagree in every row with the incorrect shortcut. Reject all invalid cases. Fail closed on discrepancy. This check grants no selection or permission to access a new cohort.',
        compute=dict(owners=[OWNER],ref=REF,jobs=1,cpu_hours_max=1,gpu_hours_max=0,
                     private=True,internet=False,kernel_sources=[],dataset_sources=[]))


def verify_sources(spec):
    assert spec==dict(**definition(),registered_vn=spec['registered_vn'])


if __name__=='__main__':
    common.main(sys.modules[__name__])
