"""Construct research-only packages. Never accept an arbitrary cohort or test manifest."""
import sys,hashlib,json,ast,subprocess
from pathlib import Path
from .build_val import R
from .remote import CACHE,check
from .package import pack
from .inputs import template
from .build_recovery import stats
from .roster import registered, fingerprint, verify_teacher
from scripts.extension.v5_c3_jobs import MODELS

def pin(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main(stage,version,phase=None):
    check()
    assert stage in ('independent','c5','medley','teacher','long')
    slug='sc203-v37-'+stage+'-r'+version
    if stage=='independent':
        from .confirm_contract import check_stage,run_name
        assert version=='1'
        phase=phase or 'render'
        slug=run_name(phase)
        check_stage(R,CACHE,phase,slug)
    else:
        assert phase is None
    files=['scripts/v36/inference.py','scripts/v36/dev_infer.py','scripts/v37/'+('teacher' if stage=='teacher' else 'long' if stage=='long' else 'confirm')+'.py']
    kernels=[];datasets=[]
    extras={}
    if stage in ('teacher','long'):datasets.append('aajayagh/sc203-frozen-assets-20261104')
    if stage=='teacher':
        kernels.append('sc203-v37-degrade-r2')
        extras['result.json']=Path('artifacts/v36/parity/result.json').read_bytes()
        extras['input_hashes.json']=json.dumps({name:pin(R/'external'/name) for name in ('corruptions.json','c5.json')}).encode()
        return pack(slug,'scripts.v37.teacher',files,extras,kernels,datasets,gpu=True,internet=True)
    files.append('scripts/v37/roster.py')
    pins={}
    if stage in ('independent','c5','medley'):
        rows=registered(stage,R/'external',Path('artifacts/v36/medley/sample_manifest.json'))
        pins['ordered_ids']=fingerprint(rows)
    if stage in ('independent','c5'):
        receipt=R/'teacher/receipt.json'
        verify_teacher(json.loads(receipt.read_bytes()),R/'external',Path('artifacts/v36/parity/result.json'),
                       Path('scripts/v37/teacher.py'),Path('scripts/v36/inference.py'))
        pins.update(teacher=pin(receipt),maestro=pin(R/'external/maestro_manifest.json'))
        kernels+=['sc203-v37-degrade-r2','sc203-v37-teacher-r1']
    if stage=='independent':
        from .confirm_contract import RESULTS,run_name
        files+=['scripts/v37/independent.py','scripts/v37/transfer.py']
        if phase!='render':
            kernels+=[run_name('render')]
            pins['render']=pin(R/'independent'/RESULTS[0])
            pins['cpu_versions']=json.loads((R/'export0/receipt.json').read_bytes())['versions']
        if phase=='reduce':
            kernels+=[run_name(f'column{i}') for i in range(4)]
            pins['scores']=[pin(R/'independent'/f) for f in RESULTS[1:5]]
    if stage=='medley':
        kernels+=['sc203-v36-medley-stage-r1','sc203-v36-medley-cpu-s0-r1','sc203-v36-medley-cpu-s1-r1']
        files+=['artifacts/v36/medley/'+s+'.json' for s in ('sample_manifest','infer_s0','infer_s1')]
    else:kernels.append('sc203-v37-maestro-r1')
    kernels+=['sc203-v37-assets-r1','sc203-v5-c3d-public-wheels-v1']
    files+=[*MODELS,'scripts/neural_codec_bypass/fallback_attributes.py','SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py',
          'scripts/v36/scorer_assets.py','scripts/v36/summarize_scores.py']
    files+=['scripts/extension/'+s+'.py' for s in ('v5_c3_jobs','v5_b6_jobs','v5_c3_validation','v5_c3_release','a1_followup_score',
            'v4_rescore_dev','v4_rescore_perceptual','v4_clap','v4_runtime','eval_dev','v5_c3c_probe','v5_c3c_harm')]
    files+=['scripts/v37/'+s+'.py' for s in ('summary','paired','worker','export')]
    if stage=='c5':
        files.append('scripts/v37/c5_report.py')
        cfg=R/'protocol_C5_report.json'
        extras[cfg.name]=cfg.read_bytes()
        pins['c5_report']=pin(cfg)
        assert all(pin(R/k)==v for k,v in json.loads(extras[cfg.name])['inputs'].items())

    if stage=='long':
        from .build_longqa import PROTOCOL, verify as verify_longqa
        qa = R/'longqa.json'
        verify_longqa(R, json.loads(qa.read_bytes()))
        files.extend(['scripts/v37/confirm.py', 'scripts/v37/long_report.py'])
        extras[PROTOCOL] = (R/PROTOCOL).read_bytes()
        pins.update(long_report=pin(R/PROTOCOL), long_qa=pin(qa))
        extras['protocol_long.json']=(R/'protocol_long.json').read_bytes()
        pins['long_protocol']=pin(R/'protocol_long.json')
        cfg=R/'protocol_long_timing.json'
        timing=json.loads(cfg.read_bytes())
        assert timing['protocol']==pins['long_protocol'] and timing['candidate']==pin(R/'candidate.json')
        assert timing['boundary_qa']==pin(R/'followupqa.json')
        assert timing['qa_worker']==json.loads((R/'followupqa.json').read_bytes())['files']['scripts/v37/long.py']
        extras[cfg.name]=cfg.read_bytes()
        pins['long_timing']=pin(cfg)
    extras.update(stats())
    extras['candidate.json']=(R/'candidate.json').read_bytes()
    extras['A1.json']=(R/'protocol_A1.json').read_bytes()
    extras['env.json']=(R/'protocol_envA0.json').read_bytes()
    required=next(s for s in template('sc203-v5-c3d-r04-controls-1-v2').splitlines() if s.startswith('REQUIRED='))
    extras['wheels.json']=json.dumps(ast.literal_eval(required.split('=',1)[1])).encode()
    extras['build.json']=json.dumps(dict(base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),stage=stage,phase=phase,pinned_inputs=pins,
        files={k:pin(Path(k)) for k in files},protocol=pin(R/'confirm_protocol.json'),candidate=pin(R/'candidate.json'))).encode()
    if stage=='independent':
        if phase!='render':
            assert json.loads(extras['build.json'])['files']==json.loads((R/'independent'/RESULTS[0]).read_bytes())['build']['files']
        return pack(slug,'scripts.v37.independent',files,extras,kernels,datasets,gpu=phase=='render',args=[phase])
    if stage=='c5':
        return pack(slug,'scripts.v37.c5_report',files,extras,kernels,datasets,gpu=True)

    if stage=='long':
        return pack(slug,'scripts.v37.long_report',files,extras,kernels,datasets,gpu=True,internet=True)
    return pack(slug,'scripts.v37.confirm',files,extras,kernels,datasets,gpu=True,args=[stage])
if __name__=='__main__':main(*sys.argv[1:])
