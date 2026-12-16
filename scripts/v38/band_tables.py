"""Render the reviewed R29 panel. No raw measurements or metric dependencies."""
import math
import re

from .eligibility import require
from .followup_tables import committed_panel, limits
from .make_tables import fmt, interval_item


def numbers(spec, data, rec, switches):
    candidate, = spec['alternatives']
    require(candidate=='project29' and spec['renders']==['free29','flat29',candidate], 'arms')
    q = data['matched'][candidate]['simple']
    clip = data['guards'][candidate]['clip']
    failures = data['gates'][candidate]
    require(failures['violations']==['clip'] and not failures['passed'] and
            all(failures[k] for k in ('kl','ssim','pq')) and data['decision']['proposed'] is None,
            'paper interpretation of thresholds')
    require(q['supported'] and q['valid_draws']==data['draws'] and q['conservative_lower']>0
            and q['mixture']['left']=='free29' and q['mixture']['right']=='flat29',
            'matched interpretation')
    changes, = [x for x in switches['changes'] if x['attribute']=='clip']
    require(switches['candidate']==candidate and changes['full']==clip['guard']
            and changes['omission']==clip['leave_source_out'][str(changes['source_index'])]
            and changes['passed_points_if_omitted']
            and sum(v['passed'] for v in data['leave_source_out'][candidate].values())==1,
            'omission evidence')
    fields = data['spatial']['contrasts']['free29']
    require(limits(fields['drift']['ci95'])[1]<0 and
            all(limits(fields[k]['ci95'])[0]>0 for k in ('covariance','width')), 'spatial directions')
    require(all(row['valid_draws']==data['draws'] and row['omissions']==data['sources']
                for row in fields.values()), 'paired support')
    m = re.search(r'cutoff 1e-(\d+)',spec['arms'][candidate])
    cap = re.search(r'\+/-([0-9]+) dB',spec['request'])
    require(m and cap and all(math.isfinite(v) for v in q['leave_source_out'].values()),'settings')
    total = len(spec['control_names'])
    new = spec['counting']['new_variants']
    require(new==len(spec['renders']) and total+1==len(data['systems']) and
            spec['counting']['new_controls']==new-1,'rule count')
    sp = data['spatial']
    result = dict(Controls=total, Previous=total-new+1, Gain=cap[1], Cutoff=m[1],
                  BandsPerClip=sp['bands']//data['clips'], Bands=f"{sp['bands']:,}",
                  Contracted=f"{sp['contracted']:,}", Seconds=fmt(rec['cpu_worker_wall_seconds'],1),
                  Bound=fmt(q['conservative_lower'],6), Gap=fmt(q['estimate'],6),
                  Weight=fmt(q['mixture']['prob_right'],6), Clip=fmt(clip['guard'],6),
                  ClipCI=interval_item(clip,'ci95',6), ClipN=clip['n'], ClipSources=clip['sources'],
                  Omitted=fmt(changes['omission'],6))
    require(result['BandsPerClip']*data['clips']==sp['bands'], 'band count')
    for k,item in fields.items():
        result[k.capitalize()] = fmt(item['estimate'],6)
        result[k.capitalize()+'CI'] = interval_item(item,'ci95',6)
    return {'Band'+k:v for k,v in result.items()}


def append(macros, load, ledger):
    files = committed_panel('r29')
    # The CLI runs make_tables as __main__. Bind every input to the caller's ledger too.
    spec, data, rec, switches, ref = (load('r29',k) for k in
                                     ('protocol','result','receipts','guard_changes','x_reference'))
    for k,h in ref['r25'].items():
        load('r25',k)
        require(ledger['r25',k][2]==h, 'R25 record')
    plan = load('primary_reduction','transport')
    require(ledger['primary_reduction','transport'][1:]==(rec['transport_commit'],rec['transport'])
            and rec['jobs'][-1]['remote']['ref']==plan['plans']['r29']['ref']
            and rec['prior_stage']['manifest']==plan['prior']['manifest'], 'CPU transport')
    require(ledger['r29','result'][2]==rec['jobs'][-1]['proof']['payload']==switches['result']
            and ledger['r29','receipts'][2]==switches['receipts']
            and ledger['r29','x_reference'][2]==plan['original_x_reference'], 'summary binding')
    values = numbers(spec,data,rec,switches)
    require(not values.keys()&macros.keys(), 'macro name collision')
    macros.update(values)
    macros['FullCount'] += len(spec['alternatives'])
    macros['FullAbove'] += int(data['matched']['project29']['simple']['conservative_lower']>0)
    macros['FullAbsolute'] += int(data['gates']['project29']['passed'])
    macros['FullAnalyzed'] += len(spec['renders'])
    macros['LedgerOpen'] -= len(spec['renders'])
    return files
