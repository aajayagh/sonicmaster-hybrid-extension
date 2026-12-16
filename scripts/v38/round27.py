"""Register and dispatch the R27 fixed-panel analysis on the existing private R25 store."""
import sys
from scripts.v37.build_recovery import stats
from scripts.v37.remote import check
from . import round25 as old, screen_offline as offline
from .common import R,ROOT,git,read,digest
from .dispatch import sha

NAME='r27'
OWNER=old.OWNER
SLUG='sc203-v38-r27-r1'
REF=OWNER+'/'+SLUG
PROOF='3894701294d2767816dc7154282cc1b5ee0830f5bd3ad42e0a8a8c70e3c612c3'
RUN=R.parent/NAME
LOCAL=old.LOCAL.parent/NAME
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
PARENT='53849a57b1564d0cc0ea04b2c8741eaece8db76b'
CODE=old.CODE+('scripts/v38/projection27.py','scripts/v38/r27_worker.py')
VERIFIED=old.VERIFIED
check_record=old.check_record
inspect_store=old.inspect_store


def dependency_files():
    check()
    files=stats()
    files['plans.json']=(old.FOLDER/'r25-index.json').read_bytes()
    for k in CODE:
        files[k]=(ROOT/k).read_bytes()
        compile(files[k],k,'exec')
    return files


def requirements():
    check()
    previous={}
    for name in ('protocol','receipt','result'):
        f=old.RUN/(name+'.json')
        assert git('rev-parse',PARENT+':'+str(f.relative_to(ROOT)))==git('hash-object',str(f))
        previous[name]=digest(f)
    cfg=read(old.RUN/'protocol.json')
    result=read(old.RUN/'result.json')
    rec=read(old.RUN/'receipt.json')
    assert previous['protocol']==old.PROOF==result['protocol']
    assert rec['proof']['payload']==previous['result'] and result['passed'] and not result['counterfactual_joint']
    assert sorted(c['arm'] for c in result['cases'] if c['cleared_after'])==old.POSITIVE
    assert rec['stage']==read(VERIFIED) and rec['stage']['collaborators']==0
    hashes={k:sha(v) for k,v in dependency_files().items()}
    assert all(hashes[k]==v for k,v in cfg['payload'].items())
    arms=[arm for s in cfg['studies'].values() for arm in s['candidates']]
    assert set(arms)=={c['arm'] for c in result['cases']} and len(arms)==len(set(arms))==37
    pairs=sum((len(s['controls'])+1)*len(s['candidates']) for s in cfg['studies'].values())
    assert pairs==3694 and all({'A0','M0'}<=set(s['controls']) and 'X' not in s['controls']
                               for s in cfg['studies'].values())
    return dict(id=NAME,run_id=NAME,stage='projected_matched_region',parent={'r25':previous},
        parent_commit=PARENT,studies_parent=cfg['parent'],studies=cfg['studies'],data=cfg['data'],model=cfg['model'],
        control_names=['A0','M0','X'],alternatives=[],direct=cfg['direct'],routed=cfg['routed'],
        original_positive=old.POSITIVE,clean_manifest=cfg['clean_manifest'],payload=hashes,weights=cfg['weights'],
        tolerances=cfg['tolerances'],decision=dict(status='diagnostic_only',eligible=[],proposed=None),
        counting=dict(new_variants=0,policies=180,candidates=37,studies=11,pairs=pairs,coordinates=2*pairs),
        prior='The R25 results are known. Four lower screens remained positive after including X, but all four failed engineering. Repeated use of Val precludes confirmatory interpretation.',
        hypothesis='At least one of the four earlier positive R25 matched screens lacks a guaranteed bracket or a strictly positive projected lower endpoint in the expanded panel.',
        boundary=dict(loss_count_at_least=1,reselect=False,
            negative='All four remain bracketed and strictly positive. This would not establish generalization or calibrated coverage.',
            positive='At least one lacks a guaranteed bracket or a strictly positive projected lower endpoint. Distinguish loss of support from intervals crossing zero. This does not establish equivalence.'),
        metrics=dict(absolute_gate=cfg['metrics']['absolute_gate'],
            main='Count and name losses among the four R25 positives when X is included. Calculate for every candidate, regardless of absolute performance.',
            secondary='Repeat on original controls using identical margins. Report conditional outer lower endpoint when only possible support exists. List all omissions, band stability with frozen radii and changes in signs.',
            frozen='Reuse R25 and its linked source-paired checks, guard ratios, KL and pooled FAD contrasts without alteration. No new score, guard, FAD, loss, policy, threshold or decision.'),
        stats=dict(unit='source_id',draws=10000,seed=42,confidence=.95,scale_floor=1e-9,
            paired='Resample 80 recordings jointly with seven variants each. Keep all sources at the point. Bound control minus candidate PQ and SSIM means for each historical pair and X.',
            calibration='Sample SD of the 80 recording contrasts divided by sqrt(80), floored at 1e-9 in each raw unit. In each bootstrap draw take the maximum absolute centered deviation divided by that fixed scale over all 7388 coordinates. Use the 0.95 higher empirical quantile times each scale as its radius.',
            matching='Upper convex hull at zero PQ difference including ties, no extrapolation. Negate to obtain the candidate gap. A match is guaranteed in the box if some right endpoint is nonpositive and some left endpoint nonnegative. A possible match alone is insufficient.',
            projection='Maximum control height over boxes from the convex hull of both top corners. Minimum under guaranteed support from minimizing the supporting line over each half of the slope axis, with bottom right for nonnegative slopes and bottom left otherwise. Reverse signs and order. Report both endpoints only under guaranteed support.',
            omission='Recompute every point after omitting each source and recenter fixed full-data radii there. Do not interpret these perturbations as recalibrated intervals.',
            limitation='Conditional sensitivity under fixed observed panels. No nominal coverage claim after search, under dependence, or at small sample size. No new selection opportunity.'),
        technical=dict(constructed=18,lp_tolerance=1e-7,point_tolerance=1e-9,
            required='Match all defined and undefined points and 80 omissions in R25, for both panels. Check projected full-data extrema separately by linear programming. Fail closed on any mismatch or incomplete case.'),
        exclusion='Development metadata and existing anonymous numerical scores only. No confirmation, official test, locked data, artist strata, waveform or training. No inclusion of R21, R23 or R26.',
        compute=dict(owners=[OWNER],ref=REF,gpu_hours_max=0,cpu_hours_max=1,
                     dataset_sources=[old.DATASET],kernel_sources=[],private=True,internet=False,jobs=1))


def verify_sources(spec):
    assert spec==dict(**requirements(),registered_vn=spec['registered_vn'])


def protocol(remote=True):
    return offline.protocol(sys.modules[__name__],remote)


def audit():
    return offline.audit(sys.modules[__name__])


def before_lease(api,current):
    from .round21 import verify_unassigned
    assert REF not in current and not any(p.exists() for p in (TICKET,ACK,OUT))
    verify_unassigned(api,dict(ref=REF,owner=OWNER,slug=SLUG))
    check_record(inspect_store(api))


if __name__=='__main__':
    offline.main(sys.modules[__name__])
