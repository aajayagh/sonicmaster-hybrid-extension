"""Import only registered metric evidence from one completed private r05 notebook."""
from pathlib import Path
import json,hashlib,sys,re,csv
from .remote import OWNER,CACHE,check,authenticate,state,CONFIRM_READER
from .pull import get
from .build_val import R
from .roster import verify_teacher, registered, fingerprint
from .verify_panel import verify_export
from .pool_contract import ALL_JOBS, READER, PREFLIGHT, CODEC_ONLY, CODEC_READER, validate_package, package_file

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def archive(p,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    if dest.exists():
        if sha(p)!=sha(dest):raise FileExistsError(dest)
    else:
        with dest.open('xb') as f:f.write(p.read_bytes())

def main(name):
    check()
    slug='sc203-v37-'+name
    if OWNER==CONFIRM_READER:
        from .confirm_dispatch import validate_import
        validate_import(slug)
    elif slug in ALL_JOBS:
        if OWNER!=(CODEC_READER if slug==CODEC_ONLY else READER):raise ValueError('Use the assigned Val pool account')
        validate_package(slug,load(CACHE/'packages'/slug/'kernel-metadata.json'),OWNER)
        packages=load(R/package_file(slug))
        assert packages['jobs'][slug]['sha256']==sha(CACHE/'packages'/slug/'kernel.py')
    elif OWNER==READER and name in ('seed20261202-r1','seed20261203-r1'):
        manifest=load(CACHE/'packages'/OWNER/slug/'kernel-metadata.json')
        assert manifest['id']==OWNER+'/'+slug and manifest['kernel_sources']==[OWNER+'/sc203-v37-pool-mount0-r1']
        assert sha(CACHE/'packages'/OWNER/slug/'kernel.py')==sha(CACHE/'packages'/slug/'kernel.py')
    elif OWNER!='maitvng':
        raise ValueError('Unexpected account')
    core=name.rsplit('-r',1)[0]
    patterns={
        'oodreport':r'^medley_descriptive[.]json$',
        'codec-report':r'^codec_paired[.]json$',
        'followupqa':r'^followupqa[.]json$',
        'longqa':r'^longqa[.]json$',
        'cohortcheck':r'^cohortcheck[.]json$',
        'm3base0':r'^m0_pcm16_loss[.]json$',
        'm1tail0':r'^m1_tail[.]json$',
        'm2tail0':r'^m2_tail[.]json$',
        'plot':r'^pareto_detail[.](json|png)$',
        'pool-mount0':r'pool_ready[.]json$',
        'blindref0':r'blindref/receipt[.]json$',
        'm3route0':'policy.json$','m30':'result.json$','m31':'result.json$','m3fit':'linear.json$',
        'render0':r'parity0.json$|pcm16_0/pq.json$','render1':r'parity1.json$|pcm16_1/pq.json$',
        'export0':'panel0/receipt.json$','export1':'panel1/receipt.json$',
        'export2':r'panel2/(receipt|smoke|env_trace).json$','export3':'panel3/receipt.json$',
        'summary0':'c3b_A1_selection.json$','summary1':'env_result.json$|pareto.png$','summary2':'blind_result.json$',
        'mix0':'m1_manifest.json$','blind0':'blind_manifest.json$',
        **{f'arm-score{i}': (f'mixscore{i}/receipt.json$' if i<4 else 'blindscore/receipt.json$') for i in range(5)},'oracle0':'oracle/(result.json|region.csv)$',
        'codec0':'(codec_parity.json|result.json|failed_parity.json|codec.csv)$','risk':'risk.json$|risk_coverage.csv$',
        'independent':'independent/result.json$','medley':'medley/result.json$','c5':r'^c5/(result|paired)[.]json$',
        'teacher':'teacher/receipt.json$','long':r'^(result|paired)[.]json$','listening-job0':'receipt.json$',
        'seedeval11':r'^seeds_manifest[.]json$','seedeval12':r'^seeds_manifest[.]json$','seedeval1':r'^replicate_20261202/receipt[.]json$',
        'seedeval2':r'^replicate_20261203/receipt[.]json$','seedeval3':r'^seeds/result[.]json$','seed20261202':r'^receipt[.]json$','seed20261203':r'^receipt[.]json$'}
    if core.startswith('independent-'):
        from .confirm_contract import PHASES,RESULTS,validate_result,run_name
        phase=core.removeprefix('independent-')
        assert slug==run_name(phase)
        relative=RESULTS[PHASES.index(phase)]
        pattern='^'+re.escape(relative)+'$'
    else:
        pattern=patterns[core]
    api=authenticate(OWNER)
    receipt=load(CACHE/'receipts'/slug)
    assert receipt['ref']==OWNER+'/'+slug and sha(CACHE/'packages'/slug/'kernel.py')==receipt['job_sha']
    st=state(api,receipt['ref'])
    print(slug,st,flush=True)
    if st!='COMPLETE':return
    files=get(api,slug,pattern)
    assert files
    if core=='plot':
        sources={f.suffix:f for f in files}
        assert set(sources)=={'.json','.png'} and len(files)==2
        proof=load(sources['.json'])
        assert proof['source']==sha(R/'env_result.json') and proof['png']==sha(sources['.png'])
        assert proof['code']==sha(Path('scripts/v37/val_plot.py'))
    if core.startswith('export'):
        verify_export(R,core,files)
    if core in ('oracle0','codec0'):
        from .verify_diagnostics import verify
        verify(R,core,files)
    if core=='long':
        from .verify_long_report import verify_pair
        verify_pair(R,files)
        files=sorted(files,key=lambda p:p.name!='result.json')
    if core=='c5':
        from .verify_c5 import verify_c5
        verify_c5(R,files)
        files=sorted(files,key=lambda p:p.name!='result.json')
    for p in files:
        d=load(p) if p.suffix=='.json' else {}
        if core=='oodreport':
            from .build_oodreport import SLUG, verify_report
            assert slug==SLUG and len(files)==1
            verify_report(R,d)
            dest=R/'medley'/p.name
        elif core=='codec-report':
            from .build_codec_report import SLUG, verify_report
            assert slug==SLUG and len(files)==1
            verify_report(R,d)
            dest=R/'codec0'/p.name
        elif core=='longqa':
            from .build_longqa import SLUG, verify as verify_longqa
            assert slug==SLUG and len(files)==1
            verify_longqa(R,d)
            dest=R/p.name
        elif core=='followupqa':
            from .build_followupqa import SLUG, verify as verify_qa
            assert slug==SLUG and len(files)==1
            verify_qa(d)
            dest=R/p.name
        elif core in ('c5','long') and p.name=='paired.json':
            dest=R/core/p.name
        elif core=='cohortcheck':
            from .confirm_dispatch import verify_audit,AUDIT_FILE
            assert OWNER==CONFIRM_READER and len(files)==1
            verify_audit(d)
            dest=AUDIT_FILE
        elif core.startswith('independent-'):
            assert len(files)==1
            validate_result(R,phase,d)
            dest=R/'independent'/('result.json' if phase=='reduce' else relative)
        elif core.startswith('render'):
            if p.name=='pq.json':
                old=load(R/'c3b/pq.json')
                assert d['ids']==old['ids'] and all(len(v)==560 for v in d['scores'].values())
                print('PQ exact per clip',{a:v==old['scores'][a] for a,v in d['scores'].items()})
                continue
            assert d['protocol']==sha(R/'protocol_A1.json')
            assert set(d['records'])==set(load(R/'c3b/pq.json')['ids']) and len(d['arms'])==2
            for a,v in d['arms'].items():
                assert len(v['guard_delta'])==15 and all(x[a]['frames']==1320960 for x in d['records'].values())
                print(a,'guard max',max(map(abs,v['guard_delta'].values())),'mean PQ delta',v['mean_pq_delta'],'pass',v['passed'])
            dest=R/p.name
        elif core.startswith('summary'):
            if p.suffix=='.json':
                assert d['protocol']==sha(R/'protocol_A1.json') and d['sources']==80 and d['clips']==560
                assert d['groups']['all']['draws']==10000 and d['groups']['all']['seed']==42
                if core=='summary2':
                    from .verify_followup import verify_blind
                    verify_blind(R,d)
                print('panel',list(d['groups']['all']['systems']),d.get('decision',d.get('warnings')))
            dest=R/p.name
        else:
            if core.startswith('export') and p.name=='receipt.json':assert d['protocol']==sha(R/'protocol_A1.json')
            if slug==PREFLIGHT:
                assert d['pool']['manifest_sha256']==packages['manifest_sha256']
                assert d['pool']['archive_sha256']==packages['archive_sha256']
                assert d['pool']['support']['archive_sha256']==packages['support_sha256']
                assert d['protocol']==sha(R/'protocol_A1.json') and (d['clips'],d['sources'])==(560,80)
                assert d['parity']=={**load(R/'parity0.json')['arms'],**load(R/'parity1.json')['arms']}
                assert d['versions']==load(R/'selfcheck.json')['versions']
            if core=='m1tail0':
                from .verify_diagnostics import verify_m1
                verify_m1(R,d)
            if core=='m2tail0':
                from .verify_diagnostics import verify_m2
                verify_m2(R,d)
            if core=='m3base0':
                import math
                assert (d['clips'],d['sources'],d['encoding'])==(560,80,'PCM16')
                assert d['parity']==sha(R/'parity0.json')
                assert d['build']['files']['protocol_M3.json']==sha(R/'protocol_M3.json')
                assert [r['sample_id'] for r in d['cases']]==load(R/'c3b/pq.json')['ids']
                assert all(r['source_id']==r['sample_id'].rsplit('_',1)[0] and
                           math.isfinite(r['M0']) and r['M0']>=0 for r in d['cases'])
            if core=='m3route0':
                assert d['ids']==load(R/'c3b/pq.json')['ids']
                assert 0<=d['u_parity']<=1e-5 and 0<=d['waveform_max_abs']<=2e-6
                assert d['fit_sha']==sha(R/'m3fit/linear.json') and d['protocol_sha']==sha(R/'protocol_M3.json')
                assert [sid for sid,keep in zip(d['ids'],d['keep']['M2'],strict=True) if not keep]==load(R/'export3/receipt.json')['switched']
                for arm in ('R0','R1'):
                    assert sum(d['keep'][arm+'_80'])==448
                    assert sum(d['keep'][arm+'_matched'])==sum(d['keep']['M2'])
            if core in ('m30','m31'):
                assert d['policy_sha256']==sha(R/'m3route0/policy.json')
                if name.endswith('-r3'):
                    from .verify_followup import verify_m3
                    verify_m3(R,d)
                    assert d['inputs']['m2_tail.json']==sha(R/'m2tail0/m2_tail.json')
                    if core=='m30':assert d['inputs']['m0_pcm16_loss.json']==sha(R/'m3base0/m0_pcm16_loss.json')
                    else:assert d['inputs']['panel0/receipt.json']==sha(R/'export0/receipt.json')
                assert d['encoding']==('PCM16' if core=='m30' else 'PCM24')
                assert (d['sources'],d['clips'],d['draws'],d['seed'])==(80,560,10000,42)
            if core in ('mix0','blind0'):
                assert d['ids']==load(R/'c3b/pq.json')['ids'] and len(d['ids'])==560
                assert d['protocol']==sha(R/'protocol_envA0.json') and d['a1']==sha(R/'protocol_A1.json')
                assert all(sorted(v)==d['ids'] and all(re.fullmatch('[0-9a-f]{64}',h) for h in v.values()) for v in d['files'].values())
                assert set(d['files'])==set(d['arms'])
                if core=='mix0':
                    assert d['arms']==['r0.25','r0.5','r0.75','r1'] and sorted(d['checks'])==d['ids']
                    assert all(v['ola']<=2e-6 and v['r0_vs_F111']<=2e-6 for v in d['checks'].values())
                else:
                    assert d['baseline']==sha(R/'blindref0/receipt.json')
                    assert d['kappa']==load(R/'env_result.json')['decision']['kappa']
                    assert d['arms']==['M0_blind']+(['EnvA0_blind'] if d['kappa']>0 else [])
            if core.startswith('arm-score'):
                idx=int(core[-1])
                src=R/('mix0/m1_manifest.json' if idx<4 else 'blind0/blind_manifest.json')
                assert d['manifest']==sha(src) and d['protocol']==sha(R/'protocol_envA0.json')
                assert d['arms']==([load(src)['arms'][idx]] if idx<4 else load(src)['arms'])
                assert d['a1']==sha(R/'protocol_A1.json') and (d['sources'],d['clips'])==(80,560)
            if core=='blindref0':
                assert d['arms']==['A0_blind'] and (d['sources'],d['clips'])==(80,560)
                assert d['manifest']==load(Path('artifacts/v36/val/blind_dataset_receipt.json'))['manifest_sha256']
                assert d['protocol']==sha(R/'protocol_envA0.json')
            if core.startswith('seed2'):
                from .seed_contract import validate_training
                validate_training(d,int(core[4:]),load(R/'protocol_A1.json'),load(R.parents[1]/'clean_retrain/clean_splits.json'))
            if core in ('seedeval11','seedeval12'):
                seed=str(20261201+int(core[-1]))
                assert d['candidate']==load(R/'candidate.json') and d['arms']==[seed]
                assert d['ids']==load(R/'c3b/pq.json')['ids'] and d['a1']==sha(R/'protocol_A1.json')
                assert d['protocol']==sha(R/'protocol_envA0.json') and d['execution']==sha(R/'protocol_seed_execution.json')
                assert d['receipts']=={seed:load(R/f'seed{seed}/receipt.json')}
                assert set(d['files'])=={seed} and sorted(d['files'][seed])==d['ids']
                assert all(re.fullmatch('[a-f0-9]{64}',h) for h in d['files'][seed].values())
            if core in ('seedeval1','seedeval2'):
                idx=int(core[-1])
                assert d['render']==sha(R/f'seedeval{10+idx}/seeds_manifest.json') and d['candidate']==sha(R/'candidate.json')
                assert d['arms']==[str(20261201+idx)] and (d['sources'],d['clips'])==(80,560)
                assert d['execution']==sha(R/'protocol_seed_execution.json')
                assert d['versions']==load(R/'export0/receipt.json')['versions']
                assert set(d['scores'])=={'pq.json','spectral.json','embeddings.npz'}
            if core=='seedeval3':
                from .verify_followup import verify_replicas
                verify_replicas(R,d)
                assert d['deployment_seed']==20261201 and d['systems']==['20261201','20261202','20261203']
                assert d['inputs']['candidate']==sha(R/'candidate.json')
                assert d['inputs']['scores']==[sha(R/f'seedeval{i}/receipt.json') for i in (1,2)]
                assert d['inputs']['execution']==sha(R/'protocol_seed_execution.json')
                for i in (1,2):
                    seed=str(20261201+i)
                    assert d['inputs']['renders'][seed]==sha(R/f'seedeval{10+i}/seeds_manifest.json')
                    assert d['receipts'][seed]==load(R/f'seed{seed}/receipt.json')
                assert d['groups']['all']['sources']==80 and d['groups']['all']['clips']==560
                assert d['groups']['all']['seed']==42 and d['groups']['all']['draws']==10000
            if core=='listening-job0':
                audit=d['audit']
                assert d['no_external_distribution'] and d['submitted_ballots']==0 and d['cohort']=='development'
                assert d['candidate']==load(R/'candidate.json') and audit['key_separate']
                assert 35<=d['selected']==audit['cards']==audit['unique_sources']<=40
                assert audit['files']==6*d['selected'] and 0<=audit['max_abs_loudness_gap']<.1
                assert sum(audit['strata'].values())==sum(audit['sampling'].values())==d['selected']
            if core=='long':
                from .verify_followup import verify_long
                verify_long(R,d)
                protocol=load(R/'protocol_long.json')
                assert d['candidate']==load(R/'candidate.json') and d['build']['candidate']==sha(R/'candidate.json')
                assert d['build']['pinned_inputs']['long_protocol']==sha(R/'protocol_long.json')
                assert len(d['rows'])==10 and {r['id'] for r in d['rows']}==set(protocol['long_sha256'])
                for row in d['rows']:
                    assert row['u_chunks'] and all(0<=v<=1 for v in row['u_chunks'])
                    assert row['rtf']>=row['v5_rtf']>0 and row['vram_bytes']>0
                    for grid in ('4s','20s'):
                        assert len({row[name+'_'+grid]['n'] for name in ('input','teacher','output')})==1
                        assert row['output_'+grid]['n']>0
            if core=='teacher':
                verify_teacher(d,R/'external',Path('artifacts/v36/parity/result.json'),Path('scripts/v37/teacher.py'),
                               Path('scripts/v36/inference.py'))
            if core in ('independent','medley','c5'):
                expected=registered(core,R/'external',Path('artifacts/v36/medley/sample_manifest.json'))
                assert d['cohort']==core and d['ordered_ids']==fingerprint(expected)
                assert [x['id'] for x in d['diagnostics']]==[row['sample_id'] for row in expected]
                assert d['candidate']==load(R/'candidate.json')
                assert d['build']['protocol']==sha(R/'confirm_protocol.json')
                assert d['build']['candidate']==sha(R/'candidate.json')
                if core in ('c5','medley'):
                    assert set(d['systems'])=={'input','A0','base_ctf','candidate'}
                    assert (d['sources'],d['clips'])==((50,50) if core=='c5' else (2,16))
                    if core=='c5':
                        for row in d['diagnostics']:
                            assert all(0<=row[k]<=1 for k in ('u_eff_mean','phasor_below_02','gate_zero','gate_one'))
            if core=='independent':assert d['cohort']=='independent' and (d['sources'],d['clips'])==(60,420)
            if core=='risk':assert d.get('clips',2940)==2940
            dest=R/('c3e' if core=='risk' else core)/p.name
        archive(p,dest)
        print(dest.resolve().relative_to(R.resolve()),sha(dest)[:12])
if __name__=='__main__':main(sys.argv[1])
