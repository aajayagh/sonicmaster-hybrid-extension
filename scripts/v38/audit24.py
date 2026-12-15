"""Verify R24's declared domain, paired estimands, decision and receipt."""
from . import round24
from .audit import require
from .audit22 import verify_interval
from .common import digest, read
from .screen_offline import preserve


def positive(row):
    return (not row['constant'] and row['ci95'] is not None and
            row['ci95'][0] > 0 and row['omit_min'] > 0)


def check_stat(item, fraction):
    verify_interval(item,80,fraction)
    require(0<=item['omit_nonpositive']<=80 and
            (item['omit_nonpositive']==0)==(item['omit_min']>0) and
            (item['omit_nonpositive']==80)==(item['omit_max']<=0),'omission signs')
    require(0<=item['less']<=10000 and 0<=item['ties']<=10000-item['less'],'ranks')
    require(0<item['denominator']<=560**2 and
            abs(item['numerator'])<=item['denominator'],'ratio')
    require(item['estimate']==item['numerator']/item['denominator'],'point mismatch')
    numbers=[item['estimate'],item['omit_min'],item['omit_max'],*(item['ci95'] or [])]
    require(all(-1<=x<=1 for x in numbers),'contrast domain')


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='within_recording_stereo' and
            data['protocol']==round24.PROOF and data['parent']==spec['parent'],'registration')
    require(data['decision']==spec['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
            and data['new_variants']==0 and data['passed'] is True and data['constructed'] is True,'scope')
    require(data['weights']==spec['weights'] and data['seed']==42 and data['draws']==10000,'bootstrap')
    domain=data['domain']
    common=domain['both']
    require(domain['sources']==80 and domain['clips']==560 and domain['tagged']==81 and
            domain['other']==479 and common>=10 and common+domain['only_tagged']==47 and
            domain['only_other']==33 and domain['paired_clips']==7*common and
            6*common<=domain['discordant_pairs']<=12*common,'source domain')
    require(data['pair']==spec['pair']==['e100k5','power17'] and len(data['cases'])==2,'case identity')
    for case,epsilon,anchor in zip(data['cases'],spec['margins'],spec['anchors'],strict=True):
        require(case['margin']==epsilon and 0<=case['max_drift']<=1e-12,'comparison tolerance')
        require(case['tagged_hits']==anchor['tagged'] and case['other_hits']<=479 and
                case['tagged_hits']+case['other_hits']==case['total_hits'] and
                anchor['total'] in (None,case['total_hits']),'R22 correspondence')
        items=case['estimates']
        require(set(items)=={'pooled_tagged','pooled_other','pooled_gap','paired_tagged','paired_other',
                             'paired_gap','pair_weighted_gap'},'estimands')
        for key,row in items.items():
            check_stat(row,not key.endswith('gap'))
        for side in ('tagged','other'):
            require(items['pooled_'+side]['numerator']==case[side+'_hits'] and
                    items['pooled_'+side]['denominator']==domain[side],'hit count')
        for panel in ('pooled','paired'):
            gap=items[panel+'_gap']['estimate']
            delta=items[panel+'_tagged']['estimate']-items[panel+'_other']['estimate']
            require(abs(gap-delta)<=1e-12,'contrast sign')
        require(items['paired_gap']['denominator']==420*common and
                items['pair_weighted_gap']['denominator']==domain['discordant_pairs'],'within weights')
    primary,secondary=data['cases']
    require(all(secondary[k]<=primary[k] for k in ('tagged_hits','other_hits','total_hits')),'nested events')
    support=positive(primary['estimates']['paired_gap'])
    stable=support and positive(secondary['estimates']['paired_gap'])
    require(support is data['primary_supported'] and stable is data['stable_at_margin'],'scope of claim')
    return True


if __name__=='__main__':
    require(read(round24.OUT/'proof.json')['weights']==read(round24.RUN/'protocol.json')['weights'],'draw hash')
    preserve(round24,verify_result)
    print('Verified R24',digest(round24.RUN/'result.json'))
