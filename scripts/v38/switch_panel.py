"""Bind two non-teacher choices alongside the original teacher-deferral policies.

This does not change the code or accept the historical masks of any earlier study.
"""
from pathlib import Path
from types import MappingProxyType
from .panel_join import JoinedPanel,digest,require,roster_hash
from .attribute_panel import AttributePanel,schema,verify_rows


def scope(plan,expected):
    require(digest(plan)==expected and plan['run']=='r28','plan identity')
    arms,direct,old=plan['arms'],plan['direct'],plan['routes']
    require(arms[-1]==plan['candidate']=='rise28','ineligible selection')
    require(len(set(arms))==len(arms)==182 and len(set(direct))==len(direct)==41,'direct roster')
    require({'A0','M0','X','n100k5','h100k5'}<=set(direct),'incomplete anchors')
    require(len(old)==139 and set(old.values())<=set(direct)-{'A0','X'},'legacy recipients')
    require(plan['switches']==['rise28','reverse28'] and plan['endpoints']==['n100k5','h100k5'],'endpoint order')
    require(set(arms)==set(direct)|set(old)|set(plan['switches']),'panel coverage')


def cue_digest(keys,cues,roster):
    from math import isfinite
    require(set(keys)==set(cues) and len(keys)==len(cues),'cue membership')
    require(all(type(q) in (int,float) and isfinite(q) for q in cues.values()),'finite modulation')
    return digest([roster,[(k,cues[k]) for k in keys]])


class SwitchPanel:
    def __init__(self,plan,keys,sources,decisions,cues,*,plan_sha,roster_sha,cue_sha):
        require(Path('/kaggle/working').is_dir(),'private runner only')
        import numpy as np
        from .method28 import choose
        scope(plan,plan_sha)
        require(roster_hash(keys,sources)==roster_sha,'changed roster')
        require(set(decisions)==set(plan['routes']),'legacy decisions only')
        require(cue_digest(keys,cues,roster_sha)==cue_sha,'changed observation')
        self.keys=tuple(keys)
        self.arms=tuple(plan['arms'])
        self.direct=tuple(plan['direct'])
        self.plan_sha,self.roster_sha=plan_sha,roster_sha
        self._token=object()
        routes={}
        def attach(name,mask,yes,no):
            require(isinstance(mask,np.ndarray) and mask.dtype==np.bool_ and mask.shape==(len(keys),),
                    'one Boolean decision per clip')
            # An immutable bytes owner prevents even explicit write-enable on a view.
            frozen=np.frombuffer(mask.tobytes(),dtype=np.bool_)
            routes[name]=(frozen,yes,no)
        for name,(mask,target) in decisions.items():
            require(target==plan['routes'][name],'changed legacy recipient')
            attach(name,mask,target,'A0')
        masks=choose([cues[k] for k in keys])
        require(list(masks)==plan['switches'],'policy identity')
        for name,mask in masks.items():
            attach(name,mask,*plan['endpoints'])
        self.routes=MappingProxyType(routes)
        self.decision_sha=digest([plan_sha,roster_sha,cue_sha,
            {k:[y,n,mask.tolist()] for k,(mask,y,n) in routes.items()}])

    def align(self,columns,width,expected,decision_sha):
        return JoinedPanel.align(self,columns,width,expected,decision_sha)

    def resolve(self,block,arm):
        import numpy as np
        token,aligned=block
        require(token is self._token and set(aligned)==set(self.direct),'unbound rows')
        require(arm in self.arms,'unknown policy')
        if arm not in self.routes:
            return aligned[arm]
        mask,positive,other=self.routes[arm]
        return np.where(mask[:,None],aligned[positive],aligned[other])


class SwitchErrors(AttributePanel):
    def __init__(self,panel,sources,labels,columns,*,manifest,decision_sha,schema_sha):
        require(Path('/kaggle/working').is_dir() and isinstance(panel,SwitchPanel),'wrong panel')
        from scripts.v36.summarize_scores import GUARDS,REVERB
        require(panel.decision_sha==decision_sha,'changed decisions')
        require(set(columns)==set(manifest)==set(panel.direct),'direct error tables')
        expected,sig=schema(list(panel.keys),sources,labels,GUARDS,REVERB,roster_sha=panel.roster_sha)
        require(sig==schema_sha,'changed labels')
        blocks={}
        for name in panel.direct:
            block,marker=verify_rows(name,columns[name],expected,schema_sha=sig)
            require(manifest[name]==marker,'changed error payload')
            blocks[name]=block
        self.panel=panel
        self.sources=tuple(sources)
        self.blocks=MappingProxyType(blocks)
        self.support=MappingProxyType({tag:tuple(i for i,k in enumerate(panel.keys) if tag in expected[k])
                                       for tag in GUARDS})

    def values(self,arm,tag):
        require(arm in self.panel.arms and tag in self.support,'unknown system or attribute')
        idx=self.support[tag]
        if arm in self.blocks:
            return [self.blocks[arm][i][tag] for i in idx]
        mask,yes,no=self.panel.routes[arm]
        return [self.blocks[yes if mask[i] else no][i][tag] for i in idx]
