"""Bind frozen decisions to clip-keyed values and embeddings for a single candidate panel."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from types import MappingProxyType



def require(ok,why):
    if not ok:
        raise ValueError(why)


def digest(record):
    return hashlib.sha256(json.dumps(record,sort_keys=True,ensure_ascii=True,
        separators=(',',':'),allow_nan=False).encode()).hexdigest()


def roster_hash(keys,sources):
    require(isinstance(keys,list) and isinstance(sources,list) and len(keys)==len(sources)>0,'roster size')
    require(all(isinstance(x,str) and x for x in keys+sources),'opaque IDs')
    require(len(set(keys))==len(keys) and len(set(sources))>=2,'clip identity')
    require(set(Counter(sources).values())=={7},'source cluster')
    return digest(list(zip(keys,sources,strict=True)))


def plan_check(plan,expected):
    require(digest(plan)==expected,'changed plan')
    arms=plan['arms']
    direct=plan['direct']
    routes=plan['routes']
    require(len(set(arms))==len(arms) and len(set(direct))==len(direct),'duplicate system')
    require(set(direct).isdisjoint(routes) and set(direct)|set(routes)==set(arms),'panel coverage')
    require({'A0','M0',plan['candidate']}<=set(direct) and arms[-1]==plan['candidate'],'anchors')
    require(len(routes)==139 and all(k!='A0' and k in direct for k in routes.values()),'recipient')


def payload_hash(arm,keys,array,roster,plan):
    """Call at export, then retain the expected digest independently of file transport."""
    require(Path('/kaggle/working').is_dir(),'private runner only')
    import numpy as np
    require(isinstance(array,np.ndarray) and array.ndim==2 and array.shape[0]==len(keys),'row count')
    require(array.dtype.kind=='f' and np.isfinite(array).all(),'finite floating columns')
    body=hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()
    return digest([plan,roster,arm,keys,array.dtype.str,array.shape,body])


class JoinedPanel:
    """This class never infers routes from scores or other outcome columns."""
    def __init__(self,plan,keys,sources,decisions,*,plan_sha,roster_sha):
        require(Path('/kaggle/working').is_dir(),'private runner only')
        import numpy as np
        plan_check(plan,plan_sha)
        require(roster_hash(keys,sources)==roster_sha,'order or membership changed')
        require(set(decisions)==set(plan['routes']),'incomplete route roster')
        self._token=object()
        self.keys=tuple(keys)
        self.arms=tuple(plan['arms'])
        self.direct=tuple(plan['direct'])
        self.plan_sha=plan_sha
        self.roster_sha=roster_sha
        self.routes={}
        for name,(mask,target) in decisions.items():
            require(target==plan['routes'][name],'wrong recipient')
            require(isinstance(mask,np.ndarray) and mask.dtype==np.bool_ and mask.shape==(len(keys),),
                    'one Boolean decision per clip')
            keep=mask.copy()
            keep.flags.writeable=False
            self.routes[name]=(keep,target)
        self.routes=MappingProxyType(self.routes)
        self.decision_sha=digest([plan_sha,roster_sha,{name:[target,mask.tolist()]
                for name,(mask,target) in self.routes.items()}])

    def align(self,columns,width,expected,decision_sha):
        """Reorder each direct matrix by clip key and verify bindings before mixing."""
        require(decision_sha==self.decision_sha,'frozen decisions changed')
        require(set(columns)==set(expected)==set(self.direct),'wrong direct outputs')
        require(isinstance(width,int) and width>0,'invalid column schema')
        aligned={}
        for arm in self.direct:
            keys,block=columns[arm]
            require(isinstance(keys,list) and len(keys)==len(self.keys) and set(keys)==set(self.keys),
                    'missing, changed or duplicate clip')
            require(payload_hash(arm,keys,block,self.roster_sha,self.plan_sha)==expected[arm],'changed payload')
            require(block.shape[1]==width,'feature width')
            position={k:i for i,k in enumerate(keys)}
            aligned[arm]=block[[position[k] for k in self.keys]]
            aligned[arm].flags.writeable=False
        return self._token,MappingProxyType(aligned)

    def resolve(self,block,arm):
        """One system at a time, so a full bank of routed embeddings never has to be retained."""
        import numpy as np
        token,aligned=block
        require(token is self._token,'foreign assembly')
        require(arm in self.arms and set(aligned)==set(self.direct),'unregistered output')
        if arm in self.routes:
            keep,target=self.routes[arm]
            return np.where(keep[:,None],aligned[target],aligned['A0'])
        return self._token,MappingProxyType(aligned)[arm]
