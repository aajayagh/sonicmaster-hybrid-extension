"""A technical check of R28 row assembly on artificial keys. No research inputs."""
from pathlib import Path
import sys
from scripts.v37.build_recovery import stats
from . import screen_offline as common,round26,round28
from .common import LOCAL as CACHE,R,read,digest
from .control_roster import registry
from .dispatch import encode,sha
from .panel_join import digest as panel_digest
from .switch_panel import scope

NAME='screen14'
OWNER=round26.TRAINER
PROOF='7abf5a2ef7704782353dc19e7793d7d2552061b8ffdcb251f10b5c8b6d4e6b5b'
RUN=R.parent/NAME
LOCAL=CACHE.parent/NAME
SLUG='sc203-v38-'+NAME+'-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
FAULTS=sorted(['legacy','fallback','reversed','duplicate','cue_change','cue_invalid','mask_injection',
               'decision','cross_panel','missing_error','wrong_block','reopen','row_alias','error_change'])
CODE=('scripts/v38/panel_join.py','scripts/v38/attribute_panel.py','scripts/v38/switch_panel.py',
      'scripts/v38/method28.py','scripts/v38/screen14_worker.py','scripts/v36/summarize_scores.py',
      'scripts/v37/paired.py')


def plan():
    # R28 and this synthetic gate can be registered together. No outcomes or masks are read.
    direct,routes,previous=registry('r20')
    p=round28.RUN/'protocol.json'
    spec=read(p)
    assert spec['control_names']==previous['control_names']+previous['alternatives']+['X','reverse28']
    assert spec['alternatives']==['rise28'] and digest(p)==round28.PROOF
    assert spec['payload']['scripts/v38/method28.py']==digest('scripts/v38/method28.py')
    cfg=dict(run='r28',protocol=round28.PROOF,candidate='rise28',arms=spec['control_names']+spec['alternatives'],
             direct=sorted(direct|{'X'}),routes={k:v[1] for k,v in routes.items()},
             endpoints=spec['fixed'],switches=spec['arms'])
    scope(cfg,panel_digest(cfg))
    return cfg


def dependency_files():
    files=stats()
    files['plans.json']=encode([plan()])
    for k in CODE:
        files[k]=Path(k).read_bytes()
        compile(files[k],k,'exec')
    return files


def definition():
    cfg=plan()
    payload={k:sha(v) for k,v in dependency_files().items()}
    return dict(id=NAME,stage='two_endpoint_parity',registration=round28.PROOF,split='constructed',
        seed=42,draws=10000,sizes=[12,40,80],tolerance=1e-10,invalid_cases=FAULTS,
        panel_digests={'rise28':panel_digest(cfg)},payload=payload,clean_manifest=payload['plans.json'],
        purpose='Before any use on an independent cohort, test decisions between two non-teacher endpoints. Historical rules still use A0 as fallback. No model evaluation, real clip identifiers, audio, scores, selection or confirmation.',
        checks='Use seven artificial versions per source. Permute matrix rows by arm. Compare all 182 systems to a key lookup and compare sparse errors on 15 attributes. For each of the two new policies compare guard bootstrap results with grouping by recording first. Exercise sizes 0, 9, 10, 14, exact 0.05 and undefined omissions. No changes to R28.',
        pass_rule='All assignments and invalid-case rejections exact. Maximum absolute difference for ratios, valid omissions and available confidence endpoints <=1e-10 in each case. Fail closed on any other discrepancy.',
        compute=dict(owners=[OWNER],ref=REF,private=True,internet=False,jobs=1,gpu_hours_max=0,
                     cpu_hours_max=1,dataset_sources=[],kernel_sources=[]))


def verify_sources(spec):
    assert spec==dict(**definition(),registered_vn=spec['registered_vn'])
    round26.closed()


def protocol(remote=True):
    return common.protocol(sys.modules[__name__],remote)


def audit():
    return common.audit(sys.modules[__name__])


if __name__=='__main__':
    common.main(sys.modules[__name__])
