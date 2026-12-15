"""Assemble only the three open development schemas and the existing statistics code."""
from pathlib import Path
from scripts.v37.build_recovery import stats
from .control_roster import registry
from .dispatch import encode
from .make_tables import SOURCES

CODE=('scripts/v38/panel_join.py','scripts/v38/attribute_panel.py','scripts/v38/screen09_worker.py',
      'scripts/v36/summarize_scores.py','scripts/v37/paired.py')


def plans():
    result=[]
    for run in ('r18','r20','r21'):
        direct,routes,spec=registry(run)
        key,=spec['alternatives']
        arms=spec['control_names']+[key]
        assert set(arms)==direct|set(routes) and len(routes)==139
        result.append(dict(run=run,protocol=SOURCES[run,'protocol'][2],candidate=key,
                           arms=arms,direct=sorted(direct),routes={k:routes[k][1] for k in arms if k in routes}))
    return result


def payload():
    files=stats()
    files['plans.json']=encode(plans())
    for name in CODE:
        files[name]=Path(name).read_bytes()
        compile(files[name],name,'exec')
    return files
