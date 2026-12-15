"""Apply only the preregistered secondary interpretation criteria to audited R17 intervals."""
from math import isfinite


def supports(row, sign):
    if sign not in ('negative','positive'):
        raise ValueError('Unknown direction')
    span=row['ci95']
    if span is None:
        return False
    if len(span)!=2 or not all(isfinite(v) for v in span) or span[0]>span[1]:
        raise ValueError('Invalid interval')
    return span[0]>0 if sign=='positive' else span[1]<0


def assessments(record):
    if record['version']!='r17' or not record['technical']['passed']:
        raise ValueError('Need technically accepted R17 evidence')
    stereo=record['spatial']['stereo']
    if (stereo['sources'],stereo['clips'])!=(47,81):
        raise ValueError('Wrong stereo subset')
    rows=stereo['summaries']
    conditions={'excess_loss':'positive','raw_f_minus_p':'negative','b100k5_error_vs_g':'negative'}
    observed={}
    for key,sign in conditions.items():
        item=rows[key]
        if item['omissions']!=stereo['sources'] or item['valid_draws']!=10000:
            raise ValueError('Incomplete spatial sensitivity')
        observed[key]=supports(item,sign)
    paired=record['paired_contrasts']['e100k5_minus_b100k5']['ssim']
    if paired['valid_draws']!=10000:
        raise ValueError('Incomplete paired contrast')
    return {'components':observed,
            'consistent_with_cancellation':all(observed.values()),
            'power_pooling_support':('e100k5' in record['decision']['eligible'] and supports(paired,'positive'))}
