"""Select only frozen code, verified development input paths and unscored policy fixtures."""
import json
from pathlib import Path

from .common import R, digest, read
from .dispatch import encode, sha
from . import round16, screen03_inputs

FILES=('branch_r','v4_alignment','v4_8_phase_utility','v4_models','v5_core')


def dependency_files():
    prior=read(round16.RUN/'protocol.json')
    source=round16.original_files(prior)
    index=json.loads(source['artifacts/v36/val/c3b_registered.json'])['gt_a0_manifest.csv']
    assert index['registry_sha256']==prior['data']['a0']
    items=sorted(index['rows'],key=lambda r:r['sample_id'])
    refs=json.loads(source['original_refs.json'])['files']
    truth=read(R/'m3route0/policy.json')
    assert len(items)==560 and [r['sample_id'] for r in items]==truth['ids']==sorted(set(truth['ids']))
    assert all(refs[r['sample_id']+'_input.flac']==r['input_sha256'] for r in items)
    assert all(not Path(r['path']).is_absolute() and '..' not in Path(r['path']).parts for r in items)
    # No clean paths, text prompts, source credits or attribute labels.
    pairs=[[r['sample_id']+'_input.flac',r['input_sha256'],r['path'],r['sha256']] for r in items]
    assert all(r[0].endswith('_input.flac') and r[2].endswith('.flac') for r in pairs)
    smoke=set(read(R/'protocol_envA0.json')['smoke_ids'])
    assert len(smoke)==8 and smoke<=set(truth['ids'])
    features=screen03_inputs.dependency_files()
    frozen=read(R.parent/'screen03/repair.json')
    assert {k:sha(v) for k,v in features.items()}==frozen['payload']
    files={k:v for k,v in features.items() if k not in ('scripts/v38/screen03_worker.py',
                                                          'scripts/v38/original_rank.py','cues.json')}
    cues=json.loads(features['cues.json'])
    assert cues['p0']==truth['risk']['R0'] and cues['p1']==truth['risk']['R1']
    files['roster04.json']=encode(pairs)
    files['local04.json']=encode({k:cues[k] for k in ('d','change')})
    files['reference04.json']=encode(dict(u=cues['u'],risk=truth['risk'],
        keep={k:truth['keep'][k] for k in ('R0_train','R1_train','R1_matched')}))
    files['check04.json']=encode([i for i,r in enumerate(items) if r['sample_id'] in smoke])
    for module in FILES:
        key='scripts/extension/'+module+'.py'
        files[key]=source[key]
    for module in ('activations04','screen04_worker'):
        key='scripts/v38/'+module+'.py'
        files[key]=Path(key).read_bytes()
    for name,buf in files.items():
        if name.endswith('.py'):
            compile(buf,name,'exec')
        else:
            json.loads(buf)
    return files
