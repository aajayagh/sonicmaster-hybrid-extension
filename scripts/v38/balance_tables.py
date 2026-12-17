"""Git-only R35 readers. The clean-balance diagnostic never decides nomination."""
import csv
import io
import math
import re

from .eligibility import require, trace
from .followup_tables import finite, format_panel, limits, review_hash, table
from .make_tables import fmt, interval_item, panel_flags
from .moment_tables import fad_fallback
from .phase_tables import candidate_outcomes
from .run_index import validate_balance_schedule

NEW = ('mean35', 'linear35', 'share35')
P = NEW[-1]
CONTROLS = ('free29', *NEW[:-1])
METRICS = ('balance_mae','width','peak_change')
IDS = {str(i) for i in range(80)}
COUNTERS = ('both','added','neither','higher','reversed','boundary')


def support(row, old, full):
    """Distinguish feasibility, a higher envelope and a strict reversal on shared draws."""
    require(set(row)==set(COUNTERS) and all(type(n) is int and 0<=n<=10000 for n in row.values()),
            'support counters')
    require(row['both']==old['valid_draws'] and row['neither']==full['undefined'] and
            row['both']+row['added']==full['valid_draws'] and
            row['both']+row['added']+row['neither']==10000, 'support accounting')
    require(row['reversed']<=row['higher']<=row['both'] and
            row['reversed']+row['boundary']<=row['both'], 'reversal accounting')
    require(set(old['leave_source_out'])==set(full['leave_source_out'])==IDS, 'paired omission roster')
    for k,a in old['leave_source_out'].items():
        b=full['leave_source_out'][k]
        require((b is None or finite(b)) and (a is None or finite(a) and b is not None and b<=a+1e-9),
                'omission lost support or improved')


def support_values(data):
    old = data['historical_comparison'][P]
    full = data['matched'][P]['simple']
    counts = data['diagnostics']['support_audit']
    support(counts,old,full)
    require(old['estimate'] is None or full['estimate'] is not None and
            full['estimate'] <= old['estimate']+1e-9, 'lost support or improved point')
    values = {'Balance'+k.title():counts[k] for k in COUNTERS}
    # If the historical arm cannot be matched there is no comparison of the two gaps.
    values.update(BalanceOldGap=fmt(old['estimate'],6),
                  BalanceOldBound=fmt(old['conservative_lower'],6))
    return values


def contrast_rows(diag):
    systems, contrasts = diag['arms'], diag['share_minus']
    require(set(systems)=={*CONTROLS,P} and set(contrasts)==set(CONTROLS), 'balance roster')
    for arm,row in systems.items():
        means = row['means']
        require(set(means)==set(METRICS) and all(finite(x) and x>=0 for x in means.values())
                and means['balance_mae']<=48.000001, 'invalid diagnostic')
        require(type(row['clipped']) is int and 0<=row['clipped']<=2*1320960*560,
                'over-range samples')
        if arm=='free29':
            require(means['peak_change']==0., 'movement from itself')
        else:
            counts=row['counts']
            require(all(type(n) is int for n in counts.values()) and
                    0<=counts['saturated']<=counts['cells']==560*64*2581, 'saturation count')
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['comparator','metric','share_mean','comparator_mean','paired_difference',
                     'low','high','omitted_min','omitted_max','share_over_range_samples',
                     'comparator_over_range_samples','share_saturated','comparator_saturated'])
    target=systems[P]
    lines=[]
    for arm in CONTROLS:
        comp=systems[arm]
        require(set(contrasts[arm])==set(METRICS), 'diagnostic roster')
        line=[arm]
        for metric in METRICS:
            r=contrasts[arm][metric]
            est=r['estimate']
            x,y=target['means'][metric],comp['means'][metric]
            low,high=limits(r['ci95'])
            a,b=limits((r['omit_min'],r['omit_max']))
            require(low is not None and r['valid_draws']==10000 and r['omissions']==80 and
                    finite(est) and math.isclose(est,x-y,rel_tol=1e-10,abs_tol=1e-10),
                    'diagnostic interval or contrast direction')
            writer.writerow([arm,metric,x,y,est,low,high,a,b,target['clipped'],comp['clipped'],
                             target['counts']['saturated'],comp.get('counts',{}).get('saturated')])
            if metric!='peak_change':
                line.extend((fmt(est,7),interval_item(r,'ci95',7)))
        lines.append(line)
    r=contrasts['linear35']['balance_mae']
    # Use the unrounded upper endpoint and only the registered comparator.
    values=dict(BalanceMean=fmt(target['means']['balance_mae'],7),
                BalanceDifference=fmt(r['estimate'],7),BalanceCI=interval_item(r,'ci95',7),
                BalanceHelpful=int(r['ci95'][1]<0),BalanceOverRange=format(target['clipped'],','),
                BalanceSaturated=format(target['counts']['saturated'],','),
                BalanceCells=format(target['counts']['cells'],','))
    return values,table(lines),buf.getvalue()


def describe(spec,data,rec):
    require(spec['run_id']==data['version']=='r35' and spec['alternatives']==[P] and
            tuple(spec['renders'])==NEW and len(spec['control_names'])==210 and
            spec['control_names'][-2:]==list(NEW[:-1]) and 'free29' in spec['control_names'],
            'balance design')
    require((data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42) and
            data['coverage']==dict.fromkeys(NEW,560) and data['decision']['status']=='review_required',
            'balance sample')
    (absolute,above),=panel_flags([P],data)
    values,rows,raw=contrast_rows(data['diagnostics'])
    values.update(support_values(data))
    values.update(candidate_outcomes(data,rec,P,'Balance'))
    values.update(BalanceHistory=len(spec['control_names'])-2,BalanceControls=len(spec['control_names']),
                  BalanceAbsolute=int(absolute),BalanceAbove=int(above),BalanceEligible=int(absolute and above))
    files=format_panel(spec,data)
    files.update({'r35_balance.tex':rows,'r35_diagnostics.csv':raw})
    return values,files


def fit_values(spec,early):
    job,=early['jobs']
    proof=job['proof']
    train=spec['train']
    require(early['seed'] is None and early['gpu_seconds']==0 and proof['role']=='fit' and
            early['fit']==proof['payload'] and re.fullmatch('[0-9a-f]{64}',early['fit']) and
            proof['probes'] is proof['exact_reload'] is proof['design_check'] is True and
            early['cpu_worker_wall_seconds']==proof['elapsed'], 'fit provenance')
    require(proof['sources']==train['train_sources']==420 and proof['clips']==train['clips']==2940 and
            proof['observations_per_band']==431*proof['clips'] and
            all(proof[k]==train[k] for k in ('dimensions','train_sha','samples_sha','penalty')) and
            train['dimensions']=={'linear35':9,'share35':25} and train['penalty']==.001 and
            set(proof['normal_error'])==set(train['dimensions']) and
            all(finite(v) and 0<=v<=1e-9 for v in proof['normal_error'].values()), 'fit dimensions')
    bands=re.search(r'(\d+) disjoint bands',spec['features'])
    cap=re.search(r'clip at \+/-([0-9]+) dB',spec['synthesis'])
    require(bands and cap and (bands[1],cap[1])==('64','4'), 'registered signal coordinates')
    dims=train['dimensions']
    return dict(BalanceLinearDim=dims['linear35'],BalanceFullDim=dims[P],
                BalanceProducts=dims[P]-dims['linear35'],BalancePenalty=train['penalty'],
                BalanceFitSources=proof['sources'],BalanceFitClips=format(proof['clips'],','),
                BalanceBands=bands[1],BalanceLimit=cap[1],BalanceFitTime=fmt(proof['elapsed'],1),
                BalanceFrames=proof['observations_per_band']//proof['clips'])


def history(spec,data,rec,early,changes,load,ledger):
    parent,old,previous=[load('r34',k) for k in ('protocol','result','receipts')]
    _,reg,digest=ledger['r35','protocol']
    validate_balance_schedule(spec,rec,reg,previous)
    fit,*renders,last=rec['jobs']
    require(early['jobs']==[fit] and early['crop_acl']==rec['crop_acl'] and
            early['protocol_commit']==rec['protocol_commit']==reg and
            early['protocol']==rec['protocol']==data['protocol']==digest and
            ledger['r35','training'][2]==rec['training'] and
            early['fit']==rec['fit']==data['technical']['fit'], 'fit evidence')
    require(sum(j['proof']['elapsed'] for j in rec['jobs'])==rec['cpu_worker_wall_seconds'] and
            0<rec['cpu_worker_wall_seconds']<=3600*spec['compute']['cpu_hours_max'], 'worker time')
    source=last['source']
    tech=data['technical']
    require(changes['candidate']==P and ledger['r35','result'][2]==changes['result']==last['proof']['payload']
            and ledger['r35','receipts'][2]==changes['receipts'] and
            all(j['proof']['payload']['spectral.json']==changes['spectral_sha256'][j['proof']['role']]
                for j in renders), 'omission evidence')
    hashes={k:ledger['r34',k][2] for k in ('protocol','result','receipts')}
    require(hashes==spec['parent']['r34'] and
            tech['prior']==rec['prior']==source['prior']==dict(hashes,review=review_hash('r34')) and
            parent['control_names']+parent['alternatives']==spec['control_names'][:-2] and
            set(old['systems'])==set(spec['control_names'][:-2]), 'R34 comparison')
    fixed=previous['jobs'][-1]['source']
    require(source['r32']==fixed['r32'] and source['previous']==fixed['render']==spec['inputs']['previous']
            and tech['render']==source['render'] and set(tech['render'])==set(spec['groups']) and
            tech['fixed_exports']==spec['inputs']['fixed_exports']==old['technical']['fixed_exports']
            and tech['weights']==last['proof']['weights']==parent['weights']==spec['weights']
            and tech['network']==rec['network']==spec['inputs']['fitboth']==previous['network']
            and tech['manifest']==source['r32']['manifest']==rec['stage']['manifest']
            and all(rec[k]['private'] and rec[k]['collaborators']==0 for k in ('stage','prior_stage')),
            'numerical dependencies')


def fad_fields(row,prefix):
    """Respect the method chosen by the frozen reducer. Percentiles remain separate."""
    require(finite(row['estimate']) and row['valid_draws']==10000 and
            limits(row['paired_percentile_ci95'])[0] is not None and limits(row['ci95'])[0] is not None,
            'FAD coverage')
    fields=dict(FADPoint=fmt(row['estimate'],6), FADInterval=interval_item(row,'ci95',6))
    if row['method']=='paired source BCa':
        require(not {'jackknife_estimate','bca_ci95','groups'} & set(row),'BCa with jackknife fields')
        fields['FADMethod']='paired source BCa'
    else:
        require(row['method']=='paired delete-group jackknife t' and 'bca_ci95' in row,'FAD method')
        limits(row['bca_ci95'])
        jack=fad_fallback(row)
        fields.update({k.removeprefix('Moment'):v for k,v in jack.items()})
        fields['FADMethod']='paired delete-group jackknife t'
    return {prefix+k:v for k,v in fields.items()}


def append(macros,load,ledger):
    review_hash('r35')
    trace('r35')
    spec,data,rec,early,changes=[load('r35',k) for k in
                                 ('protocol','result','receipts','training','guard_changes')]
    history(spec,data,rec,early,changes,load,ledger)
    values,files=describe(spec,data,rec)
    values.update(fit_values(spec,early))
    values.update(fad_fields(data['paired_contrasts'][P+'_minus_A0']['fad_clap'],'Balance'))
    counts=spec['counting']
    require(not macros.keys() & values.keys() and macros['LedgerOpen']==0 and
            macros['LedgerRegistered']==counts['prior_registered'] and
            counts['registered']==counts['prior_registered']+counts['new_variants'] and
            counts['new_variants']==len(NEW)==counts['new_controls']+counts['new_candidates'] and
            counts['new_candidates']==1 and macros['FullCount']==counts['prior_adjudicated_candidates'],
            'R34 must precede R35')
    macros.update(values)
    macros['FullCount']+=counts['new_candidates']
    macros['FullAbsolute']+=values['BalanceAbsolute']
    macros['FullAbove']+=values['BalanceAbove']
    macros['FullAnalyzed']+=counts['new_variants']
    macros['LedgerRegistered']=counts['registered']
    return files
