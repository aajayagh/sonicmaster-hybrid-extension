"""Freeze a retrospective diagnostic using only already reviewed Val comparisons."""
from scripts.v37.remote import now
from . import round27 as base, round30 as source
from .common import D, ROOT, check, digest, git, read, save
from .dispatch import encode, sha
from .eligibility import trace

NAME = 'r33'
RUN, LOCAL = base.RUN.parent/NAME, base.LOCAL.parent/NAME
OWNER = base.OWNER
SLUG = 'sc203-v38-r33-r1'
REF = OWNER+'/'+SLUG
WORKER = 'scripts/v38/r33_worker.py'
CODE = base.CODE + (WORKER,)
PARENTS = ('r21', 'r23', 'r25', 'r27')
TARGET = 'shape23'
TREATMENT = 'shape23_minus_sum23'


def history():
    check()
    parent, reviews = {}, {}
    for tag in PARENTS:
        path = RUN.parent/tag
        key = 'receipts' if tag in ('r21','r23') else 'receipt'
        parent[tag] = {k: source.design.tracked(path/(k+'.json')) for k in ('protocol',key,'result')}
        reviews[tag] = source.design.tracked(D/('SELF_REVIEW_'+tag.upper()+'.md'))
        record, result = read(path/(key+'.json')), read(path/'result.json')
        assert record['protocol_commit'] == source.revision(path/'protocol.json')
        proof = record['jobs'][-1]['proof'] if key == 'receipts' else record['proof']
        assert result['protocol'] == parent[tag]['protocol'] and proof['payload'] == parent[tag]['result']
        if key == 'receipts':
            assert record['protocol'] == parent[tag]['protocol'] and result['technical']['passed']
            trace(tag)
        else:
            assert proof['protocol'] == parent[tag]['protocol'] and result['passed']
            assert record['stage'] == read(base.VERIFIED) and record['stage']['collaborators'] == 0
    assert parent['r27']['protocol'] == base.PROOF
    previous = read(base.RUN/'protocol.json')
    assert parent['r25'] == previous['parent']['r25']
    assert parent['r23']['result'] == 'c336f4283c48fe4030e8f4a45e7687b10dc50122b7b083bfcb3cdab29193a9b7'
    return parent, reviews


def attachment(parent):
    """Only pack ordered columns. Do not estimate or resample on this machine."""
    ids = source.index()
    order = source.order(ids)
    hashes, values = {}, {}
    for tag in ('r21','r23'):
        new, hashes[tag] = source.additions(tag, parent[tag], ids)
        assert len(new) == 5 and not set(values).intersection(new)
        values.update(new)
    result = read(RUN.parent/'r23/result.json')
    matched = result['matched'][TARGET]['simple']
    direct = result['paired_contrasts'][TREATMENT]['ssim']
    assert list(matched['leave_source_out']) == order
    assert matched['valid_draws'] == direct['valid_draws'] == 10000 and matched['undefined'] == 0
    assert direct['method'] == 'paired source BCa' and direct['ci95'][0] > 0
    assert matched['conservative_lower'] == matched['conditional_ci95'][0] < 0
    assert all(x > 0 for x in matched['leave_source_out'].values())
    assert result['decision']['eligible'] == [] and result['decision']['proposed'] is None
    assert result['gates'][TARGET]['passed']
    reference = dict(direct=[direct['estimate'], *direct['ci95']],
                     matched=[matched['estimate'], *matched['conditional_ci95'], *matched['leave_source_out'].values()])
    means = {arm:{k:row[k] for k in source.PAIR} for arm,row in result['systems'].items()}
    assert len(means) == 189 and len(values) == 10 and 'X' not in means
    order_hash = sha(encode(ids))
    data = encode(dict(new=values, means=means, reference=reference, parents=parent, order=order_hash))
    assert not any(encode(s) in data for s in ids+order)
    return data, dict(sha=sha(data), size=len(data), sources=hashes), sorted(values), order_hash


def dependency_files():
    files = base.dependency_files()
    files[WORKER] = (ROOT/WORKER).read_bytes()
    compile(files[WORKER], WORKER, 'exec')
    return files


def definition():
    parent, reviews = history()
    old = read(base.RUN/'protocol.json')
    hashes = {k:sha(v) for k,v in dependency_files().items()}
    assert {k:v for k,v in hashes.items() if k != WORKER} == old['payload']
    for tag in ('r21','r23'):
        path = RUN.parent/tag
        origin = read(path/'protocol.json')
        assert origin['data']['split_sha'] == old['data']['split_sha'] and origin['model'] == old['model']
        assert origin['metrics']['absolute_gate'] == old['metrics']['absolute_gate']
        assert read(path/'receipts.json')['jobs'][-1]['proof']['weights'] == old['weights']
    _, record, outputs, order = attachment(parent)
    assert order == read(base.old.FOLDER/'r25-index.json')['provenance']['source_order']
    original = read(RUN.parent/'r23/protocol.json')
    controls = original['control_names']
    assert len(controls) == len(set(controls)) == 188 and {'A0','M0'} <= set(controls)
    assert set(controls) | {TARGET,'X'} == set(old['direct'] + old['routed'] + outputs)
    fixed = read(RUN.parent/'r23/result.json')['matched'][TARGET]['simple']['mixture']
    assert fixed == dict(left='e100k5', right='sum23', prob_right=0.9983126818224916)
    return dict(id=NAME, run_id=NAME, stage='matched_gap_decomposition', parent=parent, reviews=reviews,
        studies_parent=old['studies_parent'], direct=old['direct'], routed=old['routed'],
        extra_outputs=outputs, attachment=record, order=order, clean_manifest=old['clean_manifest'],
        weights=old['weights'], data=old['data'], model=old['model'], tolerances=old['tolerances'],
        fixed=fixed, control_names=controls, target=TARGET, alternatives=[], payload=hashes,
        decision=dict(status='diagnostic_only', eligible=[], proposed=None),
        counting=dict(new_variants=0, policies=189, controls=188, pairs=17578, studies=1),
        prior='R23 direct BCa and all matched single omissions are positive. The full matched percentile interval crosses zero. The observed R23 fit determined this question. No re-selection, no confirmation.',
        hypothesis='Among draws with nonpositive optimized gap M, strictly more than half have positive frozen-mixture gap F. This compares signs within the same source draws, not a difference between interval endpoints.',
        boundary=dict(rule='2 * count(M <= 0 and F > 0) > count(M <= 0). Equality fails. Zero denominator contradicts the prior and places the diagnostic on technical hold.',
            partition='Among M <= 0, assign exactly once in order: F <= 0, E unsupported, E <= 0, E > 0. Last category needs a different pair. Unsupported E cannot isolate the effect of retuning.',
            interpretation='A descriptive frequency conditional on the observed panel. No MC draw is an independent recording. No generalization, improvement or equivalence claim.'),
        metrics=dict(absolute_gate=old['metrics']['absolute_gate'],
            main='D is shape23 minus sum23. F freezes both full-sample endpoints and probability. E freezes only the endpoints and exactly rematches PQ where feasible. M optimizes over the original 188 controls. Always candidate minus comparator SSIM.',
            secondary='Count pair changes, strict advantages E-M above 1e-9, joint sign cells, and optimizer frequencies. Report PQ gaps for D and F, right-hand probabilities for E and M, and every source omission. Keep all original gates, guard ratios, KL and paired pooled FAD unchanged.',
            increments='On E support report F-D, E-F and M-E. Check the telescoping sum draw by draw. Else report M-F without interpolation. Also report M-F on the complete panel. Do not add quantiles.'),
        stats=dict(unit='source_id', draws=10000, seed=42, confidence=.95,
            paired='Exact R23 joint recording bootstrap, seven clips together, all 80 recordings retained. Repeat each point omitting each recording once. Hold the full-sample pair and probability fixed for F throughout.',
            matching='Full panel in R23 order with strict improvement, higher SSIM for identical PQ, no extrapolation. Missing E has null value. Recurring optimizer names may represent ties. Positive means strictly above zero.',
            intervals='Linear empirical 2.5 and 97.5 percentiles for all gaps and increments on their own reported support. Additional paired source BCa for D, F, M using all omissions. Retain null at a pole. No BCa for E, no coverage or causal claims.'),
        technical=dict(constructed=5, tolerance=1e-9, independent_hulls=10081,
            checks='Reproduce R23 point, 80 omissions, both percentile endpoints, direct BCa endpoints and full mixture. Validate all M heights by a separate upper chain. Check subset ordering, every count and telescoping identity. Fail closed.'),
        exclusion='No new signal, fitting, confirmation, test, label, per-source choice or additional arm. Anonymous existing paired columns only. Never change any R23 decision or use ongoing results.',
        compute=dict(owners=[OWNER], ref=REF, private=True, internet=False, jobs=1, cpu_hours_max=1,
                     gpu_hours_max=0, dataset_sources=[base.old.DATASET], kernel_sources=[]))


def verify_sources(spec):
    assert spec == dict(**definition(), registered_vn=spec['registered_vn'])


if __name__ == '__main__':
    check()
    assert not RUN.exists() and not LOCAL.exists()
    assert git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0] == git('rev-parse','HEAD')
    spec = dict(**definition(), registered_vn=now())
    verify_sources(spec)
    save(RUN/'protocol.json',spec)
    print(digest(RUN/'protocol.json'))
