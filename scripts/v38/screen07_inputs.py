"""Use only previously committed panel descriptions and metric code. No model outputs."""
from pathlib import Path

from scripts.v37.build_recovery import stats
from .control_roster import registry,plan_outputs
from .dispatch import encode
from .make_tables import SOURCES


def export_plans():
    out=[]
    for name in ('r17','r18','r20'):
        direct,routes,spec=registry(name)
        for candidate,record in plan_outputs(name).items():
            panel=spec['control_names']+[candidate]
            assert len(panel)==record['evaluated_policies']
            assert not record['intermediate_only']
            assert set(panel)&direct==set(record['direct_outputs'])
            assert set(panel)&set(spec['alternatives'])=={candidate}
            out.append(dict(run=name,protocol=SOURCES[name,'protocol'][2],candidate=candidate,
                arms=panel,direct=record['direct_outputs'],routes={k:routes[k][1] for k in panel if k in routes}))
    return out


def payload():
    files=stats()
    files['plans.json']=encode(export_plans())
    for name in ('scripts/v38/panel_join.py','scripts/v38/screen07_worker.py','scripts/v36/summarize_scores.py'):
        files[name]=Path(name).read_bytes()
        compile(files[name],name,'exec')
    return files
