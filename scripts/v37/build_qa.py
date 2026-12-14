"""Package edge-case checks without mounts, network access or GPU."""
from .build_recovery import stats
from .build_val import R
from .package import pack
from scripts.extension.v5_c3_jobs import MODELS

def build():
    paths=[*MODELS,'scripts/v36/inference.py','scripts/v36/summarize_scores.py']
    paths+=['scripts/extension/'+k+'.py' for k in ('v5_c3_jobs','v5_c3_validation','v5_b6_jobs')]
    paths+=['scripts/v37/'+k+'.py' for k in ('worker','summary','export','paired','m3route','check_selection')]
    pack('sc203-v37-qa-selection-r1','scripts.v37.check_selection',paths,
        {**stats(),'A1.json':(R/'protocol_A1.json').read_bytes(),'env.json':(R/'protocol_envA0.json').read_bytes()})
if __name__=='__main__':build()
