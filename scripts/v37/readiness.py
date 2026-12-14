"""Read-only C4 gate audit. Never touches either protected dataset or creates a selection lock."""
from pathlib import Path
import math,json,hashlib
from .remote import check
from .confirm_contract import validate_lock, validate_result
from .build_val import R
from .roster import require, fingerprint, registered

def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def required(panel,a):
    systems=panel['groups']['all']['systems']
    b,y=systems['A0'],systems[a]
    if not all(math.isfinite(s[k]) for k in ['pq','kl1000','ssim','fad_clap'] for s in (b,y)):raise ValueError('invalid scores')
    table=panel['guards'][a]['attributes']
    assert len(table)==15
    violations={}
    for tag,entry in table.items():
        if entry['n']>=10:
            assert entry['eligible'] and math.isfinite(entry['guard'])
            if entry['guard']>.05:violations[tag]=entry['guard']
    return dict(guards=not violations,failed=violations,pq=y['pq']-b['pq']>=-.05,
           kl=y['kl1000']<=1.05*b['kl1000'],ssim=y['ssim']>=b['ssim']+.12)

def ready():
    check()
    lock=validate_lock(R)
    assert lock['seed']==20261201
    for f,sha in lock['inputs'].items():assert digest(R/f)==sha
    method=lock['arm']
    arm={0:method,.5:'k05',1:'k1'}[lock['kappa']]
    src='env_result.json' if lock['kappa'] else 'c3b_A1_selection.json'
    val=read(R/src)
    assert val['groups']['all']['sources']==80 and val['groups']['all']['clips']==560
    dev=required(val,arm)
    g1=all(dev[k] for k in ('guards','pq','kl','ssim'))
    g2=None
    independent=None
    confirmation=R/'independent/result.json'
    if confirmation.is_file():
        data=read(confirmation)
        validate_result(R,'reduce',data)
        assert data['cohort']=='independent' and data['candidate']==lock
        assert data['sources']>=60 and data['clips']==7*data['sources']
        assert data['build']['candidate']==digest(R/'candidate.json')
        assert data['build']['protocol']==digest(R/'confirm_protocol.json')
        approved=registered('independent',R/'external',None)
        require(data['ordered_ids']==fingerprint(approved),'Confirmation roster changed')
        require([r['id'] for r in data['diagnostics']]==[r['sample_id'] for r in approved], 'Confirmation IDs incomplete')
        require(data['build']['pinned_inputs']['teacher']==digest(R/'teacher/receipt.json'), 'A0 receipt mismatch')
        independent=required(data,'candidate')
        independent['ssim_ci_positive']=data['groups']['all']['paired_contrasts']['candidate_minus_A0']['ssim']['ci95'][0]>0
        g2=all(independent[k] for k in ('guards','pq','kl','ssim','ssim_ci_positive'))
        assert data['passed']==g2
    evidence={}
    notebook_hashes=set()
    for name in ('notebook_independent_parity','zero_clip_dry_run'):
        file=R/(name+'.json')
        if not file.exists():evidence[name]=None;continue
        rec=read(file)
        assert rec['candidate_sha256']==digest(R/'candidate.json')
        assert rec['official_clips']==0
        assert rec['code_sha256'] and rec['checkpoint_sha256']==lock['checkpoint_sha256']
        require(len(rec['code_sha256'])==64 and all(c in '0123456789abcdef' for c in rec['code_sha256']), 'Invalid notebook hash')
        notebook_hashes.add(rec['code_sha256'])
        if name=='notebook_independent_parity':
            assert confirmation.is_file() and rec['confirmation_sha256']==digest(confirmation)
        evidence[name]=rec['passed'] is True
    require(len(notebook_hashes)<=1,'Parity and dry run used different notebook revisions')
    return {'val':dev,'independent':independent,'gates':[g1,g2,*evidence.values()],
        'eligible_to_prepare_lock':all(v is True for v in [g1,g2,*evidence.values()])}
if __name__=='__main__':print(json.dumps(ready(),indent=2))
