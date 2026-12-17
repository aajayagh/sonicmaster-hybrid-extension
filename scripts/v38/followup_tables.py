"""Outcome-independent follow-up table fragments. Only committed receipts supply paper data."""
import csv
import hashlib
import re
import io
import math

from .eligibility import require, trace
from .make_tables import SOURCES, LINE, committed, fmt, git, interval_item


CANDIDATES = {'r29': 'project29', 'r31': 'joint31', 'r32': 'common32', 'r34': 'lapped34', 'r35': 'share35', 'r36': 'agree36'}
REFERENCES = ('A0', 'M0', 'b100k5', 'h100k5')
METRICS = ('pq', 'ssim', 'kl1000', 'fad_clap')


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def limits(bounds):
    if bounds is None:
        return None, None
    require(len(bounds)==2 and all(map(finite, bounds)) and bounds[0]<=bounds[1], 'interval')
    return tuple(bounds)


def matched_record(q, controls, draws):
    """Keep support counts, the interval given support and the conservative bound distinct."""
    point, mix, n = q['estimate'], q['mixture'], q['valid_draws']
    require(type(n) is int and 0<=n<=draws and n+q['undefined']==draws, 'draws')
    require(q['supported'] is (point is not None and n>=9500), 'support flag')
    require((q['conditional_ci95'] is None)==(n==0), 'conditional interval availability')
    require(finite(q['conservative_lower']), 'bound')
    endpoints = (None, None, None)
    if point is None:
        require(mix is None, 'mixture without point')
    else:
        require(finite(point) and isinstance(mix, dict), 'point without mixture')
        a, b, prob = (mix[k] for k in ('left', 'right', 'prob_right'))
        require(a!=b and {a,b}<=set(controls) and finite(prob) and 0<=prob<=1, 'mixture endpoints')
        endpoints = (a,b,prob)
    return (point, *limits(q['conditional_ci95']), n, q['undefined'], q['supported'],
            q['conservative_lower'], *endpoints)


def effect_row(label, comparison):
    row = [label]
    for k in METRICS:
        item = comparison[k]
        ci = 'paired_percentile_ci95' if k=='fad_clap' else 'ci95'
        require(finite(item['estimate']) and item['valid_draws']==10000, 'incomplete contrast')
        limits(item[ci])
        require(k!='fad_clap' or item[ci] is not None, 'pooled difference interval')
        row.extend((fmt(item['estimate'],6), interval_item(item,ci,6)))
    return row


def table(rows):
    return ''.join(' & '.join(str(v) for v in row)+LINE+'\n' for row in rows)


def format_panel(spec, data):
    run = spec['run_id']
    candidate = CANDIDATES[run]
    new = spec['renders']
    controls = spec['control_names']
    require(new[-1]==candidate and spec['alternatives']==[candidate], 'candidate')
    require(controls[-len(new)+1:]==new[:-1] and candidate not in controls, 'local controls')
    require(len(set(controls))==len(controls) and set(data['systems'])=={*controls,candidate}, 'roster')
    require(set(data['matched'])=={candidate}, 'unexpected comparison')
    q = data['matched'][candidate]['simple']
    matched = matched_record(q, controls, data['draws'])
    references = (*REFERENCES,'free29') if run in ('r32','r34','r35','r36') else REFERENCES
    names = (*references, *new)
    require(all(k in data['gates'] for k in names), 'missing absolute flags')
    # Historical systems may carry only PQ and SSIM. Never impute other columns or a failed gate.
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(['system', 'role', *METRICS, 'absolute_pass', 'attribute_failures',
        'matched_ssim', 'conditional_low', 'conditional_high', 'support', 'undefined', 'supported',
        'conservative_lower', 'left', 'right', 'prob_right'])
    for arm, scores in sorted(data['systems'].items()):
        role = 'candidate' if arm==candidate else 'ablation' if arm in new else 'historical'
        require(all(finite(scores[k]) for k in ('pq','ssim')), 'missing point')
        require(all(finite(scores[k]) for k in METRICS if k in scores), 'nonfinite metric')
        gate = data['gates'].get(arm)
        flags = (gate['passed'], '|'.join(gate['violations'])) if gate else (None, None)
        writer.writerow([arm,role,*(scores.get(k) for k in METRICS),*flags,
                         *(matched if arm==candidate else [None]*len(matched))])
    absolute = []
    for arm in names:
        values = data['systems'][arm]
        require(all(finite(values[k]) for k in METRICS), 'incomplete focus record')
        flags = data['gates'][arm]
        absolute.append([arm, *[fmt(values[k],5) for k in METRICS], len(flags['violations']),
                         'yes' if flags['passed'] else 'no'])
    comparisons = [('M1', data['m1_comparison'][candidate]),
                   ('Historical', data['historical_comparison'][candidate]), ('Full', q)]
    matched_record(comparisons[0][1], ('M0','r0.25','r0.5','r0.75','r1'), data['draws'])
    matched_record(comparisons[1][1], controls[:-len(new)+1], data['draws'])
    gaps = [[label, fmt(item['estimate'],6), interval_item(item,'conditional_ci95',6),
             item['valid_draws'], fmt(item['conservative_lower'],6)] for label, item in comparisons]
    effects = [effect_row(k, data['paired_contrasts'][candidate+'_minus_'+k]) for k in names[:-1]]
    outputs = {run+'_matched.tex':table(gaps), run+'_absolute.tex':table(absolute),
            run+'_effects.tex':table(effects), run+'_policies.csv':buffer.getvalue()}
    if run=='r32':
        outputs['r32_diagnostics.csv'] = phase_rows(data['diagnostics'])
    return outputs


def review_hash(run):
    review = 'docs/v38/SELF_REVIEW_'+run.upper()+'.md'
    require(review.encode() in git('ls-tree','--name-only','-z','HEAD','--',review).split(b'\0'),
            'review missing')
    raw = git('show','HEAD:'+review)
    require(raw.strip(), 'empty review')
    return hashlib.sha256(raw).hexdigest()


def phase_history(spec, data, receipt):
    """Check the committed comparisons that supply free29 and the 202 historical policies."""
    tech = data['technical']
    src = receipt['jobs'][-1]['source']
    require(tech['prior']==receipt['prior']==src['prior'] and set(tech['prior'])=={'r29','r31'},
            'phase history')
    require(tech['fixed_exports']==src['fixed_exports'] and
            re.fullmatch('[a-f0-9]{64}', tech['fixed_exports']), 'fixed export binding')
    require(tech['network']==receipt['network']==src['network']==spec['inputs']['fitboth'],
            'magnitude network')
    require(SOURCES['r29','x_reference'][2]==spec['parent']['r29']['x_reference'], 'reference addendum')
    for run in ('r29','r31'):
        review = review_hash(run)
        trace(run)
        records = {k:committed(run,k) for k in ('protocol','result','receipts')}
        manifest = records['receipts']['stage']['manifest']
        require(records['result']['technical']['manifest']==manifest and
                records['protocol']['weights']==spec['weights'] and
                records['protocol']['inputs']['history']==spec['inputs']['history'] and
                spec['inputs']['history']['order']==spec['inputs']['order'] and
                (run=='r29' or records['protocol']['inputs']['order']==spec['inputs']['order']) and
                spec['parent'][run]['protocol']==SOURCES[run,'protocol'][2], 'historical comparison')
        expected = {k:SOURCES[run,k][2] for k in records}
        require(tech['prior'][run]==dict(expected, review=review, manifest=manifest), 'historical evidence')
        if run=='r29':
            require('free29' in records['protocol']['renders'], 'no fixed comparator')
            require(all(abs(data['systems']['free29'][k]-records['result']['systems']['free29'][k])
                        <=spec['tolerances'][k] for k in METRICS), 'fixed comparator drift')
        else:
            require(spec['control_names'][:-2]==records['protocol']['control_names']+
                    records['protocol']['alternatives'], 'inherited policy order')


def phase_rows(diagnostics):
    """Report all descriptive endpoints. No diagnostic enters candidate eligibility."""
    arms = ('free29','mirror32','separate32','common32')
    fields = ('ipd','covariance','width','peak_change','residual')
    summaries, comparisons = diagnostics['arms'], diagnostics['common_minus']
    require(set(summaries)==set(arms) and set(comparisons)==set(arms[:-1]), 'phase rows')
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['comparator','metric','common_mean','comparator_mean','paired_difference',
                     'low','high','omitted_min','omitted_max','zero_weight_clips',
                     'common_over_range_samples','comparator_over_range_samples'])
    common = summaries['common32']
    for arm in arms[:-1]:
        base = summaries[arm]
        require(common['weightless']==base['weightless'] and type(base['weightless']) is int
                and 0<=base['weightless']<=560, 'zero-weight count')
        require(set(comparisons[arm])==set(fields), 'diagnostic fields')
        for field in fields:
            row = comparisons[arm][field]
            vals = common['means'][field], base['means'][field], row['estimate']
            require(all(map(finite,vals)) and row['valid_draws']==10000 and row['omissions']==80 and
                    math.isclose(vals[0]-vals[1],vals[2],rel_tol=1e-10,abs_tol=1e-10), 'paired diagnostic')
            writer.writerow([arm,field,*vals,*limits(row['ci95']),
                             *limits([row['omit_min'],row['omit_max']]),base['weightless'],
                             common['clipped'],base['clipped']])
    return buf.getvalue()


def committed_panel(run):
    """No partial renders. Validate selection, summary, weights and a separate review in HEAD."""
    require(run in ('r29','r31','r32'), 'scope')
    review_hash(run)
    trace(run)
    spec, data, rec = (committed(run,k) for k in ('protocol','result','receipts'))
    proof = rec['jobs'][-1]['proof']
    require(proof['role']=='summary' and proof['weights']==spec['weights']==data['technical']['weights'],
            'bootstrap record')
    require(all(j['remote']['private'] and not j['remote']['internet'] for j in rec['jobs']), 'scope')
    require(rec['stage']['manifest']==data['technical']['manifest'] and
            rec['stage']['private'] and rec['stage']['collaborators']==0, 'stage')
    fix = committed('r29','x_reference')
    for stem, digest in fix['r25'].items():
        committed('r25',stem)
        require(SOURCES['r25',stem][2]==digest, 'historical input')
    require(fix['weights']==spec['weights'], 'reference weights')
    if run=='r29':
        require(fix['registration']==rec['protocol'] and
                rec['jobs'][0]['remote']['sha256']==fix['render_job'], 'render reference')
    elif run=='r31':
        training = committed(run,'training')
        bindings = committed('r30','bindings')
        require(SOURCES[run,'training'][2]==rec['training'] and
                training['network']==rec['network']==data['technical']['network'], 'training record')
        require(bindings['weights']==proof['weights'] and
                SOURCES['r30','bindings'][2]==data['technical']['prior'], 'complete panel')
    else:
        phase_history(spec,data,rec)
    return format_panel(spec,data)
