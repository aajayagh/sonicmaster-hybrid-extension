"""R25. Add the already evaluated degraded input to each previously registered comparison. Private CPU only."""
from itertools import combinations
from pathlib import Path
import hashlib
import time
import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v36.summarize_scores import GUARDS
from scripts.v37.frozen_stats import draw_weights, interval, PooledFAD
from scripts.v37.paired import guard
from .method07 import route as structure
from .method08 import route as modulation
from .worker import load, sha, ROOT, OUTPUT, save
from .summary import flags, match, checks

B=10000
PAIR=('pq','ssim')
RANK=('X','A0','M0')


def array(path):
    return np.load(path,allow_pickle=False)


def routes(cue):
    u=np.asarray(cue['utility'])
    f=cue['fields']
    choices=structure(u,np.asarray(cue['structure']),f['r07'])
    def add(k,mask,arm):
        assert k not in choices and mask.shape==(560,) and mask.dtype==np.bool_
        choices[k]=(mask,arm)
    for k,(mask,role) in modulation(u,np.asarray(cue['modulation']),f['r08']).items():
        add(k,mask,role)
    for k,(mask,role) in cue['risk'].items():
        add(k,np.asarray(mask),role)
    for run in ('r11','r13','r15'):
        for tag,role in f[run]['modes'].items():
            for cut in f[run]['cutoffs']:
                add(f'{tag}{cut}k5',u<cut/100,role)
    assert {k:v[1] for k,v in choices.items()}==cue['targets'] and len(choices)==139
    assert all(v[1] not in ('X','A0') for v in choices.values())
    return choices


def pooled(folder,w):
    out={k:np.full(len(w),np.nan) for k in ('A0','M0')}
    seen=np.zeros(len(w),dtype=int)
    for i in range(8):
        idx=array(folder/f'part{i}-indices.bin')
        expected=([0] if i==0 else [])+list(range(1250*i+1,1250*(i+1)+1))
        if i==7:
            expected+=list(range(B+1,len(w)))
        assert idx.ndim==1 and idx.dtype.kind in 'iu' and idx.tolist()==expected
        seen[idx]+=1
        for k,v in out.items():
            old=array(folder/f'part{i}-{k}.bin')
            assert old.shape==idx.shape
            v[idx]=old
    assert (seen==1).all()
    clean,original=[array(folder/(s+'25.bin')) for s in ('clean','input')]
    assert clean.shape==original.shape==(560,512) and np.isfinite([clean,original]).all()
    pooled_input=PooledFAD(clean,original)
    out['X']=np.asarray([pooled_input(row) for row in w])
    assert all(np.isfinite(v).all() and (v>=0).all() for v in out.values())
    return out


def paired(a,b,n,g):
    answer={}
    for k in ('pq','ssim','kl1000','fad_clap'):
        diff=a[k]-b[k]
        item=interval(diff,n,g,k=='fad_clap')
        assert item['valid_draws']==B
        if k=='fad_clap':
            item['paired_percentile_ci95']=np.quantile(diff[1:B+1],[.025,.975]).tolist()
        jack=diff[B+1:B+1+n]
        item.update(omit_min=float(jack.min()),omit_max=float(jack.max()),omissions=int(len(jack)))
        answer[k]=item
    return answer


def chord(x,a,b):
    lo,hi=a['pq'],b['pq']
    valid=(x>=np.minimum(lo,hi)) & (x<=np.maximum(lo,hi))
    fraction=np.divide(x-lo,hi-lo,out=(b['ssim']>a['ssim']).astype(float),where=hi!=lo)
    level=(1.-fraction)*a['ssim']+fraction*b['ssim']
    return valid,level,fraction


def result(x,y,best,m,mixture,n):
    ok=np.isfinite(best)
    diff=y-best
    point=float(diff[0]) if ok[0] else None
    mask=ok[1:B+1]
    conditional=diff[1:B+1][mask]
    bound=np.quantile(np.where(mask,diff[1:B+1],-2.),.025/m)
    valid=len(conditional)
    omit=[float(diff[i]) if ok[i] else None for i in range(B+1,B+n+1)]
    assert len(omit)==n
    return dict(pq=float(x[0]),estimate=point,mixture=mixture,
                conditional_ci95=np.quantile(conditional,[.025,.975]).tolist() if valid else None,
                conservative_lower=float(bound),valid_draws=valid,undefined=B-valid,
                supported=point is not None and valid>=9500,omit=omit)


def passed(item):
    return item['supported'] and item['conservative_lower']>0


def hull_point(scores,controls,pq):
    """Independent upper boundary at one PQ, without scanning all pairs."""
    levels={}
    for role in controls:
        x,y=(float(scores[role][field][0]) for field in PAIR)
        levels[x]=max(levels.get(x,-np.inf),y)
    xs=sorted(levels)
    if pq<xs[0] or pq>xs[-1]:
        return None
    chain=[]
    for x in xs:
        y=levels[x]
        while len(chain)>=2:
            (a,b),(c,d)=chain[-2:]
            if (d-b)*(x-c)>(y-d)*(c-a):
                break
            chain.pop()
        chain.append((x,y))
    if pq==chain[0][0]:
        return chain[0][1]
    for (a,b),(c,d) in zip(chain,chain[1:]):
        if a<pq<=c:
            return b+(pq-a)*(d-b)/(c-a)
    raise AssertionError('Missing matched segment')


def confirm_point(scores,controls,item,y,tol):
    level=hull_point(scores,controls,item['pq'])
    if item['estimate'] is None:
        assert level is None and item['mixture'] is None
        return None
    row=item['mixture']
    assert row['left'] in controls and row['right'] in controls and row['left']!=row['right']
    assert 0<=row['prob_right']<=1 and level is not None
    drift=abs(y-level-item['estimate'])
    assert drift<=tol
    return float(drift)


def compare(name,controls,scores,count,n,old,tol):
    assert name not in controls and 'X' not in controls and {'A0','M0'}<=set(controls)
    assert len(controls)==len(set(controls)) and count>0
    x,y=[scores[name][k] for k in PAIR]
    best=np.full(x.shape,-np.inf)
    mixture=None
    def scan(pairs):
        nonlocal mixture
        for left,right in pairs:
            valid,level,fraction=chord(x,scores[left],scores[right])
            take=valid & (level>best)
            if take[0]:
                mixture=dict(left=left,right=right,prob_right=float(fraction[0]))
            best[take]=level[take]
        return result(x,y,best,count,mixture,n)
    base=scan(combinations(controls,2))
    drift=[]
    def same(a,b):
        if a is None or b is None:
            assert a is b
        elif isinstance(a,list):
            assert len(a)==len(b)
            for p,q in zip(a,b,strict=True):
                same(p,q)
        else:
            assert np.isfinite([a,b]).all()
            drift.append(abs(a-b))
    for key in ('estimate','conditional_ci95','conservative_lower','omit'):
        same(base[key],old[key])
    assert base['valid_draws']==old['valid_draws'] and base['supported']==old['supported']
    assert passed(base)==passed(old) and max(drift)<=tol
    prior=best.copy()
    plus=scan((v,'X') for v in controls)
    base['hull_error']=confirm_point(scores,controls,base,float(y[0]),tol)
    plus['hull_error']=confirm_point(scores,[*controls,'X'],plus,float(y[0]),tol)
    assert np.all(best>=prior) and plus['valid_draws']>=base['valid_draws']
    # Only comparable draws enter the change interval. Extra support is tabulated separately.
    available=np.isfinite(prior)
    common=available[1:B+1]
    delta=prior[1:B+1][common]-best[1:B+1][common]
    assert len(delta)==base['valid_draws'] and np.all(delta<=0)
    effect=float(prior[0]-best[0]) if available[0] else None
    if effect is not None:
        assert abs((plus['estimate']-base['estimate'])-effect)<=tol
    supported_change=available[B+1:B+n+1]
    extra_omit=int((~supported_change & np.isfinite(best[B+1:B+n+1])).sum())
    assert not any(u is not None and (v is None or v>u+tol)
                   for u,v in zip(base['omit'],plus['omit'],strict=True))
    return dict(arm=name,controls=len(controls),base=base,expanded=plus,extra_omissions=extra_omit,
                engineering=old['passed'],cleared_before=passed(base),cleared_after=passed(plus),
                joint_before=passed(base) and old['passed'],joint_after=passed(plus) and old['passed'],
                change=effect,common_draws=len(delta),
                change_ci95=np.quantile(delta,[.025,.975]).tolist() if len(delta) else None,
                extra_support=plus['valid_draws']-base['valid_draws'],
                tightened=int((delta<0).sum()),max_drift=float(max(drift)))


def constructed():
    checks()
    def row(p,s):
        return dict(pq=np.full(10101,p),ssim=np.full(10101,s))
    table={'A0':row(1.,.3),'M0':row(2.,.5),'candidate':row(1.5,.6),'X':row(1.5,.7)}
    def trial():
        m=match('candidate',['A0','M0'],table,list(range(80)),1)
        m.update(omit=list(m['leave_source_out'].values()),passed=True)
        out=compare('candidate',['A0','M0'],table,1,80,m,1e-12)
        extra=match('candidate',['A0','M0','X'],table,list(range(80)),1)
        for field in ('valid_draws','conservative_lower','estimate','mixture','supported','conditional_ci95'):
            assert extra[field]==out['expanded'][field]
        return out
    v=trial()
    assert v['cleared_before'] and not v['cleared_after'] and v['change']<0
    table['X']=row(2.,.2)
    assert trial()['change']==0
    table['candidate']=row(.5,.8)
    table['X']=row(.5,.4)
    v=trial()
    assert v['change'] is None and v['extra_support']==B and v['cleared_after']
    table['X']=row(1.,.9)
    v=trial()
    assert v['expanded']['estimate'] is None and v['change_ci95'] is None
    table['M0']=row(1.,.6)
    table['candidate']=row(1.,.8)
    assert trial()['change']<0  # All controls at the same PQ.
    table['candidate']['pq'][1:102]=1.5
    table['X']=row(2.,.1)
    v=trial()
    assert v['extra_support']==101 and v['change']==0 and v['cleared_after']
    return True


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r25') and OUTPUT.is_dir()
    spec,lock=load('screen.json'),load('binding.json')
    assert spec['id']=='r25' and sha('screen.json')==lock['protocol']
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['clean_manifest']==sha('plans.json') and spec['stats']['seed']==42 and spec['stats']['draws']==B
    manifest,=ROOT.rglob('r25-index.json')
    assert sha(manifest)==spec['clean_manifest'] and manifest.read_bytes()==Path('plans.json').read_bytes()
    info=load(manifest)
    folder=manifest.parent
    assert info['provenance']['rounds']==spec['parent']
    assert len(info['files'])==29 and all(sha(folder/k)==v for k,v in info['files'].items())
    assert constructed()
    choices=routes(load(folder/'decisions25.bin'))
    data=load(folder/'scores25.bin')
    src=np.asarray(data['sources'],dtype=int)
    assert np.array_equal(src,np.repeat(np.arange(80),7)) and len(data['tags'])==560
    assert set(choices)==set(spec['routed']) and list(GUARDS)==spec['guard_order']
    w,n,g=draw_weights(src)
    wsha=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()
    assert wsha==spec['weights'] and (n,g,w.shape)==(80,20,(10101,560))
    direct=data['values']
    assert len(direct)==41 and set(direct)==set(spec['direct']) and not set(choices)&set(direct)
    assert all(target in direct and mask.shape==(560,) and mask.dtype==np.bool_
               for mask,target in choices.values())
    assert all(len(direct[k]['err'])==len(direct[k]['kl1000'])==560 for k in RANK)
    assert all(np.isfinite([v['pq'],v['ssim']]).all() and len(v['pq'])==len(v['ssim'])==560 for v in direct.values())
    den=w.sum(axis=1)
    scores={}
    for name in [*direct,*choices]:
        if name in direct:
            signals={k:direct[name][k] for k in ((*PAIR,'kl1000') if name in RANK else PAIR)}
        else:
            keep,arm=choices[name]
            signals={k:np.where(keep,direct[arm][k],direct['A0'][k]) for k in PAIR}
        scores[name]={k:w@np.asarray(v,dtype=np.float64)/den for k,v in signals.items()}
    history=load(folder/'history25.bin')
    assert set(scores)==set(history['points'])|{'X'} and len(scores)==180
    point_errors={k:max(abs(float(scores[a][k][0])-v[k]) for a,v in history['points'].items()) for k in PAIR}
    assert all(e<=spec['tolerances'][k] for k,e in point_errors.items())
    for k,values in pooled(folder,w).items():
        scores[k]['fad_clap']=values
    points={k:{f:float(v[0]) for f,v in scores[k].items()} for k in RANK}
    assert all(abs(points[k][field]-value)<=spec['tolerances'][field]
               for k,v in history['metrics'].items() for field,value in v.items())
    tests,attrs={},{}
    for k in RANK:
        table={}
        for tag in GUARDS:
            use=[i for i,item in enumerate(data['tags']) if tag in item]
            ex,es,ey=[[direct[a]['err'][i][tag] for i in use] for a in ('X','A0',k)]
            table[tag]=guard(src[use],ex,es,ey)
            assert [table[tag]['n'],table[tag]['sources']]==spec['guard_support'][tag]
            assert set(table[tag]['leave_source_out'])=={str(i) for i in src[use]}
            if k!='X':
                assert abs(table[tag]['guard']-history['guards'][k][tag])<=spec['tolerances']['guard']
        tests[k]=flags(k,scores,table)
        attrs[k]=table
        if k!='X':
            assert tests[k]==history['flags'][k]
    assert all(len(v)==15 for v in attrs.values())
    omissions=[flags('X',scores,attrs['X'],B+1+i,str(i)) for i in range(n)]
    contrasts={k:paired(scores['X'],scores[k],n,g) for k in ('A0','M0')}
    cases=[]
    assert set(spec['studies'])==set(history['studies'])==set(spec['parent'])
    for key,config in spec['studies'].items():
        group=history['studies'][key]
        assert all(group[k]==v for k,v in config.items())
        for name in group['candidates']:
            v=compare(name,group['controls'],scores,len(group['candidates']),n,
                      group['history'][name],spec['tolerances']['matched'])
            cases.append(dict(study=key,**v))
    assert len(cases)==len({v['arm'] for v in cases})==37
    assert sum(row['engineering'] for row in cases)==28 and not any(row['joint_before'] for row in cases)
    winners=sorted(v['arm'] for v in cases if v['cleared_before'])
    assert winners==spec['original_positive']
    lost=[v['arm'] for v in cases if v['cleared_before'] and not v['cleared_after']]
    gained=[v['arm'] for v in cases if not v['cleared_before'] and v['cleared_after']]
    joint=[v['arm'] for v in cases if v['joint_after']]
    result=dict(protocol=lock['protocol'],stage=spec['stage'],decision=spec['decision'],parent=spec['parent'],
                passed=True,constructed=True,seed=42,draws=B,weights=wsha,sources=n,clips=len(src),
                new_variants=0,old_reference_added='X',cases=cases,systems=points,gates=tests,
                input_guards=attrs['X'],input_omissions=omissions,contrasts=contrasts,
                old_point_error=point_errors,lost=lost,gained=gained,counterfactual_joint=joint,
                sensitivity=bool(lost),prior_policy_count=len(scores)-1)
    assert 0<time.monotonic()-start<3600*spec['compute']['cpu_hours_max']
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,weights=wsha,payload=sha(OUTPUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
