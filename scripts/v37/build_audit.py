from .build_recovery import stats
from .inputs import registered,receipt
from .package import pack
from scripts.extension.v5_c3_jobs import VAL
if __name__=='__main__':
    pack('sc203-v37-sourcecheck-r1','scripts.v37.source_audit',['scripts/v37/source_audit.py','scripts/v37/paired.py',
         'scripts/v36/summarize_scores.py','scripts/extension/v5_c3c_harm.py'],{**stats(),'refs.json':receipt(),
         'val.json':registered()[VAL+'/c3b_registered.json']},kernels=['sc203-v37-ref-r1','sc203-v37-degrade-r2','sc203-v37-maestro-r1'])
