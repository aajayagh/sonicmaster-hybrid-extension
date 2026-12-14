"""Package by allowlist, with source digests for every Kaggle validation job."""
from pathlib import Path
import sys,subprocess,hashlib,json,ast
from .package import pack
from .remote import OWNER,PRIMARY,CACHE
from .pool_contract import READER,CODEC_ONLY,CODEC_READER,mounts
from .inputs import registered,receipt,template
from .build_recovery import stats
from scripts.extension.v5_c3_jobs import MODELS,SPLIT,VAL

R=Path('artifacts/10_extension/v5/post_c3b/r05')
def build(stage,part,attempt):
    paths=[SPLIT,*MODELS,'scripts/neural_codec_bypass/fallback_attributes.py','SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py']
    paths+=['scripts/extension/'+n+'.py' for n in ('v5_c3_jobs','v5_b6_jobs','v5_c3_validation','v5_c3_release','a1_followup_score',
        'v4_rescore_dev','v4_rescore_perceptual','v4_clap','v4_runtime','eval_dev','v5_c3c_probe','v5_c3c_harm','v5_c3d_score','v5_c3d_guard_effects','v5_c3e_worker')]
    paths+=['scripts/v36/'+n+'.py' for n in ('inference','scorer_assets','summarize_scores')]
    paths+=['scripts/v37/worker.py','scripts/v37/paired.py','scripts/v37/'+stage+'.py']
    data=registered()
    reg=data[VAL+'/c3b_registered.json']
    extra={VAL+'/c3b_registered.json':reg,'original_refs.json':receipt(),**stats()}
    for target,name in [('A1','protocol_A1'),('env','protocol_envA0'),('diagnostics','protocol_diagnostics')]:
        extra[target+'.json']=(R/(name+'.json')).read_bytes()
    required=next(s for s in template('sc203-v5-c3d-r04-controls-1-v2').splitlines() if s.startswith('REQUIRED='))
    deps=ast.literal_eval(required.split('=',1)[1])
    assert all('/' not in dep and not dep.startswith('-') for dep in deps)
    extra['wheels.json']=json.dumps(deps).encode()
    kernels=['sc203-v37-assets-r1','sc203-v37-ref-r1','sc203-v5-c3d-public-wheels-v1','sc203-v5-c3-score-r1']
    datasets=['sc203-v36-val-a0-gt']
    if stage in ('export','env','mix','summary','blind','oracle'):
        kernels+=['sc203-v37-render0-r1','sc203-v37-render1-r1']
    if stage in ('summary','env','mix','blind','oracle'):
        paths+=['scripts/v37/export.py']
    if stage in ('mix','blind'):
        assert part==0 and attempt>=2
        paths+=['scripts/v37/transfer.py']
    if stage=='arm_score':
        assert part in range(5)
        paths+=['scripts/v37/transfer.py']
        kernels.remove('sc203-v5-c3-score-r1')
        kernels+=['sc203-v37-mix0-r2' if part<4 else 'sc203-v37-blind0-r2']
    if stage=='summary':
        # The reducer only needs measurements and registration receipts.
        datasets=[]
        kernels=['sc203-v5-c3-score-r1','sc203-v37-render0-r1','sc203-v37-render1-r1',
                 'sc203-v37-export0-r1','sc203-v37-export1-r1']
        if part==1:
            assert attempt>=2
            kernels+=['sc203-v37-export2-r1','sc203-v37-export3-r1']
            if attempt==2:
                kernels+=[f'sc203-v37-arm-score{i}-r1' for i in range(4)]
            else:
                from .pool_scores import BASE as bridge, NAME, package
                from .pool_contract import digest
                meta=json.loads((bridge/'verified.json').read_bytes())
                assert meta['phase']=='verified' and meta['manifest_sha256']==package()['manifest_sha256']
                datasets=[NAME]
                paths+=['scripts/v37/score_mount.py']
                extra['m1_return.json']=json.dumps(dict(manifest_sha256=meta['manifest_sha256'],
                    render=digest(R/'mix0/m1_manifest.json'),
                    scores=[digest(R/f'arm-score{i}/receipt.json') for i in range(4)])).encode()
        elif part==2:
            assert attempt>=2
            kernels+=['sc203-v37-blindref0-r1','sc203-v37-arm-score4-r1','sc203-v37-summary1-r2']
    if stage=='blindref':
        datasets.append('sc203-v36-val-a0-blind')
        extra['blind_lock.json']=Path('artifacts/v36/val/blind_dataset_receipt.json').read_bytes()
    if stage=='blind':
        datasets+=['sc203-v36-val-a0-blind']
        paths+=['scripts/v37/blindref.py']
        kernels+=['sc203-v37-summary1-r2','sc203-v37-blindref0-r1']
        extra['blind_lock.json']=Path('artifacts/v36/val/blind_dataset_receipt.json').read_bytes()
    if stage=='m1tail':
        from .pool_contract import digest
        assert OWNER==READER and part==0 and attempt==1
        paths+=['scripts/v37/export.py','scripts/v37/m2tail.py','scripts/v37/transfer.py']
        extra['m1tail.json']=(R/'protocol_M1_tail.json').read_bytes()
        extra['tail_cases.json']=(R/'m2tail0/m2_tail.json').read_bytes()
        extra['tail_inputs.json']=json.dumps(dict(baseline=digest(R/'m2tail0/m2_tail.json'),
                                                  manifest=digest(R/'mix0/m1_manifest.json'))).encode()
    if stage=='m3base':
        assert OWNER==PRIMARY and part==0 and attempt==1
        paths+=['scripts/v37/export.py']
        kernels+=['sc203-v37-render0-r1','sc203-v37-render1-r1']
        extra['protocol_M3.json']=(R/'protocol_M3.json').read_bytes()
    if stage=='m2tail':
        assert part==0 and attempt==1 and OWNER==PRIMARY
        paths+=['scripts/v37/export.py']
        kernels+=['sc203-v37-render0-r1','sc203-v37-render1-r1','sc203-v37-export3-r1']
        extra['m2tail.json']=(R/'protocol_M2_tail.json').read_bytes()
    if stage in ('m3','m3route'):
        paths.append('scripts/v37/export.py')
        kernels.append('sc203-v37-render0-r1')
        extra['protocol_M3.json']=(R/'protocol_M3.json').read_bytes()
        extra['fit_lock.json']=json.dumps({'sha256':hashlib.sha256((R/'m3fit/linear.json').read_bytes()).hexdigest()}).encode()
        if stage=='m3route':
            kernels.append('sc203-v37-m3fit-r1')
        else:
            from .pool_contract import digest
            assert attempt==3 and part in (0,1) and OWNER==PRIMARY
            extra['protocol_M3_report.json']=(R/'protocol_M3_report.json').read_bytes()
            report=json.loads(extra['protocol_M3_report.json'])
            assert all(digest(R/k)==v for k,v in report['inputs'].items())
            assert report['policy_job']==json.loads((CACHE/'receipts/sc203-v37-m3route0-r1').read_bytes())['job_sha']
            paths+=['scripts/v37/summary.py','scripts/v37/m2tail.py']
            datasets=[]
            kernels=['sc203-v5-c3-score-r1','sc203-v37-m3route0-r1','sc203-v37-m2tail0-r1']
            inputs={'m2_tail.json':digest(R/'m2tail0/m2_tail.json'),'policy.json':digest(R/'m3route0/policy.json')}
            if part==0:
                kernels+=['sc203-v37-m3base0-r1']
                inputs['m0_pcm16_loss.json']=digest(R/'m3base0/m0_pcm16_loss.json')
            else:
                assert (R/'m30/result.json').is_file() and (R/'c3b_A1_selection.json').is_file()
                kernels+=['sc203-v37-export0-r1']
                inputs['panel0/receipt.json']=digest(R/'export0/receipt.json')
            extra['m3_measurements.json']=json.dumps(inputs).encode()
    if stage=='listening_job':
        paths+=['scripts/v37/listening.py','scripts/v37/export.py']
        extra['listener.html']=Path('scripts/v37/listener.html').read_bytes()
        extra['candidate.json']=(R/'candidate.json').read_bytes()
        kernels+=['sc203-v37-render0-r1','sc203-v37-render1-r1','sc203-v37-export0-r1','sc203-v37-export1-r1','sc203-v37-export2-r1']
    if stage=='seedeval':
        from .seed_contract import allow_replication
        from .pool_contract import digest
        assert part in (1,2,3,11,12) and attempt==2
        assert OWNER==(PRIMARY if part==3 else READER)
        allow_replication(R,CACHE,f'sc203-v37-seedeval{part}-r2')
        paths+=['scripts/v37/export.py','scripts/v37/summary.py','scripts/v37/transfer.py']
        extra['candidate.json']=(R/'candidate.json').read_bytes()
        policy=json.loads((R/'protocol_seed_execution.json').read_bytes())
        assert policy['candidate']==digest(R/'candidate.json') and policy['baseline']==digest(R/'export0/receipt.json')
        seeds=(20261202,20261203) if part==3 else (20261201+part%10,)
        pins={'candidate':policy['candidate'],'execution':digest(R/'protocol_seed_execution.json'),
              'trained':{str(i):digest(R/f'seed{i}/receipt.json') for i in seeds},
              'versions':policy['versions']}
        if part<10:
            pins['renders']={str(s):digest(R/f'seedeval{10+(s-20261201)}/seeds_manifest.json') for s in seeds}
        if part==3:
            from .seed_return import BASE as transfer,NAME as stage_name,package as validate_return
            proof=json.loads((transfer/'verified.json').read_bytes())
            assert proof['phase']=='verified' and proof['manifest_sha256']==validate_return()['manifest_sha256']
            pins['replication_manifest']=proof['manifest_sha256']
            pins['scores']=[digest(R/f'seedeval{i}/receipt.json') for i in (1,2)]
            pins['baseline']=policy['baseline']
            kernels.append('sc203-v37-export0-r1')
            datasets.append(stage_name)
            extra['training_history.json']=json.dumps({str(i):json.loads((R/f'seed{i}/receipt.json').read_bytes()) for i in seeds}).encode()
        extra['seed_lock.json']=json.dumps(pins,sort_keys=True).encode()
    if stage=='selfcheck':
        paths+=['scripts/v37/export.py','scripts/v37/summary.py']
        kernels.remove('sc203-v37-ref-r1')
        datasets=[]
    if stage=='codec':
        paths.append('scripts/v36/dev_infer.py')
        datasets+=['aajayagh/sc203-frozen-assets-20261104']
    short_name=stage.replace('_','-')
    slug=f'sc203-v37-{short_name}{part}-r{attempt}'
    gpu=stage in ('m3route','render','mix','blind','oracle','codec','seedeval')
    if stage=='seedeval':gpu=part in (11,12)
    internet=stage in ('codec','listening_job')
    if OWNER==PRIMARY and attempt>=3 and stage in ('blind','summary','arm_score'):
        deps={'sc203-v37-summary1-r2':'sc203-v37-summary1-r3','sc203-v37-blind0-r2':'sc203-v37-blind0-r3',
              'sc203-v37-arm-score4-r1':'sc203-v37-arm-score4-r3'}
        kernels=[deps.get(k,k) for k in kernels]
    if OWNER!=PRIMARY:
        assert OWNER==(CODEC_READER if slug==CODEC_ONLY else READER)
        cfg=mounts(slug)
        datasets=cfg['dataset_sources']
        kernels=[k.split('/')[1] for k in cfg['kernel_sources']]
        gpu,internet=cfg['enable_gpu'],cfg['enable_internet']
        if stage=='pool_mount':
            paths+=['scripts/v37/export.py','scripts/v37/assets.py','artifacts/10_extension/v5/clean_retrain/public_release.json']
        else:
            paths+=['scripts/v37/pool_mount.py']
        stage_root=CACHE/'val560-transfer'
        binding=json.loads((stage_root/'intent.json').read_bytes())
        binding['support']=json.loads((stage_root/'support.json').read_bytes())
        assert binding['support']['archive_sha256']==binding['support_sha256']
        extra['pool.json']=json.dumps(binding,sort_keys=True).encode()
    files={p:Path(p).read_bytes() for p in paths}
    extra['build.json']=json.dumps(dict(stage=stage,part=part,commit_base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        registry=hashlib.sha256(reg).hexdigest(),files={str(k):hashlib.sha256(v).hexdigest() for k,v in {**files,**extra}.items()})).encode()
    return pack(slug,'scripts.v37.'+stage,paths,extra,kernels,datasets,gpu=gpu,internet=internet,args=[str(part)])
if __name__=='__main__':build(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
