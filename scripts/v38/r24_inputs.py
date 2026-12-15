"""The R22 table restricted to the predeclared contrast. No calculations on the host."""
import json
from scripts.v37.build_recovery import stats
from .common import ROOT
from .dispatch import encode, sha
from .make_tables import committed, SOURCES
from .r22_inputs import table
from .audit22 import verify_result

CODE = ('scripts/v38/r24_worker.py','scripts/v36/summarize_scores.py')
PAIR = ['e100k5','power17']


def inputs():
    cfg,out,receipt = [committed('r22',k) for k in ('protocol','result','receipt')]
    assert verify_result(out,cfg)
    parent = {k:SOURCES['r22',k][2] for k in ('protocol','result','receipt')}
    assert receipt['proof']['protocol'] == parent['protocol'] and receipt['proof']['payload'] == parent['result']
    assert parent['result']=='a5aa095cedad42ae9a5cc603b6b97ea8136c7683a4033e10624e9c302ceef898'
    assert out['weights']['stereo'] == receipt['proof']['weights']
    assert cfg['pairs'][0]==PAIR and cfg['sensitivity_margin']==1e-5
    tagged,strict,all_clips = [out['cases'][i] for i in (0,1,5)]
    assert all(v['arms']==PAIR and v['definition']=='absolute' for v in (tagged,strict,all_clips))
    assert [v['scope'] for v in (tagged,strict,all_clips)]==['stereo','stereo','all']
    checks = [dict(tagged=tagged['counts'][0][2],total=all_clips['counts'][0][2]),
              dict(tagged=strict['counts'][0][2],total=None)]
    return cfg,parent,checks,out['weights']['all']


def payload():
    cfg,_,_,_ = inputs()
    raw = table()
    assert sha(raw)==cfg['clean_manifest']
    plan = json.loads(raw)
    plan['columns'] = {k:{field:plan['columns'][k][field] for field in ('absolute','covariance')}
                       for k in PAIR}
    files = stats()
    files['plans.json'] = encode(plan)
    for name in CODE:
        files[name] = (ROOT/name).read_bytes()
        compile(files[name],name,'exec')
    return files
