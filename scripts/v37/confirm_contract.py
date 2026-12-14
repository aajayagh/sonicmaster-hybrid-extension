"""The independent study admits exactly one candidate and one packet per scoring column."""
from hashlib import sha256
import json
from math import isfinite
import re

from .roster import require, fingerprint, registered

PHASES=['render','column0','column1','column2','column3','reduce']
ARM_NAMES=['input','A0','base_ctf','candidate']
RESULTS=['independent_manifest.json',*[f'ind_column_{i}/receipt.json' for i in range(4)],'independent/result.json']


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run_name(phase):
    require(phase in PHASES,'Unexpected independent stage')
    return 'sc203-v37-independent-'+phase+'-r1'


def validate_lock(root):
    candidate=read(root/'candidate.json')
    required={'c3b_A1_selection.json','env_result.json','protocol_A1.json','protocol_envA0.json','confirm_protocol.json'}
    require(set(candidate['inputs'])==required,'Incomplete selection evidence')
    require(all(digest(root/k)==v for k,v in candidate['inputs'].items()),'Selection evidence changed')
    require(candidate['C4_authorized'] is False and candidate['seed']==20261201,'Invalid independent scope')
    require(candidate['F']=='111' and candidate['export']=='PCM_24','Invalid export or arm')
    evidence=read(root/'c3b/summary.json')['checkpoints']
    arm=candidate['arm']
    override='c4_v3_learned_gamma1'
    chosen=read(root/'c3b_A1_selection.json')['decision']['selected'] or override
    require(arm==chosen and arm in {override,'c4_gamma1_fixed','c4_v3_learned'},'A1 selection changed')
    require(candidate['gamma_override']==(1. if arm==override else None),'Override changed')
    for key in ('checkpoint_sha256','epoch','inference_config'):
        require(candidate[key]==evidence[arm][key],'Checkpoint mismatch')
    k=read(root/'env_result.json')['decision']['kappa'] if arm==override else 0
    require(k==candidate['kappa'] and k in [0,.5,1],'Kappa changed')
    return candidate


def check_stage(root,cache,phase,slug):
    require(slug==run_name(phase),'Unregistered independent job')
    validate_lock(root)
    used={p.name for p in (cache/'receipts').glob('sc203-v37-independent-*')}
    allowed={run_name('render')}|{run_name(p) for p in PHASES[1:5]}
    require(not used-allowed and slug not in used,'Cannot repeat an independent pass')
    folder=root/'independent'
    require(not (folder/'result.json').exists(),'Independent outcome already recorded')
    if phase=='render':
        require(not used and not (folder/RESULTS[0]).exists(),'Candidate already rendered or attempted')
    else:
        require(run_name('render') in used and (folder/RESULTS[0]).is_file(),'Missing render receipt')
    if phase=='reduce':
        require(used==allowed and all((folder/k).is_file() for k in RESULTS[1:5]),'Missing independent scores')


def validate_result(root,phase,d):
    candidate=validate_lock(root)
    rows=registered('independent',root/'external',None)
    ids=[r['sample_id'] for r in rows]
    build=d['build']
    require(build['phase']==phase and build['stage']=='independent','Unexpected receipt phase')
    require(build['protocol']==digest(root/'confirm_protocol.json'),'Confirmation protocol changed')
    require(build['candidate']==digest(root/'candidate.json'),'Candidate digest changed')
    pins=build['pinned_inputs']
    require(pins['teacher']==digest(root/'teacher/receipt.json') and pins['ordered_ids']==fingerprint(rows),'Input drift')
    require(d['cohort']=='independent' and (d['sources'],d['clips'])==(60,420),'Unexpected cohort')
    folder=root/'independent'
    if phase!='render':
        original=folder/RESULTS[0]
        require(d['render']==pins['render']==digest(original),'Different candidate render')
        require(build['files']==read(original)['build']['files'],'Code differs between stages')
        require(d['versions']==read(root/'export0/receipt.json')['versions'],'Inconsistent CPU versions')
    if phase.startswith('column'):
        require(d['arms']==[ARM_NAMES[int(phase[-1])]],'Arm mismatch')
        require(set(d['scores'])=={'pq.json','spectral.json','embeddings.npz'},'Incomplete scoring output')
        require(all(re.fullmatch('[0-9a-f]{64}',h) for h in d['scores'].values()),'Invalid score hash')
        return
    require(d['candidate']==candidate and d['ordered_ids']==fingerprint(rows),'Independent candidate mismatch')
    require([r['id'] for r in d['diagnostics']]==ids,'Diagnostics changed')
    if phase=='render':
        require(d['ids']==ids and d['arms']==ARM_NAMES[2:],'Bad render roster')
        require(d['protocol']==digest(root/'protocol_envA0.json') and d['a1']==digest(root/'protocol_A1.json'),'Export changed')
        require(set(d['files'])==set(ARM_NAMES[2:]),'Unexpected candidate arm')
        for files in d['files'].values():
            require(sorted(files)==ids and all(re.fullmatch('[0-9a-f]{64}',h) for h in files.values()),'Bad audio manifest')
        for row in d['diagnostics']:
            require(d['files']['candidate'][row['id']]==row['sha256'] and 0<=row['u_eff_mean']<=1,'Invalid diagnostics')
    else:
        require(phase=='reduce' and pins['scores']==[digest(folder/k) for k in RESULTS[1:5]],'Missing score digest')
        group=d['groups']['all']
        require(set(group['systems'])==set(ARM_NAMES),'Missing independent system')
        require((group['sources'],group['clips'],group['draws'],group['seed'])==(60,420,10000,42),'Invalid paired groups')
        require(all(isfinite(v) for row in group['systems'].values() for v in row.values()),'Nonfinite aggregate')
