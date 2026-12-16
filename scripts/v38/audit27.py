"""Check identity and metadata against the frozen R25 report. No host estimation."""
import math
import re
from . import round27 as run
from .audit import require
from .common import read
from .screen_offline import preserve


def finite(v):
    return type(v) in (int,float) and math.isfinite(v)


def check_projection(row,earlier,limits):
    region=row['region']
    lower,upper=region['lower'],region['upper']
    require(type(region['guaranteed']) is bool and type(region['possible']) is bool,'support type')
    require(finite(lower) if region['possible'] else lower is None,'possible match')
    require(finite(upper) if region['guaranteed'] else upper is None,'guaranteed match')
    require(finite(row['lp_error']) and 0<=row['lp_error']<=limits['lp_tolerance'],'linear programs')
    require(len(row['omit'])==len(earlier['omit'])==80,'omission count')
    for a,b in zip([row['point'],*row['omit']],[earlier['estimate'],*earlier['omit']],strict=True):
        require(a is None if b is None else finite(a) and abs(a-b)<=limits['point_tolerance'],'point parity')
    if row['point'] is not None:
        require(region['possible'] and row['point']>=lower-limits['point_tolerance'],'lower containment')
    if region['guaranteed']:
        require(region['possible'] and row['point'] is not None and row['point']<=upper+limits['point_tolerance'],
                'upper containment')
    require(row['positive'] is (region['guaranteed'] and lower>0),'direction')
    indices=row['omit_positive_fixed_width']
    require(indices==sorted(set(indices)) and all(type(i) is int and 0<=i<80 and
            finite(row['omit'][i]) and row['omit'][i]>0 for i in indices),'omission flags')


def verify_result(data,spec):
    for k in ('stage','decision','parent','weights'):
        require(data[k]==spec[k],k)
    require(data['stage']=='projected_matched_region' and data['passed'] is True and data['constructed']==18,
            'technical checks')
    require(data['decision']==dict(status='diagnostic_only',eligible=[],proposed=None),'decision')
    require((data['draws'],data['seed'],data['sources'],data['clips'],data['new_variants'])==(10000,42,80,560,0),
            'scope')
    calibration=data['calibration']
    require(finite(calibration['critical']) and calibration['critical']>0 and 9500<=calibration['within']<=10000
            and 0<=calibration['floored']<=spec['counting']['coordinates']
            and re.fullmatch('[0-9a-f]{64}',calibration['draws_sha256']),'common calibration')
    history=read(run.old.RUN/'result.json')
    cases={(c['study'],c['arm']):c for c in history['cases']}
    seen=set()
    positive=[]
    for row in data['cases']:
        tag=row['study'],row['arm']
        require(tag in cases and tag not in seen,'parent case')
        seen.add(tag)
        old=cases[tag]
        require(row['controls']==old['controls']+1==len(spec['studies'][tag[0]]['controls'])+1,'controls')
        for key in ('base','expanded'):
            check_projection(row[key],old[key],spec['technical'])
        for key in ('lower','upper'):
            a=row['base']['region'][key]
            b=row['expanded']['region'][key]
            require(a is None or (finite(b) and b<=a+1e-9),'nested panels')
        if row['expanded']['positive']:
            positive.append(row['arm'])
    require(seen==set(cases) and len(seen)==37 and sum(c['controls'] for c in data['cases'])==3694,'all cases')
    require(data['positive']==sorted(positive),'positive list')
    lost=sorted(set(spec['original_positive'])-set(positive))
    require(data['lost']==lost and data['sensitivity'] is bool(lost),'loss list')


if __name__=='__main__':
    preserve(run,verify_result)
