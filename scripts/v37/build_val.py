"""Package by allowlist, with source digests for every Kaggle validation job."""
from pathlib import Path
import sys,subprocess,hashlib,json,ast
from .package import pack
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
            kernels+=[f'sc203-v37-arm-score{i}-r1' for i in range(4)]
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
    if stage in ('m3','m3route'):
        paths.append('scripts/v37/export.py')
        kernels.append('sc203-v37-render0-r1')
        extra['protocol_M3.json']=(R/'protocol_M3.json').read_bytes()
        extra['fit_lock.json']=json.dumps({'sha256':hashlib.sha256((R/'m3fit/linear.json').read_bytes()).hexdigest()}).encode()
        if stage=='m3route':
            kernels.append('sc203-v37-m3fit-r1')
        else:
            paths.append('scripts/v37/summary.py')
            kernels.append('sc203-v37-m3route0-r1')
            if part==1:kernels+=['sc203-v37-render1-r1','sc203-v37-export0-r1']
    if stage=='listening_job':
        paths+=['scripts/v37/listening.py','scripts/v37/export.py']
        extra['listener.html']=Path('scripts/v37/listener.html').read_bytes()
        extra['candidate.json']=(R/'candidate.json').read_bytes()
        kernels+=['sc203-v37-render0-r1','sc203-v37-render1-r1','sc203-v37-export0-r1','sc203-v37-export1-r1','sc203-v37-export2-r1']
    if stage=='seedeval':
        paths+=['scripts/v37/export.py','scripts/v37/summary.py']
        extra['candidate.json']=(R/'candidate.json').read_bytes()
        k=json.loads(extra['candidate.json'])['kappa']
        kernels+=[f'sc203-v37-seed{s}-r1' for s in (20261202,20261203)]
        kernels+=['sc203-v37-export2-r1' if k else 'sc203-v37-export0-r1']
    if stage=='selfcheck':
        paths+=['scripts/v37/export.py','scripts/v37/summary.py']
        kernels.remove('sc203-v37-ref-r1')
        datasets=[]
    if stage=='codec':
        paths.append('scripts/v36/dev_infer.py')
        datasets+=['aajayagh/sc203-frozen-assets-20261104']
    files={p:Path(p).read_bytes() for p in paths}
    extra['build.json']=json.dumps(dict(stage=stage,part=part,commit_base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        registry=hashlib.sha256(reg).hexdigest(),files={str(k):hashlib.sha256(v).hexdigest() for k,v in {**files,**extra}.items()})).encode()
    short_name=stage.replace('_','-')
    return pack(f'sc203-v37-{short_name}{part}-r{attempt}','scripts.v37.'+stage,paths,extra,kernels,datasets,
                gpu=stage in ('m3route','render','mix','blind','oracle','codec','seedeval'),internet=stage in ('codec','listening_job'),args=[str(part)])
if __name__=='__main__':build(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
