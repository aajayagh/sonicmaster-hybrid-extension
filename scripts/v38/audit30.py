"""Read-only consistency checks on frozen historical estimates and private CPU outputs."""
import re

from . import round30 as run
from .audit import require
from .audit27 import check_projection,finite
from .common import digest,read
from .screen_offline import preserve

PANELS=('original','expanded','common')


def reference(tag,q,source_ids):
    keys=[str(i) for i in range(80)] if tag in ('r26','r28','r29') else source_ids
    rows=q['leave_source_out']
    require(len(keys)==len(set(keys))==80 and set(rows)==set(keys),'source order')
    return dict(estimate=q['estimate'],omit=[rows[k] for k in keys])


def nested(small,large,tol):
    for k in ('possible','guaranteed'):
        require(not small['region'][k] or large['region'][k],'lost support at fixed width')
    for k in ('lower','upper'):
        a,b=small['region'][k],large['region'][k]
        require(a is None or (finite(b) and b<=a+tol),'endpoint increased with more controls')
    for x,y in zip([small['point'],*small['omit']],[large['point'],*large['omit']],strict=True):
        require(x is None or (finite(y) and y<=x+tol),'gap increased with more controls')


def wider(old,new,tol):
    a,b=old['region'],new['region']
    require(not a['possible'] or b['possible'],'wider box removed possibility')
    require(not b['guaranteed'] or a['guaranteed'],'wider box created guarantee')
    if a['possible']:
        require(b['lower']<=a['lower']+tol,'lower endpoint increased with wider box')
    if b['guaranteed']:
        require(a['upper']<=b['upper']+tol,'upper endpoint decreased with wider box')


def validate_panel(v,technical,prior=None):
    # A new panel has no historical target. Only check its support, containment,
    # signs, finiteness and indexing here. Its independent LP runs on Kaggle.
    require(len(v['omit'])==80 and all(x is None or finite(x) for x in [v['point'],*v['omit']]),
            'nonfinite gap')
    if prior is None:
        prior=dict(estimate=v['point'],omit=v['omit'])
    check_projection(v,prior,technical)
    r=v['region']
    if r['guaranteed']:
        require(r['lower']<=r['upper']+technical['point_tolerance'],'reversed interval')


def check_calibration(c,cfg):
    ref=cfg['reference']
    require(c['restricted_pairs']==ref['pairs']==3694 and finite(c['restricted']) and
            abs(c['restricted']-ref['critical'])<=ref['tolerance'],'R27 maximum mismatch')
    require(finite(c['critical']) and c['critical']>=c['restricted']>0 and
            re.fullmatch('[0-9a-f]{64}',c['draws_sha256']),'full maximum')
    for k,lo,hi in (('within',9501,10000),('floored',0,16548),('increased',0,10000)):
        require(type(c[k]) is int and lo<=c[k]<=hi,'calibration count '+k)


def check_losses(data,focus):
    by={v['arm']:v for v in data['cases']}
    require(len(by)==len(data['cases']) and set(focus)<=set(by),'focus identity')
    positive={k:sorted(a for a,v in by.items() if v[k]['positive']) for k in PANELS}
    require(positive==data['positive'],'positive lists')
    lost=sorted(set(focus)-set(positive['common']))
    reasons={k:('sign' if by[k]['common']['region']['guaranteed'] else 'support') for k in lost}
    require(data['lost']==lost and data['reasons']==reasons and data['sensitivity'] is bool(lost),
            'hypothesis or reason')


def verify_result(data,cfg):
    binding=read(run.BIND)
    require(digest(run.BIND)==data['plan'] and binding['parent']==data['parent'] and
            data['protocol']==binding['protocol']==run.PROOF,'provenance')
    require(data['stage']==cfg['stage']=='joint_frontier' and data['passed'] is True and
            data['constructed']==cfg['technical']['constructed']==18,'worker')
    require(data['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
            and data['new_variants']==0,'scope')
    require(data['weights']==binding['weights']==cfg['weights'] and
            (data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42),'resampling')
    require(set(data['errors'])==set(run.PAIR) and all(finite(x) and 0<=x<=cfg['tolerances'][k]
            for k,x in data['errors'].items()),'point drift')
    check_calibration(data['calibration'],cfg)
    sources=run.order(run.index())
    prior={(v['study'],v['arm']):v for v in read(run.RUN.parent/'r25/result.json')['cases']}
    old={(v['study'],v['arm']):v for v in read(run.RUN.parent/'r27/result.json')['cases']}
    require(set(prior)==set(old) and len(prior)==37,'old family')
    rows={(v['study'],v['arm']):v for v in data['cases']}
    expected={(k,a) for k,t in cfg['studies'].items() for a in t['candidates']}
    require(set(rows)==expected and len(rows)==len(data['cases'])==42,'complete family')
    technical=cfg['technical']
    tol=technical['point_tolerance']
    for tag,trial in cfg['studies'].items():
        study=read(run.RUN.parent/tag/'result.json')
        controls=set(trial['controls'])
        for arm in trial['candidates']:
            key=tag,arm
            v=rows[key]
            require(v['counts']==[len(controls),len(controls|{'X'}),197],'comparison count')
            original=reference(tag,study['matched'][arm]['simple'],sources)
            validate_panel(v['original'],technical,original)
            validate_panel(v['expanded'],technical,prior[key]['expanded'] if key in prior else None)
            validate_panel(v['common'],technical)
            if key in prior:
                validate_panel(v['original'],technical,prior[key]['base'])
                wider(old[key]['base'],v['original'],tol)
                wider(old[key]['expanded'],v['expanded'],tol)
            if 'X' in controls:
                require(v['original']==v['expanded'],'duplicate X')
            nested(v['original'],v['expanded'],tol)
            nested(v['expanded'],v['common'],tol)
    require(sum(v['counts'][1] for v in rows.values())==4622 and
            sum(v['counts'][2] for v in rows.values())==8274,'total comparisons')
    check_losses(data,cfg['focus'])


if __name__=='__main__':
    preserve(run,verify_result)
