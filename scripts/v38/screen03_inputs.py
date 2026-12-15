"""Build the development-only decision test. No recordings, clean labels or performance scores."""
import ast
import json
import subprocess
from pathlib import Path

from . import round10, round13
from .common import R, ROOT, digest, read
from .control_roster import bindings, registry
from .dispatch import encode, sha
from .round09 import unpack


def tracked(name):
    buf=(ROOT/name).read_bytes()
    assert subprocess.check_output(['git','show','HEAD:'+name])==buf
    return buf


def dependency_files():
    # Use the same serialized features and rules that produced the historical records.
    r13=round13.audit('summary')
    old=unpack((round13.LOCAL/'packages'/round13.job('summary')['slug']/'kernel.py').read_bytes())
    assert sha(old['lock13.json'])==r13['build']
    sids,u,d=json.loads(old['historical_routing.json'])
    ids,other,change=json.loads(old['routing.json'])
    assert sids==ids==sorted(set(ids)) and len(ids)==560 and other==u
    assert all(json.loads(old['utility'+tag+'.json'])==[ids,u] for tag in ('11','13'))
    fits=read(round10.RUN/'protocol.json')
    m=R/'m3route0/policy.json'
    assert digest(m)==fits['inputs']['m3']['m3route0/policy.json']
    record=read(m)
    prior=json.loads(old['routes.json'])
    assert record['ids']==prior['ids']==ids
    assert sha(old['routes.json'])==digest(round10.collected('fit')/'routes.json')
    original=tracked('scripts/v37/m3route.py')
    node,=[n for n in ast.parse(original).body if isinstance(n,ast.FunctionDef) and n.name=='decisions']
    ref='import numpy as np\nfrom scipy.special import expit\n\n'+ast.get_source_segment(original.decode(),node)+'\n'
    f={'scripts/v38/original_rank.py':ref.encode(),
       'cues.json':encode(dict(u=u,d=d,change=change,p0=record['risk']['R0'],p1=record['risk']['R1'])),
       'archives.json':encode({k:v for k,v in prior['routes'].items() if not k.startswith('R')}),
       'models.json':(round10.collected('fit')/'models.json').read_bytes(),
       'linear.json':(R/'m3fit/linear.json').read_bytes()}
    assert sha(f['models.json'])==bindings()['q'] and sha(f['linear.json'])==bindings()['m3']
    inputs={}
    for run,fields in [('r07',['new_utility_threshold_percent','cutoffs_milli']),('r08',['risk_cutoffs_percent']),
                       ('r10',['utility_cap','coverages']),('r11',['modes','cutoffs']),
                       ('r13',['modes','cutoffs']),('r15',['modes','cutoffs'])]:
        source=read(R.parent/run/'protocol.json')
        inputs[run]={k:source[k] for k in fields}
    f['settings.json']=encode(inputs)
    for name in ('method07','method08','method10'):
        k='scripts/v38/'+name+'.py'
        f[k]=tracked(k)
    assert all(f[k]==old[k] for k in f if k in old)
    for name in ('frozen_routes','screen03_worker'):
        k='scripts/v38/'+name+'.py'
        f[k]=Path(k).read_bytes()
    for name,buf in f.items():
        if name.endswith('.py'):
            compile(buf,name,'exec')
        elif name.endswith('.json'):
            assert not set(ids).intersection(json.loads(buf))
            assert all(json.dumps(sid).encode() not in buf for sid in ids)
    assert set(f)=={'cues.json','archives.json','models.json','linear.json','settings.json'}|{
        'scripts/v38/'+n+'.py' for n in ('original_rank','method07','method08','method10',
                                         'frozen_routes','screen03_worker')}
    return f


def rules():
    _,routes,_=registry('r16')
    assert len(routes)==139
    threshold={}
    for run in ('r11','r13','r15'):
        spec=read(R.parent/run/'protocol.json')
        for key,system in spec['modes'].items():
            for cut in spec['cutoffs']:
                name=f'{key}{cut}k5'
                assert routes[name]==('utility',system)
                threshold[name]=system
    assert len(threshold)==48
    return sorted(routes),threshold
