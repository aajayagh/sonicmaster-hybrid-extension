"""Build R36 paper rows from committed results without re-estimating any metric."""
import csv
import io
import math
import re

from .balance_tables import COUNTERS, fad_fields, support
from .eligibility import require, trace
from .followup_tables import finite, format_panel, limits, review_hash, table
from .make_tables import fmt, interval_item, panel_flags
from .phase_tables import candidate_outcomes
from .run_index import validate_agreement_schedule

NEW=('uniform36','agree36')
P=NEW[-1]
CONTROLS=('free29',NEW[0])
MEASURES=('nrmse','width','peak_change')


def contrasts(diag):
    arms=diag['arms']
    pairs=diag['agree_minus']
    require(set(arms)=={P,*CONTROLS} and set(pairs)==set(CONTROLS),'temporal roster')
    candidate=arms[P]
    fixed=arms['free29']
    uniform=arms['uniform36']
    bound=diag['maximum_energy_error']
    require(diag['energy_pairs']==560 and finite(bound) and 0<=bound<=1e-10,
            'pre-cast update energy')
    counts=candidate['counts']
    require(counts==uniform['counts'] and set(counts)=={'knots','silent','zero'}
            and all(type(n) is int for n in counts.values())
            and 0<=counts['silent']<=counts['zero']<=counts['knots']==2581*560,
            'knots per recording')
    ctrl=candidate['controller']
    require(set(ctrl)==set(uniform['controller'])==
            {'variation','mean_gate','uniform','displacement','full_displacement'} and
            all(finite(x) and x>=0 and abs(x-uniform['controller'][k])<=1e-10 for k,x in ctrl.items())
            and max(ctrl['mean_gate'],ctrl['uniform'])<=1 and ctrl['variation']<=.50000001
            and ctrl['displacement']<=ctrl['full_displacement']+1e-10, 'controller mismatch')
    require(fixed['means']['peak_change']==0. and all(0<=arms[k]['worst_budget']<=1e-10 for k in NEW),
            'reference and per-render energy check')
    for arm in arms.values():
        require(type(arm['clipped']) is int and 0<=arm['clipped']<=2*1320960*560 and
                set(arm['means'])==set(MEASURES) and
                all(finite(x) and x>=0 for x in arm['means'].values()),'diagnostic values')
    stream=io.StringIO()
    out=csv.writer(stream,lineterminator='\n')
    out.writerow(['comparator','metric','agree_mean','comparator_mean','paired_difference',
                  'low','high','omitted_min','omitted_max','agree_over_range_samples',
                  'comparator_over_range_samples'])
    rows=[]
    for name in CONTROLS:
        require(set(pairs[name])==set(MEASURES),'missing diagnostic')
        other=arms[name]
        line=[name]
        for key in MEASURES:
            item=pairs[name][key]
            x,y=candidate['means'][key],other['means'][key]
            low,high=limits(item['ci95'])
            omit=limits([item['omit_min'],item['omit_max']])
            require(low is not None and item['valid_draws']==10000 and item['omissions']==80 and
                    item['method']=='paired source BCa' and finite(item['estimate']) and
                    math.isclose(item['estimate'],x-y,rel_tol=1e-10,abs_tol=1e-10),'paired difference')
            out.writerow([name,key,x,y,item['estimate'],low,high,*omit,candidate['clipped'],other['clipped']])
            if key!='peak_change':
                line.extend([fmt(item['estimate'],7),interval_item(item,'ci95',7)])
        rows.append(line)
    error=pairs['uniform36']['nrmse']
    values=dict(AgreementHelpful=int(error['ci95'][1]<0),AgreementDifference=fmt(error['estimate'],7),
                AgreementCI=interval_item(error,'ci95',7),AgreementPairs=diag['energy_pairs'],
                AgreementMaxError=format(bound,'.4g'),AgreementMean=fmt(ctrl['mean_gate'],6),
                AgreementUniform=fmt(ctrl['uniform'],6),AgreementVariation=fmt(ctrl['variation'],6),
                AgreementOverRange=format(candidate['clipped'],','),
                AgreementUniformOverRange=format(uniform['clipped'],','))
    values.update({'Agreement'+k.title():format(v,',') for k,v in counts.items()})
    return values,table(rows),stream.getvalue()


def describe(spec,data,rec):
    names=spec['control_names']
    require(spec['run_id']==data['version']=='r36' and spec['alternatives']==[P]
            and tuple(spec['renders'])==NEW and len(names)==212 and names[-1]==NEW[0]
            and {'free29','mean35','linear35','share35'}<=set(names[:-1]),'agreement design')
    require((data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42)
            and data['coverage']==dict.fromkeys(NEW,560) and data['decision']['status']=='review_required',
            'agreement sample')
    (absolute,above),=panel_flags([P],data)
    values,rows,raw=contrasts(data['diagnostics'])
    old=data['historical_comparison'][P]
    full=data['matched'][P]['simple']
    counts=data['diagnostics']['support_audit']
    support(counts,old,full)
    require(old['estimate'] is None or full['estimate'] is not None and
            full['estimate']<=old['estimate']+1e-9,'historical comparison')
    values.update({'Agreement'+k.title():counts[k] for k in COUNTERS})
    values.update(candidate_outcomes(data,rec,P,'Agreement'))
    values.update(fad_fields(data['paired_contrasts'][P+'_minus_A0']['fad_clap'],'Agreement'))
    values.update(AgreementHistory=len(names)-1,AgreementControls=len(names),
                  AgreementAbsolute=int(absolute),AgreementAbove=int(above),AgreementEligible=int(absolute and above),
                  AgreementOldGap=fmt(old['estimate'],6),AgreementOldBound=fmt(old['conservative_lower'],6))
    window=re.search(r'j\*(\d+)-(\d+),j\*\1\+\2\), truncated to the clip, j=0\.\.(\d+)',spec['method'])
    require(window and window.groups()==('512','1024','2580'),'time grid')
    values.update(AgreementHop=window[1],AgreementWindow=2*int(window[2]),AgreementNodes=int(window[3])+1)
    files=format_panel(spec,data)
    files.update({'r36_agreement.tex':rows,'r36_diagnostics.csv':raw})
    return values,files


def history(spec,data,rec,changes,parent,load,ledger):
    earlier=load('r34','receipts')
    previous=load('r35','receipts')
    old=load('r35','result')
    _,reg,digest=ledger['r36','protocol']
    validate_agreement_schedule(spec,rec,reg,earlier,previous)
    *renders,last=rec['jobs']
    require(rec['protocol_commit']==reg and rec['protocol']==data['protocol']==digest and
            sum(j['proof']['elapsed'] for j in rec['jobs'])==rec['cpu_worker_wall_seconds'] and
            0<rec['cpu_worker_wall_seconds']<=3600*spec['compute']['cpu_hours_max'],'job bindings')
    require(changes['candidate']==P and ledger['r36','result'][2]==changes['result']==last['proof']['payload']
            and ledger['r36','receipts'][2]==changes['receipts'] and
            all(j['proof']['payload']['spectral.json']==changes['spectral_sha256'][j['proof']['role']]
                for j in renders),'omission evidence')
    src=last['source']
    tech=data['technical']
    hashes={k:ledger['r35',k][2] for k in ('protocol','training','result','receipts')}
    require(spec['parent']['r35']=={k:hashes[k] for k in ('protocol','training')} and
            tech['prior']==rec['prior']==src['prior']==dict(hashes,review=review_hash('r35')) and
            parent['control_names']+parent['alternatives']==spec['control_names'][:-1] and
            set(old['systems'])==set(spec['control_names'][:-1]),'prior balance comparison')
    fixed=previous['jobs'][-1]['source']
    require(src['r32']==fixed['r32'] and src['r34']==fixed['previous']==earlier['jobs'][-1]['source']['render']
            ==spec['inputs']['previous'] and src['r35']==fixed['render']==old['technical']['render']
            and tech['previous']==dict(r34=src['r34'],r35=src['r35'])
            and tech['render']==src['render'] and set(tech['render'])==set(spec['groups'])
            and tech['fixed_exports']==spec['inputs']['fixed_exports']==old['technical']['fixed_exports']
            and tech['weights']==last['proof']['weights']==parent['weights']==spec['weights']
            and tech['network']==rec['network']==spec['inputs']['fitboth']==previous['network']
            and tech['manifest']==src['r32']['manifest']==rec['stage']['manifest']
            and rec['prior_stage']['manifest']==spec['inputs']['r25_manifest']
            and all(rec[k]['private'] and rec[k]['collaborators']==0 for k in ('stage','prior_stage')),
            'numerical dependencies')


def append(macros,load,ledger):
    review_hash('r36')
    trace('r36')
    parent=load('r35','protocol')
    spec,data,rec,changes=[load('r36',k) for k in ('protocol','result','receipts','guard_changes')]
    history(spec,data,rec,changes,parent,load,ledger)
    values,files=describe(spec,data,rec)
    counts=spec['counting']
    prev=parent['counting']
    # The R35 decision was pending when R36 was registered. It must now be counted exactly once.
    require(not macros.keys() & values.keys() and macros['LedgerOpen']==0
            and macros['LedgerRegistered']==prev['registered']==counts['prior_registered']
            and counts['registered']==counts['prior_registered']+counts['new_variants']
            and counts['new_variants']==len(NEW)==counts['new_controls']+counts['new_candidates']
            and counts['new_candidates']==prev['new_candidates']==1 and 'BalanceEligible' in macros
            and counts['prior_adjudicated_candidates']==prev['prior_adjudicated_candidates']
            and macros['FullCount']==counts['prior_adjudicated_candidates']+prev['new_candidates'],
            'R35 decision must precede R36')
    macros.update(values)
    macros['FullCount']+=counts['new_candidates']
    macros['FullAbsolute']+=values['AgreementAbsolute']
    macros['FullAbove']+=values['AgreementAbove']
    macros['FullAnalyzed']+=counts['new_variants']
    macros['LedgerRegistered']=counts['registered']
    return files
