"""Reproduce the three R30 comparisons from reviewed records without the Kaggle SDK."""
import csv
import io
import math

from .eligibility import require
from .followup_tables import review_hash, table
from .make_tables import DATA, git, fmt

PANELS = ('original','expanded','common')
TITLES = ('Original', r'With $X$', 'All others')


def summarize(spec, data):
    counts = spec['counting']
    arms = {arm:tag for tag,study in spec['studies'].items() for arm in study['candidates']}
    by = {c['arm']:c for c in data['cases']}
    require(len(arms)==counts['candidates']==len(data['cases']) and
            {k:v['study'] for k,v in by.items()}==arms, 'case identities')
    require(len(set(spec['universe']))==counts['policies'] and set(arms)<set(spec['universe']),
            'policy inventory')
    require(data['decision']==spec['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
            and data['new_variants']==0 and data['passed'] is True,'diagnostic only')
    focused = sorted(spec['focus'])
    require(focused==['h100k5','n100k5'] and data['sensitivity'] is True
            and sorted(data['lost'])==focused and data['reasons']==dict.fromkeys(focused,'sign'),
            'interpretation of lost bounds')
    cal = data['calibration']
    require(cal['critical']>=cal['restricted']>0 and
            abs(cal['restricted']-spec['reference']['critical'])<=spec['reference']['tolerance']
            and cal['restricted_pairs']==spec['reference']['pairs'], 'reference calibration')
    summary, focal = [], []
    for index, (label,title) in enumerate(zip(PANELS,TITLES,strict=True)):
        pairs = supported = above = negative = 0
        positives = []
        for name,row in sorted(by.items()):
            controls = spec['studies'][row['study']]['controls']
            sizes = [len(controls),len(set(controls)|{'X'}),counts['policies']-1]
            require(row['counts']==sizes and name not in controls,'panel sizes')
            pairs += sizes[index]
            item = row[label]
            region = item['region']
            ok, low, high = region['guaranteed'], region['lower'], region['upper']
            point = item['point']
            require(type(ok) is bool and region['possible'] is True and math.isfinite(point)
                    and math.isfinite(low) and low<=point and (high is not None)==ok
                    and (not ok or (math.isfinite(high) and point<=high)), 'supported interval')
            require(item['positive'] is (ok and low>0), 'lower endpoint')
            require(len(item['omit'])==data['sources'] and all(map(math.isfinite,item['omit'])),
                    'omission coverage')
            above += int(point>0)
            supported += int(ok)
            negative += int(ok and high<0)
            if item['positive']:
                positives.append(name)
            if name in focused:
                require(ok and (point>0 if index<2 else point<0), 'focal direction')
                if index==2:
                    require((high<0)==(name=='h100k5'), 'upper endpoint interpretation')
                focal.append([name,title,sizes[index],fmt(point,6),fmt(low,6),fmt(high,6),
                              len(item['omit_positive_fixed_width'])])
        require(positives==data['positive'][label]==(focused if index<2 else []),'retained bounds')
        summary.append([title,f'{pairs:,}',above,supported,len(positives),negative])
    require(summary[1][1]==format(counts['historical_with_input'],',') and
            summary[2][1]==format(counts['directed_pairs'],',') and
            counts['directed_pairs']*2==counts['coordinates'], 'pair totals')
    macros = dict(Candidates=len(arms), Controls=counts['policies']-1, Policies=counts['policies'],
                  First=fmt(cal['restricted'],6), Critical=fmt(cal['critical'],6),
                  Increased=format(cal['increased'],','), Coordinates=format(counts['coordinates'],','),
                  Fixed=summary[1][4], Matched=summary[-1][3], Positive=summary[-1][2],
                  Negative=summary[-1][5], Uncertain=len(arms)-summary[-1][3])
    for arm, label in [('h100k5','Interval'),('n100k5','Median')]:
        for panel, suffix in [('expanded','Prior'),('common','All')]:
            macros[label+suffix] = fmt(by[arm][panel]['point'],6)
    files = {'r30_summary.tex':table(summary),'r30_focus.tex':table(focal)}
    return files, {'Common'+k:v for k,v in macros.items()}


def append(macros, load, ledger):
    review_hash('r30')
    spec, link, rec, data = [load('r30',k) for k in ('protocol','bindings','receipt','result')]
    proof = rec['proof']
    require(ledger['r30','protocol'][1:]==(rec['protocol_commit'],proof['protocol'])
            and ledger['r30','bindings'][1:]==(rec['bindings_commit'],proof['plan'])
            and ledger['r30','result'][2]==proof['payload']
            and link['design_revision']==proof['revision']==rec['protocol_commit']
            and link['protocol']==proof['protocol']==data['protocol'] and link['extra']==proof['extra']
            and data['plan']==proof['plan'] and data['parent']==link['parent']
            and data['weights']==link['weights']==proof['weights']==spec['weights'], 'two-stage lock')
    transport = load('primary_reduction','transport')
    require(ledger['primary_reduction','transport'][1:]==(rec['transport_commit'],rec['transport'])
            and rec['remote']['ref']==transport['plans']['r30']['ref'] and rec['remote']['private']
            and not rec['remote']['internet'] and rec['stage']==load('r29','receipts')['prior_stage']
            and rec['stage']['manifest']==spec['clean_manifest']==proof['meta'], 'R30 packet')
    for tag,digest in link['reviews'].items():
        require(review_hash(tag)==digest, 'prior review')
    for tag,group in {**spec['history'],**spec['studies_parent'],**link['parent']}.items():
        for key,h in group.items():
            if (tag,key) not in ledger:
                load(tag,key)
            require(ledger[tag,key][2]==h, 'parent binding')
    files, values = summarize(spec,data)
    raw = export(data)
    require(raw==git('show','HEAD:'+str(DATA/'r30/projection.csv')), 'projection file')
    require(not values.keys()&macros.keys(), 'macro collision')
    macros.update(values)
    files['r30_projection.csv'] = raw.decode()
    return files


def export(result):
    stream=io.StringIO()
    writer=None
    for row in sorted(result['cases'],key=lambda c:(c['study'],c['arm'])):
        for panel,n in zip(PANELS,row['counts'],strict=True):
            v=row[panel]
            r=v['region']
            fields=dict(study=row['study'],candidate=row['arm'],panel=panel,controls=n,
                        point=v['point'],possible=r['possible'],guaranteed=r['guaranteed'],
                        lower=r['lower'],upper=r['upper'],positive=v['positive'],
                        undefined_omissions=v['omit'].count(None),
                        positive_omissions_fixed_width=len(v['omit_positive_fixed_width']),
                        lp_error=v['lp_error'],critical=result['calibration']['critical'],
                        loss_reason=result['reasons'].get(row['arm'],'') if panel=='common' else '')
            if writer is None:
                writer=csv.DictWriter(stream,fieldnames=list(fields),lineterminator='\n')
                writer.writeheader()
            writer.writerow(fields)
    return stream.getvalue().encode()
