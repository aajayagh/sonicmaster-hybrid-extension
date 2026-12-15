"""Frozen control routing, independent of the number of clips.

Only the cohort-relative R1 rank uses the supplied, precommitted order keys.
No targets, historical masks, benchmark scores, or degradation labels enter this API.
"""
from pathlib import Path

import numpy as np
from scipy.special import expit

from .method07 import route as structural
from .method10 import predict


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def cues(u,d,change):
    require(Path('/kaggle/working').is_dir(),'private Kaggle execution only')
    u,d,change=(np.asarray(z,np.float64) for z in (u,d,change))
    require(u.ndim==1 and len(u)>0 and d.shape==u.shape==change.shape,'invalid feature length')
    require(np.isfinite([u,d,change]).all() and ((0<=u)&(u<=1)).all() and (d>=0).all(),
            'feature range')
    return u,d,change


def linear_inputs(raw,coefs):
    raw=np.asarray(raw,dtype=np.float64)
    require(raw.ndim==2 and raw.shape[1]==30 and np.isfinite(raw).all(),'expected M3 features')
    values={}
    for name,part in [('R0',raw[:,:2]),('R1',raw[:,2:])]:
        item=coefs[name]
        z=(part-np.asarray(item['mean']))/np.asarray(item['scale'])
        pred=z@np.asarray(item['coef'])+item['intercept']
        prob=expit(z@np.asarray(item['log_coef'])+item['log_bias'])
        require(np.isfinite([pred,prob]).all(),'invalid prediction')
        values[name]=(pred,prob)
    return values


def select_risk(u,order,predictions,coefs):
    require(len(order)==len(u) and len(set(order))==len(order),'one distinct order key per clip')
    require(all(isinstance(v,str) and v for v in order),'nonempty keys')
    decisions={}
    for name in ('R0','R1'):
        score=predictions[name][0]
        require(score.shape==u.shape and np.isfinite(score).all(),'incomplete risk vector')
        decisions[name+'_train']=score<=coefs[name]['score80']
    # The old algorithm performed a stable sort on a canonical roster. Make
    # the secondary key explicit so rearranging batches cannot break ties.
    ranking=np.lexsort((np.asarray(order),predictions['R1'][0]))
    mask=np.zeros(len(u),dtype=bool)
    mask[ranking[:int(np.count_nonzero(u<.5))]]=True
    decisions['R1_matched']=mask
    return decisions


def modulation(u,change,cuts):
    shift=1-10**(-np.maximum(change,0.)/10)
    reverse=1-10**(-np.maximum(-change,0.)/10)
    combined=1-(1-u)*(1-shift)
    inverse=1-(1-u)*(1-reverse)
    rules={}
    for t in cuts:
        for code,risk in [('m',combined),('h',shift),('b',np.maximum(u,shift)),('n',inverse)]:
            rules[f'{code}{t}k5']=(risk<t/100,'k05')
        rules[f'm{t}k0']=(combined<t/100,'M0')
    return rules


def local_rules(u,d,change,p0,p1,trees,settings):
    """All decisions other than the six legacy M3 assignments."""
    u,d,change=cues(u,d,change)
    rules=structural(u,d,settings['r07'])
    def add(k,value):
        require(k not in rules,'duplicate rule')
        mask,target=value
        mask=np.asarray(mask)
        require(mask.shape==u.shape and mask.dtype==np.bool_,'non-Boolean or incomplete decision')
        rules[k]=(mask,target)
    for k,v in modulation(u,change,settings['r08']['risk_cutoffs_percent']).items():
        add(k,v)
    x=np.column_stack([u,p0,p1])
    require(x.shape==(len(u),3) and np.isfinite(x).all() and (x>=0).all() and (x<=1).all(),
            'risk domain')
    for k,v in predict(x,trees,settings['r10']).items():
        add(k,v)
    for run in ('r11','r13','r15'):
        r=settings[run]
        for code,target in r['modes'].items():
            for t in r['cutoffs']:
                add(f'{code}{t}k5',(u<t/100,target))
    require(len(rules)==133,'local rule roster')
    return rules


def decisions(order,u,d,change,raw,coefs,trees,settings):
    u,d,change=cues(u,d,change)
    predicted=linear_inputs(raw,coefs)
    legacy=select_risk(u,order,predicted,coefs)
    rules=local_rules(u,d,change,predicted['R0'][1],predicted['R1'][1],trees,settings)
    for name,mode in legacy.items():
        for k,target in ((0,'M0'),(5,'k05')):
            rules[f'{name}_k{k}']=(mode,target)
    require(len(rules)==139,'complete decision roster')
    return rules
