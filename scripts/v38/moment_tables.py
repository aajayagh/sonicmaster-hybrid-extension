"""Format R34 only after the four jobs, omission record and separate review are in Git."""
import csv
import hashlib
import io
import json
import math
import re

from .eligibility import require, trace
from .followup_tables import finite, format_panel, limits, review_hash, table
from .make_tables import fmt, interval_item, panel_flags
from .phase_tables import candidate_outcomes

FIXED = 'free29'
NEW = ('energy34', 'direct34', 'lapped34')
CANDIDATE = NEW[-1]
METRICS = ('clean', 'base', 'width', 'peak_change')


def diagnostics(rows):
    arms, pairs = rows['arms'], rows['lapped_minus']
    controls = (FIXED, *NEW[:-1])
    require(set(arms) == {*controls, CANDIDATE} and set(pairs) == set(controls), 'moment roster')
    target = arms[CANDIDATE]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['comparator', 'metric', 'lapped_mean', 'comparator_mean', 'paired_difference',
                     'low', 'high', 'omitted_min', 'omitted_max', 'silent_clean', 'silent_base',
                     'lapped_over_range_samples', 'comparator_over_range_samples'])
    for arm, record in arms.items():
        require(set(record['means']) == set(METRICS) and
                all(finite(v) and v >= 0 for v in record['means'].values()), 'moment distances')
        for flag in ('zero_truth', 'zero_base'):
            require(type(record[flag]) is int and 0 <= record[flag] <= 560 and
                    record[flag] == target[flag], 'reference coverage')
        require(type(record['clipped']) is int and 0 <= record['clipped'] <= 2*1320960*560,
                'sample count')
    require(arms[FIXED]['means']['peak_change'] == 0, 'fixed proposal drift')
    lines = []
    for arm in controls:
        require(set(pairs[arm]) == set(METRICS), 'incomplete diagnostics')
        other = arms[arm]
        line = [arm]
        for metric in METRICS:
            record = pairs[arm][metric]
            estimate = record['estimate']
            low, high = limits(record['ci95'])
            omit = limits([record['omit_min'], record['omit_max']])
            x, y = target['means'][metric], other['means'][metric]
            require(low is not None and omit[0] is not None and record['valid_draws'] == 10000 and record['omissions'] == 80
                    and finite(estimate) and math.isclose(x-y, estimate, rel_tol=1e-10, abs_tol=1e-10),
                    'paired moment comparison')
            writer.writerow([arm,metric,x,y,estimate,low,high,*omit,target['zero_truth'],target['zero_base'],
                             target['clipped'],other['clipped']])
            if metric in ('clean', 'base'):
                line.extend((fmt(estimate,7), interval_item(record,'ci95',7)))
        lines.append(line)
    delta = pairs[FIXED]['clean']
    # This conditional claim is descriptive. It is never part of nomination.
    values = dict(Clean=fmt(target['means']['clean'],7), Base=fmt(target['means']['base'],7),
                  CleanChange=fmt(delta['estimate'],7), CleanCI=interval_item(delta,'ci95',7),
                  BaseChange=fmt(pairs[FIXED]['base']['estimate'],7),
                  BaseCI=interval_item(pairs[FIXED]['base'],'ci95',7),
                  ZeroClean=target['zero_truth'], ZeroBase=target['zero_base'],
                  LowerClean=int(target['zero_truth']==0 and delta['ci95'][1]<0),
                  OverRange=format(target['clipped'],','))
    return {'Moment'+k:v for k,v in values.items()}, table(lines), buf.getvalue()


def describe(spec, data, rec):
    require(spec['run_id']=='r34' and tuple(spec['renders'])==NEW and
            spec['alternatives']==[CANDIDATE] and spec['control_names'][-2:]==list(NEW[:-1]) and
            len(spec['control_names'])==207 and FIXED in spec['control_names'], 'moment design')
    require((data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42) and
            data['coverage']==dict.fromkeys(NEW,560), 'moment coverage')
    require(data['decision']['status']=='review_required', 'review status')
    (absolute, above), = panel_flags(spec['alternatives'],data)
    values, rows, raw = diagnostics(data['diagnostics'])
    values.update(candidate_outcomes(data, rec, CANDIDATE, 'Moment'))
    values.update(MomentHistory=len(spec['control_names'])-2, MomentControls=len(spec['control_names']),
                  MomentAbsolute=int(absolute), MomentAbove=int(above),
                  MomentEligible=int(absolute and above))
    files = format_panel(spec,data)
    files.update({'r34_moments.tex':rows, 'r34_diagnostics.csv':raw})
    return values, files


def lock_hash(source):
    # Same canonical encoding as dispatch.encode, without the Kaggle client at paper build time.
    raw = json.dumps(source, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def history(spec, data, rec, changes, load, ledger):
    fixed = load('r34', 'render_preflight')
    require(fixed['registration']==ledger['r34','protocol'][2] and
            set(fixed['worker_sha'])==set(spec['groups']), 'render registration')
    prev, result, receipt = [load('r32', k) for k in ('protocol','result','receipts')]
    prior = {k:ledger['r32',k][2] for k in ('protocol','result','receipts')}
    prior['review'] = review_hash('r32')
    tech = data['technical']
    jobs = rec['jobs']
    require(len(jobs)==4 and rec['gpu_seconds']==0 and
            0 < rec['cpu_worker_wall_seconds'] <= 3600*spec['compute']['cpu_hours_max'], 'job count or cost')
    elapsed = [job['proof']['elapsed'] for job in jobs]
    require(all(finite(t) and 0<t<12*3600 for t in elapsed)
            and sum(elapsed)==rec['cpu_worker_wall_seconds'], 'inconsistent worker time')
    for job, plan in zip(jobs, spec['compute']['jobs'], strict=True):
        remote, proof = job['remote'], job['proof']
        require(proof['role']==plan['role'] and proof['protocol']==ledger['r34','protocol'][2]
                and proof['revision']==ledger['r34','protocol'][1] and remote['ref']==plan['ref']
                and remote['version']==1 and remote['private'] and not remote['internet']
                and not remote['gpu'] and not proof['gpu'], 'worker identity')
        source = job['source']
        require(source['role']==proof['role'] and source['protocol']==proof['protocol']
                and source['revision']==proof['revision'] and lock_hash(source)==proof['build'],
                'worker input lock')
        if plan['role']!='summary':
            require(remote['sha256']==fixed['worker_sha'][plan['role']]
                    and source['network']==proof['network_sha']==spec['inputs']['fitboth']
                    and proof['arms']==spec['groups'][plan['role']]
                    and (proof['sources'],proof['clips'])==(80,560)
                    and proof['payload']['spectral.json']==changes['spectral_sha256'][plan['role']],
                    'render evidence')
    last = jobs[-1]
    src = last['source']
    require(last['proof']['role']=='summary' and changes['candidate']==CANDIDATE
            and ledger['r34','result'][2]==changes['result']==last['proof']['payload']
            and ledger['r34','receipts'][2]==changes['receipts'], 'omission record')
    require(tech['prior']==rec['prior']==src['prior']==prior and
            spec['parent']['r32']['protocol']==prior['protocol'] and
            prev['control_names']+prev['alternatives']==spec['control_names'][:-2]
            and set(result['systems'])==set(spec['control_names'][:-2]), 'R32 control list')
    require(tech['render']==src['render'] and set(src['render'])==set(spec['groups'])
            and all(re.fullmatch('[0-9a-f]{64}',v) for v in src['render'].values()), 'render hashes')
    require(tech['weights']==last['proof']['weights']==spec['weights']==prev['weights'] and
            tech['network']==rec['network']==spec['inputs']['fitboth']==receipt['network'] and
            tech['fixed_exports']==spec['inputs']['fixed_exports']==result['technical']['fixed_exports'],
            'frozen proposal')
    require(rec['stage']==receipt['stage'] and rec['prior_stage']==receipt['prior_stage'] and
            tech['manifest']==rec['stage']['manifest']==src['r32']['manifest'] and
            spec['inputs']['r25_manifest']==rec['prior_stage']['manifest'] and
            spec['inputs']['transport']==receipt['transport'] and
            all(rec[k]['private'] and rec[k]['collaborators']==0 for k in ('stage','prior_stage')),
            'numerical inputs')


def method_dimensions(spec):
    """Use the preregistered sample coordinates in the reproducibility description."""
    syn = re.search(r'Blocks of (\d+) samples, (\d+) per channel\. Adjacent boundaries have (\d+) disjoint pairs', spec['synthesis'])
    win = re.search(r'Use (\d+)-sample Hann-weighted uncentered LR Gram matrices, symmetric Hann, hop (\d+), zero padding of (\d+) samples', spec['diagnostics'])
    require(syn and win, 'missing waveform or analysis support')
    block, blocks, pairs = map(int,syn.groups())
    window, hop, pad = map(int,win.groups())
    require(block == 2*pairs == hop and window == 2*pad == 4*hop and
            block*blocks == 1320960 and 'pi/4 times (1-(d+0.5)/256)' in spec['synthesis'],
            'sample coordinates')
    return dict(MomentBlock=block, MomentBlocks=blocks, MomentPairs=pairs,
                MomentWindow=window, MomentHop=hop, MomentPad=pad)


def fad_fallback(row):
    """Keep the pseudovalue center separate from the raw pooled difference in Table 74."""
    require(row['method']=='paired delete-group jackknife t' and row['groups']==20
            and row['valid_draws']==10000 and finite(row['jackknife_estimate']), 'FAD method')
    low, high = limits(row['ci95'])
    require(low is not None and low <= row['jackknife_estimate'] <= high, 'FAD center')
    return dict(MomentFADGroups=row['groups'], MomentFADJack=fmt(row['jackknife_estimate'],6),
                MomentFADJackCI=interval_item(row,'ci95',6))


def append(macros, load, ledger):
    review_hash('r34')
    trace('r34')
    spec, data, rec, changes = [load('r34', k) for k in ('protocol','result','receipts','guard_changes')]
    history(spec,data,rec,changes,load,ledger)
    values, files = describe(spec,data,rec)
    values.update(method_dimensions(spec))
    values.update(fad_fallback(data['paired_contrasts'][CANDIDATE+'_minus_A0']['fad_clap']))
    counts = spec['counting']
    require(not macros.keys() & values.keys() and
            macros['LedgerRegistered']==counts['registered'] and
            macros['LedgerOpen']==counts['new_variants']==len(NEW) and
            macros['FullCount']==counts['prior_adjudicated_candidates']+1, 'R32 must precede R34')
    macros.update(values)
    macros['FullCount'] += counts['new_candidates']
    macros['FullAbove'] += values['MomentAbove']
    macros['FullAbsolute'] += values['MomentAbsolute']
    macros['FullAnalyzed'] += len(NEW)
    macros['LedgerOpen'] -= len(NEW)
    return files
