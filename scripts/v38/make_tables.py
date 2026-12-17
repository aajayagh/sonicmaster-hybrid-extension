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
FOLLOWUPS = {None: (), 'r29': ('r29',), 'r31': ('r29','r30','r31'),
             'r32': ('r29','r30','r31','r32'), 'r34': ('r29','r30','r31','r32','r34'),
             'r35': ('r29','r30','r31','r32','r34','r35')}
FOLLOWUPS['r36']=(*FOLLOWUPS['r35'],'r36')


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
    assert run!='r12', 'Held waveform panel has no quality table'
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
    short={'r06':'U','r07':'D','r08':'M','r10':'Q','r11':'W','r12':'J','r13':'Y','r15':'V','r16':'L','r17':'C','r18':'H','r20':'T','r21':'P'}[run]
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
    elif run in ('r15','r16','r17','r18','r20','r21'):
        from .eligibility import evaluate
        reasons,proposal=evaluate(run,spec,result)
        predecessor={'r15':'r13','r16':'r15','r17':'r16','r18':'r17','r20':'r18','r21':'r20'}[run]
        prior=committed(predecessor,'result')
        assert set(prior['systems'])==set(spec['frozen_controls'])==set(result['technical']['drifts'])
        assert spec['inputs']['r13_result']==SOURCES['r13','result'][2]
        assert spec['compute']['jobs']==[j['proof']['role'] for j in jobs]
        assert proof['protocol']==result['protocol']
        if run in ('r17','r21'):
            assert proof['gpu_seconds']==spec['compute']['gpu_hours_max']==0
            assert not any(v['remote']['gpu'] for v in jobs)
        else:
            assert 0<proof['gpu_seconds']<spec['compute']['gpu_hours_max']*3600
        counts=spec['counting']
        assert len(spec['renders'])==counts['new_audio_renders']
        assert len(names)+len(spec['ablation'])==counts['new_variants']
        assert set(names+spec['ablation'])==set(result['systems'])-set(prior['systems'])
        assert all(result['gates'][k]==v for k,v in prior['gates'].items())
        assert all(result['leave_source_out'][k]==v for k,v in prior['leave_source_out'].items())
        assert len(reasons)==len(names) and proposal==result['decision']['proposed']
        last={'r15':'Y','r16':'V','r17':'L','r18':'C','r20':'H','r21':'T'}[run]
        assert counts['previous_registered']==macros[last+'Registered']
        assert counts['registered_through_'+run]==counts['previous_registered']+counts['new_variants']
        for kind,value in dict(Registered=counts['registered_through_'+run],
                               Tried=macros[last+'Tried']+counts['new_variants'],
                               Analyzed=macros[last+'Analyzed']+counts['new_variants'],
                               TotalRounds=counts['v38_rounds'],TotalRenders=counts['new_audio_clips'],
                               TotalCandidates=macros[last+'TotalCandidates']+len(names),
                               AbsoluteAll=macros[last+'AbsoluteAll']+macros[short+'Absolute'],
                               SelectedAll=macros[last+'SelectedAll']+macros[short+'Selected'],
                               GpuSeconds=fmt(proof['gpu_seconds'],1)).items():
            macros[short+kind]=value
        if run in ('r18','r20','r21'):
            macros[short+'Above']=macros[last+'Above']+sum(
                item['simple']['supported'] and item['simple']['conservative_lower']>0
                for item in result['matched'].values())
        if run=='r15':
            assert proof['jobs'][0]['proof']['payload']==result['technical']['views_sha']
            assert proof['jobs'][0]['proof']['additional_passes']==len(spec['views'])
            macros.update(VPasses=len(spec['views'])+1,VExtra=counts['intermediate_clips'],
                          VCuts=', '.join(map(str,spec['cutoffs'])))
            extraction=committed(run,'extraction')
            assert extraction['jobs']==jobs[:1] and SOURCES[run,'extraction'][2]==proof['extraction']
            assert not proposal and macros['VAbsolute']==macros['VSelected']==0
            assert all(result['gates'][a]['violations']==['stereo'] and
                       all(result['gates'][a][k] for k in ('pq','ssim','kl')) for a in names)
            assert all(all('stereo' in flags['violations'] for flags in result['leave_source_out'][a].values())
                       for a in names)
            focus=result['matched']['g100k5']['simple']
            assert all((result['matched'][a]['simple']['conservative_lower']>0)==(a=='g100k5') for a in names)
            assert all(v>0 for v in focus['leave_source_out'].values()) and focus['undefined']==0
            assert {focus['mixture'][k] for k in ('left','right')}=={'neglr','x40k5'}
            assert all(result['guards'][a]['stereo']['violated'] for a in ('neglr','x40k5'))
            stereo=result['guards']['g100k5']['stereo']
            assert stereo['flips']==stereo['undefined']==stereo['loo_undefined']==0
            assert stereo['ci95'][0]>spec['metrics']['absolute_gate']['guard_ratio_max']
            assert all(len(result['guards'][a])==15 and all(v['eligible'] for v in result['guards'][a].values())
                       for a in names)
            macros.update(VGap=fmt(focus['estimate'],6),VGapCI=interval_item(focus,'conditional_ci95',6),
                          VLower=fmt(focus['conservative_lower'],6),VRatio=fmt(stereo['guard'],6),
                          VRatioCI=interval_item(stereo,'ci95',6),VTagged=stereo['n'],VTagSources=stereo['sources'],
                          VMinOmit=fmt(min(focus['leave_source_out'].values()),6),
                          VMaxOmit=fmt(max(focus['leave_source_out'].values()),6),
                          VStereoMin=fmt(min(stereo['leave_source_out'].values()),6),
                          VStereoMax=fmt(max(stereo['leave_source_out'].values()),6),
                          VGridPairs=sum(len(row)-1 for row in result['importance']['arms']))
            for arm,code in [('paired','Y'),('neg','Neg'),('lr','Swap'),('neglr','Both'),('anchor','Anchor')]:
                macros['VStereo'+code]=fmt(result['guards'][arm]['stereo']['guard'],6)
                for metric,tag in [('ssim','SSIM'),('pq','PQ')]:
                    pair=result['paired_contrasts']['g100k5_minus_'+arm][metric]
                    macros['VD'+tag+code]=fmt(pair['estimate'],6)
                    macros['VD'+tag+code+'CI']=interval_item(pair,'ci95',6)
        elif run=='r16':
            assert jobs[-1]['source']['r15_result']==SOURCES['r15','result'][2]
            assert jobs[-1]['source']['r15_receipts']==SOURCES['r15','receipts'][2]
            assert proof['networks']==result['technical']['networks']
            training=committed('r16','training')
            failed=committed('r16','failure_onlyx16')
            correction=committed('r16','repair_onlyx16')
            assert proof['training']==SOURCES['r16','training'][2] and training['jobs']==jobs[:3]
            assert proof['amendment']==SOURCES['r16','repair_onlyx16'][2]
            assert proof['failure']==SOURCES['r16','failure_onlyx16'][2]==correction['failure']
            assert failed['scored']==0 and failed['output_files']==0
            replacement,=[j for j in jobs if j['remote']['ref']==correction['ref']]
            assert replacement['remote']['sha256']==correction['new_hash']
            assert replacement['proof']['build']==failed['build']
            train=spec['train']
            assert all(j['proof']['payload']==proof['networks'][j['proof']['role']] for j in jobs[:3])
            macros.update(LParams=f"{train['parameters']:,}",LEpochs=train['epochs'],LSeed=train['seed'],
                          LBatch=train['batch'],LRate=train['lr'],LQuantiles=', '.join(map(str,train['quantiles'])))
            rep=train['representation']
            widths=re.search(r'^(\d+) disjoint bands',rep)
            windows=re.search(r'Divide (\d+) and (\d+) frame mean powers by (\d+)',rep)
            settings=re.search(r'clip to \+/-([0-9]+) dB and smooth for (\d+) frames',spec['transform'])
            assert widths and windows and settings
            macros.update(LSteps=f"{jobs[0]['proof']['steps']:,}",LBands=widths[1],
                          LShort=windows[1],LMedium=windows[2],LRef=windows[3],
                          LClamp=settings[1],LSmooth=settings[2],LNetworks=len(training['networks']))
            for arm,letter in [('n100k5','Median'),('h100k5','Interval')]:
                row=result['matched'][arm]['simple']
                macros['L'+letter+'Gap']=fmt(row['estimate'],6)
                macros['L'+letter+'Lower']=fmt(row['conservative_lower'],6)
                macros['L'+letter+'CI']=interval_item(row,'conditional_ci95',6)
                macros['L'+letter+'Support']=row['valid_draws']
                for field in ('pq','ssim'):
                    pair=result['paired_contrasts'][arm+'_minus_paired'][field]
                    macros['L'+letter+field.upper()]=fmt(pair['estimate'],6)
                    macros['L'+letter+field.upper()+'CI']=interval_item(pair,'ci95',6)
            effect=committed('r16','influence')
            assert effect['all_sources_retained'] and effect['result']==SOURCES[run,'result'][2]
            reversal,=effect['flips']
            assert reversal['arm']=='h100k5' and reversal['tag']=='clip'
            assert set(result['gates']['n100k5']['violations'])=={'airy','boom'}
            assert not result['gates']['n100k5']['pq'] and result['gates']['h100k5']['pq']
            assert result['gates']['h100k5']['violations']==['clip']
            clip=result['guards']['h100k5']['clip']
            assert reversal['full']==clip['guard'] and reversal['omission']==clip['leave_source_out'][reversal['source']]
            assert clip['flips']==1 and reversal['omission']<spec['metrics']['absolute_gate']['guard_ratio_max']
            held=result['leave_source_out']['M0'][reversal['source']]
            assert result['guards']['M0']['clip']['violated'] and held['violations']==['bright']
            assert not held['passed'] and result['guards']['M0']['clip']['leave_source_out'][reversal['source']]<=spec['metrics']['absolute_gate']['guard_ratio_max']
            assert all(result['matched'][k]['simple']['valid_draws']==spec['stats']['draws'] and
                       all(v is not None and v>0 for v in result['matched'][k]['simple']['leave_source_out'].values())
                       for k in names)
            better=[a for group in ('r06','r07','r08','r10','r11','r13','r15','r16')
                    for a,item in committed(group,'result')['matched'].items()
                    if item['simple']['supported'] and item['simple']['conservative_lower']>0]
            assert set(better)=={'g100k5',*names} and not macros['LSelectedAll']
            assert result['matched']['n100k5']['m1']['estimate'] is None
            macros.update(LAbove=len(better),LClipsTag=clip['n'],LTagSources=clip['sources'],
                          LGuard=fmt(clip['guard'],6),LGuardCI=interval_item(clip,'ci95',6),
                          LOmit=fmt(reversal['omission'],6),LFlips=clip['flips'],
                          LMOneSupport=result['matched']['n100k5']['m1']['valid_draws'],
                          LNominalPQ=fmt(result['paired_contrasts']['n100k5_minus_A0']['pq']['estimate'],6),
                          LNominalAir=fmt(result['guards']['n100k5']['airy']['guard'],6),
                          LNominalBoom=fmt(result['guards']['n100k5']['boom']['guard'],6))
            for suffix,other in [('Fixed','fixed16'),('Median','n100k5')]:
                for field in ('ssim','pq'):
                    x=result['paired_contrasts']['h100k5_minus_'+other][field]
                    macros['LD'+field.upper()+suffix]=fmt(x['estimate'],6)
                    macros['LD'+field.upper()+suffix+'CI']=interval_item(x,'ci95',6)
        elif run=='r17':
            assert jobs[-1]['source']['r16_result']==SOURCES['r16','result'][2]
            assert jobs[-1]['source']['r16_receipts']==SOURCES['r16','receipts'][2]
            assert spec['inputs']['r15_extraction']==SOURCES['r15','extraction'][2]
            assert spec['inputs']['view_manifest']==result['technical']['views_sha']==proof['views_sha']
            assert spec['inputs']['residual']==result['technical']['model_sha']
            assert len(jobs)==14 and len(jobs[:5])==counts['new_audio_renders']
            assert all(j['proof']['views_sha']==proof['views_sha'] for j in jobs[:5])
            stereo=result['spatial']['stereo']
            assert (stereo['sources'],stereo['clips'])==(macros['VTagSources'],macros['VTagged'])
            from .interpret17 import assessments
            interpretation=assessments(result)
            assert not proposal and all(reasons[name]==['adjusted_lower'] for name in names)
            assert interpretation['consistent_with_cancellation'] and not interpretation['power_pooling_support']
            assert macros['CSelectedAll']==0 and macros['CAbsolute']==len(names)
            assert all(result['matched'][a]['simple']['valid_draws']==spec['stats']['draws'] and
                       all(v is not None and v>0 for v in result['matched'][a]['simple']['leave_source_out'].values())
                       and all(g['passed'] for g in result['leave_source_out'][a].values()) for a in names)
            assert all(result['matched'][a]['simple']['mixture']['right']=='teacher17' and
                       result['matched'][a]['simple']['mixture']['left']=='g40k5' for a in names)
            assert all(not result['matched'][a]['m1']['supported'] for a in names)
            macros.update(CAbove=macros['LAbove']+sum(
                item['simple']['supported'] and item['simple']['conservative_lower']>0
                for item in result['matched'].values()),
                CTeacherMin=fmt(100*min(result['matched'][a]['simple']['mixture']['prob_right']
                                        for a in names),1),
                CStereoA=fmt(result['guards']['b100k5']['stereo']['guard'],5),
                CStereoB=fmt(result['guards']['e100k5']['stereo']['guard'],5))
            for alias,key in [('FixedCov','e100k5_minus_power17_covariance'),
                              ('FixedRms','e100k5_minus_power17_absolute'),
                              ('TeacherCov','b100k5_minus_teacher17_covariance')]:
                metric=stereo['summaries'][key]
                assert metric['omissions']==stereo['sources'] and metric['valid_draws']==spec['stats']['draws']
                macros['C'+alias]=fmt(metric['estimate'],5)
                macros['C'+alias+'CI']=interval_item(metric,'ci95',5)
            assert stereo['summaries']['e100k5_minus_power17_covariance']['ci95'][0]>0
            assert stereo['summaries']['e100k5_minus_power17_absolute']['ci95'][1]<0
            assert result['paired_contrasts']['e100k5_minus_b100k5']['ssim']['ci95'][1]<0
            assert '2048 samples and 512 hop' in spec['transform']
            macros.update(CTimed=jobs[0]['proof']['timed_clips'],CViews=len(spec['views'])+1,
                          CFft=re.search(r'(\d+) samples and 512 hop',spec['transform'])[1],
                          CCancellation=int(interpretation['consistent_with_cancellation']),
                          CPowerBenefit=int(interpretation['power_pooling_support']))
            for alias,key in [('Excess','excess_loss'),('Width','raw_f_minus_p'),
                              ('Error','b100k5_error_vs_g')]:
                block=stereo['summaries'][key]
                macros['C'+alias]=fmt(block['estimate'],6)
                macros['C'+alias+'CI']=interval_item(block,'ci95',6)
        elif run=='r21':
            assert len(jobs)==14 and names==['balance21']
            failed=committed('r21','failure_mean21')
            repair=committed('r21','repair_mean21')
            assert proof['amendment']==SOURCES['r21','repair_mean21'][2]
            assert proof['failure']==SOURCES['r21','failure_mean21'][2]==repair['failure']
            assert failed['remote']['sha256']==repair['old_hash'] and failed['remote']['ref']==repair['old_ref']
            assert failed['scored']==failed['output_files']==0 and failed['status']=='ERROR'
            replacement,=[j for j in jobs if j['remote']['ref']==repair['ref']]
            assert replacement['proof']['role']==failed['role']=='mean21'
            assert replacement['proof']['build']==failed['build']==repair['build']
            assert replacement['remote']['sha256']==repair['new_hash']
            assert proof['cpu_worker_wall_seconds']+proof['unmetered_reserve_seconds']<3600*spec['compute']['cpu_hours_max']
            macros.update(PFailureReserve=proof['unmetered_reserve_seconds'],PFailedScores=failed['scored'])
            assert proof['level_training']==SOURCES['r16','training'][2]==spec['inputs']['r16_training']
            assert proof['networks']==result['technical']['networks']=={'fitboth':spec['inputs']['fitboth']}
            assert committed('r16','training')['networks']['fitboth']==spec['inputs']['fitboth']
            for k in ('result','receipts'):
                assert jobs[-1]['source']['r20_'+k]==SOURCES['r20',k][2]
            for j in jobs[:5]:
                rec=j['proof']
                assert rec['network_sha']==proof['networks'].get(spec['predictors'][rec['role']])
                assert rec['constructed_checks'] and rec['conservation_n']==result['clips']
                assert rec['conservation_max']<=spec['scaling']['output_l1_max']
                assert rec['solver_error']<=spec['scaling']['internal_l1_max']
            macros.update(PLimit=spec['scaling']['max_iterations'],PMaxError=spec['scaling']['output_l1_max'])
        else:
            assert run in ('r18','r20')
            for key in ('result','receipts'):
                assert jobs[-1]['source'][predecessor+'_'+key]==SOURCES[predecessor,key][2]
            training=committed(run,'training')
            assert proof['training']==SOURCES[run,'training'][2] and training['jobs']==jobs[:3]
            assert proof['networks']==result['technical']['networks']==training['networks']
            expected,control={'r18':('f100k5','simple18'),'r20':('time20','mean20')}[run]
            assert len(jobs)==17 and names==[expected]
            if run=='r18':
                from .component_claims import components
                review=components(spec,result,proposal)
                q=result['matched'][expected]
                full=q['simple']
                assert not review['primary'] and all(v['positive'] and not v['supported']
                                                       for v in review['direct'].values())
                assert reasons[expected]==['pq','boom','bright','clarity','clip','stereo','vocal']
                assert q['m1']['estimate'] is None and q['m1']['valid_draws']==0
                assert [full['mixture'][side] for side in ('left','right')]==['direct18','real18']
                assert all(not result['gates'][v]['passed'] for v in ('direct18','real18'))
                assert all(value is not None and value>0 for value in full['leave_source_out'].values())
                assert all(not row['pq'] and {'clarity','stereo'}<=set(row['violations'])
                           for row in result['leave_source_out'][expected].values())
                contrast=result['paired_contrasts'][expected+'_minus_A0']['pq']
                macros.update(HPQChange=fmt(contrast['estimate'],4),
                              HPQInterval=interval_item(contrast,'ci95',4),
                              HGuardFailures=len(result['gates'][expected]['violations']),
                              HStereo=fmt(result['guards'][expected]['stereo']['guard'],4),
                              HRight=fmt(100*full['mixture']['prob_right'],2),
                              HMatched=fmt(full['estimate'],6), HBound=fmt(full['conservative_lower'],6))
            if run=='r20':
                c=names[0]
                delta=result['paired_contrasts'][c+'_minus_A0']['pq']
                match=result['matched'][c]['simple']
                violations=result['gates'][c]['violations']
                macros.update(TPQChange=fmt(delta['estimate'],5),TPQInterval=interval_item(delta,'ci95',5),
                              TMatched=fmt(match['estimate'],6),TBound=fmt(match['conservative_lower'],6),
                              TMatchedCI=interval_item(match,'conditional_ci95',6),
                              TGuardFailures=len(violations),TDirectSSIM=fmt(result['systems'][c]['ssim'],5),
                              TClip=fmt(result['guards'][c]['clip']['guard'],5),
                              TClipCI=interval_item(result['guards'][c]['clip'],'ci95',5),
                              TClipOmit=fmt(result['guards'][c]['clip']['leave_source_out']['1458848'],5))
                assert violations==['clip'] and not proposal
                assert result['guards'][c]['clip']['flips']==1 and result['leave_source_out'][c]['1458848']['passed']
                assert match['conservative_lower']<0 and match['supported']
                assert match['mixture']['left']=='n100k5' and match['mixture']['right']=='h100k5'
                for code,baseline in [('Free','free20'),('Mean','mean20')]:
                    comparison=result['paired_contrasts'][c+'_minus_'+baseline]['ssim']
                    macros['TAgainst'+code]=fmt(comparison['estimate'],6)
                    macros['TAgainst'+code+'CI']=interval_item(comparison,'ci95',6)
            train=spec['train']
            for suffix,value in dict(Params=f"{train['parameters']:,}",Epochs=train['epochs'],Seed=train['seed'],
                                     Batch=train['batch'],Rate=train['lr'],Steps=jobs[0]['proof']['steps']).items():
                macros[short+suffix]=value
            for j in jobs[3:8]:
                rec=j['proof']
                key=spec['predictors'][rec['role']]
                assert rec['network_sha']==training['networks'].get(key)
                assert (key is None)==(rec['role']==control)
                if run=='r20':
                    if rec['role']=='free20':
                        assert rec['conservation_n']==0 and rec['conservation_max'] is None
                    else:
                        assert rec['conservation_n']==result['clips'] and 0<=rec['conservation_max']<=1e-5
    elif run=='r13':
        training=committed('r13','training')
        assert training['protocol']==result['protocol'] and training['protocol_commit']==proof['protocol_commit']
        assert proof['training']==SOURCES['r13','training'][2] and jobs[:6]==training['jobs']
        assert result['decision']['status']=='review_required'
        assert result['technical']['model_sha']==training['fit_sha256']==jobs[5]['proof']['payload']
        assert spec['inputs']['r12_parity']==SOURCES['r12','parity'][2]
        assert spec['inputs']['r11_result']==SOURCES['r11','result'][2]
        assert [j['proof']['role'] for j in jobs]==spec['compute']['jobs']
        assert [j['remote']['gpu'] for j in jobs]==[True]*5+[False]*14
        assert set(result['technical']['drifts'])==set(spec['frozen_controls'])
        assert result['sources']==macros['Sources'] and result['clips']==macros['Clips']
        counts=spec['counting']
        assert counts['prior_fully_analyzed']==macros['WHistory']
        assert counts['prior_registered']==macros['JRegistered']
        assert counts['prior_measured_at_least_partially']==macros['JTried']
        assert counts['new_candidates']==len(names)
        assert counts['new_controls']==len(spec['ablation'])
        assert counts['new_variants']==len(names)+len(spec['ablation'])
        assert counts['new_audio_clips']==sum(j['proof']['clips'] for j in jobs[6:10])
        assert all(job['proof']['model_sha']==training['fit_sha256'] for job in jobs[6:10])
        assert counts['registered_through_r13']==macros['JRegistered']+counts['new_variants']
        fit=jobs[5]['proof']
        assert fit['sources']==macros['TrainSources'] and f"{fit['clips']:,}"==macros['TrainClips']
        assert len(fit['folds'])==macros['Folds'] and fit['penalty']==spec['train']['penalty']
        assert all(row['proof']['sources']==jobs[0]['proof']['sources'] for row in jobs[:5])
        assert set(spec['modes'])==set('ycei')
        assert all(x in spec['control_names'] for x in ('A0','M0','k05','k1'))
        windows=re.search(r'means of (\d+) and (\d+) frames',spec['train']['representation'])
        assert windows is not None
        desc=spec['train']['representation']
        exponent=re.search(r'floored at 1e-(\d+), add 1e-(\d+)',desc)
        variance=re.search(r'variance floor 1e-(\d+)',spec['train']['fit'])
        caps=re.search(r'\[-(\d+),\d+\].*\[-(\d+),\d+\] dB',desc)
        assert all(v is not None for v in (exponent,variance,caps))
        def inverse_power(v):
            return '10^{-'+str(v)+'}'
        kl_name,=[k for k in spec['metrics']['secondary'] if re.fullmatch(r'kl[0-9]+',k)]
        macros.update(KLScale=kl_name[2:],YDenFloor=inverse_power(exponent[1]),YLogFloor=inverse_power(exponent[2]),
                      YVarFloor=inverse_power(variance[1]),YCueCap=caps[1],YTargetCap=caps[2])
        same=[result['paired_contrasts'][a+'_minus_'+c+a[1:]] for a in names for c in 'tvwcei']
        assert all(x[k]['ci95'][0]>0 for x in same for k in ('pq','ssim'))
        focus=result['matched']['y40k5']['simple']
        assert all(v is not None and v>0 for v in focus['leave_source_out'].values())
        assert all(result['matched'][k]['simple']['estimate']<0 for k in names if k!='y40k5')
        assert all('paired' in {result['matched'][k]['simple']['mixture'][side] for side in ('left','right')}
                   for k in names)
        assert macros['YAbsolute']==macros['YCandidates'] and macros['YSelected']==0
        assert result['gates']['paired']['passed'] and result['gates']['t20k0']['passed']
        assert all(r['passed'] for a in names for r in result['leave_source_out'][a].values())
        assert all(result['matched'][a]['simple']['valid_draws']==result['draws'] for a in names)
        assert all(not result['gates'][a]['passed'] and result['gates'][a]['violations']
                   for a in ('intercept','single','stationary'))
        paired=result['paired_contrasts']['paired_minus_M0']
        macros.update(YDirect=len(same),YFocus=fmt(focus['estimate'],6),
                      YInterval=interval_item(focus,'conditional_ci95',6),
                      YFocusLow=fmt(focus['conservative_lower'],6),
                      YMinOmit=fmt(min(focus['leave_source_out'].values()),6),
                      YMaxOmit=fmt(max(focus['leave_source_out'].values()),6),
                      YBaseDeltaPQ=fmt(paired['pq']['estimate'],6),YBaseDeltaS=fmt(paired['ssim']['estimate'],6),
                      YBaseIntPQ=interval_item(paired['pq'],'ci95',6),YBaseIntS=interval_item(paired['ssim'],'ci95',6))
        macros.update(YFolds=len(fit['folds']),YFoldSize=jobs[0]['proof']['sources'],YPenalty=fit['penalty'],
                      YShort=windows[1],YLong=windows[2],
                      YCap=re.search(r'cap at (\d+) dB',spec['transform'])[1],
                      YFeatures=re.search(r'1,(\d+) features,target',spec['train']['fit'])[1],
                      YMethods=len(spec['renders']),YVariants=counts['new_variants'],
                      YTotalCandidates=macros['WTotalCandidates']+len(names),
                      YTotalRenders=counts['new_audio_clips'],YTotalRounds=counts['v38_rounds'],
                      YRegistered=counts['registered_through_r13'],
                      YTried=counts['prior_measured_at_least_partially']+counts['new_variants'],
                      YAnalyzed=counts['prior_fully_analyzed']+counts['new_variants'],
                      YAbsoluteAll=sum(macros[k+'Absolute'] for k in 'UDMQWY'),
                      YSelectedAll=sum(macros[k+'Selected'] for k in 'UDMQWY'),
                      YGpuSeconds=fmt(training['gpu_seconds'],1),YCuts=', '.join(map(str,spec['cutoffs'])))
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
    if run in ('r15','r16','r17','r18','r20','r21'):
        def fixed(pair):
            a,b=pair
            row=result['paired_contrasts'][a+'_minus_'+b]
            yield a
            yield b
            for key in ('ssim','pq'):
                assert row[key]['valid_draws']==spec['stats']['draws']
                yield fmt(row[key]['estimate'],6)
                yield interval_item(row[key],'ci95',6)
        def sensitivity(a):
            m=result['matched'][a]['simple']
            valid=[x for x in m['leave_source_out'].values() if x is not None]
            yield a
            yield fmt(min(valid) if valid else None,5)
            yield fmt(max(valid) if valid else None,5)
            yield str(result['sources']-len(valid))
            yield str(sum(not q['passed'] for q in result['leave_source_out'][a].values()))
            yield fmt(max(r['guard'] for r in result['guards'][a].values() if r['eligible']),5)
            fad=result['paired_contrasts'][a+'_minus_A0']['fad_clap']
            yield fmt(fad['estimate'],5)
            yield interval_item(fad,'paired_percentile_ci95',5)
        if run=='r15':
            grid=result['importance']['arms']
            assert [row[-1] for row in grid]==names and all(len(row)==9 for row in grid)
            pairs=[(row[-1],c) for row in grid for c in row[:-1]]
            def study(a):
                q=result['matched'][a]['simple']
                guard=result['guards'][a]['stereo']
                yield a
                yield fmt(result['systems'][a]['pq'],5)
                yield fmt(result['systems'][a]['ssim'],5)
                yield fmt(q['estimate'],6)
                yield interval_item(q,'conditional_ci95',6)
                yield str(q['valid_draws'])
                yield fmt(q['conservative_lower'],6)
                yield fmt(guard['guard'],5)
                yield interval_item(guard,'ci95',5)
            extra['r15_stereo.tex']=table(study,names)
            def projection(arm):
                yield arm
                for k in ('pq','ssim','kl1000','fad_clap'):
                    yield fmt(result['systems'][arm][k],5)
                for k in ('clip','bright','stereo'):
                    yield fmt(result['guards'][arm][k]['guard'],5)
                yield interval_item(result['guards'][arm]['stereo'],'ci95',5)
            extra['r15_absolute.tex']=table(projection,['paired','neg','lr','neglr','anchor','g100k5'])
        elif run=='r16':
            pairs=[(a,b) for a in names for b in ['k05','paired','g100k5',*spec['renders']] if a!=b]
            def attribute(key):
                arm,tag=key
                item=result['guards'][arm][tag]
                yield arm
                yield tag
                yield str(item['sources'])
                yield str(item['n'])
                yield fmt(item['guard'],6)
                yield interval_item(item,'ci95',6)
                yield str(item['flips'])
                yield fmt(min(item['leave_source_out'].values()),6)
                yield fmt(max(item['leave_source_out'].values()),6)
            extra['r16_attributes.tex']=table(attribute,[(a,k) for a in [*names,'fixed16']
                                                        for k in ('clip','airy','boom','stereo')])
        elif run=='r17':
            pairs=[(a,b) for a in names for b in ['k05','paired','neg','g100k5','n100k5','h100k5',
                                                    *spec['renders']] if a!=b]
            def diagnostic_row(item):
                key,caption=item
                yield caption
                for group in ('all','stereo'):
                    v=result['spatial'][group]['summaries'][key]
                    assert v['valid_draws']==spec['stats']['draws']
                    assert v['omissions']==result['spatial'][group]['sources']
                    yield fmt(v['estimate'],6)
                    yield interval_item(v,'ci95',6)
                    yield fmt(v['omit_min'],6)
                    yield fmt(v['omit_max'],6)
            probes=[('mid_loss','Mid loss'),('side_loss','Side loss'),('excess_loss','Side minus mid'),
                    ('raw_p','Raw P bias'),('raw_f','Raw F bias'),('raw_f_minus_p','Raw F minus P')]
            probes += [(a+'_'+suffix,a+' '+label) for a in spec['renders'] for suffix,label in
                       [('signed','bias'),('cov_vs_A0','cov. gap')]]
            for first,second in [('b100k5','teacher17'),('e100k5','power17'),('e100k5','b100k5')]:
                for key,label in [('absolute','RMS error'),('covariance','cov. error')]:
                    probes.append((first+'_minus_'+second+'_'+key,first+' vs. '+second+', '+label))
            extra['r17_spatial.tex']=table(diagnostic_row,probes)
            def stereo_check(arm):
                g=result['guards'][arm]['stereo']
                assert (g['n'],g['sources'])==(macros['VTagged'],macros['VTagSources'])
                assert g['eligible'] and not g['undefined'] and not g['loo_undefined']
                yield arm
                yield fmt(g['guard'],5)
                yield interval_item(g,'ci95',5)
                yield str(g['flips'])
            extra['r17_width.tex']=table(stereo_check,['g100k5',*spec['renders']])
            eps=re.search(r'RMS\(mid\)\+1e-(\d+)',spec['spatial_diagnostics']['final'])
            macros.update(CMidEpsilon=eps[1],CMOneA=result['matched'][names[0]]['m1']['valid_draws'],
                          CMOneB=result['matched'][names[1]]['m1']['valid_draws'])
            def stereo_row(item):
                key,caption=item
                value=result['spatial']['stereo']['summaries'][key]
                yield caption
                yield fmt(value['estimate'],6)
                yield interval_item(value,'ci95',6)
                yield fmt(value['omit_min'],6)
                yield fmt(value['omit_max'],6)
            attribution=[(arm+'_error_vs_g',arm+' vs. g100k5') for arm in spec['renders']]
            attribution.extend([('side_at_p','Side at P'),('side_at_f','Side at F'),
                                ('side_at_power','Side at pooled power'),('cross_interaction','Interaction')])
            extra['r17_attribution.tex']=table(stereo_row,attribution)
            def components(key):
                title,block=key
                yield title
                for field in ('pq','ssim','kl1000','fad_clap'):
                    span='paired_percentile_ci95' if field=='fad_clap' else 'ci95'
                    yield fmt(block[field]['estimate'],6)
                    yield interval_item(block[field],span,6)
            rows=[(a+' vs. '+b,result['paired_contrasts'][a+'_minus_'+b])
                  for a,b in spec['importance']['effects'].values()]
            extra['r17_components.tex']=table(components,rows+[('Interaction',result['interaction'])])
            def times(j):
                p=j['proof']
                assert p['timed_clips']==macros['CTimed']
                yield p['role']
                for field in ('cross','postprocess'):
                    yield fmt(p['timing'][field],2)
                yield fmt(p['scoring_seconds'],2)
                yield fmt(p['diagnostic_seconds'],2)
                yield fmt(p['elapsed'],2)
            extra['r17_costs.tex']=table(times,jobs[:5])
        elif run in ('r18','r20','r21'):
            reference=['k05','paired','neg','g100k5','n100k5','h100k5','b100k5','e100k5']
            if run in ('r20','r21'):
                reference.append('f100k5')
            if run=='r21':
                reference+=['time20','free20']
                def scaling(job):
                    record=job['proof']
                    yield record['role']
                    yield str(record['peak_iterations'])
                    for key in ('frequency_l1','frame_l1','min_gain','max_gain'):
                        yield format(record[key],'.4g')
                def interaction(k):
                    entry=result['interaction'][k]
                    assert entry['valid_draws']==spec['stats']['draws']
                    yield {'pq':'PQ','ssim':'SSIM','kl1000':'$K$','fad_clap':'FAD'}[k]
                    yield fmt(entry['estimate'],6)
                    yield interval_item(entry,'paired_percentile_ci95' if k=='fad_clap' else 'ci95',6)
                extra['r21_scaling.tex']=table(scaling,jobs[:5])
                extra['r21_interaction.tex']=table(interaction,('pq','ssim','kl1000','fad_clap'))
            pairs=[(a,b) for a in names for b in reference+spec['renders'] if a!=b]
            def phase_times(job):
                row=job['proof']
                yield row['role']
                yield str(row['timed_clips'])
                for key in ('filter_seconds','score_seconds','elapsed'):
                    yield fmt(row[key],2)
            extra[run+'_costs.tex']=table(phase_times,jobs[:5] if run=='r21' else jobs[3:8])
            def phase_arms(a):
                yield a
                for key in ('pq','ssim','kl1000','fad_clap'):
                    yield fmt(result['systems'][a][key],5)
                for key in ('stereo','bright','clip'):
                    yield fmt(result['guards'][a][key]['guard'],5)
                yield 'yes' if result['gates'][a]['passed'] else 'no'
            extra[run+'_absolute.tex']=table(phase_arms,spec['renders'])
        extra[run+'_controls.tex']=('\\midrule\n'.join(
            table(fixed,[pair for pair in pairs if pair[0]==a]) for a in names))
        extra[run+'_sensitivity.tex']=table(sensitivity,names)
    if run=='r13':
        def effect(pair):
            a,c=pair
            contrast=result['paired_contrasts'][a+'_minus_'+c+a[1:]]
            yield a
            yield c+a[1:]
            for metric in ('ssim','pq'):
                item=contrast[metric]
                assert item['valid_draws']==spec['stats']['draws']
                yield fmt(item['estimate'],5)
                yield interval_item(item,'ci95',5)
        extra['r13_controls.tex']=table(effect,[(a,c) for a in names for c in 'tvwcei'])
        def fad13(a):
            row=result['paired_contrasts'][a+'_minus_A0']['fad_clap']
            assert row['method'] in ('paired source BCa','paired delete-group jackknife t')
            fallback=row['method']=='paired delete-group jackknife t'
            yield a
            yield fmt(row['estimate'],5)
            yield 'JK' if fallback else 'BCa'
            yield fmt(row['jackknife_estimate'] if fallback else row['estimate'],5)
            yield interval_item(row,'ci95',5)
            yield interval_item(row,'paired_percentile_ci95',5)
        extra['r13_fad.tex']=table(fad13,names)
        def absolute_y(arm):
            yield arm
            item=result['paired_contrasts'][arm+'_minus_A0']
            for key in ('pq','ssim'):
                yield fmt(item[key]['estimate'],5)
                yield interval_item(item[key],'ci95',5)
            yield fmt(result['systems'][arm]['kl1000'],5)
            yield fmt(max(r['guard'] for r in result['guards'][arm].values() if r['eligible']),5)
            yield 'yes' if result['gates'][arm]['passed'] else 'no'
        extra['r13_absolute.tex']=table(absolute_y,['M0','k05',*spec['renders'],*names])
        assert all(x>0 for x in [v['pq']['estimate'] for v in same]+[v['ssim']['estimate'] for v in same])
        assert all(all(o['passed'] for o in result['leave_source_out'][a].values()) for a in names)
        assert result['matched']['y40k5']['simple']['mixture']['left']=='t20k0'
        assert result['matched']['y40k5']['simple']['mixture']['right']=='paired'
        macros.update(YMinDeltaS=fmt(min(v['ssim']['estimate'] for v in same),6),
                      YMaxDeltaS=fmt(max(v['ssim']['estimate'] for v in same),6),
                      YMinDeltaPQ=fmt(min(v['pq']['estimate'] for v in same),6),
                      YMaxDeltaPQ=fmt(max(v['pq']['estimate'] for v in same),6),
                      YProb=fmt(result['matched']['y40k5']['simple']['mixture']['prob_right'],5),
                      YComparatorFailures=sum(not r['passed'] for r in result['leave_source_out']['t20k0'].values()))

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
        keep=result['coverage'].get(arm)
        if run in ('r15','r16','r17','r18','r20','r21') and arm in spec['renders']:
            assert keep is None
            keep=1.0
        table_out.writerow([arm,'candidate' if arm in names else 'control',x['pq'],x['ssim'],x['kl1000'],
            x['fad_clap'],keep,g['passed'],' '.join(g['violations']),q.get('estimate'),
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


def forest(extended=False):
    """Generate a vector forest plot of the reported conditional intervals only."""
    group={'r06':'U','r07':'D','r08':'M','r10':'Q'}
    if extended:
        group.update(r11='W',r13='Y')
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
    if extended:
        assert n==26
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
        ink='blue!50!black' if letter in ('U','M','W') else 'black'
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
    components=committed('credits','credit_components')
    assert components['parent']==SOURCES['credits','catalog_recheck'][2] and components['split']==current['split']
    groups=components['groups']['joint']
    assert groups['val_per_component']=={'1':current['validation']['identified']}
    assert groups['val_linked_to_train']==flags['validation_sources_sharing_name']==groups['shared_components']
    macros.update(CreditLinkedTraining=groups['train_linked_to_val'],CreditTraining=current['train']['identified'],
                  CreditVal=current['validation']['identified'],
                  CreditTrainIDs=flags['train_sources_with_artist_id'],
                  CreditValIDs=flags['val_sources_with_artist_id'],
                  CreditShared=flags['validation_sources_sharing_name'])


def held_round(macros):
    spec=committed('r12','protocol')
    fix=committed('r12','repair')
    rec=committed('r12','parity')
    assert rec['status']=='technical_hold' and rec['accepted_attempt'] is None
    assert rec['protocol_commit']==SOURCES['r12','protocol'][1]
    assert rec['protocol']==fix['protocol']==SOURCES['r12','protocol'][2]
    assert rec['repair_commit']==SOURCES['r12','repair'][1] and rec['repair']==SOURCES['r12','repair'][2]
    assert spec['inputs']['r11_result']==SOURCES['r11','result'][2]
    assert spec['counting']['prior_distinct_new']==macros['WHistory']
    assert [v['proof']['role'] for v in rec['jobs']]==spec['renders']
    assert all(v['proof']['clips']==macros['Clips'] and v['proof']['sources']==macros['Sources']
               for v in rec['jobs'])
    assert rec['affected_ids']==fix['failed_ids'] and rec['affected_controls']==fix['roles']
    ids=set(fix['failed_ids'])
    bad={k+'/'+s for k in fix['roles'] for s in ids}
    errors=[]
    assert len(rec['repairs'])==3
    for report in rec['repairs']:
        proof=report['proof']
        assert proof['registration']==rec['repair'] and proof['revision']==rec['repair_commit']
        assert not proof['accepted'] and proof['scored']==0 and not proof['corrected']
        diag=report['diagnostics']
        assert not diag['accepted'] and set(diag['rerendered'])==bad
        errors.extend(diag['rerendered'].values())
    assert min(errors)>fix['tolerance']
    assert spec['counting']['new_audio_clips']-len(bad)==rec['valid_original_rows']
    n=spec['counting']['new_variants']
    assert n==len(spec['ablation'])+len(spec['alternatives'])
    assert macros['WHistory']+n==spec['counting']['total_distinct_new_v38']
    macros.update(JPlanned=n,JMethods=len(spec['renders']),JMissing=n-len(spec['renders']),
                  JErrIDs=len(ids),JErrSources=len({x.rsplit('_',1)[0] for x in ids}),
                  JErrCells=len(bad),JControlsAffected=len(fix['roles']),JRepairs=len(rec['repairs']),
                  JTried=macros['WHistory']+len(spec['renders']),
                  JRegistered=spec['counting']['total_distinct_new_v38'],
                  JTotalRounds=spec['counting']['v38_rounds'],
                  JMassMax=fmt(max(errors),5),JMassLimit=fmt(fix['tolerance'],6))


def constrained(macros):
    run='r14'
    spec,result,rec=(committed(run,name) for name in ('protocol','result','receipts'))
    assert spec['run_id']==result['version']==run
    assert rec['protocol_commit']==rec['proof']['revision']==SOURCES[run,'protocol'][1]
    assert SOURCES[run,'protocol'][2]==rec['protocol']==result['protocol']
    assert rec['proof']['payload']==SOURCES[run,'result'][2]
    assert spec['inputs']['r11_result']==SOURCES['r11','result'][2]
    assert spec['inputs']['r09_result']==SOURCES['r09','result'][2]
    assert spec['inputs']['resamples']==rec['proof']['weights']==result['technical']['weights']
    assert result['sources']==macros['Sources'] and result['clips']==macros['Clips']
    assert result['technical']['passed'] and result['decision']['status']=='diagnostic_only'
    assert result['decision']['eligible']==[] and result['decision']['proposed'] is None
    assert set(spec['controls'])==set(result['systems']) and spec['counting']['new_variants']==0
    assert spec['counting']['previous_registrations']==macros['YRegistered']
    rows=[]
    support=[]
    detail=[]
    anchors=result['geometry']['anchors']
    assert set(anchors)==set(spec['operating_points'])
    for a in spec['operating_points']:
        row=anchors[a]
        assert row['point_status']=='both' and result['gates'][a]['passed']
        c=row['contrasts']
        ug,hg=(row['programs'][x+'_program']['optimum'] for x in ('clip','global'))
        main=c['against_full']
        values=[row['target'],row['control'],hg,row['upper'],ug,main['point']]
        rows.append(' & '.join([a,*[fmt(x,5) for x in values],
            interval_item(main,'conditional_ci95',5),str(main['supported_draws']),
            fmt(main['conservative_low'],5)])+LINE)
        statuses=row['draw_status']
        assert sum(statuses.values())==spec['stats']['draws']
        support.append(' & '.join([a,*[str(statuses.get(k,0)) for k in
            ('both','clip_only','global_only','neither','pq_floor','denominator')]])+LINE)
        # Remove negative zero after display rounding only. Preserve raw estimates in Git.
        def shown(x):
            value=fmt(x,5)
            return '0.00000' if value=='-0.00000' else value
        for key,display in [('against_full','U_g-H'),('joint','U_g-H_g'),
                           ('unrestricted','U-H'),('clip_cost','U-U_g'),('global_cost','H-H_g')]:
            v=c[key]
            assert v['supported_draws']+v['missing']==spec['stats']['draws']
            assert len(v['leave_source_out'])==result['sources']
            loo=[x for x in v['leave_source_out'].values() if x is not None]
            detail.append(' & '.join([a,'$'+display+'$',shown(v['point']),
                interval_item(v,'conditional_ci95',5).replace('-0.00000','0.00000'),str(v['supported_draws']),
                shown(v['conservative_low']),shown(v['conservative_high']),
                shown(min(loo) if loo else None),shown(max(loo) if loo else None),
                str(result['sources']-len(loo))])+LINE)
    q=anchors['t35k5']['contrasts']['against_full']
    assert all(set(a['draw_status'])=={'both','pq_floor'} for a in anchors.values())
    assert all(a['programs']['clip_program']['active']==['clip'] for a in anchors.values())
    assert all(abs(a['contrasts']['global_cost']['point'])<1e-7 for a in anchors.values())
    assert result['decision']['screen']=='indeterminate'
    macros.update(FMissing=anchors['t35k5']['draw_status']['pq_floor'],
                  FAbsCost=fmt(max(a['contrasts']['clip_cost']['point'] for a in anchors.values()),7),
                  FFocusInterval=interval_item(q,'conditional_ci95',6))
    macros.update(FControls=len(spec['controls']),FQuestions=len(anchors),
                  FTotalRounds=spec['counting']['v38_rounds'],FFocus=fmt(q['point'],6),
                  FFocusLow=fmt(q['conservative_low'],6),FFocusHigh=fmt(q['conservative_high'],6),
                  FFocusSupport=q['supported_draws'],FGuardCount=len(spec['guard_counts']),
                  FFloor=spec['direction_screen']['materiality'])
    return {f'r14_{key}.tex':'\n'.join(lines)+'\n' for key,lines in
            [('geometry',rows),('support',support),('effects',detail)]}


def concentration(macros):
    """Describe R16 sensitivity from the registered follow-up. No additional candidate."""
    parent=committed('r16','result')
    note=committed('r16','influence_correction')
    spec,failed,repair,rec,data=(committed('r19',n) for n in
                                 ('protocol','failure','repair','receipts','result'))
    assert note['original']==SOURCES['r16','influence'][2] and note['result']==SOURCES['r16','result'][2]
    fix=repair['repair']
    assert fix['protocol']==failed['protocol']==SOURCES['r19','protocol'][2]
    assert fix['correction']==SOURCES['r16','influence_correction'][2]
    assert fix['failure']==rec['prior_error']==SOURCES['r19','failure'][2]
    assert failed['status']=='ERROR' and failed['output_files']==0
    assert rec['proof']['payload']==SOURCES['r19','result'][2]
    assert rec['protocol_commit']==rec['proof']['revision']==SOURCES['r19','repair'][1]
    assert data['protocol']==SOURCES['r19','repair'][2]==rec['proof']['protocol']
    assert spec['parent_hashes']['result']==repair['parent_hashes']['result']==SOURCES['r16','result'][2]
    assert spec['cohorts']==repair['cohorts'] and spec['direct']==repair['direct']
    assert data['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
    assert data['technical']['passed'] and data['technical']['max_drift']<=spec['tolerance']
    assert data['draws']==spec['stats']['draws'] and data['seed']==spec['stats']['seed']
    assert data['attributes'].keys()==spec['cohorts'].keys()==parent['guards']['A0'].keys()
    entries=[]
    for name,row in sorted(data['attributes'].items()):
        roster=spec['systems'] if name=='clip' else spec['direct']
        assert set(roster)==set(row['arms'])
        assert [row['sources'],row['n']]==spec['cohorts'][name]
        assert row['dominant_flips']==sum(r['dominant_flips'] for r in row['arms'].values())
        for arm,r in row['arms'].items():
            frozen=parent['guards'][arm][name]
            assert abs(r['estimate']-frozen['guard'])<=spec['tolerance']
            assert r['dominant_flips']+r['other_flips']==frozen['flips']
            assert r['valid_draws']==data['draws']
            assert sum(g['n'] for g in r['conditional'])==data['draws']
        entries.append(' & '.join((name,str(row['sources']),str(row['n']),fmt(row['max_share'],4),
                       fmt(row['denominator_count'],2),str(len(roster)),str(row['dominant_flips'])))+LINE)
    clip=data['attributes']['clip']
    assert clip['marked_is_dominant'] and clip['dominant_clips']==1
    assert [k for k,r in data['attributes'].items() if r['max_share']>.5]==['clip']
    assert all(r['estimate']>spec['metrics']['absolute_gate']['guard_ratio_max']
               for r in clip['arms'].values() if r['dominant_flips'])
    target=clip['arms']['h100k5']
    assert target['dominant_flips'] and not target['other_flips']
    assert abs(target['dominant_omitted']-parent['guards']['h100k5']['clip']['leave_source_out'][note['source']])<=spec['tolerance']
    groups=target['conditional']
    assert [g['copies'] for g in groups]==['none','once','repeated']
    assert groups[0]['above']==0 and all(g['above']==g['n'] for g in groups[1:])
    macros.update(DenShare=fmt(100*clip['max_share'],2),DenFlips=clip['dominant_flips'],
                  DenPanel=len(clip['arms']),DenOthers=len(spec['direct']),
                  DenTerms=fmt(clip['denominator_count'],3),DenTags=len(data['attributes']),
                  DenMissing=f"{groups[0]['n']:,}",DenSingle=f"{groups[1]['n']:,}",
                  DenMore=f"{groups[2]['n']:,}",DenContribution=fmt(target['dominant_contribution'],6),
                  DenDelta=fmt(clip['contrasts']['h100k5_minus_M0']['estimate'],6),
                  DenDeltaCI=interval_item(clip['contrasts']['h100k5_minus_M0'],'ci95',6))
    return {'r19_concentration.tex':'\n'.join(entries)+'\n'}


def paired_stereo_counts(macros):
    """Post hoc C diagnostic. Consume only committed sign grids, never rerun the worker."""
    spec,rec,result=(committed('r22',stem) for stem in ('protocol','receipt','result'))
    assert result['stage']==spec['stage']=='paired_stereo_diagnostic' and result['passed']
    assert result['protocol']==rec['proof']['protocol']==SOURCES['r22','protocol'][2]
    assert rec['protocol_commit']==rec['proof']['revision']==SOURCES['r22','protocol'][1]
    assert rec['proof']['payload']==SOURCES['r22','result'][2]
    assert rec['proof']['meta']==spec['clean_manifest'] and rec['proof']['weights']==result['weights']['stereo']
    assert rec['remote']['private'] and not rec['remote']['gpu'] and not rec['remote']['internet']
    assert result['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
    assert result['new_variants']==0 and len(result['cases'])==8
    for k in ('protocol','result','receipts'):
        assert result['parent_hashes'][k]==spec['parent_hashes'][k]==SOURCES['r17',k][2]
    assert result['max_drift']<=spec['anchor_tolerance'] and result['anchors_checked']==39
    assert result['draws']==spec['stats']['draws']==10000 and result['seed']==42
    tagged,margin,guard,first,second,full,all_first,all_second=result['cases']
    assert all(t['scope']=='stereo' and (t['sources'],t['clips'])==(47,81)
               for t in (tagged,margin,guard,first,second))
    assert all(t['scope']=='all' and (t['sources'],t['clips'])==(80,560)
               for t in (full,all_first,all_second))
    assert [v['arms'] for v in (tagged,first,second)]==[v['arms'] for v in (full,all_first,all_second)]==spec['pairs']
    assert tagged['arms']==guard['arms']==margin['arms']==['e100k5','power17']
    assert tagged['definition']==margin['definition']=='absolute' and guard['definition']=='tagged_guard'
    assert tagged['margin']==guard['margin']==full['margin']==0 and margin['margin']==spec['sensitivity_margin']
    def count(row):
        grid=row['counts']
        assert len(grid)==3 and all(len(v)==3 for v in grid) and sum(map(sum,grid))==row['clips']
        return grid[0][2]
    macros.update(CConflict=count(tagged), CConflictDen=tagged['clips'],
                  CConflictAny=tagged['recordings_with_event'], CConflictAll=tagged['recordings_all_events'],
                  CConflictSources=tagged['sources'], CConflictMargin=count(margin),
                  CConflictTolerance=fmt(margin['margin'],5), CConflictGuard=count(guard),
                  CConflictFull=count(full), CConflictBetter=tagged['counts'][0][0])
    values=[]
    for name,t in [('Tagged',tagged),('Margin',margin),('Scorer',guard),('All',full)]:
        fields=[name,str(t['clips']),str(t['sources']),str(count(t)),
                fmt(t['clip_fraction']['estimate'],4),interval_item(t['clip_fraction'],'ci95',4),
                fmt(t['recording_fraction']['estimate'],4),interval_item(t['recording_fraction'],'ci95',4)]
        values.append(' & '.join(fields)+LINE)
    return {'r22_events.tex':'\n'.join(values)+'\n'}


def within_recording(macros):
    """Add only a descriptive comparison from the committed R24 table."""
    spec,rec,out=(committed('r24',stem) for stem in ('protocol','receipt','result'))
    assert rec['protocol_commit']==rec['proof']['revision']==SOURCES['r24','protocol'][1]
    assert rec['proof']['protocol']==out['protocol']==SOURCES['r24','protocol'][2]
    assert rec['proof']['payload']==SOURCES['r24','result'][2]
    assert rec['proof']['meta']==spec['clean_manifest']==spec['payload']['plans.json']
    assert rec['remote']['private'] and not rec['remote']['internet'] and not rec['remote']['gpu']
    assert rec['remote']['ref']==spec['compute']['ref'] and rec['remote']['version']==1
    assert spec['parent']==out['parent']=={k:SOURCES['r22',k][2] for k in ('protocol','result','receipt')}
    assert out['weights']==spec['weights']==rec['proof']['weights']==committed('r22','result')['weights']['all']
    assert out['decision']==spec['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
    assert out['passed'] and out['constructed'] and out['new_variants']==0 and spec['alternatives']==[]
    assert out['stage']==spec['stage']=='within_recording_stereo'
    assert out['pair']==spec['pair']==['e100k5','power17']
    assert out['draws']==spec['stats']['draws']==10000 and out['seed']==spec['stats']['seed']==42
    domain=out['domain']
    assert (domain['sources'],domain['clips'])==(macros['Sources'],macros['Clips'])
    assert domain['both']==macros['CConflictSources'] and domain['only_tagged']==0
    assert domain['tagged']==macros['CConflictDen'] and domain['other']+domain['tagged']==domain['clips']
    assert out['primary_supported'] and out['stable_at_margin']
    base,strict=out['cases']
    assert base['total_hits']==macros['CConflictFull'] and base['tagged_hits']==macros['CConflict']
    assert strict['tagged_hits']==macros['CConflictMargin']
    assert [base['margin'],strict['margin']]==spec['margins']==[0.,1e-5]
    rows=[]
    for label,row in [('Signs',base),('Margin',strict)]:
        stats=row['estimates']
        assert row['max_drift']<=1e-12
        for name,s in stats.items():
            assert s['valid_draws']==out['draws'] and s['omissions']==domain['sources']
            assert s['method']=='paired source BCa' and not s['constant'] and s['ci95'] is not None
        main=stats['paired_gap']
        assert main['ci95'][0]>0 and main['omit_min']>0 and main['omit_nonpositive']==0
        for what,policy in [('Pooled','pooled_gap'),('Recording','paired_gap'),('Pairs','pair_weighted_gap')]:
            values=[label,what]
            if policy=='pair_weighted_gap':
                values.extend([r'\textemdash',r'\textemdash'])
            else:
                for tag in ('tagged','other'):
                    values.append(fmt(stats[policy.replace('gap',tag)]['estimate'],4))
            effect=stats[policy]
            values.extend([fmt(effect['estimate'],4),interval_item(effect,'ci95',4),
                           fmt(effect['omit_min'],4),fmt(effect['omit_max'],4)])
            rows.append(' & '.join(values)+LINE)
    primary=base['estimates']['paired_gap']
    sensitivity=strict['estimates']['paired_gap']
    macros.update(CWithin=fmt(primary['estimate'],4), CWithinCI=interval_item(primary,'ci95',4),
                  CWithinMargin=fmt(sensitivity['estimate'],4), CWithinMarginCI=interval_item(sensitivity,'ci95',4),
                  CWithinClips=domain['paired_clips'],CWithinPairs=domain['discordant_pairs'],
                  CUnmarked=domain['other'], CUnmarkedHits=base['other_hits'],
                  CUnmarkedOnly=domain['only_other'], CUnmarkedMarginHits=strict['other_hits'])
    return {'r24_within.tex':'\n'.join(rows)+'\n'}


def input_comparison(macros):
    """Use only released Git records for the retrospective input comparison."""
    import csv
    import io
    spec,receipt,result=(committed('r25',k) for k in ('protocol','receipt','result'))
    assert receipt['protocol_commit']==receipt['proof']['revision']==SOURCES['r25','protocol'][1]
    assert result['protocol']==receipt['proof']['protocol']==SOURCES['r25','protocol'][2]
    assert receipt['proof']['payload']==SOURCES['r25','result'][2]
    assert spec['decision']==result['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
    assert result['old_reference_added']=='X' and result['new_variants']==0
    assert not result['lost'] and not result['gained'] and not result['sensitivity']
    assert not result['counterfactual_joint'] and len(result['cases'])==macros['TTotalCandidates']
    assert result['draws']==10000 and result['sources']==80 and result['clips']==560
    assert result['weights']==receipt['proof']['weights']==spec['weights']
    for study,binding in result['parent'].items():
        assert binding==spec['parent'][study]
        for k,h in binding.items():
            if (study,k) not in SOURCES:
                committed(study,k)
            assert h==SOURCES[study,k][2]
    codes=dict(r06='U',r07='D',r08='M',r10='Q',r11='W',r13='Y',r15='V',r16='L',r17='C',r18='H',r20='T')
    rows=[]
    export=io.StringIO()
    out=csv.writer(export,lineterminator='\n')
    out.writerow(['study','candidate','historical_controls','target_pq','old_gap','old_lower','new_gap',
                  'new_lo95','new_hi95','new_lower','common_draws','additional_draws','change','change_lo95',
                  'change_hi95','tighter_draws','left','right','prob_right','engineering','joint'])
    for v in result['cases']:
        a,b=v['base'],v['expanded']
        assert v['extra_support']==v['extra_omissions']==0 and a['valid_draws']==b['valid_draws']
        assert v['cleared_before']==v['cleared_after'] and not v['joint_before'] and not v['joint_after']
        assert v['change'] is None or v['change']<=0
        mix=b['mixture'] or {}
        out.writerow([codes[v['study']],v['arm'],v['controls'],a['pq'],a['estimate'],a['conservative_lower'],
                      b['estimate'],*(b['conditional_ci95'] or [None,None]),b['conservative_lower'],
                      v['common_draws'],v['extra_support'],v['change'],*(v['change_ci95'] or [None,None]),
                      v['tightened'],mix.get('left'),mix.get('right'),mix.get('prob_right'),v['engineering'],v['joint_after']])
        if v['cleared_before']:
            assert b['supported'] and 0<b['conservative_lower']<=a['conservative_lower'] and not v['engineering']
            rows.append(' & '.join([v['arm'],fmt(a['estimate'],6),fmt(b['estimate'],6),
                 interval_item(b,'conditional_ci95',6),fmt(a['conservative_lower'],6),
                 fmt(b['conservative_lower'],6),str(v['tightened'])])+LINE)
    assert len(rows)==len(spec['original_positive'])==4
    median,=[v for v in result['cases'] if v['arm']=='n100k5']
    x=median['expanded']
    assert median['tightened']==result['draws'] and x['mixture']['right']=='X'
    assert x['mixture']['left']=='fixed16' and not median['engineering']
    a=result['contrasts']['A0']
    fad=result['contrasts']['M0']['fad_clap']
    assert fad['method']=='paired delete-group jackknife t' and fad['ci95'][0]<=fad['jackknife_estimate']<=fad['ci95'][1]
    assert len(result['gates']['X']['violations'])==len(spec['guard_order'])==15
    bindings=committed('screen06','bindings')
    for name in ('screen04','screen06'):
        saved=committed(name,'result')
        ticket=committed(name,'receipt')
        assert bindings[name]['protocol']==saved['protocol']==ticket['proof']['protocol']
        assert bindings[name]['result']==SOURCES[name,'result'][2]==ticket['proof']['payload']
        assert bindings[name]['kernel']==ticket['remote']['sha256']
        assert saved['passed'] and not saved['performance_scored'] and saved['clips']==bindings['identity']['rows']
        if name=='screen04':
            macros.update(ReplayAll=saved['rules'])
        else:
            assert not saved['mismatches'] and saved['max_abs']==[0.]*6
            macros.update(ReplayLocal=saved['local_rules'],ReplayValues=len(saved['max_abs']),ReplayN=saved['clips'])
    macros.update(InputPassed=len(rows),InputBaselineGap=fmt(median['base']['estimate'],5),
                  InputNewGap=fmt(x['estimate'],5),InputProbability=fmt(x['mixture']['prob_right'],5),
                  InputChange=fmt(median['change'],6),InputChangeCI=interval_item(median,'change_ci95',6),
                  InputDeltaPQ=fmt(a['pq']['estimate'],5),InputDeltaPQCI=interval_item(a['pq'],'ci95',5),
                  InputDeltaSSIM=fmt(a['ssim']['estimate'],5),InputDeltaSSIMCI=interval_item(a['ssim'],'ci95',5),
                  InputViolations=len(result['gates']['X']['violations']),
                  InputFAD=fmt(fad['estimate'],5),InputFADCI=interval_item(fad,'paired_percentile_ci95',5),
                  InputFADGroups=fad['groups'],InputFADJack=fmt(fad['jackknife_estimate'],5),
                  InputFADJackCI=interval_item(fad,'ci95',5))
    return {'r25_input.tex':'\n'.join(rows)+'\n','Input_policies.csv':export.getvalue()}


def projected_comparison(macros):
    """Report the fixed-panel stress test without re-running any estimator."""
    import math
    import csv
    import io
    cfg,receipt,data=(committed('r27',k) for k in ('protocol','receipt','result'))
    assert receipt['protocol_commit']==receipt['proof']['revision']==SOURCES['r27','protocol'][1]
    assert data['protocol']==receipt['proof']['protocol']==SOURCES['r27','protocol'][2]
    assert receipt['proof']['payload']==SOURCES['r27','result'][2]
    assert data['weights']==cfg['weights']==receipt['proof']['weights']
    assert data['parent']==cfg['parent']=={'r25':{k:SOURCES['r25',k][2] for k in ('protocol','result','receipt')}}
    assert data['passed'] and data['constructed']==cfg['technical']['constructed']
    assert data['decision']==cfg['decision']==dict(status='diagnostic_only',eligible=[],proposed=None)
    parent=committed('r25','result')
    assert data['new_variants']==0 and data['draws']==parent['draws']==cfg['stats']['draws']
    assert data['sources']==parent['sources'] and data['clips']==parent['clips']
    rows=[]
    stream=io.StringIO()
    out=csv.writer(stream,lineterminator='\n')
    columns=['point','possible','guaranteed','projected_lower','projected_upper','positive','fixed_width_positive_omissions']
    out.writerow(['candidate','expanded_controls','engineering','positive_screen']+
                 [mode+'_'+col for mode in ('base','expanded') for col in columns])
    previous={(c['study'],c['arm']):c for c in parent['cases']}
    assert len(previous)==len(data['cases'])==macros['TTotalCandidates']
    assert sum(v['controls'] for v in data['cases'])==cfg['counting']['pairs']
    robust=[]
    for row in data['cases']:
        old=previous.pop((row['study'],row['arm']))
        assert row['controls']==old['controls']+1 and old['cleared_before']==old['cleared_after']
        values=[row['arm'],row['controls'],old['engineering'],old['cleared_after']]
        for mode in ('base','expanded'):
            item=row[mode]
            band=item['region']
            assert abs(item['point']-old[mode]['estimate'])<=cfg['technical']['point_tolerance']
            assert item['lp_error']<=cfg['technical']['lp_tolerance']
            assert band['possible'] and band['lower']<=item['point']+1e-9
            assert band['guaranteed']==(band['upper'] is not None)
            assert not band['guaranteed'] or band['upper']>=item['point']-1e-9
            assert item['positive']==(band['guaranteed'] and band['lower']>0)
            values.extend([item['point'],band['possible'],band['guaranteed'],band['lower'],
                           band['upper'],item['positive'],len(item['omit_positive_fixed_width'])])
        out.writerow(values)
        q=row['expanded']
        region=q['region']
        if q['positive']:
            assert old['cleared_after'] and not old['engineering']
            robust.append(row['arm'])
        if old['cleared_after']:
            assert not old['engineering']
            rows.append(' & '.join([row['arm'],fmt(q['point'],6),fmt(old['expanded']['conservative_lower'],6),
                        'Yes' if region['guaranteed'] else 'No',fmt(region['lower'],6),fmt(region['upper'],6),
                        str(len(q['omit_positive_fixed_width']))])+LINE)
    assert not previous and len(rows)==macros['InputPassed']
    assert sorted(robust)==data['positive']==['h100k5','n100k5'] and data['lost']==['f100k5','g100k5']
    by_arm={c['arm']:c['expanded'] for c in data['cases']}
    assert not by_arm['g100k5']['region']['guaranteed']
    assert by_arm['f100k5']['region']['lower']<0<by_arm['f100k5']['region']['upper']
    assert all(c['expanded']['positive']==c['base']['positive'] for c in data['cases'])
    assert cfg['stats']['scale_floor']==1e-9 and cfg['stats']['confidence']==.95
    calibration=data['calibration']
    assert calibration['floored']==0
    macros.update(ProjectCases=len(data['cases']),ProjectPairs=cfg['counting']['pairs'],
                  ProjectCoords=cfg['counting']['coordinates'],ProjectKept=len(robust),
                  ProjectCrit=fmt(calibration['critical'],4),ProjectStudies=cfg['counting']['studies'],
                  ProjectFloorExp=round(-math.log10(cfg['stats']['scale_floor'])),
                  ProjectOmit=len(by_arm['h100k5']['omit_positive_fixed_width']),
                  ProjectBracket=sum(c['expanded']['region']['guaranteed'] for c in data['cases']),
                  ProjectInitial=sum(c['base']['region']['guaranteed'] for c in data['cases']))
    return {'r27_projection.tex':'\n'.join(rows)+'\n','Projection_policies.csv':stream.getvalue()}


def closing_panels(macros):
    """Bind the final three completed comparisons to their individual, prespecified rosters."""
    import csv
    import io
    out={}
    wave=committed('r26','protocol')
    data=committed('r26','result')
    receipt=committed('r26','receipts')
    training=committed('r26','training')
    fit,render,summary=receipt['jobs']
    assert receipt['training']==SOURCES['r26','training'][2] and training['jobs']==[fit]
    assert training['network']==receipt['network']==fit['proof']['payload']==data['technical']['network']
    assert render['proof']['payload']==data['technical']['render']==summary['source']['render']
    assert summary['proof']['payload']==SOURCES['r26','result'][2]
    assert training['protocol_commit']==receipt['protocol_commit']==SOURCES['r26','protocol'][1]
    assert data['protocol']==receipt['protocol']==SOURCES['r26','protocol'][2]
    assert data['technical']['passed'] and fit['proof']['exact_reload']
    assert receipt['permissions'][-1]['http']==403 and not receipt['stage']['collaborators']
    assert wave['alternatives']==['blend26'] and len(set(wave['control_names']))==182
    assert wave['control_names'][-3:]==['X','direct26','linear26']
    assert data['decision']==dict(status='review_required',eligible=[],proposed=None)
    assert data['technical']['weights']==wave['weights']==summary['proof']['weights']
    for study,parents in wave['parent'].items():
        for name,h in parents.items():
            assert SOURCES[study,name][2]==h
    assert all(j['proof']['protocol']==data['protocol'] and j['proof']['revision']==receipt['protocol_commit']
               for j in receipt['jobs'])
    fitcfg=wave['train']
    assert all(fit['proof'][q]==fitcfg[q] for q in ('seed','epochs','steps','parameters','clips'))
    assert fitcfg['train_sources']==macros['TrainSources'] and fitcfg['val_sources']==data['sources']==macros['Sources']
    assert wave['renders']==['direct26','linear26','blend26']
    assert wave['data']['split_sha']==committed('r20','protocol')['data']['split_sha']
    def rows(items):
        return ''.join(' & '.join(map(str,row))+LINE+'\n' for row in items)
    def measures(a):
        y=data['systems'][a]
        return [a,*[fmt(y[k],5) for k in ('pq','ssim','kl1000','fad_clap')],
                len(data['gates'][a]['violations']),'yes' if data['gates'][a]['passed'] else 'no']
    def estimates(name):
        q=data['paired_contrasts'][name]
        return [name.split('_minus_')[1],*[s for k in ('pq','ssim','kl1000','fad_clap')
                for s in (fmt(q[k]['estimate'],5),interval_item(q[k],'paired_percentile_ci95' if k=='fad_clap' else 'ci95',5))]]
    out['r26_absolute.tex']=rows(measures(k) for k in ['A0','M0',*wave['renders']])
    out['r26_effects.tex']=rows(estimates('blend26_minus_'+b) for b in ['A0','M0','direct26','linear26'])
    selected=data['matched']['blend26']['simple']
    linear=data['paired_contrasts']['blend26_minus_linear26']
    assert selected['valid_draws']==data['draws']==10000 and selected['conditional_ci95'][1]<0
    assert all(v<0 for v in selected['leave_source_out'].values())
    assert linear['pq']['ci95'][1]<0<linear['ssim']['ci95'][0]
    assert not any(data['gates']['blend26'][k] for k in ('pq','ssim','kl'))
    assert not any(d['flips'] for d in data['guards']['blend26'].values())
    assert not any(v['supported'] for v in data['m1_comparison'].values())
    assert data['historical_comparison']['direct26']['estimate'] is None
    out['r26_matched.tex']=rows([name,fmt(item['estimate'],6),interval_item(item,'conditional_ci95',6),
                                  item['valid_draws'],fmt(item['conservative_lower'],6)]
                                 for name,item in [(k,data['historical_comparison'][k]) for k in wave['renders']]
                                 +[('blend26 (full)',selected)])
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['policy','reference','metric','difference','bc_or_fallback_lo','bc_or_fallback_hi',
                     'percentile_lo','percentile_hi','fallback_center','interval_method','omission_min','omission_max'])
    for key,block in data['paired_contrasts'].items():
        for field,metric in block.items():
            assert metric['valid_draws']==data['draws'] and metric['omissions']==data['sources']
            writer.writerow([*key.split('_minus_'),field,metric['estimate'],*metric['ci95'],
                             *(metric.get('paired_percentile_ci95') or [None,None]),
                             metric.get('jackknife_estimate'),metric['method'],metric['omit_min'],metric['omit_max']])
    out['Waveform_policies.csv']=stream.getvalue()
    power=committed('r21','result')
    pctrl=committed('r21','protocol')
    route=committed('r28','result')
    rctrl=committed('r28','protocol')
    assert power['decision']['proposed'] is None
    pm=power['matched']['balance21']['simple']
    pq=power['paired_contrasts']['balance21_minus_A0']['pq']
    clip=power['guards']['balance21']['clip']
    assert 0<pq['estimate']-pctrl['metrics']['absolute_gate']['pq_delta_min']<1e-5
    assert all(v is not None and v<0 for v in pm['leave_source_out'].values())
    assert pm['conditional_ci95'][0]<0<pm['conditional_ci95'][1] and pm['valid_draws']==power['draws']
    assert clip['flips']==1 and power['gates']['balance21']['violations']==['clip']
    assert not any(v['passed'] for v in power['leave_source_out']['balance21'].values())
    omitted,=[k for k,x in clip['leave_source_out'].items() if x<=.05]
    assert not power['leave_source_out']['balance21'][omitted]['pq']
    assert not any(power['gates'][k]['passed'] for k in pctrl['renders'])
    assert all(v['method']=='paired source BCa' for v in data['paired_contrasts']['blend26_minus_A0'].values())
    # The later registrations do not enlarge the panels used to make earlier decisions.
    nominees=[(data,'blend26'),(route,'rise28')]
    assert all(not d['decision']['eligible'] and not d['gates'][a]['passed'] and
               d['matched'][a]['simple']['conservative_lower']<=0 for d,a in nominees)
    completed=sum(s['counting']['new_variants'] for s in (wave,rctrl))
    macros.update(FullCount=macros['PTotalCandidates']+len(nominees),FullAbsolute=macros['PAbsoluteAll'],
        FullAbove=macros['PAbove'],FullAnalyzed=macros['PAnalyzed']+completed,
        PPQChange=fmt(pq['estimate'],6),PClip=fmt(clip['guard'],5),POmitClip=fmt(clip['leave_source_out'][omitted],5),
        PInterval=interval_item(pm,'conditional_ci95',6),PMatched=fmt(pm['estimate'],6),
        PPQPass=sum(q['pq'] for q in power['leave_source_out']['balance21'].values()),
        PFactor=fmt(power['interaction']['ssim']['estimate'],6),
        PFactorCI=interval_item(power['interaction']['ssim'],'ci95',6),
        WavParameters=f"{fitcfg['parameters']:,}",WavEpochs=fitcfg['epochs'],WavBatch=fitcfg['batch'],
        WavSteps=f"{fitcfg['steps']:,}",WavLR=fitcfg['lr'],WavSeed=fitcfg['seed'],
        WavCrops=f"{fitcfg['clips']:,}",WavControls=len(wave['control_names']),
        WavGpu=fmt(receipt['gpu_seconds'],1),WavCpu=fmt(receipt['cpu_worker_wall_seconds'],1),
        WavDirectMatches=data['historical_comparison']['direct26']['valid_draws'],
        WavSSIM=fmt(linear['ssim']['estimate'],6),WavPQ=fmt(linear['pq']['estimate'],6),
        WavGap=fmt(selected['estimate'],5),WavGapCI=interval_item(selected,'conditional_ci95',5),
        WavFailures=len(data['gates']['blend26']['violations']))
    main_rows=[]
    for arm,res in [('blend26',data),('rise28',route)]:
        full=res['matched'][arm]['simple']
        m1=res['m1_comparison'][arm]
        main_rows.append([arm,fmt(m1['estimate'],5),fmt(full['estimate'],5),
                          interval_item(full,'conditional_ci95',5),full['valid_draws'],fmt(full['conservative_lower'],5)])
    out['closing_matched.tex']=rows(main_rows)
    return out


def complementary_decisions(macros):
    """Use only Git bindings for the two choices between the L processors."""
    import csv
    import io
    cfg,receipt,data=(committed('r28',k) for k in ('protocol','receipts','result'))
    job,=receipt['jobs']
    assert job['proof']['payload']==SOURCES['r28','result'][2]
    assert receipt['protocol_commit']==job['proof']['revision']==SOURCES['r28','protocol'][1]
    assert receipt['protocol']==data['protocol']==SOURCES['r28','protocol'][2]
    assert data['parent']==cfg['parent'] and data['technical']['passed'] and data['technical']['constructed']
    for run,inputs in data['parent'].items():
        for key,h in inputs.items():
            if (run,key) not in SOURCES:
                committed(run,key)
            assert SOURCES[run,key][2]==h
    assert data['decision']==dict(status='review_required',eligible=[],proposed=None)
    assert data['weights']==cfg['weights']==job['proof']['weights']
    assert cfg['control_names'][-2:]==['X','reverse28'] and cfg['alternatives']==['rise28']
    assert len(set(cfg['control_names']))==len(cfg['control_names'])==181
    assert data['draws']==10000 and data['seed']==42 and data['sources']==80 and data['clips']==560
    assert data['new_variants']==cfg['counting']['new_variants']==2
    assert cfg['counting']['prior_registered_including_conditional']==macros['RegisteredToDate']
    assert cfg['counting']['new_waveforms']==0
    main=data['matched']['rise28']['simple']
    assert main['valid_draws']==data['draws'] and main['conservative_lower']<0<main['estimate']
    assert main['mixture']['left']=='h100k5' and main['mixture']['right']=='time20'
    assert all(v>0 for v in main['leave_source_out'].values())
    assert data['gates']['rise28']==dict(pq=True,ssim=True,kl=True,violations=['clip'],passed=False)
    assert data['gates']['reverse28']==dict(pq=False,ssim=True,kl=True,violations=['airy','boom'],passed=False)
    choices=data['routing']
    for a,b in [('rise28','reverse28'),('reverse28','rise28')]:
        assert choices[a]['median_clips']==choices[b]['interval_clips']
        assert choices[a]['median_clips']+choices[a]['interval_clips']==data['clips']
        assert choices[a]['split_recordings']==choices[b]['split_recordings']
    names=cfg['arms']
    assert names==['rise28','reverse28']
    scope={'fixed_comparison':'L only','m1_comparison':'M1','historical_comparison':'T and X'}
    rows=[]
    stream=io.StringIO()
    out=csv.writer(stream,lineterminator='\n')
    out.writerow(['policy','eligible_for_selection','panel','median_clips','interval_clips',
        'target_pq','SSIM','KL_scaled','FAD','clip_ratio','conditional_gap','conditional_lo95','conditional_hi95',
        'defined_draws','screen_bound','left','right','prob_right','engineering_pass'])
    records=[(k,v,a,data[k][a]) for k,v in scope.items() for a in names]
    records.append(('full','Full','rise28',main))
    for label,title,a,q in records:
        y=data['systems'][a]
        assert y['pq']==q['pq'] and len(q['leave_source_out'])==data['sources']
        lo,hi=q['conditional_ci95'] or [None,None]
        mix=q['mixture'] or {}
        out.writerow([a,a=='rise28',label,choices[a]['median_clips'],choices[a]['interval_clips'],
            q['pq'],y['ssim'],y['kl1000'],y['fad_clap'],data['guards'][a]['clip']['guard'],
            q['estimate'],lo,hi,q['valid_draws'],q['conservative_lower'],
            mix.get('left'),mix.get('right'),mix.get('prob_right'),data['gates'][a]['passed']])
        rows.append(' & '.join([title,a,fmt(q['pq'],5),fmt(q['estimate'],6),
                    interval_item(q,'conditional_ci95',6),str(q['valid_draws']),fmt(q['conservative_lower'],6)])+LINE)
    # The display does not convert the omission estimates into any new interval.
    c=data['guards']['rise28']['clip']
    passes=[i for i,row in enumerate(data['leave_source_out']['rise28']) if row['passed']]
    assert len(passes)==1 and c['flips']==1 and c['guard']>.05
    direct=data['paired_contrasts']['rise28_minus_h100k5']
    assert direct['ssim']['ci95'][0]>0 and direct['pq']['ci95'][1]<0
    limits=data['projection']['region']
    assert limits['guaranteed'] and limits['lower']<0<limits['upper']
    macros.update(SwitchRegistered=cfg['counting']['registered_including_conditional'],
                  SwitchNew=data['new_variants'],SwitchMedian=choices['rise28']['median_clips'],
                  SwitchInterval=choices['rise28']['interval_clips'],SwitchMixed=choices['rise28']['split_recordings'],
                  SwitchPanel=len(cfg['control_names']),SwitchGap=fmt(main['estimate'],6),
                  SwitchLower=fmt(main['conservative_lower'],6),SwitchClip=fmt(c['guard'],6),
                  SwitchClipRange=interval_item(c,'ci95',6),SwitchOmit=fmt(c['leave_source_out'][str(passes[0])],6),
                  SwitchVsIntervalPQ=fmt(direct['pq']['estimate'],6),
                  SwitchVsIntervalPQCI=interval_item(direct['pq'],'ci95',6),
                  SwitchVsIntervalSSIM=fmt(direct['ssim']['estimate'],6),
                  SwitchVsIntervalSSIMCI=interval_item(direct['ssim'],'ci95',6),
                  SwitchBoxLo=fmt(limits['lower'],6),SwitchBoxHi=fmt(limits['upper'],6))
    return {'r28_switch.tex':'\n'.join(rows)+'\n','Switch_policies.csv':stream.getvalue()}


def shape_comparison(macros):
    """Record the late conditional study without revising earlier control rosters."""
    import csv
    import io
    spec, data, rec = (committed('r23', k) for k in ('protocol', 'result', 'receipts'))
    assert rec['protocol_commit'] == SOURCES['r23','protocol'][1]
    assert data['protocol'] == rec['protocol'] == SOURCES['r23','protocol'][2]
    assert data['technical']['passed'] and data['version'] == spec['run_id'] == 'r23'
    assert data['decision'] == dict(status='review_required', proposed=None, eligible=[])
    assert spec['alternatives'] == ['shape23'] and spec['renders'] == ['shape23', *spec['ablation']]
    assert set(data['systems']) == set(spec['control_names']) | {'shape23'}
    assert len(set(spec['control_names'])) == 188
    prior = committed('r21', 'result')
    assert set(prior['systems']) == set(spec['frozen_controls'])
    assert set(data['systems']) - set(prior['systems']) == set(spec['renders'])
    assert all(data['gates'][k] == v for k,v in prior['gates'].items())
    jobs = rec['jobs']
    assert len(jobs) == 14 and [j['proof']['role'] for j in jobs] == spec['compute']['jobs']
    assert jobs[-1]['proof']['payload'] == SOURCES['r23','result'][2]
    assert jobs[-1]['proof']['weights'] == data['technical']['resamples_sha256']
    assert all(j['remote']['private'] and not j['remote']['gpu'] and not j['remote']['internet'] for j in jobs)
    assert set(rec['amendments']) == {'sum23', 'log23'}
    for arm, pair in rec['amendments'].items():
        for key, field in [('amendment','repair_'), ('failure','failure_')]:
            committed('r23',field+arm)
            assert pair[key] == SOURCES['r23',field+arm][2]
    assert rec['gpu_seconds'] == 0
    assert rec['cpu_worker_wall_seconds'] + rec['unmetered_reserve_seconds'] < spec['compute']['cpu_hours_max']*3600
    assert (data['sources'],data['clips'],data['seed'],data['draws']) == (80,560,42,10000)
    arm = 'shape23'
    q, m = (data['matched'][arm][k] for k in ('simple','m1'))
    mix = q['mixture']
    assert [mix[k] for k in ('left','right')] == ['e100k5','sum23']
    assert all(data['gates'][j]['passed'] for j in (arm,mix['left'],mix['right']))
    assert q['supported'] and q['valid_draws'] == data['draws'] and q['estimate'] > 0
    assert q['conservative_lower'] == q['conditional_ci95'][0] < 0 < q['conditional_ci95'][1]
    assert m['conservative_lower'] > 0 and m['supported']
    omitted = data['leave_source_out'][arm]
    assert len(omitted) == data['sources'] and set(omitted) == set(q['leave_source_out'])
    assert all(v['passed'] and q['leave_source_out'][k] > 0 for k,v in omitted.items())
    guards = data['guards'][arm]
    assert len(guards) == 15 and all(v['eligible'] and not v['violated'] for v in guards.values())
    assert max(guards, key=lambda k: guards[k]['guard']) == 'airy'
    paired = data['paired_contrasts']
    direct = paired['shape23_minus_sum23']
    assert direct['ssim']['ci95'][0] > 0 and direct['pq']['ci95'][0] < 0 < direct['pq']['ci95'][1]
    interaction = data['interaction']['ssim']
    assert interaction['ci95'][0] < 0 < interaction['ci95'][1]
    settings = spec['shape']
    marks = {j['proof']['role']: j['proof'] for j in jobs[:5]}
    assert list(marks) == spec['renders']
    for name, proof in marks.items():
        assert proof['frame_count'] == data['clips']*settings['frames_per_clip']
        assert sum(proof['frame_counts'].values()) == proof['frame_count']
        assert proof['conservation_max'] <= settings['output_max']
        assert proof['frame_counts']['degenerate'] == 0
        if name in ('shape23','sum23','log23'):
            assert proof['frame_counts']['out_of_range'] == 0
    def rows(block):
        return ''.join(' & '.join(map(str,r))+LINE+'\n' for r in block)
    def effect(name):
        pair = paired[arm+'_minus_'+name]
        return [name,*[s for k in ('pq','ssim','kl1000','fad_clap') for s in (
            fmt(pair[k]['estimate'],6),interval_item(pair[k],'paired_percentile_ci95' if k=='fad_clap' else 'ci95',6))]]
    out = {}
    out['r23_matched.tex'] = rows([[arm,fmt(m['estimate'],5),fmt(q['estimate'],5),
                                   interval_item(q,'conditional_ci95',5),q['valid_draws'],fmt(q['conservative_lower'],5)]])
    out['r23_absolute.tex'] = rows([name,*[fmt(data['systems'][name][k],5)
        for k in ('pq','ssim','kl1000','fad_clap')],fmt(data['guards'][name]['clip']['guard'],5),
        len(data['gates'][name]['violations']),'yes' if data['gates'][name]['passed'] else 'no',
        proof['frame_counts']['out_of_range']] for name,proof in marks.items())
    out['r23_effects.tex'] = rows(effect(name) for name in ('A0','M0','h100k5',*spec['ablation']))
    stream = io.StringIO()
    w = csv.writer(stream,lineterminator='\n')
    w.writerow(['system','pq','ssim','kl1000','fad_clap','absolute_pass','failed_attributes',
                'policy_type','matched_gap','conditional_low','conditional_high','support',
                'lower_bound','left','right','prob_right','positive_omissions','absolute_pass_omissions'])
    for name, score in sorted(data['systems'].items()):
        gate = data['gates'][name]
        role = 'candidate' if name == arm else 'ablation' if name in marks else 'historical'
        fields = [q['estimate'],*q['conditional_ci95'],q['valid_draws'],q['conservative_lower'],
                  mix['left'],mix['right'],mix['prob_right'],len(omitted),len(omitted)] if name==arm else [None]*10
        w.writerow([name,*[score[k] for k in ('pq','ssim','kl1000','fad_clap')],gate['passed'],
                    '|'.join(gate['violations']),role,*fields])
    out['Shape_policies.csv'] = stream.getvalue()
    reverb = data['reverb']['paired_vs_A0'][arm]
    latest, diagnostic, current = (committed(k,'protocol')['counting'] for k in ('r29','r30','r31'))
    assert diagnostic['new_variants'] == 0 and latest['prior_registered'] == macros['SwitchRegistered']
    assert current['prior_registered'] == latest['registered'] == latest['prior_registered']+latest['new_variants']
    assert current['registered'] == current['prior_registered']+current['new_variants']
    assert len(marks) == macros['PlannedShape'] == spec['counting']['new_variants']
    macros['FullCount'] += len(spec['alternatives'])
    macros['FullAbsolute'] += int(data['gates'][arm]['passed'])
    macros['FullAnalyzed'] += len(marks)
    macros.update(LedgerRegistered=current['registered'], LedgerOpen=latest['new_variants']+current['new_variants'],
        ShapeControls=len(spec['control_names']),ShapeBound=fmt(q['conservative_lower'],6),
        ShapeMatch=fmt(q['estimate'],6),ShapeMix=fmt(mix['prob_right'],6),
        ShapeMatchCI=interval_item(q,'conditional_ci95',6),ShapeDirect=fmt(direct['ssim']['estimate'],6),
        ShapeDirectCI=interval_item(direct['ssim'],'ci95',6),ShapeClip=fmt(guards['clip']['guard'],6),
        ShapeAiry=fmt(guards['airy']['guard'],6),ShapeFrameCount=f"{marks[arm]['frame_count']:,}",
        ShapeLimit=settings['limit_db'],ShapeIterations=settings['steps'],ShapeInteraction=fmt(interaction['estimate'],6),
        ShapeInteractionCI=interval_item(interaction,'ci95',6),ShapeCpu=fmt(rec['cpu_worker_wall_seconds'],1),
        ShapeTail=fmt(reverb['pq']['estimate'],5),ShapeTailCI=interval_item(reverb['pq'],'ci95',5),
        ShapeReverbN=data['reverb']['clips'],ShapeReverbSources=data['reverb']['sources'])
    return out


def rematching_comparison(macros):
    """Include the R33 diagnostic and the preceding R32 registration without a new decision."""
    from .gap_tables import reviewed
    phase = committed('r32','protocol')['counting']
    audit = committed('r33','protocol')
    assert phase['prior_registered'] == macros['LedgerRegistered']
    assert phase['registered'] == phase['prior_registered'] + phase['new_variants']
    assert phase['new_candidates'] + phase['new_controls'] == phase['new_variants']
    assert phase['prior_adjudicated_candidates'] == macros['FullCount']
    assert audit['counting']['new_variants'] == 0 and audit['alternatives'] == []
    assert audit['counting']['controls'] == macros['ShapeControls']
    rows, values = reviewed(load=committed, ledger=SOURCES)
    assert all(key.startswith('scRematch') and key[2:] not in macros for key in values)
    macros.update({key[2:]:val for key,val in values.items()})
    macros['LedgerRegistered'] = phase['registered']
    macros['LedgerOpen'] += phase['new_variants']
    return {'r33_rematch.tex':rows}


def panel_flags(candidates,result):
    """Reconcile eligibility with the two registered gates before counting a comparison."""
    assert len(set(candidates))==len(candidates) and set(candidates)==set(result['matched'])
    flags={}
    for key,item in result['matched'].items():
        matched=item['simple']
        flags[key]=(result['gates'][key]['passed'],
                    bool(matched['supported'] and matched['conservative_lower']>0))
    passed=[k for k in candidates if all(flags[k])]
    decision=result['decision']
    assert sorted(decision['eligible'])==sorted(passed)
    assert (decision['proposed'] in passed if passed else decision['proposed'] is None)
    return list(flags.values())


def include_phase(macros):
    """Count R32 decisions and R34 registrations on separate lines of the ledger."""
    from .phase_tables import append
    new=committed('r34','protocol')
    before=committed('r32','protocol')
    counts=new['counting']
    assert new['parent']['r32']['protocol']==SOURCES['r32','protocol'][2]
    assert new['control_names']==before['control_names']+before['alternatives']+new['renders'][:-1]
    assert counts['prior_registered']==macros['LedgerRegistered']==before['counting']['registered']
    assert counts['prior_adjudicated_candidates']==macros['FullCount']
    assert counts['registered']==counts['prior_registered']+counts['new_variants']
    assert counts['new_variants']==len(new['renders'])==counts['new_candidates']+counts['new_controls']
    files=append(macros,committed,SOURCES)
    assert macros['LedgerOpen']==0 and macros['PhaseHistory']==len(before['control_names'])-2
    macros['LedgerOpen']=counts['new_variants']
    macros['LedgerRegistered']=counts['registered']
    return files


def crosscheck_scope(macros, include_shape=False, include_rematch=False, followups=()):
    """Count protocol IDs, decisions and eligible arms separately from all new variants."""
    ids=sorted(r for r,k in SOURCES if k=='protocol' and re.fullmatch('r[0-9]{2}',r))
    assert not include_rematch or include_shape
    assert followups in FOLLOWUPS.values() and (not followups or include_rematch)
    added = sum(committed(k,'protocol')['counting']['new_variants'] for k in followups)
    last = 34 if 'r32' in followups else (33 if include_rematch else (31 if include_shape else 28))
    if 'r35' in followups:
        last=int(followups[-1][1:])
    assert ids==[f'r{i:02d}' for i in range(6,last+1)]
    panels={}
    for run in ids:
        protocol=committed(run,'protocol')
        assert protocol['run_id']==run
        candidates=protocol.get('alternatives',[])
        if not candidates:
            continue
        if run in ({'r12','r29','r31','r32','r34'}-set(followups) if include_shape else {'r12','r23'}):
            assert (run,'result') not in SOURCES
            continue
        assert (run,'result') in SOURCES
        result=committed(run,'result')
        panels[run]=panel_flags(candidates,result)
    decisions=[row for panel in panels.values() for row in panel]
    assert len(decisions)==macros['FullCount']
    assert sum(g for g,m in decisions)==macros['FullAbsolute']
    assert sum(m for g,m in decisions)==macros['FullAbove']
    eligible=sum(g and m for g,m in decisions)
    if 'r32' in followups:
        expected=macros['PhaseEligible']
        if 'r34' in followups:
            expected+=macros['MomentEligible']
        if 'r35' in followups:
            expected+=macros['BalanceEligible']
        if 'r36' in followups:
            expected+=macros['AgreementEligible']
        assert eligible==expected
        macros['FullEligible']=eligible
    else:
        assert eligible==0
    original={k:v for k,v in panels.items() if k<='r20'}
    assert len(original)==macros['ProjectStudies']
    assert sum(map(len,original.values()))==macros['ProjectCases']
    if include_shape:
        assert macros['LedgerRegistered']==macros['FullAnalyzed']+macros['JPlanned']+macros['LedgerOpen']
        assert macros['SwitchRegistered']+added==macros['FullAnalyzed']+macros['JPlanned']
        if include_rematch:
            if 'r32' in followups:
                assert len(ids)==committed(f'r{last}','protocol')['counting']['study_ids']
                assert (('r36','result') in SOURCES)==('r36' in followups)
                assert (('r35','result') in SOURCES)==('r35' in followups)
                assert (('r34','result') in SOURCES)==('r34' in followups)
            else:
                assert len(ids)==committed('r32','protocol')['counting']['study_ids']+1
            assert ('r33','result') in SOURCES
        else:
            assert len(ids)==committed('r31','protocol')['counting']['study_ids']
    else:
        assert macros['SwitchRegistered']==macros['FullAnalyzed']+macros['JPlanned']+macros['PlannedShape']
    assert macros['FullAnalyzed']+macros['JMethods']==(macros['PTried']+macros['PlannedWave']+
        macros['SwitchNew']+added+(macros['PlannedShape'] if include_shape else 0))
    macros.update(StudyIDs=len(ids),DecisionPanels=len(panels))


def generate(runs, followups=()):
    assert followups in FOLLOWUPS.values() and (not followups or 'r33' in runs)
    files,macros={},{}
    SOURCES.clear()
    for r in runs:
        if r in ('r22','r23','r33'):
            continue
        if r=='r12':
            held_round(macros)
        elif r=='r14':
            files.update(constrained(macros))
        else:
            files.update(diagnostic(macros) if r=='r09' else section(r,macros))
    if 'r13' in runs:
        assert macros['YAbsoluteAll']==macros['YTotalCandidates'] and not macros['YSelectedAll']
    if 'r10' in runs:
        files['gaps.tex']=forest('r13' in runs)
        credit_counts(macros)
    if 'r16' in runs:
        files.update(concentration(macros))
    if 'r18' in runs:
        files.update(paired_stereo_counts(macros))
    if 'r20' in runs:
        files.update(within_recording(macros))
        files.update(input_comparison(macros))
        files.update(projected_comparison(macros))
        # Disclose other registrations made before the R20 outcome without assigning them scores.
        p_count=committed('r21','protocol')['counting']
        pending=committed('r23','protocol')['counting']
        assert p_count['previous_registered']==macros['TRegistered']
        assert pending['previous_registered']==p_count['registered_through_r21']
        assert committed('r24','result')['new_variants']==0
        direct=committed('r26','protocol')['counting']
        assert direct['prior_registered_including_conditional']==pending['registered_through_r23']
        macros.update(RegisteredToDate=direct['total_registered_including_conditional'],
                      PlannedWave=direct['new_variants'],
                      PlannedP=p_count['new_variants'],PlannedShape=pending['new_variants'])
    if 'r21' in runs:
        files.update(complementary_decisions(macros))
        files.update(closing_panels(macros))
        if 'r23' in runs:
            files.update(shape_comparison(macros))
        if 'r33' in runs:
            files.update(rematching_comparison(macros))
        if 'r29' in followups:
            from .band_tables import append as band_tables
            files.update(band_tables(macros, committed, SOURCES))
        if 'r30' in followups:
            from .common_tables import append as common_tables
            files.update(common_tables(macros, committed, SOURCES))
            assert macros['CommonCandidates']==macros['FullCount']
        if 'r31' in followups:
            from .signed_tables import append as signed_tables
            files.update(signed_tables(macros, committed, SOURCES))
            assert macros['SignedHistory']==macros['CommonPolicies']
        if 'r32' in followups:
            files.update(include_phase(macros))
        if 'r34' in followups:
            from .moment_tables import append as moment_tables
            files.update(moment_tables(macros,committed,SOURCES))
        if 'r35' in followups:
            from .balance_tables import append as balance_tables
            files.update(balance_tables(macros,committed,SOURCES))
        if 'r36' in followups:
            from .agreement_tables import append as agreement_tables
            files.update(agreement_tables(macros,committed,SOURCES))
        crosscheck_scope(macros,'r23' in runs,'r33' in runs,followups)
    files['values.tex']=''.join(r'\newcommand{\sc'+k+'}{'+str(v)+'}\n' for k,v in macros.items())
    log=['# Internal mapping for the anonymous draft','',
         'Keep this file separate from the blinded manuscript. U, D, M, G and Q denote utility, structure, modulation, the diagnostic bound and the learned risk model respectively. '
         'Only the rounds listed below are represented in this build. All rounding is for display.','',
         '| ID | Artifact | Revision | SHA-256 |','|---|---|---|---|']
    for (r,k),(p,rev,h) in SOURCES.items():
        log.append('| '+({'r05':'Setup','r06':'U','r07':'D','r08':'M','r09':'G','r10':'Q','r11':'W','r12':'J','r13':'Y','r14':'F','r15':'V','r16':'L','r17':'C','r18':'H','r20':'T','r21':'P','r19':'Sensitivity','r22':'Within clip','r23':'Shape','r24':'Within recording','r25':'Input sensitivity','r26':'Waveform comparator','r27':'Projection','r28':'Modulation choice','r29':'Stereo allocation','r30':'Common controls','r31':'Signed differences','r32':'Stereo phase','r33':'Rematching','r34':'Local stereo moments','r35':'Clean stereo balance','r36':'Temporal agreement','primary_reduction':'CPU transport','screen04':'Activation replay','screen06':'Spectral replay','credits':'Catalog'}[r])+' | ['+r+'/'+k+'](../../../'+p+') | '+rev+' | '+h+' |')
    if 'r10' in runs:
        groups='U, D, M, Q, W and Y' if 'r13' in runs else 'U, D, M and Q'
        log+=['',f'The figure reads matched.simple.estimate and conditional_ci95 from {groups}. '
              'The opening absolute and matched tables use U. The unconstrained geometric table uses G. '
              'The first paired tables in the supplement use U, D, M and Q. The decision ablation uses D. '
              'The next matched table uses D, M and Q. Setup records supply configuration constants. '
              'Catalog supplies recording credit counts, linked to Q by the split digest.']
    if 'r11' in runs:
        log+=['','W denotes the temporal waveform experiment. The waveform table uses matched estimates. '
              'W paired contrasts at identical utility decisions, absolute results and pooled FAD records '
              'supply the corresponding tables in the supplement.']
    if 'r12' in runs:
        log+=['','J was stopped at the technical gate. Counts and the intervention error refer to the '
              'J protocol, its pre-scoring repair specification and the seven original and repair receipts. '
              'J has no matched outcomes or candidate CSV and contributes no scientific estimates.']
    if 'r13' in runs:
        log+=['','Y denotes the cross-fitted band correction. Its protocol and training record supply settings '
              'and sample counts. The waveform comparison, local correction table, paired ablations and FAD '
              'intervals use Y result and receipts. The exploration ledger includes the incomplete J study.']
    if 'r14' in runs:
        log+=['','F uses G targets and the W panel. It has no Y measurements. The constrained optima, costs '
              'of restrictions, support and omission limits read F geometry.anchors. F created no additional '
              'deployment policy and does not change earlier selections.']
    if 'r15' in runs:
        log+=['','V denotes the polarity and channel projection study. The stereo, paired and matched tables '
              'use V result. V protocol, extraction and receipts supply the roster, compute and historical binding. '
              'The figure retains the earlier routing comparison. V and subsequent unconditional '
              'processors are tabulated separately.']
    if 'r16' in runs:
        log+=['','L denotes predicted clean levels. Training settings and identities use L protocol and '
              'receipts. L result supplies the matched contrasts, local width comparison and sensitivity. L influence preserves the recorded single-source reversal. L failure and repair document the interrupted control.']
    if 'r17' in runs:
        log+=['','C denotes the crossed mid and side interventions. C result supplies the control contrasts, '
              'interaction and spatial diagnostics. C receipts supply component and full worker times. '
              'C uses the frozen V views and retains the entire L panel.']
    if 'r18' in runs:
        log+=['','H denotes the shared two-input complex filter. H protocol, training and receipts provide '
              'the fixed architecture, component definitions, steps, costs and exact checkpoint hashes. '
              'H result supplies the comparisons against the entire C panel and the four new controls.', '',
              'Within clip refers to the post hoc C joint sign analysis, using the same clips as C. The joint event counts and the two weighting conventions come from R22. No candidate was added.']
    if 'r21' in runs:
        log+=['','P denotes two constrained power marginals. P uses the registered L level estimator. '
              'Interaction intervals use paired P resamples including the unconstrained L processor. '
              'Residual and gain extrema refer to coefficient arrays before synthesis. The first unscored mean21 session and its registered replacement are recorded separately.']
    if 'r20' in runs:
        log+=['','T denotes within-band temporal allocation. The full panel is H and the four additional ablations. The energy check applies to coefficient arrays before synthesis.', '',
              'Within recording uses the joint event and the original measurements from C. R24 compares versions with and without the stereo tag inside the same recording. Its registration followed the pooled figures in R22. It adds no restoration system.', '',
              'R25 result and receipt supply the input-reference sensitivity table, expanded comparison file and FAD example. Parent hashes bind all original control sets. R23 contributes a conditional registration only. The two replay results and the shared-input receipt support the scope of the decision checks.']
    if 'r16' in runs:
        log+=['','Sensitivity is a post hoc diagnostic of L. Input shares, omission changes and bootstrap strata use the R19 result. The R19 repair binds the PCM24 column, and the failed session contributes no measurements. Only the illustrative M0 field in L influence is superseded by L influence_correction. No new policy was tested.']
    if 'r20' in runs:
        log+=['','Projection uses the R27 protocol, result and receipt with the R25 controls. The projection table and Projection_policies.csv use full precision before formatting. A missing upper endpoint indicates that a match was not guaranteed across the box. Catalog linkage counts come from credit_components, verified against the prior name audit.']
    if 'r21' in runs:
        log+=['','Modulation choice is a separate follow-up. The full comparison, matched support, guard and omission rows use R28, its receipt, its two R16 outputs and the R25 control panel. The waveform tables and Waveform_policies.csv use R26 training, protocol, receipts and result. The R27 chapter and the original counts through T exclude this later choice. Study IDs count all protocols from R06 through R28. Candidate counts use only completed decision panels. The rule ledger includes controls and diagnostic assignments, counting each new entry once.']
    if 'r23' in runs:
        log=[row.replace('R23 contributes a conditional registration only. ', '').replace('R06 through R28.', 'R06 through R31.') for row in log]
        log+=['','Shape uses the R23 protocol, result and receipts for the main matched row, supplement, and Shape_policies.csv. Both stopped jobs preceded scoring. Their failure records and diagnostic amendments are bound to the same original protocol. The matched comparison used the controls available through P and four new ablations. R29 and R31 contribute registration counts only. R30 is a diagnostic registration with no new policy.']
    if 'r33' in runs:
        log=[line.replace('R06 through R31.', 'R06 through R33.').replace(
            'R29 and R31 contribute', 'R29, R31 and R32 contribute') for line in log]
        log+=['','Rematching is a retrospective analysis of R23. The source ledger binds the R33 protocol, '
              'failed execution, repair, receipt and result. The supplement table reads the four cases in '
              'result.json. Its sign counts come from decomposition.reasons. The fixed-endpoint interval '
              'is conditional on a feasible mixture. R33 introduces no new policy or candidate.']
    if 'r29' in followups:
        log=[row.replace('R29, R31 and R32 contribute','R31 and R32 contribute') for row in log]
        log+=['','Stereo allocation uses the R29 result and receipts for the main result, '
              'the three tables in the supplement and r29_policies.csv. The R29 comparison includes '
              'the two local controls and the historical roster fixed before R23 completed. '
              'The guard_changes record matches each attribution to an omission. The X reference '
              'and the CPU transport amendment are bound separately. The latter changed the owner '
              'of the pending reduction without changing its scoring program.']
    if 'r31' in followups:
        log=[row.replace('R31 and R32 contribute registration counts only. R30 is a diagnostic registration with no new policy.',
                         'R32 contributes registration counts only.') for row in log]
        log+=['','Common controls uses the R30 binding, result and receipt for both projected tables '
              'and r30_projection.csv. The bound family ends with R29. This analysis adds no candidates. '
              'The Signed differences tables and r31_policies.csv include every R31 comparison with the '
              'historical family and three same-network controls. The fit, omission changes, prior table '
              'and CPU transport are recorded separately.']
    if 'r32' in followups:
        log=[row.replace('R06 through R33.', 'R06 through R34.').replace(
            'R32 contributes registration counts only.', 'R34 contributes registration counts only.')
            for row in log]
        log+=['','Stereo phase uses the R32 registration, receipts, result and omission record. '
              'The full policy roster is in r32_policies.csv. The phase table and r32_diagnostics.csv '
              'use paired descriptive contrasts against the fixed output and both ablations. '
              'No diagnostic enters the candidate decision.']
    if 'r34' in followups:
        log=[row.replace(' R34 contributes registration counts only.', '') for row in log]
        log+=['','The local stereo analysis uses the R34 registration, preflight, result, receipts and guard changes. '
              'r34_policies.csv includes the full comparison. The moments table separates comparisons '
              'to clean audio and to the earlier restoration. r34_diagnostics.csv includes every paired '
              'descriptive contrast. The FAD column uses paired percentiles. The separate jackknife '
              'center and t interval use paired_contrasts.lapped34_minus_A0.fad_clap in the R34 result. '
              'These are separate from eligibility.']
    if 'r35' in followups:
        log+=['','The R35 tables use protocol, training, receipts, result and guard_changes. '
              'The policy file covers all systems. The balance table and r35_diagnostics.csv '
              'use share_minus with paired source intervals. The interaction contrast uses linear35. '
              'Counts in support_audit separate newly supported draws from changes within shared support. '
              'FAD percentiles summarize the pooled difference. For the contrast against A0, the frozen '
              'reducer used '+macros['BalanceFADMethod']+'. '+(
                  'The t interval uses the reported pseudovalue mean, separate from the pooled difference.'
                  if 'BalanceFADJack' in macros else 'No jackknife replacement was applied.')]
    if 'r36' in followups:
        log+=['','R36 uses protocol, receipts, result and guard_changes. Both renderers use the same '
              'four views. Each clip is matched on update energy before casting and export. '
              'The historical comparison includes all R35 systems. The full comparison adds uniform36. '
              'The policy file lists every system. The agreement table and r36_diagnostics.csv use '
              'agree_minus. Only the paired normalized error against uniform36 tests temporal placement. '
              'Gate variation averages within-clip standard deviations. Zero counts include silent knots. '
              'The registration predates adjudication of R35, which enters the final counts once. '
              'Pooled FAD differences use paired percentiles. The interval against A0 uses '
              +macros['AgreementFADMethod']+'. '+(
                  'The t interval is centered at the pseudovalue mean.'
                  if 'AgreementFADJack' in macros else 'No jackknife replacement was applied.')]
    files['SOURCE_MAP.md']='\n'.join(log)+'\n'
    return files


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--through',choices=['r06','r07','r08','r09','r10','r11','r12','r13','r14','r15','r16','r17','r18','r20','r21','r23','r33'],required=True)
    p.add_argument('--followups-through',choices=[key for key in FOLLOWUPS if key])
    p.add_argument('--check',action='store_true')
    opt=p.parse_args()
    # Follow-ups have dedicated formatters, independent of the chronological protocol IDs.
    last = min(23, int(opt.through[1:]))
    panels = [f'r{i:02d}' for i in range(6,last+1) if i!=19]
    if opt.through=='r33':
        panels.append('r33')
    files=generate(panels,FOLLOWUPS[opt.followups_through])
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
