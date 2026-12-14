from pathlib import Path
import sys,hashlib,json
from .remote import CACHE
from .package import pack

def stats():
    src=Path('scripts/extension/v5_plan_dev_stats.py').read_text()
    code='import numpy as np\nfrom scipy import stats\nfrom scripts.v36.summarize_scores import bca\nSEED=42\nB=10000\n'
    return {'scripts/v37/frozen_stats.py':(code+src[src.index('class PooledFAD'):src.index('def selected(')]).encode()}

def build(kind,version=1):
    inputs={'controls':['sc203-v5-c3d-r04-controls-1-v2','sc203-v5-c3d-r04-controls-2-v2'],
        'baseline':['sc203-v5-c3-score-r1'],'b6':['sc203-v5-b6-score-r2']}
    ext='scripts/extension/'
    base=Path('artifacts/10_extension/v5/clean_retrain')
    files=['scripts/v37/recover.py','scripts/v37/paired.py','scripts/v36/summarize_scores.py',
        *[ext+'v5_'+n+'.py' for n in ('c3c_harm','c3d_controls_kaggle','c3d_controls_run','c3d_collect_kaggle')]]
    extra=stats()
    if kind=='b6':extra['dev.json']=Path('artifacts/10_extension/v4/matched_dev_recheck/manifest.json').read_bytes()
    else:
        extra.update({'registry.json':(CACHE/'registry.json').read_bytes(),'split.json':(base/'clean_splits.json').read_bytes(),
                      'release.json':(base/'public_release.json').read_bytes(),'assets.json':Path('artifacts/v36/blind_prompt/scorer_assets.json').read_bytes()})
        assert hashlib.sha256(extra['registry.json']).hexdigest()=='eed108c2dd036cae5cb4c97b304a60a9b2543d9b89b86a7453ee85001c25424c'
        c3=CACHE/'pull/sc203-v5-c3-score-r1/c3b'
        extra['pinned.json']=json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in c3.iterdir() if p.suffix in ('.npz','.json')}).encode()
    pack(f'sc203-v37-{kind}-r{version}','scripts.v37.recover',files,extra,kernels=inputs[kind],args=[kind])
if __name__=='__main__':build(sys.argv[1],int(sys.argv[2]))
