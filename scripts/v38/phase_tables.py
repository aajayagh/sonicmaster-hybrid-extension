"""Reader for R32. Keep the interchannel diagnostic independent from the nomination."""
from .eligibility import require
from .followup_tables import committed_panel, finite, limits, phase_rows, table
from .make_tables import fmt, interval_item

FIXED = 'free29'
CANDIDATE = 'common32'
NEW = ('mirror32', 'separate32', CANDIDATE)


def describe(spec, data):
    require(spec['run_id']=='r32' and spec['alternatives']==[CANDIDATE]
            and tuple(spec['renders'])==NEW and len(spec['control_names'])==204
            and spec['control_names'][-2:]==list(NEW[:-1]), 'phase design')
    require((data['draws'],data['sources'],data['clips'],data['seed'])==(10000,80,560,42),
            'phase sample')
    diag = data['diagnostics']
    phase_rows(diag)
    base = diag['arms'][FIXED]
    target = diag['arms'][CANDIDATE]
    delta = diag['common_minus'][FIXED]['ipd']
    bounds = limits(delta['ci95'])
    require(None not in bounds, 'missing phase interval')
    # The preregistration permits a directional sentence only for this comparator.
    lower_cost = base['weightless']==0 and bounds[1]<0
    rows = []
    for other in (FIXED,*NEW[:-1]):
        rec = diag['arms'][other]
        cost = diag['common_minus'][other]['ipd']
        require(limits(cost['ci95'])[1] is not None, 'incomplete interval')
        for system in (target,rec):
            require(0<=system['means']['ipd']<=2 and type(system['clipped']) is int and
                    0<=system['clipped']<=2*1320960*data['clips'], 'cost or sample count')
        rows.append([other, fmt(rec['means']['ipd'],7), fmt(cost['estimate'],7),
                     interval_item(cost,'ci95',7), fmt(cost['omit_min'],7),
                     fmt(cost['omit_max'],7), format(rec['clipped'],',')])
    matched = data['matched'][CANDIDATE]['simple']
    absolute = data['gates'][CANDIDATE]['passed']
    above = matched['supported'] and matched['conservative_lower']>0
    expected = [CANDIDATE] if absolute and above else []
    decision = data['decision']
    require(decision['eligible']==expected and decision['proposed']==(CANDIDATE if expected else None)
            and decision['status']=='review_required', 'selection is independent of phase costs')
    values = dict(History=len(spec['control_names'])-2, Controls=len(spec['control_names']),
                  Weightless=base['weightless'], Cost=fmt(target['means']['ipd'],7),
                  Difference=fmt(delta['estimate'],7), CI=interval_item(delta,'ci95',7),
                  OverRange=format(target['clipped'],','), LowerCost=int(lower_cost),
                  Absolute=int(absolute), Above=int(above), Eligible=int(bool(expected)))
    return {'Phase'+k:v for k,v in values.items()}, table(rows)


def candidate_outcomes(data, receipt, candidate, prefix):
    """Use the pooled attribute ratio and policy match independently of the phase diagnostic."""
    q = data['matched'][candidate]['simple']
    clip = data['guards'][candidate]['clip']
    seconds = receipt['cpu_worker_wall_seconds']
    require(clip['eligible'] and 10 <= clip['n'] <= data['clips'] and
            0 < clip['sources'] <= min(clip['n'], data['sources']) and finite(clip['guard']) and
            clip['violated'] is (clip['guard'] > .05), 'clipping guard')
    require(limits(clip['ci95'])[0] is not None and finite(seconds) and seconds > 0,
            'candidate report inputs')
    require(set(q['leave_source_out'])=={str(i) for i in range(data['sources'])}, 'omission keys')
    values = dict(Clip=fmt(clip['guard'],6), ClipCI=interval_item(clip,'ci95',6),
                ClipN=clip['n'], ClipSources=clip['sources'], CPU=fmt(seconds,1),
                Gap=fmt(q['estimate'],6), Bound=fmt(q['conservative_lower'],6),
                MatchCI=interval_item(q,'conditional_ci95',6), Supported=q['valid_draws'])
    return {prefix+k:v for k,v in values.items()}


def phase_outcomes(data, receipt):
    return candidate_outcomes(data, receipt, CANDIDATE, 'Phase')


def append(macros, load, ledger):
    """Require a committed review, a complete summary and the published transport amendment."""
    files = committed_panel('r32')
    spec, data, rec, changes = [load('r32', k) for k in
                                ('protocol','result','receipts','guard_changes')]
    plan = load('primary_reduction','transport')
    require(ledger['primary_reduction','transport'][1:]==(rec['transport_commit'],rec['transport'])
            and rec['jobs'][-1]['remote']['ref']==plan['plans']['r32']['ref']
            and rec['prior_stage']==load('r29','receipts')['prior_stage'], 'transport')
    require(ledger['r32','result'][2]==rec['jobs'][-1]['proof']['payload']==changes['result']
            and ledger['r32','receipts'][2]==changes['receipts']
            and changes['candidate']==CANDIDATE and rec['gpu_seconds']==0
            and len(rec['jobs'])==3, 'phase evidence')
    values, rows = describe(spec,data)
    values.update(phase_outcomes(data,rec))
    require(not values.keys()&macros.keys(), 'macro name collision')
    files['r32_phase.tex'] = rows
    macros.update(values)
    macros['FullCount'] += 1
    macros['FullAbove'] += values['PhaseAbove']
    macros['FullAbsolute'] += values['PhaseAbsolute']
    macros['FullAnalyzed'] += len(NEW)
    macros['LedgerOpen'] -= len(NEW)
    return files
