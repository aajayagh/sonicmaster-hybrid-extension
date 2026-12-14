"""Record a single research candidate. No official test lock is created here."""
from pathlib import Path
import json,hashlib,subprocess
from .remote import check
from .build_val import R
from scripts.extension.v5_c3_validation import CANDIDATES,OVERRIDE,LEARNED,FIXED,select_candidate

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def choose():
    check()
    a1=read(R/'c3b_A1_selection.json')
    env=read(R/'env_result.json')
    assert all(d['sources']==80 and d['clips']==560 and d['protocol']==sha(R/'protocol_A1.json') for d in (a1,env))
    summary=a1['groups']['all']['systems']
    arm,gates=select_candidate(summary,{k:v['violations'] for k,v in a1['guards'].items()})
    assert arm==a1['decision']['selected'] and gates==a1['decision']['gates']
    choice=env['decision']
    k=choice['kappa']
    assert k in [0,.5,1]
    # T2 choice has priority if it picked a different checkpoint. Preserve a null result explicitly.
    selected=arm or OVERRIDE
    if selected!=OVERRIDE:k=0.
    key={0:OVERRIDE,.5:'k05',1:'k1'}[k] if selected==OVERRIDE else selected
    data=env if k>0 else a1
    scores=data['groups']['all']['systems']
    delta=scores[key]['pq']-scores['A0']['pq']
    hard=(not data['guards'][key]['violations'] and scores[key]['kl1000']<=scores['A0']['kl1000']*1.05 and
          scores[key]['ssim']>=scores['A0']['ssim']+.12)
    c3=read(R/'c3b/summary.json')['checkpoints'][selected]
    record=dict(scope='research candidate for independent validation only',arm=selected,seed=20261201,
          checkpoint_sha256=c3['checkpoint_sha256'],epoch=c3['epoch'],inference_config=c3['inference_config'],
          gamma_override=1. if selected==OVERRIDE else None,kappa=k,F='111',export='PCM_24',gate=hard,
          delta_pq=delta,pq_ok=delta>=-.05,violations=data['guards'][key]['violations'],arm_score=scores[key],
          A1_selection=arm,env_result=choice,claim_better=bool(k and choice['matched_better']),
          C4_authorized=False,selection_code_base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
          inputs={name:sha(R/name) for name in ('c3b_A1_selection.json','env_result.json','protocol_A1.json','protocol_envA0.json','confirm_protocol.json')})
    with (R/'candidate.json').open('x') as file:json.dump(record,file,indent=2)
    return record
if __name__=='__main__':print(choose())
