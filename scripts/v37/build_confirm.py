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
def main(stage,version):
    check()
    assert stage in ('independent','c5','medley','teacher','long')
    slug='sc203-v37-'+stage+'-r'+version
    if stage=='independent' and any((CACHE/'receipts').glob('sc203-v37-independent-*')):
        raise RuntimeError('one-shot confirmation already attempted')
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
    if stage=='long':files.append('scripts/v37/confirm.py')
    extras.update(stats())
    extras['candidate.json']=(R/'candidate.json').read_bytes()
    extras['A1.json']=(R/'protocol_A1.json').read_bytes()
    extras['env.json']=(R/'protocol_envA0.json').read_bytes()
    required=next(s for s in template('sc203-v5-c3d-r04-controls-1-v2').splitlines() if s.startswith('REQUIRED='))
    extras['wheels.json']=json.dumps(ast.literal_eval(required.split('=',1)[1])).encode()
    extras['build.json']=json.dumps(dict(base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),stage=stage,pinned_inputs=pins,
        files={k:pin(Path(k)) for k in files},protocol=pin(R/'confirm_protocol.json'),candidate=pin(R/'candidate.json'))).encode()
    pack(slug,'scripts.v37.'+('long' if stage=='long' else 'confirm'),files,extras,kernels,datasets,gpu=True,internet=stage=='long',args=[stage])
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
