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
    path = str(DATA/run/(stem+'.json'))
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
    short={'r06':'U','r07':'D','r08':'M'}[run]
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
        yield arm
        yield fmt(result['coverage'][arm])
        yield fmt(result['paired_contrasts'][arm+'_minus_A0']['pq']['estimate'])
        yield interval_item(result['paired_contrasts'][arm+'_minus_A0']['pq'],'ci95',4)
        yield fmt(result['systems'][arm]['ssim'])
        yield fmt(result['guards'][arm]['bright']['guard'])
        yield 'yes' if result['gates'][arm]['passed'] else 'no'
    extra = {} if run=='r06' else {run+'_detail.tex':table(detail,spec['ablation']+names)}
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


def generate(runs):
    files,macros={},{}
    SOURCES.clear()
    for r in runs:
        files.update(diagnostic(macros) if r=='r09' else section(r,macros))
    files['values.tex']=''.join(r'\newcommand{\sc'+k+'}{'+str(v)+'}\n' for k,v in macros.items())
    log=['# Internal mapping for the anonymous draft','',
         'Keep this file separate from the blinded manuscript. U, D, M and G denote utility, structure, modulation and the diagnostic bound respectively. '
         'Only the rounds listed below are represented in this build. All rounding is for display.','',
         '| ID | Artifact | Revision | SHA-256 |','|---|---|---|---|']
    for (r,k),(p,rev,h) in SOURCES.items():
        log.append('| '+({'r05':'Setup','r06':'U','r07':'D','r08':'M','r09':'G'}[r])+' | ['+r+'/'+k+'](../../../'+p+') | '+rev+' | '+h+' |')
    files['SOURCE_MAP.md']='\n'.join(log)+'\n'
    return files


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--through',choices=['r06','r07','r08','r09'],required=True)
    p.add_argument('--check',action='store_true')
    opt=p.parse_args()
    files=generate([f'r{i:02d}' for i in range(6,int(opt.through[1:])+1)])
    directory=DOC/'generated'
    if not opt.check:
        from scripts.v37.remote import check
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
