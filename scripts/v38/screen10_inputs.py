"""Use only anonymous, already reported aggregates at a committed paper revision."""
import hashlib
import json
import re
from pathlib import Path
from .make_tables import git

REV='3d841ad22ef6efaad9f4a2832eeff7ec1e0c9a0f'
ROUNDS={'U':'r06','D':'r07','M':'r08','Q':'r10','W':'r11','Y':'r13','V':'r15','L':'r16','C':'r17'}
CODE=('scripts/v38/replay_points.py','scripts/v38/screen10_worker.py')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reported(rev,rounds):
    if not re.fullmatch('[0-9a-f]{40}',rev):
        raise ValueError('Require a full revision')
    def load(run,part):
        return json.loads(git('show',rev+':artifacts/10_extension/v5/post_c3b/'+run+'/'+part+'.json'))
    studies={}
    tables={}
    for alias,run in rounds.items():
        spec,result,rec=(load(run,part) for part in ('protocol','result','receipts'))
        assert spec['run_id']==run==result['version'] and result['protocol']==rec['protocol']
        assert result['technical']['passed'] and result['decision']['status']=='review_required'
        assert result['draws']==spec['stats']['draws']==10000 and result['seed']==spec['stats']['seed']==42
        assert '9500' in spec['matched']['support']
        data=git('show',rev+':docs/v38/paper/generated/'+alias+'_policies.csv')
        assert not re.search(rb'https?://|@|/Users/|[0-9a-f]{40}',data)
        tables[alias]=data.decode('utf-8')
        arms=spec['control_names']+spec['alternatives']
        assert set(arms)==set(result['guards'])==set(result['systems'])
        tags=sorted(result['guards']['A0'])
        counts=[result['guards']['A0'][tag]['n'] for tag in tags]
        assert all(sorted(result['guards'][a])==tags and
                   [result['guards'][a][t]['n'] for t in tags]==counts for a in arms)
        rules=spec['metrics']['absolute_gate']
        studies[alias]=dict(roles={a:'candidate' if a in spec['alternatives'] else 'control' for a in arms},
            tags=tags,counts=counts,draws=result['draws'],min_draws=9500,csv_sha256=sha(data),
            absolute_gate={k:str(rules[k]) if k!='guard_n_min' else rules[k]
                           for k in ['pq_delta_min','ssim_delta_min','kl1000_ratio_max','guard_ratio_max','guard_n_min']},
            ratios={a:[str(result['guards'][a][k]['guard']) for k in tags] for a in arms})
    return dict(meta=dict(studies=studies,tolerance='1e-10'),tables=tables)


def payload():
    files={p:Path(p).read_bytes() for p in CODE}
    for name,data in files.items():compile(data,name,'exec')
    files['plans.json']=json.dumps(reported(REV,ROUNDS),sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return files
