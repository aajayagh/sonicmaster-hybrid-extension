"""Format committed measurement records for ICME. Do not estimate any metrics here."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DATA = Path('artifacts/10_extension/v5/post_c3b')
DOC = ROOT/'docs/v38/paper'
LINE = r' \\'
SOURCES = {}


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def committed(run, stem):
    parent = Path('docs/v38') if run == 'credits' else DATA/run
    path = str(parent/(stem+'.json'))
    commit = git('log','-1','--format=%H','--',path).decode().strip()
    if not re.fullmatch('[0-9a-f]{40}',commit):
        raise ValueError('No committed record for '+path)
    raw = git('show',commit+':'+path)
    if (ROOT/path).read_bytes()!=raw:
        raise ValueError('Uncommitted changes in '+path)
    sha = hashlib.sha256(raw).hexdigest()
    SOURCES[run,stem] = (path,commit,sha)
    return json.loads(raw)


def fmt(x, places=4):
    if x is None:
        return r'\textemdash'
    return f'{x:.{places}f}'


def interval_item(item, field, places):
    limits = item[field]
    if limits is None:
        return r'\textemdash'
    return '['+', '.join(fmt(z,places) for z in limits)+']'


def section(run, macros):
    spec, result, proof = (committed(run,k) for k in ('protocol','result','receipts'))
    assert spec['run_id']==result['version']==run
    assert SOURCES[run,'protocol'][2]==result['protocol']==proof['protocol']
    assert proof['protocol_commit']==SOURCES[run,'protocol'][1]
    assert result['technical']['passed']
    assert set(spec['alternatives'])==set(result['matched'])
    assert set(result['systems'])==set(spec['control_names']+spec['alternatives'])
    jobs=proof['jobs']
    reducer=jobs[-1]['proof']
    assert reducer.get('result_sha256',reducer.get('payload'))==SOURCES[run,'result'][2]
    names = spec['alternatives']
    short={'r06':'U','r07':'D','r08':'M','r10':'Q','r11':'W','r12':'J'}[run]
    macros[short+'Candidates']=len(names)
    macros[short+'Controls']=len(spec['control_names'])
    macros[short+'Absolute']=sum(bool(result['gates'][a]['passed']) for a in names)
    macros[short+'Selected']=len(result['decision']['eligible'])
    macros[short+'WorkerSeconds']=fmt(proof['cpu_worker_wall_seconds'],1)
    if run=='r06':
        config=committed('r05','candidate')
        setup=committed('r05','protocol_A1')
        env=committed('r05','protocol_envA0')
        assert all(spec['data']['inputs'][k+'.json']==SOURCES['r05',k][2]
                   for k in ['candidate','protocol_A1','protocol_envA0'])
        assert config['checkpoint_sha256']==spec['model']['checkpoint_sha256']
        audio=setup['audio']
        pars=config['inference_config']
        assert re.search(r'9500/10000',spec['matched']['support'])
        assert re.search(r'\.025/6',spec['matched']['support'])
        macros.update(Rate=audio['sr'],Frames=f"{audio['frames']:,}",Chunk=audio['chunk_seconds'],
                      Align=audio['align_max_samples'],Hop=pars['hop'],Ulo=fmt(pars['u_deadzone_lo'],5),
                      Uhi=fmt(pars['u_deadzone_hi'],5),Overlap=audio['overlap'],Gamma=spec['model']['gamma_override'],
                      Epoch=spec['model']['epoch'],TrainSeed=spec['model']['seed'],ArmFlags=spec['model']['F'],
                      OutBits=spec['model']['export'].split('_')[1],
                      InBits=re.search(r'PCM([0-9]+)',audio['unchanged'][-1]).group(1),
                      Cap=re.search(r'([0-9]+) dB',env['gain']).group(1),
                      Bands=re.search(r'([0-9]+) decoder bands',env['ltas']).group(1),
                      Support=re.search(r'([0-9]+)/10000',spec['matched']['support']).group(1),
                      Alpha=re.search(r'quantile (\.\d+)',spec['matched']['support']).group(1),
                      Worst=re.search(r'by (-[0-9]+)',spec['matched']['support']).group(1),
                      Thresholds=', '.join(map(str,spec['thresholds'])),Kappas=', '.join(map(str,spec['kappas'])),
                      Strengths=', '.join(map(str,env['M1']['r'])),
                      BrightFlips=result['guards']['t35k0']['bright']['flips'],
                      FocusGap=fmt(result['matched']['t65k5']['simple']['estimate'],6),
                      FocusBound=fmt(result['matched']['t65k5']['simple']['conservative_lower'],6),
                      FocusMix=fmt(result['matched']['t50k5']['m1']['estimate'],6),
                      FocusAll=fmt(result['matched']['t50k5']['simple']['estimate'],6),
                      FocusLimited=interval_item(result['matched']['t50k5']['m1'],'conditional_ci95',6),
                      FocusFull=interval_item(result['matched']['t50k5']['simple'],'conditional_ci95',6),
                      AClip=fmt(result['guards']['M0']['clip']['guard'],5),
                      ABright=fmt(result['guards']['M0']['bright']['guard'],5))
        gate=spec['metrics']['absolute_gate']
        macros.update(Sources=result['sources'],Clips=result['clips'],Draws=f"{result['draws']:,}",
                      Confidence=round(100*spec['stats']['confidence']),Seed=result['seed'],Versions=spec['data']['per_source'],GuardMin=gate['guard_n_min'],
                      GuardMax=gate['guard_ratio_max'],PQFloor=gate['pq_delta_min'],
                      SSIMFloor=gate['ssim_delta_min'],KLRatio=gate['kl1000_ratio_max'],
                      ScorerCount=len(result['guards']['A0']),VariantsU=spec['counting']['new_variants_total'],
                      RefPQ=fmt(result['systems']['A0']['pq']),RefSSIM=fmt(result['systems']['A0']['ssim']))
    elif run=='r12':
        counts=spec['counting']
        assert spec['inputs']['r11_result']==SOURCES['r11','result'][2]
        assert counts['prior_distinct_new']==macros['WHistory']
        assert counts['new_candidates']==len(names) and counts['new_controls']==len(spec['ablation'])
        assert counts['distinct_this_round']==len(result['systems'])
        assert (macros['Sources'],macros['Clips'])==(result['sources'],result['clips'])
        assert set(result['technical']['drifts'])==set(spec['frozen_controls'])
        assert result['decision']['status']=='review_required'
        assert len(jobs)==len(spec['renders'])+len(spec['compute']['parts'])+1
        render_proofs={j['proof']['role']:j['proof'] for j in jobs[:len(spec['renders'])]}
        assert set(render_proofs)==set(spec['renders'])
        assert all(q['clips']==result['clips'] and q['sources']==result['sources'] for q in render_proofs.values())
        assert sum(q['clips'] for q in render_proofs.values())==counts['new_audio_clips']
        actual_mass={k:v['mass'] for k,v in render_proofs.items()}
        repair=committed('r12','repair')
        assert repair['protocol']==proof['protocol'] and len(repair['failed_ids'])==7
        for report in proof['repairs']:
            assert report['proof']['registration']==SOURCES['r12','repair'][2]
            assert report['proof']['revision']==SOURCES['r12','repair'][1]
        correction=proof['repairs'][-1]['proof']
        assert correction['accepted'] and set(correction['corrected'])==set(repair['roles'])
        for k,v in correction['corrected'].items():
            actual_mass[k]=v['mass']
        assert jobs[-1]['source']['mass']==actual_mass
        macros.update(JErrIDs=len(repair['failed_ids']),JErrCells=correction['scored'])
        diag=result['technical']['mask_diagnostics']
        assert set(diag)==set(render_proofs)
        peak=max(max(v['within_max'],v['between_max']) for v in diag.values())
        assert 0<=peak<=1e-6
        transform=spec['transform']
        assert ', '.join(map(str,spec['cutoffs']))==macros['WCuts']
        assert all(result['coverage'][a]==result['coverage']['t'+a[1:]] for a in names)
        assert all(result['paired_contrasts'][a+'_minus_'+k+a[1:]][metric]['valid_draws']==result['draws']
                   for a in names for k in ('t','v','x','o','z') for metric in ('pq','ssim','kl1000','fad_clap'))
        macros.update(JVariants=counts['new_variants'],JHistory=counts['total_distinct_new_v38'],
                      JTotalCandidates=macros['WTotalCandidates']+len(names),
                      JTotalRenders=counts['new_audio_clips'],JTotalRounds=counts['v38_rounds'],
                      JWindow=re.search(r'median of width (\d+)',transform).group(1),
                      JMargin=re.search(r'amplitude margin (\d+)',transform).group(1),
                      JStrength='0'+re.search(r'joint mask m=(\.\d+)',transform).group(1),
                      JMassMax=f'{peak:.3g}',JMethods=len(spec['renders']))
        macros['AllAbsolute']=sum(macros[x+'Absolute'] for x in 'UDMQWJ')
        macros['AllSelected']=sum(macros[x+'Selected'] for x in 'UDMQWJ')
    elif run=='r11':
        counts=spec['counting']
        assert counts['prior_distinct_new']==macros['History']
        assert spec['inputs']['r10_result']==SOURCES['r10','result'][2]
        assert counts['new_candidates']==len(names)
        assert counts['new_controls']==len(spec['ablation'])
        assert counts['distinct_this_round']==len(result['systems'])
        assert set(result['technical']['drifts'])==set(spec['frozen_controls'])
        assert result['sources']==macros['Sources'] and result['clips']==macros['Clips']
        assert result['decision']['status']=='review_required'
        assert len(jobs)==len(spec['renders'])+len(spec['compute']['parts'])+1
        assert all(j['proof']['role']==key and j['proof']['clips']==result['clips']
                   for j,key in zip(jobs,spec['renders']))
        assert sum(j['proof']['clips'] for j in jobs[:len(spec['renders'])])==counts['new_audio_clips']
        transform=spec['transform']
        macros.update(WVariants=counts['new_variants'], WHistory=counts['total_distinct_new_v38'],
                      WTotalCandidates=macros['TotalCandidates']+len(names),
                      WTotalRenders=counts['new_audio_clips'], WCuts=', '.join(map(str,spec['cutoffs'])),
                      WWindow=re.search(r'reflected (\d+)-frame',transform).group(1),
                      WGainWindow=re.search(r'over (\d+) reflected frames',transform).group(1),
                      WFactor=re.search(r'define (\d+) log10',transform).group(1),
                      WEpsilon=re.search(r'S_b\+([.\d]+)',transform).group(1),
                      WCap=re.search(r'Clamp to \[-(\d+),0\]',transform).group(1))
    elif run=='r10':
        fit=proof['jobs'][0]['proof']
        model=spec['fit']['trees']
        assert fit['role']=='fit' and fit['overlap']==0 and fit['held_sources']==result['sources']
        assert spec['counting']['prior_distinct_new']==macros['TotalNew']+macros['DiagCount']
        assert fit['models']==proof['jobs'][-1]['source']['models']
        assert len(result['technical']['legacy'])==spec['counting']['legacy_replays']
        assert all(result['gates'][name]['passed'] and not result['decision']['eligible'] for name in names)
        assert all(result['matched'][name]['simple']['conditional_ci95'][1]<0 for name in names)
        macros.update(ClipCount=result['guards']['A0']['clip']['n'],
            ClipSources=result['guards']['A0']['clip']['sources'],
            BrightCount=result['guards']['A0']['bright']['n'],
            BrightSources=result['guards']['A0']['bright']['sources'],
            PredMin=fmt(result['matched']['q80k5']['simple']['estimate'],6),
            PredMax=fmt(result['matched']['q60k5']['simple']['estimate'],6),
            PredSuppLow=result['matched']['q60k5']['m1']['valid_draws'],
            PredSuppHigh=result['matched']['q90k5']['m1']['valid_draws'])
        macros.update(TotalCandidates=macros['TotalCandidates']+len(names),
            VariantsQ=spec['counting']['new_variants'],History=spec['counting']['total_distinct_new_v38'],
            TrainSources=fit['sources'],TrainClips=f"{fit['clips']:,}",Folds=fit['folds'],
            Quantile=model['alpha'],Trees=model['n_estimators'],Depth=model['max_depth'],
            RateQ=model['learning_rate'],LeafQ=model['min_samples_leaf'],RiskCap=spec['utility_cap'],
            Coverages=', '.join(map(str,spec['coverages'])),
            QFlip=result['guards']['q60k5']['bright']['flips'],
            QKeepA=fmt(result['coverage']['q80k5']),QKeepB=fmt(result['coverage']['q90k5']),
            QBright=fmt(result['guards']['q60k5']['bright']['guard'],6),
            QInfluential=fmt(max(v for v in result['guards']['q60k5']['bright']['leave_source_out'].values()
                              if v is not None),6))
    elif run=='r08':
        high,slow=re.search(r'H=sum over \[(\d+,\d+)\) Hz, L=sum over \[(\d+,\d+)\)',spec['feature']).groups()
        macros.update(VariantsM=spec['counting']['new_variants'],TotalNew=spec['counting']['total_distinct_new_v38'],
                      TotalCandidates=macros['UCandidates']+macros['DCandidates']+len(names),
                      FastBand=high.replace(',','--'),SlowBand=slow.replace(',','--'),
                      MCuts=', '.join(str(t) for t in spec['risk_cutoffs_percent']),
                      ModBands=re.search(r'power.astype.*reshape\((\d+),',git('show',proof['protocol_commit']+
                              ':scripts/v38/method08.py').decode()).group(1),
                      NumFlip=sum(v is not None and v>0 for v in result['matched']['m35k5']['simple']['leave_source_out'].values()),
                      MLow=fmt(result['coverage']['m35k5']),MHigh=fmt(result['coverage']['m80k5']),
                      MLimited=result['matched']['m35k5']['m1']['valid_draws'],
                      MHold=fmt(result['importance']['effects']['ssim']['kappa'][0],6),
                      MCorrected=fmt(result['importance']['effects']['ssim']['kappa'][1],6),
                      MSsim=fmt(result['matched']['m35k5']['simple']['estimate'],6))
    else:
        macros.update(DUnstable=sum(bool(x is not None and x>0) for x in result['matched']['p25k5']['simple']['leave_source_out'].values()),
                      DPairLeft=result['matched']['p25k5']['simple']['mixture']['left'],
                      DPairRight=result['matched']['p25k5']['simple']['mixture']['right'],
                      DCoverStart=fmt(result['coverage']['p25k5']),DCoverEnd=fmt(result['coverage']['p200k5']),
                      DStrong=fmt(result['matched']['p25k5']['simple']['estimate'],6),
                      DLower=fmt(result['matched']['p25k5']['simple']['conservative_lower'],6),
                      DSupport=result['matched']['p200k5']['m1']['valid_draws'],
                      DPosCap=fmt(spec['kappas'][1],1),
                      DCutoffsDivisor=re.search(r'Z/([0-9]+)',spec['decision_rule']).group(1),
                      Cutoffs=', '.join(map(str,spec['cutoffs_milli'])),
                      TauExtra=', '.join(map(str,spec['new_utility_threshold_percent'])),
                      VariantsD=spec['counting']['new_variants'],VariantsAll=spec['counting']['total_distinct_new_v38'])
    def entries(arm):
        a=result['systems'][arm]
        g=result['guards'][arm]
        yield arm
        for field in ('pq','ssim','kl1000','fad_clap'):
            yield fmt(a[field])
        for field in ('clip','bright'):
            yield fmt(g[field]['guard'])
        yield 'yes' if result['gates'][arm]['passed'] else 'no'
    def compare(arm):
        q=result['matched'][arm]
        yield arm
        yield fmt(q['m1']['estimate'],5)
        yield fmt(q['simple']['estimate'],5)
        yield interval_item(q['simple'],'conditional_ci95',5)
        yield str(q['simple']['valid_draws'])
        yield fmt(q['simple']['conservative_lower'],5)
    def pq(arm):
        v=result['paired_contrasts'][arm+'_minus_A0']
        yield arm
        yield fmt(v['pq']['estimate'],4)
        yield interval_item(v['pq'],'ci95',4)
        yield fmt(v['ssim']['estimate'],4)
        yield fmt(v['fad_clap']['estimate'],4)
    controls=['A0','M0','k05','k1','t35k0','t50k0','t65k0'] if run=='r06' else []
    def table(fun,order):
        return '\n'.join(' & '.join(fun(key))+LINE for key in order)+'\n'
    def detail(arm):
        yield arm.replace('_',r'\_')
        yield fmt(1. if arm in spec.get('renders',[]) else result['coverage'][arm])
        yield fmt(result['paired_contrasts'][arm+'_minus_A0']['pq']['estimate'])
        yield interval_item(result['paired_contrasts'][arm+'_minus_A0']['pq'],'ci95',4)
        yield fmt(result['systems'][arm]['ssim'])
        yield fmt(result['guards'][arm]['bright']['guard'])
        yield 'yes' if result['gates'][arm]['passed'] else 'no'
    extra = {} if run=='r06' else {run+'_detail.tex':table(detail,spec['ablation']+names)}
    if run=='r12':
        def ablation(pair):
            name,control=pair
            ref=control+name[1:]
            yield name
            yield ref
            contrasts=result['paired_contrasts'][name+'_minus_'+ref]
            for metric in ('pq','ssim'):
                value=contrasts[metric]
                yield fmt(value['estimate'],5)
                yield interval_item(value,'ci95',5)
        extra['r12_controls.tex']=table(ablation,[(a,b) for a in names for b in 'tvxoz'])
        def fad_summary(name):
            item=result['paired_contrasts'][name+'_minus_A0']['fad_clap']
            yield name
            yield fmt(item['estimate'],5)
            yield interval_item(item,'paired_percentile_ci95',5)
            yield fmt(item.get('jackknife_estimate',item['estimate']),5)
            yield interval_item(item,'ci95',5)
            yield 'Jackknife' if 'jackknife_estimate' in item else 'BCa'
        extra['r12_fad.tex']=table(fad_summary,names)
    if run=='r11':
        def comparisons(arm):
            yield arm
            for key in ('t','v','s'):
                row=result['paired_contrasts'][arm+'_minus_'+key+arm[1:]]['ssim']
                assert row['valid_draws']==spec['stats']['draws']
                yield fmt(row['estimate'],5)
                yield interval_item(row,'ci95',5)
        extra['r11_controls.tex']=table(comparisons,names)
        def treatment_quality(a):
            yield a
            for key in ('t','v','s'):
                value=result['paired_contrasts'][a+'_minus_'+key+a[1:]]['pq']
                yield fmt(value['estimate'],5)
                yield interval_item(value,'ci95',5)
        def fad_center(a):
            f=result['paired_contrasts'][a+'_minus_A0']['fad_clap']
            assert f['method']=='paired delete-group jackknife t'
            yield a
            yield fmt(f['estimate'],5)
            yield fmt(f['jackknife_estimate'],5)
            yield interval_item(f,'ci95',5)
        extra['r11_pq.tex']=table(treatment_quality,names)
        extra['r11_fad.tex']=table(fad_center,names)
    import csv, io
    csv_data=io.StringIO()
    table_out=csv.writer(csv_data,lineterminator='\n')
    table_out.writerow(['arm','role','pq','ssim','kl_x1000','fad','retained','pass','failed_attributes',
                        'gap_all','conditional_lo','conditional_hi','supported_draws','adjusted_lower',
                        'left','right','weight_right','loo_absolute_failures'])
    for arm in spec['control_names']+names:
        x=result['systems'][arm]
        g=result['gates'][arm]
        q=result['matched'].get(arm,{}).get('simple',{})
        mix=q.get('mixture') or {}
        table_out.writerow([arm,'candidate' if arm in names else 'control',x['pq'],x['ssim'],x['kl1000'],
            x['fad_clap'],result['coverage'].get(arm),g['passed'],' '.join(g['violations']),q.get('estimate'),
            *(q.get('conditional_ci95') or [None,None]),q.get('valid_draws'),q.get('conservative_lower'),
            mix.get('left'),mix.get('right'),mix.get('prob_right'),
            sum(not item['passed'] for item in result['leave_source_out'][arm].values())])
    extra[short+'_policies.csv']=csv_data.getvalue()
    return {**extra,run+'_main.tex':table(entries,controls+names),run+'_matched.tex':table(compare,names),
            run+'_paired.tex':table(pq,[a for a in controls+names if a!='A0'])}


def diagnostic(macros):
    run='r09'
    spec,result,proof=(committed(run,name) for name in ('protocol','result','receipts'))
    assert spec['run_id']==result['version']==run
    assert proof['protocol_commit']==SOURCES[run,'protocol'][1]
    assert SOURCES[run,'protocol'][2]==proof['protocol']==result['protocol']
    assert proof['proof']['payload']==SOURCES[run,'result'][2]
    assert result['decision']=={'proposed':None,'eligible':[],'status':'diagnostic_only'}
    assert result['technical']['passed'] and result['sources']==macros['Sources']
    g=result['geometry']
    rows=[]
    for name in spec['operating_points']:
        x=g['anchors'][name]
        gap=x['gap']
        assert gap['valid_draws']==result['draws']
        row=[name,*[fmt(x[k],5) for k in ('pq','ssim','control','upper')],fmt(gap['point'],5),
             interval_item(gap,'interval95',5), interval_item(gap,'simultaneous_screen',5)]
        rows.append(' & '.join(row)+LINE)
    q=g['anchors']['t35k5']['gap']
    macros.update(GeomControls=len(spec['controls']),GeomQueries=len(rows),
                  GeomThreshold=re.search(r'exceeds ([.0-9]+) SSIM',spec['decision']).group(1),
                  GeomGap=fmt(q['point'],6),GeomLower=fmt(q['simultaneous_screen'][0],6),
                  GeomFloor=fmt(min(q['leave_source_out'].values()),6),
                  GeomCeiling=fmt(max(q['leave_source_out'].values()),6),
                  OracleRaw=fmt(result['guards']['upper_raw']['clip']['guard'],5),
                  OracleCorrected=fmt(result['guards']['upper_corrected']['clip']['guard'],5),
                  OracleMix=fmt(result['matched']['upper_corrected']['simple']['estimate'],6),
                  DiagCount=spec['counting']['new_diagnostic_assignments'])
    return {'r09_geometry.tex':'\n'.join(rows)+'\n'}


def forest():
    """Generate a vector forest plot of the reported conditional intervals only."""
    group={'r06':'U','r07':'D','r08':'M','r10':'Q'}
    points=[]
    for r,letter in group.items():
        spec=committed(r,'protocol')
        result=committed(r,'result')
        for name in spec['alternatives']:
            q=result['matched'][name]['simple']
            assert q['supported'] and q['conditional_ci95'] is not None
            lo,hi=q['conditional_ci95']
            points.append((letter,name,q['estimate'],lo,hi))
    n=len(points)
    xlow=-.020
    xhigh=.010
    left,right=55,230
    def x(v):
        if not xlow<=v<=xhigh:
            raise ValueError('Plot axis must include the entire interval')
        return left+(right-left)*(v-xlow)/(xhigh-xlow)
    y0=22
    step=10
    top=y0+n*step
    lines=[r'\setlength{\unitlength}{1pt}',r'\begin{picture}(237,'+str(top+9)+')',
           r'\scriptsize']
    def put(xpos,ypos,style):
        lines.append(r'\put('+f'{xpos:.3f},{ypos:.3f}'+'){'+style+'}')
    def label(xpos,ypos,alignment,word):
        put(xpos,ypos,r'\makebox(0,0)['+alignment+']{'+word+'}')
    for tick in (-.020,-.010,0.,.010):
        put(x(tick),y0,r'\color{black!25}\linethickness{0.25pt}\line(0,1){'+str(n*step)+'}')
        label(x(tick),y0-8,'c','$'+('0' if not tick else f'{tick:.2f}')+'$')
    put(x(0),y0,r'\linethickness{0.7pt}\line(0,1){'+str(n*step)+'}')
    label((left+right)/2,2,'c',r'SSIM gap at matched PQ')
    prev=None
    for i,(letter,k,p,lo,hi) in enumerate(points):
        y=top-(i+.5)*step
        if letter!=prev:
            label(1,y,'l',r'\textbf{'+letter+'}')
            if i:
                put(0,y+step/2,r'\color{black!35}\linethickness{0.25pt}\line(1,0){230}')
        label(left-6,y,'r',k)
        ink='blue!50!black' if letter in ('U','M') else 'black'
        put(x(lo),y,r'\color{'+ink+r'}\linethickness{0.9pt}\line(1,0){'+f'{x(hi)-x(lo):.3f}'+'}')
        for v in (lo,hi):
            put(x(v),y-1.6,r'\color{'+ink+r'}\linethickness{0.55pt}\line(0,1){3.2}')
        put(x(p),y,r'\color{'+ink+r'}\circle*{3.5}')
        prev=letter
    lines.append(r'\end{picture}')
    return '\n'.join(lines)+'\n'


def credit_counts(macros):
    before = committed('credits', 'credit_audit')
    current = committed('credits', 'catalog_recheck')
    assert current['initial'] == SOURCES['credits', 'credit_audit'][2]
    assert current['manifest'] == before['manifest']
    assert current['split'] == before['split'] == committed('r10','protocol')['data']['split_sha']
    flags = current['catalog_flags']
    for cohort, key, id_key in (('train','TrainSources','train_sources_with_artist_id'),
                                ('validation','Sources','val_sources_with_artist_id')):
        group = current[cohort]
        assert group['roster'] == macros[key] == before[cohort]['roster']
        assert group['identified'] + group['unresolved'] == group['roster']
        assert 0 <= flags[id_key] <= group['identified']
    assert flags['validation_sources_sharing_name'] <= current['validation']['identified']
    macros.update(CreditTraining=current['train']['identified'],
                  CreditVal=current['validation']['identified'],
                  CreditTrainIDs=flags['train_sources_with_artist_id'],
                  CreditValIDs=flags['val_sources_with_artist_id'],
                  CreditShared=flags['validation_sources_sharing_name'])


def generate(runs):
    files,macros={},{}
    SOURCES.clear()
    for r in runs:
        files.update(diagnostic(macros) if r=='r09' else section(r,macros))
    if 'r10' in runs:
        files['gaps.tex']=forest()
        credit_counts(macros)
    files['values.tex']=''.join(r'\newcommand{\sc'+k+'}{'+str(v)+'}\n' for k,v in macros.items())
    log=['# Internal mapping for the anonymous draft','',
         'Keep this file separate from the blinded manuscript. U, D, M, G and Q denote utility, structure, modulation, the diagnostic bound and the learned risk model respectively. '
         'Only the rounds listed below are represented in this build. All rounding is for display.','',
         '| ID | Artifact | Revision | SHA-256 |','|---|---|---|---|']
    for (r,k),(p,rev,h) in SOURCES.items():
        log.append('| '+({'r05':'Setup','r06':'U','r07':'D','r08':'M','r09':'G','r10':'Q','r11':'W','r12':'J','credits':'Catalog'}[r])+' | ['+r+'/'+k+'](../../../'+p+') | '+rev+' | '+h+' |')
    if 'r10' in runs:
        log+=['','The main figure reads matched.simple.estimate and conditional_ci95 from U, D, M and Q. '
              'Main comparisons use U. The geometric table uses G. Paired appendix tables use U, D, M and Q. '
              'The ablation block uses D and the final appendix block uses D, M and Q. '
              'The configuration macros also reference the Setup records above. '
              'The split limitation and the supplement use Catalog, linked by the split digest to Q. '
              'These counts describe recording credits and carry no performance information.']
    if 'r11' in runs:
        log+=['','W denotes the temporal waveform experiment. The matched table uses W matched estimates. '
              'The paired control table reads W paired contrasts at the identical utility decision. '
              'The plot remains limited to the routing experiments U, D, M and Q.']
    if 'r12' in runs:
        log+=['','J denotes matched spectral displacement. Its point and matched columns, '
              'same-cutoff ablations and paired FAD intervals read J result. '
              'The displacement check also binds the J reducer to the four export receipts.']
    files['SOURCE_MAP.md']='\n'.join(log)+'\n'
    return files


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--through',choices=['r06','r07','r08','r09','r10','r11','r12'],required=True)
    p.add_argument('--check',action='store_true')
    opt=p.parse_args()
    files=generate([f'r{i:02d}' for i in range(6,int(opt.through[1:])+1)])
    directory=DOC/'generated'
    if not opt.check:
        from .paper_env import check
        check()
        directory.mkdir(parents=True,exist_ok=True)
    for name,value in files.items():
        dest=DOC/name if name.endswith('.md') else directory/name
        assert not dest.is_symlink()
        if opt.check:
            if dest.read_text()!=value:
                raise ValueError('Stale '+name)
        else:
            check()
            dest.write_text(value)
    print('Checked' if opt.check else 'Generated',len(files),'files through',opt.through)


if __name__=='__main__':
    main()
