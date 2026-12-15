"""Package only the committed R21 topology and code for a constructed stress test."""
from pathlib import Path
from .control_roster import registry,plan_outputs
from .dispatch import encode
from .make_tables import SOURCES
from scripts.v37.build_recovery import stats

CODE=('scripts/v38/panel_join.py','scripts/v38/screen07_worker.py','scripts/v38/screen08_worker.py',
      'scripts/v36/summarize_scores.py','scripts/v38/matrix21.py')


def plan():
    direct,routes,spec=registry('r21')
    key,=spec['alternatives']
    record=plan_outputs('r21')[key]
    assert key=='balance21' and record['routed']==139 and record['comparators']==183
    assert len(direct)==45 and set(record['direct_outputs'])==direct and not record['intermediate_only']
    return dict(run='r21',protocol=SOURCES['r21','protocol'][2],candidate=key,
                arms=spec['control_names']+[key],direct=record['direct_outputs'],
                routes={k:routes[k][1] for k in spec['control_names'] if k in routes})


def payload():
    files=stats()
    files['plans.json']=encode([plan()])
    for name in CODE:
        files[name]=Path(name).read_bytes()
        compile(files[name],name,'exec')
    return files
