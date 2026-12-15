"""Blind routing for new observations from frozen utility and two frozen C3e risks."""
import hashlib
import json
from pathlib import Path
import numpy as np

OUTPUT=Path('/kaggle/working')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_bytes())


def save(name,obj):
    with (OUTPUT/name).open('x') as stream:
        json.dump(obj,stream,indent=2,allow_nan=False)


def predict_serialized(model,x):
    x=np.asarray(x,dtype=np.float32)
    assert x.ndim==2 and x.shape[1]==3 and np.isfinite(x).all()
    out=np.full(len(x),model['init'],dtype=np.float64)
    for tree in model['trees']:
        for i,row in enumerate(x):
            j=0
            while tree['left'][j]!=-1:
                cmp=float(row[tree['feature'][j]])<=tree['threshold'][j]
                j=(tree['left'] if cmp else tree['right'])[j]
            out[i]+=model['rate']*tree['value'][j]
    return out


def predict(x,trained,spec):
    x=np.asarray(x,float)
    assert (x>=0).all() and (x<=1).all()
    scores={k:predict_serialized(m,x) for k,m in trained['models'].items()}
    scores['l']=x[:,2]
    veto=x[:,0]<spec['utility_cap']
    routes={}
    for j,level in enumerate(spec['coverages']):
        for label,model,k in [('q','q',5),('q','q',0),('f','q',5),('a','a',5),('l','l',5)]:
            mask=scores[model]<=trained['thresholds'][model][j]
            if label!='f':
                mask &= veto
            routes[f'{label}{level}k{k}']=[mask.tolist(),'M0' if k==0 else 'k05']
    return routes
