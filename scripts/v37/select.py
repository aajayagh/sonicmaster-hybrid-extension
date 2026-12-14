"""Record a single research candidate. No official test lock is created here."""
from pathlib import Path
import json,hashlib,subprocess,math
from .remote import check
from .build_val import R
from scripts.extension.v5_c3_validation import CANDIDATES,OVERRIDE,select_candidate
from .roster import require

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked_failures(report, arm, expected_tags):
    row=report['guards'][arm]
    table=row['attributes']
    require(set(table)==expected_tags and len(table)==15, 'Incomplete guard table: '+arm)
    failures=[]
    for tag,m in table.items():
        eligible=m['n']>=10
        require(eligible==m['eligible'], 'Inconsistent guard eligibility')
        if eligible:
            require(math.isfinite(m['guard']), 'Non-finite guard')
            if m['guard']>.05:failures.append(tag)
    require(sorted(failures)==sorted(row['violations']), 'Inconsistent guard verdict: '+arm)
    return failures


def verify_decisions(a1,env):
    expected_tags=set(read(R/'c3b/summary.json')['guards'][OVERRIDE]['attributes'])
    require(env['env_protocol']==sha(R/'protocol_envA0.json'), 'Different EnvA0 protocol')
    require(env['mix_manifest']==sha(R/'mix0/m1_manifest.json'), 'Different M1 render')
    require(env['mix_receipts']==[sha(R/f'arm-score{i}/receipt.json') for i in range(4)], 'Different M1 scores')
    for report in (a1,env):
        group=report['groups']['all']
        require((group['sources'],group['clips'],group['draws'],group['seed'])==(80,560,10000,42), 'Invalid paired roster')
        for scores in group['systems'].values():
            require(all(math.isfinite(scores[m]) for m in ('ssim','pq','kl1000','fad_clap')), 'Non-finite score')
    scores=a1['groups']['all']['systems']
    failures={a:checked_failures(a1,a,expected_tags) for a in CANDIDATES}
    arm,gates=select_candidate(scores,failures)
    require(arm==a1['decision']['selected'] and gates==a1['decision']['gates'], 'A1 decision mismatch')
    panel=env['groups']['all']['systems']
    for name in ('A0',OVERRIDE):
        for metric in ('pq','ssim','kl1000','fad_clap'):
            require(math.isclose(scores[name][metric],panel[name][metric],rel_tol=0,abs_tol=1e-6), 'Reference mismatch')
    passes=[]
    for k,name in ((0,OVERRIDE),(.5,'k05'),(1,'k1')):
        g=checked_failures(env,name,expected_tags)
        v=panel[name]
        if (not g and v['kl1000']<=1.05*panel['A0']['kl1000']
                and v['ssim']>=panel['A0']['ssim']+.12 and v['pq']>=panel[OVERRIDE]['pq']-.01):
            passes.append((k,name))
    choice=env['decision']
    expected=passes[0] if passes else (0,OVERRIDE)
    require((choice['kappa'],choice['arm'])==expected and choice['passes']==bool(passes), 'EnvA0 decision mismatch')
    match=env['matched'][choice['arm']]
    improved=bool(match['delta_ssim'] is not None and match['valid']>=9500 and match['ci95'][0]>0)
    require(match['valid']+match['undefined']==10000 and choice['matched_better']==improved,'Matched-PQ verdict mismatch')
    return arm


def choose():
    check()
    a1=read(R/'c3b_A1_selection.json')
    env=read(R/'env_result.json')
    assert all(d['sources']==80 and d['clips']==560 and d['protocol']==sha(R/'protocol_A1.json') for d in (a1,env))
    arm=verify_decisions(a1,env)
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
