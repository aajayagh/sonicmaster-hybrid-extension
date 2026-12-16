"""Verify metadata and consistency of the R25 report. Do not re-score on the host."""
import math
from . import round25 as run
from .audit import require
from .common import read
from .screen_offline import preserve


def limits(ci,defined):
    if defined:
        require(ci is not None and len(ci)==2 and ci[0]<=ci[1] and all(map(math.isfinite,ci)),
                'invalid interval')
    else:
        require(ci is None,'interval without support')


def check_match(row,names,tol):
    n=row['valid_draws']
    require(0<=n<=10000 and row['undefined']==10000-n and len(row['omit'])==80,'support')
    limits(row['conditional_ci95'],n>0)
    defined=row['estimate'] is not None
    require(row['supported'] is (defined and n>=9500),'support flag')
    require(math.isfinite(row['conservative_lower']) and math.isfinite(row['pq']),'nonfinite')
    require(all(x is None or math.isfinite(x) for x in row['omit']),'omission')
    if defined:
        m=row['mixture']
        require(math.isfinite(row['estimate']) and 0<=row['hull_error']<=tol,'verification')
        require({m['left'],m['right']}<=set(names) and m['left']!=m['right'] and
                0<=m['prob_right']<=1,'mixture')
    else:
        require(row['mixture'] is None and row['hull_error'] is None,'unsupported point')
    return row['supported'] and row['conservative_lower']>0


def check_case(row,group,old,tol):
    name=row['arm']
    controls=group['controls']
    require(name in group['candidates'] and name not in controls and 'X' not in controls and
            row['controls']==len(controls) and 0<=row['max_drift']<=tol,'panel membership')
    a,b=row['base'],row['expanded']
    before=check_match(a,controls,tol)
    after=check_match(b,[*controls,'X'],tol)
    past=old['matched'][name]['simple']
    require(past['supported']==a['supported'] and past['valid_draws']==a['valid_draws'] and
            abs(past['conservative_lower']-a['conservative_lower'])<=tol,'prior support')
    require(a['pq']==b['pq'] and a['valid_draws']==row['common_draws'] and
            0<=row['tightened']<=row['common_draws'] and
            0<=row['extra_support']==b['valid_draws']-a['valid_draws'],'common support')
    limits(row['change_ci95'],row['common_draws']>0)
    if row['change_ci95'] is not None:
        require(row['change_ci95'][1]<=0,'weaker control')
    if a['estimate'] is None:
        require(row['change'] is None,'new support is not a change')
    else:
        require(b['estimate'] is not None and row['change']<=0 and
                abs(b['estimate']-a['estimate']-row['change'])<=tol,'sign')
    pairs=list(zip(a['omit'],b['omit'],strict=True))
    require(all(x is None or (y is not None and y<=x+tol) for x,y in pairs) and
            row['extra_omissions']==sum(x is None and y is not None for x,y in pairs),'omission support')
    gate=old['gates'][name]['passed']
    require(row['engineering'] is gate and row['cleared_before'] is before and row['cleared_after'] is after
            and row['joint_before'] is (gate and before) and row['joint_after'] is (gate and after),'flags')


def verify_result(data,spec):
    require(data['stage']==spec['stage']=='input_reference_sensitivity' and
            data['parent']==spec['parent'] and data['protocol']==run.PROOF,'registration')
    require(data['decision']==spec['decision']==dict(status='diagnostic_only',eligible=[],proposed=None) and
            data['new_variants']==0 and data['prior_policy_count']==179 and data['old_reference_added']=='X'
            and data['passed'] is data['constructed'] is True,'scope')
    require(data['seed']==42 and data['draws']==10000 and data['weights']==spec['weights'] and
            (data['sources'],data['clips'])==(80,560),'draws and coverage')
    require(set(data['systems'])==set(data['gates'])=={'A0','M0','X'} and
            set(data['contrasts'])=={'A0','M0'} and len(data['input_omissions'])==80,'anchors')
    require(set(data['input_guards'])==set(spec['guard_order']) and
            all([g['n'],g['sources']]==spec['guard_support'][k] and g['eligible']==(g['n']>=10)
                and len(g['leave_source_out'])==g['sources'] for k,g in data['input_guards'].items()),
            'attribute coverage')
    for comp in data['contrasts'].values():
        require(set(comp)=={'pq','ssim','kl1000','fad_clap'},'metrics')
        for k,item in comp.items():
            require(item['valid_draws']==10000 and item['omissions']==80 and
                    item['omit_min']<=item['omit_max'] and math.isfinite(item['estimate']),'paired coverage')
            limits(item['ci95'],item['ci95'] is not None)
            if k=='fad_clap':
                limits(item['paired_percentile_ci95'],True)
    cases=data['cases']
    order=[(k,a) for k,v in spec['studies'].items() for a in v['candidates']]
    require(len(order)==37 and [(r['study'],r['arm']) for r in cases]==order,'case roster')
    for study,group in spec['studies'].items():
        old=read(run.RUN.parent/study/'result.json')
        for row in cases:
            if row['study']==study:
                check_case(row,group,old,spec['tolerances']['matched'])
    before=[v['arm'] for v in cases if v['cleared_before']]
    after=[v['arm'] for v in cases if v['cleared_after']]
    require(sorted(before)==spec['original_positive'] and sum(v['engineering'] for v in cases)==28 and
            not any(v['joint_before'] for v in cases),'historical decision')
    require(data['lost']==[x for x in before if x not in after] and
            data['gained']==[x for x in after if x not in before] and
            data['counterfactual_joint']==[v['arm'] for v in cases if v['joint_after']] and
            data['sensitivity'] is bool(data['lost']),'diagnostic decision')


if __name__=='__main__':
    preserve(run,verify_result)
