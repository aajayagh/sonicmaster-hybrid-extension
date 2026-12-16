"""Bind the signed-difference study and check every direction stated in the draft."""
import re

from .eligibility import require
from .followup_tables import committed_panel, limits
from .make_tables import fmt, interval_item


def numbers(spec, data, rec, changes):
    arm, = spec['alternatives']
    require(arm=='joint31' and spec['renders']==['local31','damp31','edge31',arm],
            'signed intervention')
    q = data['matched'][arm]['simple']
    gate = data['gates'][arm]
    require(gate['violations']==['clip'] and all(gate[k] for k in ('pq','kl','ssim')) and
            not gate['passed'] and not data['decision']['eligible'] and data['decision']['proposed'] is None,
            'absolute criteria')
    require(q==data['historical_comparison'][arm] and q['supported'] and
            q['valid_draws']==data['draws'] and q['conservative_lower']<0
            and limits(q['conditional_ci95'])[1]<0 and q['mixture']['left']=='free29'
            and q['mixture']['right']=='median23', 'matched comparison')
    fixed = data['m1_comparison'][arm]
    require(fixed['estimate'] is None and not fixed['supported'], 'M1 unavailable')
    for k in spec['renders'][:-1]:
        contrast = data['paired_contrasts'][arm+'_minus_'+k]
        require(limits(contrast['pq']['ci95'])[1]<0 and limits(contrast['ssim']['ci95'])[0]>0,
                'ablations have opposite directions')
    clip = data['guards'][arm]['clip']
    changed, = [x for x in changes['changes'] if x['attribute']=='clip']
    omissions = q['leave_source_out']
    require(changes['candidate']==arm and len(omissions)==data['sources'] and
            all(x is not None and x<0 for x in omissions.values()) and
            sum(x['passed'] for x in data['leave_source_out'][arm].values())==1
            and changed['passed_points_if_omitted'] and changed['full']==clip['guard'] and
            changed['omission']==clip['leave_source_out'][str(changed['source_index'])] and
            changed['omission']<=.05<clip['guard'], 'omission interpretation')
    how = spec['synthesis']
    caps = re.search(r'b to \+/-([0-9]+) dB and the two difference requests f,t to \+/-([0-9]+) dB',how)
    grid = re.search(r'on (\d+) bands and (\d+) centered frames',how)
    require(caps and grid and 'orthonormal DCT-II' in how, 'reconstruction settings')
    train = rec['jobs'][0]['proof']
    require(train['role']=='fit' and train['exact_reload'] and train['payload']==rec['network']
            and train['sources']==spec['train']['train_sources'], 'fit receipt')
    diag = data['diagnostics'][arm]
    require(diag['cells']==int(grid[1])*int(grid[2])*data['clips'] and
            0<diag['limited']<diag['cells'] and data['technical']['cycle_difference']==0,
            'integration diagnostics')
    values = dict(Controls=len(spec['control_names']), History=len(spec['control_names'])-len(spec['renders'])+1,
                  Weight=fmt(q['mixture']['prob_right'],6), Gap=fmt(q['estimate'],6),
                  CI=interval_item(q,'conditional_ci95',6), Low=fmt(min(omissions.values()),6),
                  High=fmt(max(omissions.values()),6), Clip=fmt(clip['guard'],6),
                  ClipCI=interval_item(clip,'ci95',6), Omitted=fmt(changed['omission'],6),
                  Bands=grid[1], Frames=grid[2], Level=caps[1], Edge=caps[2],
                  Parameters=format(train['parameters'],','), Steps=format(train['steps'],','),
                  Epochs=train['epochs'], Examples=format(train['clips'],','), Seed=train['seed'],
                  GPU=fmt(rec['gpu_seconds'],1), CPU=fmt(rec['cpu_worker_wall_seconds'],1),
                  Cycle=fmt(diag['mean_cycle_rms'],6), Limited=format(diag['limited'],','),
                  Cells=format(diag['cells'],','))
    return {'Signed'+key:v for key,v in values.items()}


def append(macros, load, ledger):
    files = committed_panel('r31')
    spec, data, rec, changes, fit = [load('r31', k) for k in
                                   ('protocol','result','receipts','guard_changes','training')]
    plan, bindings = load('primary_reduction','transport'), load('r30','bindings')
    require(ledger['primary_reduction','transport'][1:]==(rec['transport_commit'],rec['transport'])
            and rec['jobs'][-1]['remote']['ref']==plan['plans']['r31']['ref']
            and rec['prior_stage']==load('r29','receipts')['prior_stage'], 'transport')
    require(ledger['r31','result'][2]==rec['jobs'][-1]['proof']['payload']==changes['result']
            and ledger['r31','receipts'][2]==changes['receipts']
            and ledger['r31','training'][2]==rec['training'] and fit['jobs']==rec['jobs'][:1]
            and ledger['r30','bindings'][2]==data['technical']['prior']
            and bindings['weights']==spec['weights'], 'frozen inputs')
    values = numbers(spec,data,rec,changes)
    require(not values.keys()&macros.keys(), 'macro name collision')
    macros.update(values)
    arm, = spec['alternatives']
    macros['FullCount'] += 1
    macros['FullAbove'] += int(data['matched'][arm]['simple']['conservative_lower']>0)
    macros['FullAbsolute'] += int(data['gates'][arm]['passed'])
    macros['FullAnalyzed'] += len(spec['renders'])
    macros['LedgerOpen'] -= len(spec['renders'])
    return files
