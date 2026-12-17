"""Trace registered R2 decisions to Git. No measurements, predictions, or R3 access."""
import argparse
import math
import re

from .make_tables import SOURCES, committed


ROUNDS={'r06':(6,11),'r07':(4,49),'r08':(4,69),'r10':(4,95),
        'r11':(4,110),'r13':(4,130),'r15':(5,154),'r16':(2,162),'r17':(2,167),'r18':(1,173),'r20':(1,178),'r21':(1,183),'r23':(1,188),'r26':(1,182),'r28':(1,181),'r29':(1,192),'r31':(1,201),'r32':(1,204),'r34':(1,207),'r35':(1,210),'r36':(1,212)}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def evaluate(name,spec,data):
    require(name in ROUNDS and name==spec['run_id']==data['version'],'unregistered selection round')
    require(data['technical']['passed'] and data['decision']['status']=='review_required','technical hold')
    require((data['sources'],data['clips'],data['seed'],data['draws'])==(80,560,42,10000),'design')
    candidates=spec['alternatives']
    controls=set(spec['control_names'])
    if name in ('r18','r20','r21','r23','r26','r28','r29','r31','r32','r34','r35','r36'):
        require(candidates==[{'r18':'f100k5','r20':'time20','r21':'balance21','r23':'shape23','r26':'blend26','r28':'rise28','r29':'project29','r31':'joint31','r32':'common32','r34':'lapped34','r35':'share35','r36':'agree36'}[name]],'single candidate identity')
    require((len(candidates),len(controls))==ROUNDS[name] and len(spec['control_names'])==len(controls),'counts')
    require({'A0','M0'}<=controls and controls.isdisjoint(candidates),'comparator overlap')
    require(set(data['matched'])==set(candidates) and len(set(candidates))==len(candidates),'candidate list')
    require(set(data['systems'])==controls|set(candidates),'system list')
    require(all(spec['metrics']['absolute_gate'][k]==v for k,v in
                dict(pq_delta_min=-.05,ssim_delta_min=.12,kl1000_ratio_max=1.05,guard_n_min=10,
                     guard_ratio_max=.05,all_required=True).items()),'threshold drift')
    base=data['systems']['A0']
    require(all(math.isfinite(data['systems'][name][k]) for name in ['A0',*candidates]
                for k in ('pq','ssim','kl1000')),'nonfinite point')
    eligible=[]
    reasons={}
    for arm in candidates:
        scores=data['systems'][arm]
        gate=data['gates'][arm]
        guards=data['guards'][arm]
        require(len(guards)==15 and guards.keys()==data['guards']['A0'].keys(),'missing attribute')
        violations=set()
        for key,r in guards.items():
            require(r['n']==data['guards']['A0'][key]['n'] and r['eligible']==(r['n']>=10),'guard scope')
            if r['eligible']:
                require(math.isfinite(r['guard']),'undefined ratio')
                if r['guard']>.05:
                    violations.add(key)
        tests=dict(pq=scores['pq']>=base['pq']-.05,ssim=scores['ssim']>=base['ssim']+.12,
                   kl=scores['kl1000']<=1.05*base['kl1000'])
        require(all(gate[k]==v for k,v in tests.items()) and set(gate['violations'])==violations,'absolute flags')
        absolute=all(tests.values()) and not violations
        require(absolute==gate['passed'],'absolute decision')
        q=data['matched'][arm]['simple']
        require(q['valid_draws']+q['undefined']==10000 and 0<=q['valid_draws']<=10000,'support count')
        require(len(q['leave_source_out'])==80 and q['leave_source_out'].keys()==data['leave_source_out'][arm].keys(),
                'source roster')
        require((q['mixture'] is None)==(q['estimate'] is None),'endpoint record')
        if q['mixture'] is not None:
            require(math.isfinite(q['estimate']),'nonfinite matched point')
            mix=q['mixture']
            require({mix['left'],mix['right']}<=controls and mix['left']!=mix['right'],'unregistered controls')
            require(0<=mix['prob_right']<=1,'extrapolation')
            left,right=sorted(data['systems'][mix[key]]['pq'] for key in ('left','right'))
            require(math.isfinite(left) and math.isfinite(right) and left<=scores['pq']<=right,
                    'outside observed support')
        supported=q['estimate'] is not None and q['valid_draws']>=9500
        require(q['supported']==supported and math.isfinite(q['conservative_lower']),'matched support')
        failures=[k for k,v in tests.items() if not v]+sorted(violations)
        if not supported:
            failures.append('support')
        if q['conservative_lower']<=0:
            failures.append('adjusted_lower')
        reasons[arm]=failures
        if not failures:
            eligible.append(arm)
    def order(a):
        result=re.fullmatch(r'[a-z]([0-9]+)k([0-9]+)',a)
        require(result,'unknown tie breaker')
        return (-data['matched'][a]['simple']['conservative_lower'],-data['systems'][a]['ssim'],
                int(result[2]),int(result[1]),candidates.index(a))
    # Only cutoff families with several registered candidates need a comparator.
    if len(candidates)>1:
        eligible.sort(key=order)
    first=next(iter(eligible),None)
    require(data['decision']['eligible']==eligible and data['decision']['proposed']==first,'promotion mismatch')
    return reasons,first


def waveform_record(spec,data,prior):
    """Reattach the already verified historical PQ and SSIM anchors for the Git-only gate check."""
    expected=set(spec['control_names'][:-3])
    require(len(expected)==179 and set(prior['systems'])==expected and
            spec['control_names'][-3:]==['X','direct26','linear26'],'R26 previous panel')
    require(set(data['systems'])=={'X','A0','M0','direct26','linear26','blend26'},'R26 compact roster')
    for k in ('A0','M0'):
        require(all(abs(data['systems'][k][item]-v)<=spec['tolerances'][item]
                    for item,v in prior['systems'][k].items()),'R26 anchor drift')
    rows=data['leave_source_out']
    require(all(len(v)==80 and isinstance(v,list) for v in rows.values()),'R26 omission order')
    return dict(data,systems={**prior['systems'],**data['systems']},
                leave_source_out={k:{str(i):v for i,v in enumerate(values)} for k,values in rows.items()})


def switch_record(spec,data,prior):
    expected=set(spec['control_names'][:-2])
    require(len(expected)==179 and set(prior['systems'])==expected and
            spec['control_names'][-2:]==['X','reverse28'],'R28 historical controls')
    keys={'A0','M0','X','n100k5','h100k5','rise28','reverse28'}
    require(set(data['systems'])==set(data['leave_source_out'])==keys,'R28 compact roster')
    for role in ('A0','M0','n100k5','h100k5'):
        require(all(abs(data['systems'][role][k]-v)<=spec['tolerances'][k]
                    for k,v in prior['systems'][role].items()),'R28 anchor drift')
    rows=data['leave_source_out']
    require(all(len(v)==80 and isinstance(v,list) for v in rows.values()),'R28 omission order')
    return dict(data,systems={**prior['systems'],**data['systems']},
                leave_source_out={k:{str(i):v for i,v in enumerate(values)} for k,values in rows.items()})


def trace(name):
    require(name in ROUNDS,'no selectable policies in this analysis')
    spec,data,receipts=(committed(name,key) for key in ('protocol','result','receipts'))
    require(SOURCES[name,'protocol'][1]==receipts['protocol_commit'] and
            SOURCES[name,'protocol'][2]==receipts['protocol']==data['protocol'],'registration')
    proof=receipts['jobs'][-1]['proof']
    require(proof.get('payload',proof.get('result_sha256'))==SOURCES[name,'result'][2],'reducer payload')
    if name in ('r26','r28'):
        base=committed('r20','result')
        require(SOURCES['r20','result'][2]==spec['parent']['r20']['result'],'historical data changed')
        data=(waveform_record if name=='r26' else switch_record)(spec,data,base)
    return evaluate(name,spec,data)


def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--through',choices=tuple(ROUNDS))
    mode.add_argument('--single',choices=tuple(ROUNDS))
    args=parser.parse_args()
    last=args.through
    for name in ([args.single] if args.single else ROUNDS):
        failures,first=trace(name)
        print(name,failures,'for review',first)
        if name==last:
            break
    print('Development only. Any proposal still requires review and separate preregistered confirmation.')


if __name__=='__main__':
    main()
