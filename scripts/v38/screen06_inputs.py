"""Assemble the verified decision-only replay, excluding source audio and score archives."""
from pathlib import Path
import json

from . import round07,round08,screen03_inputs
from .common import R,read,digest
from .dispatch import encode,sha


def payload():
    s7=read(round07.RUN/'protocol.json')
    s8=read(round08.RUN/'protocol.json')
    assert digest(round07.RUN/'protocol.json')==round07.PROOF
    assert digest(round08.RUN/'protocol.json')==round08.PROOF
    assert s7['inputs']['val560']==s8['inputs']['val560']
    all_inputs=screen03_inputs.dependency_files()
    assert {k:sha(v) for k,v in all_inputs.items()}==read(R.parent/'screen03/repair.json')['payload']
    files={k:all_inputs[k] for k in ('scripts/v38/method07.py','scripts/v38/method10.py',
        'scripts/v38/frozen_routes.py','models.json','settings.json')}
    cues=json.loads(all_inputs['cues.json'])
    files['conditioning.json']=encode({k:cues[k] for k in ('u','p0','p1')})
    rows={}
    reference={}
    for i in range(4):
        key='capture'+str(i)
        data,env=round07.paths_for(key,s7)
        round07.check_capture(key)
        round08.check_capture(key)
        for name in ('scripts/v38/capture07.py','scripts/v38/mel_frozen.py'):
            assert files.setdefault(name,data[name])==data[name]
        assert files.setdefault('runtime.json',encode(env))==encode(env)
        a,b=[read(mod.collected(key)/'features.json') for mod in (round07,round08)]
        for row,j,k in zip(json.loads(data['records.json']),a,b,strict=True):
            sid=row['id']
            assert sid==j[0]==k[0] and sid not in rows
            assert set(row)=={'id','x','s','x_sha','s_sha','m0_sha'}
            rows[sid]=row
            reference[sid]=j[1:]+k[1:]
    ids=sorted(rows)
    assert len(ids)==560 and ids==read(R/'c3b/pq.json')['ids']
    expected=[reference[k] for k in ids]
    assert all(len(v)==6 for v in expected)
    assert [v[2] for v in expected]==cues['d'] and [v[5] for v in expected]==cues['change']
    files['roster06.json']=encode([rows[k] for k in ids])
    files['archived06.json']=encode(expected)
    for stem in ('observed06','screen06_worker'):
        filename='scripts/v38/'+stem+'.py'
        files[filename]=Path(filename).read_bytes()
    for name,data in files.items():
        if name.endswith('.py'):
            compile(data,name,'exec')
        else:
            json.loads(data)
    return files
