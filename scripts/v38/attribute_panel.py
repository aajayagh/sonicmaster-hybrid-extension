"""Attach sparse, scoring-only attribute errors after freezing decisions for the whole panel."""
from math import isfinite
from pathlib import Path
from types import MappingProxyType
from .panel_join import digest,require,roster_hash


def schema(keys,sources,labels,attributes,reverb,*,roster_sha):
    """Clip identities are explicit. A reverb-only clip has no attribute error."""
    require(roster_hash(keys,sources)==roster_sha,'attribute roster')
    universe=set(attributes)
    require(len(universe)==len(attributes)==15 and not universe.intersection(reverb),'attribute list')
    require(set(labels)==set(keys),'tag keys')
    expected={}
    for sid in keys:
        tags=labels[sid]
        require(isinstance(tags,(tuple,list)) and all(isinstance(t,str) for t in tags),'tag type')
        require(0<len(tags)==len(set(tags)) and set(tags)<=universe|set(reverb),'unknown or duplicate tag')
        expected[sid]=tuple(sorted(universe.intersection(tags)))
    signature=digest([roster_sha,list(attributes),sorted(reverb),[(k,sorted(labels[k])) for k in keys]])
    return expected,signature


def verify_rows(arm,rows,expected,*,schema_sha):
    """Return an immutable copy and digest. Invalid active errors cannot disappear from a mean."""
    require(isinstance(rows,dict) and set(rows)==set(expected),'attribute clip keys')
    checked=[]
    for sid,tags in expected.items():
        row=rows[sid]
        require(isinstance(row,dict) and set(row)==set(tags),'missing or unexpected error')
        require(all(type(v) in (int,float) and isfinite(v) and v>=0 for v in row.values()),'invalid error')
        checked.append({t:float(row[t]) for t in tags})
    marker=digest([schema_sha,arm,list(expected),checked])
    return tuple(MappingProxyType(v) for v in checked),marker


class AttributePanel:
    """Read labels only after the JoinedPanel has bound all masks and arm recipients."""
    def __init__(self,panel,sources,labels,columns,*,manifest,decision_sha,schema_sha):
        require(Path('/kaggle/working').is_dir(),'private runner only')
        from scripts.v36.summarize_scores import GUARDS, REVERB
        require(panel.decision_sha==decision_sha,'decision binding')
        expected,signature=schema(list(panel.keys),sources,labels,GUARDS,REVERB,roster_sha=panel.roster_sha)
        require(signature==schema_sha,'score labels')
        require('X' not in panel.arms and set(columns)==set(manifest)=={'X',*panel.direct},'attribute roster')
        blocks={}
        for arm,keyed in columns.items():
            packed,marker=verify_rows(arm,keyed,expected,schema_sha=signature)
            require(manifest[arm]==marker,'changed error payload')
            blocks[arm]=packed
        self.panel=panel
        self.sources=tuple(sources)
        self.blocks=MappingProxyType(blocks)
        self.support=MappingProxyType({tag:tuple(i for i,k in enumerate(panel.keys) if tag in expected[k])
                                       for tag in GUARDS})

    def values(self,arm,tag):
        require(arm in self.panel.arms or arm=='X','unknown arm')
        require(tag in self.support,'unknown attribute')
        indices=self.support[tag]
        if arm in self.blocks:
            return [self.blocks[arm][i][tag] for i in indices]
        mask,target=self.panel.routes[arm]
        return [self.blocks[target if mask[i] else 'A0'][i][tag] for i in indices]

    def measure(self,arm,tag):
        """Use the original recording bootstrap. Never change eligibility under omission."""
        from scripts.v37.paired import guard
        require(arm in self.panel.arms,'unregistered system')
        ex,es,ey=(self.values(k,tag) for k in ('X','A0',arm))
        ids=[self.sources[i] for i in self.support[tag]]
        if not ex:
            return dict(n=0,sources=0,eligible=False,guard=None,ci95=None,
                        violated=False,status='absent',leave_source_out={})
        require(any(v>0 for v in ex),'undefined input error')
        record=guard(ids,ex,es,ey)
        require(record['eligible']==(len(ex)>=10) and record['n']==len(ex),'attribute sample')
        record['status']='evaluated' if record['eligible'] else 'below_minimum'
        return record
