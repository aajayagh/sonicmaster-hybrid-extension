"""Private CPU comparison of blind decisions between two existing, fully evaluated processors."""
import json
import sys

from scripts.v37.build_recovery import stats
from scripts.v37.remote import check
from . import round25 as anchor, screen_offline as offline, stage28
from .common import R,ROOT,git,read,digest
from .dispatch import sha
from .stage28 import OWNER,LOCAL,FIXED

NAME='r28'
SLUG='sc203-v38-r28-r1'
REF=OWNER+'/'+SLUG
PROOF='aae98d5f4b053e7cdc72944b853808b3a9c3fad720c504846a2ac7bf5d073a20'
RUN=R.parent/NAME
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
PARENT='7051d3b44a6afa621ab396a883e75783ee3360f4'
CODE=anchor.CODE+('scripts/v38/summary26.py','scripts/v38/projection27.py',
                  'scripts/v38/method28.py','scripts/v38/r28_worker.py')
POLICIES=('rise28','reverse28')


def dependency_files():
    check()
    files=stats()
    files['plans.json']=(anchor.FOLDER/'r25-index.json').read_bytes()
    for k in CODE:
        files[k]=(ROOT/k).read_bytes()
        compile(files[k],k,'exec')
    return files


def evidence():
    parents={}
    for run in ('r08','r16','r20','r25','r27','screen06'):
        parents[run]={}
        singular=run in ('r25','r27','screen06')
        for key in ('protocol','result','receipt' if singular else 'receipts'):
            path=RUN.parent/run/(key+'.json')
            assert git('rev-parse',PARENT+':'+str(path.relative_to(ROOT)))==git('hash-object',str(path))
            parents[run][key]=digest(path)
        receipt=read(path)
        proof=(receipt if singular else receipt['jobs'][-1])['proof']
        assert proof.get('payload',proof.get('result_sha256'))==parents[run]['result']
    return parents


def requirements():
    check()
    parents=evidence()
    previous=read(RUN.parent/'r20/protocol.json')
    base=read(anchor.RUN/'protocol.json')
    old16=read(RUN.parent/'r16/protocol.json')
    assert previous['data']['split_sha']==base['data']['split_sha']==old16['data']['split_sha']
    assert previous['model']==base['model']==old16['model'] and previous['model']['export']=='PCM_24'
    result27=read(RUN.parent/'r27/result.json')
    assert result27['positive']==sorted(FIXED) and result27['decision']['proposed'] is None
    assert not read(RUN.parent/'r16/result.json')['decision']['eligible']
    assert not read(anchor.RUN/'result.json')['counterfactual_joint']
    check06=read(RUN.parent/'screen06/result.json')
    assert check06['passed'] and check06['max_abs']==[0.]*6 and not check06['mismatches']
    _,index=stage28.frozen()
    meta=json.loads(index)
    assert meta['order']==read(anchor.FOLDER/'r25-index.json')['provenance']['source_order']
    controls=previous['control_names']+previous['alternatives']+['X',POLICIES[1]]
    assert len(set(controls))==len(controls)==181 and POLICIES[0] not in controls
    assert set(controls[:-1])==set(base['direct']+base['routed'])
    assert set(FIXED)|{'A0','M0','X'}<=set(controls)
    hashes={k:sha(v) for k,v in dependency_files().items()}
    assert all(hashes[k]==v for k,v in base['payload'].items())
    assert hashes['scripts/v38/projection27.py']==read(RUN.parent/'r27/protocol.json')['payload']['scripts/v38/projection27.py']
    reference=read(RUN.parent/'r26/protocol.json')
    assert hashes['scripts/v38/summary26.py']==reference['inputs']['files']['scripts/v38/summary26.py']
    assert reference['counting']['total_registered_including_conditional']==202
    return dict(id=NAME,run_id=NAME,stage='modulation_switch',parent=parents,parent_commit=PARENT,
        data=previous['data'],model=previous['model'],software=previous['software'],guard_order=base['guard_order'],
        guard_support=base['guard_support'],direct=base['direct'],routed=base['routed'],weights=base['weights'],
        control_names=controls,alternatives=[POLICIES[0]],arms=list(POLICIES),fixed=list(FIXED),
        feature=read(RUN.parent/'r08/protocol.json')['feature'],feature_used='q only. No z, r or utility input.',
        exports=meta['parents'],
        payload=hashes,clean_manifest=base['clean_manifest'],extra_manifest=sha(index),
        tolerances=base['tolerances'],metrics=previous['metrics'],
        hypothesis='A teacher-associated rise in rapid relative to slow modulation can identify clips that benefit from a stronger clean-level correction. Choosing the median on a rise and the interval otherwise can jointly pass the absolute gates and improve SSIM beyond fixed lotteries at matched PQ.',
        prior='After observing R16, R20, R25 and R27 on development. Both interval and median keep positive projected gaps in their earlier panels and fail different engineering checks. R08 failed for teacher deferral. Earlier R16 influence examples are known. No fresh clip inspection or R21, R23 or R26 outcome enters the rule.',
        method='For each whole clip take the pre-existing R08 median across 32 grouped Mel bands of teacher minus degraded fast/slow modulation log ratios (20 to 40 Hz over 2 to 12 Hz). Use the teacher in its original time base, no aligned substitute. rise28 selects n100k5 iff this difference is strictly positive and h100k5 otherwise. reverse28 takes the complementary decision including ties. No threshold sweep or retraining. The selector reads one scalar only. The upstream teacher is prompt-informed.',
        calibration='No fitting or threshold selection. screen06 matched all six input features. No clean targets, tags, identifiers, PQ or evaluator errors enter either decision. Processors, learned weights, gain limits, clip lengths and the PCM24 exports remain fixed.',
        matched='Full panel is the 179 systems through R20 plus X and reverse28. Reoptimize all bracketing chords and endpoints at the candidate PQ without extrapolation per draw. Require a defined point, >=9500 supported draws and a strictly positive 0.025 quantile after assigning -2 to unsupported draws. Include infeasible controls. The reverse decision is ineligible. Report each policy against both fixed processors alone, the M1 subset and the 180 controls before adding the reverse.',
        selection='Only rise28 is eligible. Require all absolute gates and the complete matched comparison. One eligible candidate. No tuned cutoff or ranking. Failure closes this sign rule. No promotion of the reverse or either parent. Review order remains R21, conditional R23, R26, then R28. A positive outcome requires separate R6 and a new R3 protocol and cohort before confirmation.',
        stats=dict(unit='source_id',draws=10000,seed=42,confidence=.95,
            resampling='80 sources, all seven versions together, same source draws for all systems. Report paired BCa differences, percentile FAD and frozen delete-group fallback on unstable tails. Recompute ratios on tag-specific source cohorts with eligibility fixed on the full set.',
            fad='Use the paired CLAP embedding row of the chosen whole clip in every draw. Recompute pooled FAD against clean for each new policy. Reuse the indexed pooled A0 and M0 draws from R06 and N and H from R16. Take differences within each draw. No interpolation of distances. X is a matched control with a pooled result already in R25.',
            omissions='For every omitted recording report matched gap, gate decisions and ratio changes. Keep all recordings in the main estimate.',
            sensitivity='Only as a secondary diagnostic, project a common box on the 362 candidate-control PQ and SSIM contrasts of this one panel. Apply R27 with scale floor 1e-9 and higher 0.95 quantile of the maximum absolute standardized deviation. Not a gate or post-selection guarantee.'),
        technical='Require fixed source order and export digests. Check sign, ties, wrong inputs, permutations, batching, two-way complement, R25 hull tests, 18 projection tests, R27 LP parity <=1e-7, all historical point anchors within tolerances. Additive per-draw scores and full guard ratios for complementary decisions must sum to the sum of the two parents within 1e-9. FAD is not additive. Stop interpretation on technical failure.',
        boundary='Only development. No new training, rendering, audio, confirmation data, official or locked access. No new reader. No prior policy promoted.',
        compute=dict(owners=[OWNER],ref=REF,gpu_hours_max=0,cpu_hours_max=1,
                     dataset_sources=[anchor.DATASET,stage28.STORAGE],kernel_sources=[],private=True,internet=False,jobs=1),
        counting=dict(prior_registered_including_conditional=202,registered_including_conditional=204,
                      new_variants=2,new_waveforms=0,candidates=1,controls=1,exploratory=True))


def verify_sources(spec):
    assert spec==dict(**requirements(),registered_vn=spec['registered_vn'])


def protocol(remote=True):
    return offline.protocol(sys.modules[__name__],remote)


def audit():
    return offline.audit(sys.modules[__name__])


def stores(api):
    anchor.check_record(anchor.inspect_store(api))
    data=stage28.verified(api)
    assert data['manifest']==read(RUN/'protocol.json')['extra_manifest']
    return data


def before_lease(api,current):
    from .round21 import verify_unassigned
    assert REF not in current and not any(p.exists() for p in (TICKET,ACK,OUT))
    verify_unassigned(api,dict(ref=REF,owner=OWNER,slug=SLUG))
    stores(api)


if __name__=='__main__':
    offline.main(sys.modules[__name__])
