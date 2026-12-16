"""Package metadata and arithmetic code only. No training or evaluation arrays."""
from pathlib import Path
from scripts.v37.build_recovery import stats
from .control_roster import registry
from .dispatch import encode,sha
from .make_tables import SOURCES
from .input_attribute_panel import verify_input_role

CODE=('scripts/v38/panel_join.py','scripts/v38/attribute_panel.py','scripts/v38/input_attribute_panel.py',
      'scripts/v38/screen13_worker.py','scripts/v36/summarize_scores.py','scripts/v37/paired.py')


def plan():
    direct,routes,spec=registry('r26')
    candidate,=spec['alternatives']
    arms=spec['control_names']+[candidate]
    recipients={k:routes[k][1] for k in arms if k in routes}
    assert candidate=='blend26' and len(direct)==44 and len(arms)==183 and len(routes)==139
    verify_input_role(arms,sorted(direct),recipients,direct,direct)
    return dict(run='r26',protocol=SOURCES['r26','protocol'][2],candidate=candidate,
                arms=arms,direct=sorted(direct),routes=recipients)


def payload():
    files=stats()
    files['plans.json']=encode([plan()])
    for k in CODE:
        files[k]=Path(k).read_bytes()
        compile(files[k],k,'exec')
    return files
