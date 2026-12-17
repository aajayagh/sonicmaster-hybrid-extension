"""Account for dependencies of potential R3 comparators. Never fetch data or choose a winner."""
import argparse
import hashlib
import json

from .make_tables import committed, SOURCES


def require(ok,what):
    if not ok:
        raise ValueError(what)


def bindings():
    """Only the estimator digests travel. Historical sample masks do not."""
    return dict(m3=committed('r10','protocol')['inputs']['m3']['m3fit/linear.json'],
                q=committed('r10','receipts')['jobs'][0]['proof']['models'],
                paired=committed('r13','training')['fit_sha256'])


def bind_balance(trial,early,revision,protocol):
    from .audit35 import fit_record
    require(len(early['jobs'])==1,'one training job')
    job,=early['jobs']
    require(early==fit_record(revision,trial,job,early['crop_acl']) and early['protocol']==protocol,
            'R35 training certificate')
    require(job['remote']==dict(ref=trial['compute']['jobs'][0]['ref'],version=1,private=True,
            internet=False,gpu=False,sha256=job['remote']['sha256']) and job['time']<=job['ack'],
            'R35 private worker')
    return early['fit']


def frozen_weights(last):
    if last=='r36':
        weights=frozen_weights('r35')
        trial=committed(last,'protocol')
        parent=committed('r35','protocol')
        require(trial['parent']['r35']=={k:SOURCES['r35',k][2] for k in ('training','protocol')} and
                'train' not in trial and all(trial['inputs'][k]==parent['inputs'][k]
                for k in ('fitboth','residual','views','anchor','fixed_exports')), 'R36 predecessor')
        return weights
    if last=='r35':
        weights=frozen_weights('r34')
        trial=committed(last,'protocol')
        parent=committed('r34','protocol')
        require(trial['parent']['r34']['protocol']==SOURCES['r34','protocol'][2] and
                all(trial['inputs'][k]==parent['inputs'][k] for k in ('fitboth','residual','views','anchor')),
                'R35 predecessor')
        fit=committed(last,'training')
        weights['balance35']=bind_balance(trial,fit,*SOURCES[last,'protocol'][1:])
        return weights
    if last=='r34':
        expected=frozen_weights('r32')
        old=committed('r32','protocol')
        trial=committed('r34','protocol')
        require(trial['parent']['r32']['protocol']==SOURCES['r32','protocol'][2] and
                all(trial['inputs'][k]==old['inputs'][k] for k in ('fitboth','residual','views','anchor')),
                'R34 must reuse the frozen predictors')
        return expected
    if last=='r32':
        # The old controls still require the R31 network. The phase update has no fit.
        required=frozen_weights('r31')
        trial=committed('r32','protocol')
        spatial=committed('r29','protocol')
        require(all(trial['parent'][r][file]==SOURCES[r,file][2]
                    for r,file in (('r29','protocol'),('r31','protocol'),('r31','training'))),
                'R32 predecessor identity')
        for key,name in (('fitboth','fitboth'),('residual','paired')):
            require(trial['inputs'][key]==spatial['inputs'][key]==required[name],
                    'R32 frozen predictor '+key)
        require(all(trial['inputs'][k]==spatial['inputs'][k] for k in ('anchor','views')),
                'R32 preparation history')
        return required
    weights=bindings()
    for tag in ('r16','r18','r20'):
        if tag>last:
            continue
        spec=committed(tag,'protocol')
        training=committed(tag,'training')
        require(training['protocol']==SOURCES[tag,'protocol'][2] and
                training['protocol_commit']==SOURCES[tag,'protocol'][1],'training registration')
        learned={row['proof']['role']:row['proof']['payload'] for row in training['jobs']}
        require(learned==training['networks'] and set(learned)==set(spec['predictors'].values())-{None},
                'network roster')
        require(len(set(learned.values()))==len(learned)==3 and set(learned).isdisjoint(weights),
                'network collision')
        weights.update(learned)
    if last in ('r21','r23'):
        spec=committed(last,'protocol')
        require(spec['inputs']['fitboth']==weights['fitboth'] and
                spec['inputs']['residual']==weights['paired'],last+' fixed predictors')
        require(spec['inputs']['r16_training']==SOURCES['r16','training'][2],last+' source training')
    if last=='r28':
        spec=committed(last,'protocol')
        require(all(spec['exports'][arm]['network']==weights['fitboth'] for arm in spec['fixed']),
                'shared interval and median predictor')
    if last=='r29':
        spec=committed(last,'protocol')
        require(spec['inputs']['fitboth']==weights['fitboth'] and
                spec['inputs']['residual']==weights['paired'],'R29 frozen predictors')
        committed('r26','protocol')
        require(spec['parent']['r16']['training']==SOURCES['r16','training'][2] and
                spec['parent']['r26']['protocol']==SOURCES['r26','protocol'][2],'R29 prior bindings')
    if last in ('r26','r29','r31'):
        spec=committed('r26','protocol')
        training=committed('r26','training')
        require(training['protocol_commit']==SOURCES['r26','protocol'][1] and
                training['protocol']==SOURCES['r26','protocol'][2],'waveform registration')
        job,=training['jobs']
        require(job['proof']['role']=='fit' and job['proof']['payload']==training['network'] and
                job['proof']['samples_sha']==spec['train']['samples_sha'] and training['permissions'][-1]['http']==403,
                'waveform binding')
        weights['waveform26']=training['network']
    if last=='r31':
        spec=committed('r31','protocol')
        early=committed('r31','training')
        job,=early['jobs']
        require(early['protocol']==SOURCES[last,'protocol'][2] and
                early['protocol_commit']==SOURCES[last,'protocol'][1] and
                early['permissions'][-1]['http']==403 and not early['permissions'][-1]['can_read'] and
                early['network']==job['proof']['payload'] and job['proof']['exact_reload'] and
                job['proof']['permutation_sha']==spec['train']['permutation_sha'] and
                job['proof']['samples_sha']==spec['train']['samples_sha'] and
                spec['inputs']['residual']==weights['paired'],'R31 training history')
        weights['edges31']=early['network']
    return weights


def verify_cache(last='r15'):
    from .paper_env import PAPER
    root=PAPER.parent
    paths={'m3':root.parent/'v37/pull/sc203-v37-m3fit-r1/linear.json',
           'q':root/'r10/collected/fit/models.json','paired':root/'r13/collected/fit/residual.json'}
    for role in ('fitboth','fitx','fits'):
        paths[role]=root/'r16/collected'/role/'network.npz'
    for role in ('fitphase','fitreal','fitpower'):
        paths[role]=root/'r18/collected'/role/'network.npz'
    for role in ('fitpair','fitinput','fitteacher'):
        paths[role]=root/'r20/collected'/role/'network.npz'
    paths['waveform26']=root/'r26/collected/fit/network.npz'
    paths['edges31']=root/'r31/collected/fit/network.npz'
    paths['balance35']=root/'r35/collected/fit/balance35.json'
    for name,h in frozen_weights(last).items():
        p=paths[name]
        require(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==h,name)


def registry(last):
    if last=='r36':
        direct,routes,parent=registry('r35')
        spec=committed(last,'protocol')
        require(spec['renders']==['uniform36','agree36'] and spec['alternatives']==['agree36'] and
                spec['groups']==dict(uniform=['uniform36'],agree=['agree36']), 'R36 roles')
        require(spec['control_names']==parent['control_names']+parent['alternatives']+['uniform36'] and
                {'free29','share35','linear35','mean35'}<=direct,'R36 controls')
        rendered=direct|set(spec['renders'])
        require(len(rendered)==72 and len(routes)==141 and rendered.isdisjoint(routes) and
                rendered|set(routes)==set(spec['control_names']+spec['alternatives']),'R36 coverage')
        return rendered,routes,spec
    if last=='r35':
        direct,routes,prior=registry('r34')
        spec=committed(last,'protocol')
        roles=('mean','linear','share')
        require(spec['renders']==[r+'35' for r in roles] and spec['alternatives']==['share35']
                and spec['groups']=={r:[r+'35'] for r in roles},'R35 roles')
        require(spec['control_names']==prior['control_names']+prior['alternatives']+spec['renders'][:-1]
                and {'free29','common32','lapped34'}<=direct,'R35 controls')
        rendered=direct|set(spec['renders'])
        require(len(rendered)==70 and len(routes)==141 and rendered.isdisjoint(routes) and
                rendered|set(routes)==set(spec['control_names']+spec['alternatives']),'R35 coverage')
        return rendered,routes,spec
    if last=='r34':
        direct,routes,prior=registry('r32')
        spec=committed(last,'protocol')
        roles=('energy','direct','lapped')
        require(spec['renders']==[r+'34' for r in roles] and spec['alternatives']==['lapped34']
                and spec['groups']=={r:[r+'34'] for r in roles},'R34 intervention and roles')
        require(spec['control_names']==prior['control_names']+prior['alternatives']+spec['renders'][:-1]
                and {'free29','b100k5','common32'}<=direct,'R34 inherited controls')
        rendered=direct|set(spec['renders'])
        require(len(rendered)==67 and len(routes)==141 and rendered.isdisjoint(routes) and
                rendered|set(routes)==set(spec['control_names']+spec['alternatives']),'R34 coverage')
        return rendered,routes,spec
    if last=='r32':
        direct,routes,prior=registry('r31')
        spec=committed(last,'protocol')
        require(spec['renders']==['mirror32','separate32','common32'] and
                spec['alternatives']==['common32'] and
                spec['groups']=={'shared':['mirror32','common32'],'separate':['separate32']},
                'R32 intervention and roles')
        require(spec['control_names']==prior['control_names']+prior['alternatives']+spec['renders'][:-1]
                and {'free29','project29','joint31'}<=direct,'R32 inherited controls')
        # The exact free29 reproduction in both roles is one historical signal.
        rendered=direct|set(spec['renders'])
        require(len(rendered)==64 and len(routes)==141 and rendered.isdisjoint(routes) and
                rendered|set(routes)==set(spec['control_names']+spec['alternatives']),'R32 panel coverage')
        return rendered,routes,spec
    if last=='r31':
        direct,routes,_=registry('r29')
        prior,rules,_=registry('r23')
        spec=committed(last,'protocol')
        fixed=committed('r30','protocol')
        require(all(routes[k]==v for k,v in rules.items()),'R31 incompatible route')
        historical=direct|prior|set(routes)
        require(len(historical)==198 and sorted(historical)==fixed['universe'] and
                spec['renders']==['local31','damp31','edge31','joint31'] and
                spec['alternatives']==['joint31'] and spec['control_names']==fixed['universe']+spec['renders'][:-1],
                'R31 full matched roster')
        rendered=direct|prior|set(spec['renders'])
        require(len(rendered)==61 and len(routes)==141 and rendered.isdisjoint(routes),'R31 panel coverage')
        return rendered,routes,spec
    if last=='r29':
        direct,routes,prior=registry('r21')
        nets,other,net=registry('r26')
        frozen,choices,policy=registry('r28')
        spec=committed('r29','protocol')
        require(all(routes[k]==v for k,v in other.items()) and
                all(choices[k]==v for k,v in routes.items()),'R29 inconsistent decisions')
        direct=direct|nets|frozen|set(spec['renders'])
        require(spec['alternatives']==['project29'] and spec['renders']==['free29','flat29','project29']
                and spec['control_names']==prior['control_names']+prior['alternatives']+
                ['X',*net['renders'],*policy['alternatives'],'reverse28','free29','flat29'],'R29 scope')
        require(len(direct)==52 and len(choices)==141 and direct.isdisjoint(choices)
                and direct|set(choices)==set(spec['control_names']+spec['alternatives']),'R29 panel')
        return direct,choices,spec
    if last=='r28':
        direct,routes,old=registry('r20')
        spec=committed('r28','protocol')
        require(spec['control_names']==old['control_names']+old['alternatives']+['X','reverse28']
                and spec['alternatives']==['rise28'] and spec['fixed']==['n100k5','h100k5'],'R28 scope')
        direct=direct|{'X'}
        # A three-field entry gives both endpoints, unlike older policies that fall back to A0.
        routes.update(rise28=('modulation_rise','n100k5','h100k5'),
                      reverse28=('modulation_rise','h100k5','n100k5'))
        require(len(direct)==41 and len(routes)==141 and direct.isdisjoint(routes) and
                direct|set(routes)==set(spec['control_names']+spec['alternatives']),'R28 panel')
        return direct,routes,spec
    if last=='r26':
        # This panel is deliberately based on T, independently of pending P and shape studies.
        direct,routes,old=registry('r20')
        spec=committed('r26','protocol')
        require(spec['control_names']==old['control_names']+old['alternatives']+['X','direct26','linear26']
                and spec['alternatives']==['blend26'],'waveform comparator scope')
        direct=direct|{'X',*spec['renders']}
        require(len(direct)==44 and not direct.intersection(routes) and
                direct|set(routes)==set(spec['control_names']+spec['alternatives']),'waveform panel')
        return direct,routes,spec
    require(last in ('r15','r16','r17','r18','r20','r21','r23'),'unsupported roster')
    registers={n:committed(n,'protocol') for n in ('r07','r08','r10','r11','r13','r15','r16','r17','r18','r20','r21','r23') if n<=last}
    direct={'A0','M0','k05','k1','r0.25','r0.5','r0.75','r1'}
    routes={}
    def rule(arm,role,kept):
        require(arm not in routes and arm not in direct,'ambiguous '+arm)
        require(kept in direct and kept!='A0','unknown output '+kept)
        routes[arm]=(role,kept)
    for t in (35,50,65):
        for k,label in ((0,'M0'),(5,'k05'),(10,'k1')):
            rule(f't{t}k{k}','utility',label)
    for t in registers['r07']['new_utility_threshold_percent']:
        rule(f't{t}k0','utility','M0')
        rule(f't{t}k5','utility','k05')
    for cut in registers['r07']['cutoffs_milli']:
        rule(f'd{cut}k5','structure','k05')
        rule(f'p{cut}k0','structure','M0')
        rule(f'p{cut}k5','structure','k05')
    for cut in registers['r08']['risk_cutoffs_percent']:
        for tag in ('m','h','b','n'):
            rule(f'{tag}{cut}k5','modulation','k05')
        rule(f'm{cut}k0','modulation','M0')
    for arm in registers['r10']['alternatives']+registers['r10']['ablation']:
        role='cohort_rank' if arm.startswith('R1_matched_') else 'train_threshold'
        require(arm.endswith(('k5','k0')),'unknown risk version')
        rule(arm,role,'k05' if arm.endswith('k5') else 'M0')
    for r in ('r11','r13','r15','r16','r17','r18','r20','r21','r23'):
        if r not in registers:
            continue
        spec=registers[r]
        if 'frozen_controls' in spec:
            require(set(spec['frozen_controls'])==direct|set(routes),'prior controls '+r)
        for arm in spec['renders']:
            require(arm not in direct|set(routes),'duplicate render '+arm)
            direct.add(arm)
        for code,kept in spec.get('modes',{}).items():
            for cut in spec['cutoffs']:
                rule(f'{code}{cut}k5','utility',kept)
        require(set(spec['control_names']+spec['alternatives'])==direct|set(routes),'panel '+r)
    require({a for a,(kind,_) in routes.items() if kind=='cohort_rank'}==
            {'R1_matched_k0','R1_matched_k5'},'batch-dependent comparator')
    return direct,routes,registers[last]


def plan_outputs(last):
    direct,routes,spec=registry(last)
    controls=set(spec['control_names'])
    require({'A0','M0','paired','k05'}<=controls,'anchors absent')
    plans={}
    for proposal in spec['alternatives']:
        arms=controls|{proposal}
        require(arms.intersection(spec['alternatives'])=={proposal},'multiple proposals')
        # A direct output can be an intermediate without being eligible for separate selection.
        required=(arms&direct)|{output for k in arms if k in routes for output in routes[k][1:]}
        require(required<=direct and 'A0' in required,'direct outputs')
        plans[proposal]=dict(comparators=len(controls),evaluated_policies=len(arms),
                             direct_outputs=sorted(required),intermediate_only=sorted(required-arms),
                             routed=len(arms&set(routes)))
    return plans


def dependencies(last):
    plans=plan_outputs(last)
    return dict(stage='design_only',protocol=SOURCES[last,'protocol'][2],models=frozen_weights(last),plans=plans)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('run',choices=('r15','r16','r17','r18','r20','r21','r23','r26','r28','r29','r31','r32','r34','r35','r36'))
    p.add_argument('--verify-cache',action='store_true')
    args=p.parse_args()
    if args.verify_cache:
        verify_cache(args.run)
    print(json.dumps(dependencies(args.run),indent=2))
