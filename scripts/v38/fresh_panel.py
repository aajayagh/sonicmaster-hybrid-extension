"""Recompute whole-cohort assignments from keyed observations on a private worker.

Plan, roster, parameter and feature digests must be obtained independently of
the join. Raw rows contain utility, structural change, modulation change and
30 M3 inputs. There is no input slot for historical masks or outcome columns.
"""
from math import isfinite
from pathlib import Path
from types import MappingProxyType
from .panel_join import digest, require, roster_hash


def scope(plan, seal):
    require(digest(plan)==seal, 'comparison plan')
    tag=plan['run']
    require(tag in ('r23','r29'), 'comparison version')
    current=tag=='r29'
    candidate='project29' if current else 'shape23'
    arms, direct, legacy=plan['arms'], plan['direct'], plan['legacy']
    require(len(arms)==len(set(arms))==(193 if current else 189), 'policy count')
    require(len(direct)==len(set(direct))==(52 if current else 50), 'output count')
    require(set(plan)=={'run','protocol','arms','direct','legacy','switches','settings'}, 'plan fields')
    require(arms[-1]==candidate and {'A0','M0',candidate}<=set(direct), 'anchors')
    require(('X' in direct)==current and 'X' not in legacy, 'input role')
    require(len(legacy)==139 and set(legacy.values())<=set(direct)-{'A0','X',candidate}, 'recipients')
    extra=['rise28','reverse28'] if current else []
    require(plan['switches']==extra and (not current or {'n100k5','h100k5'}<=set(direct)), 'switches')
    require(set(arms)==set(direct)|set(legacy)|set(extra), 'policy coverage')


def feature_hash(keys, sources, features, roster):
    """Bind the feature table to the ordered roster before loading any metric."""
    require(roster_hash(keys,sources)==roster, 'clip order or source membership')
    require(type(features) is dict and set(features)==set(keys), 'observation keys')
    rows=[]
    for key in keys:
        row=features[key]
        require(type(row) is list and len(row)==33 and all(
            type(v) in (int,float) and isfinite(v) for v in row), '33 finite fields')
        require(0<=row[0]<=1 and row[1]>=0, 'feature range')
        rows.append((key,row))
    return digest([roster,rows])


class Assignments:
    """Use the complete roster once, before splitting any numerical score tables."""
    def __init__(self, plan, keys, sources, features, parameters, *,
                 plan_sha, roster_sha, feature_sha, parameter_sha):
        require(Path('/kaggle/working').is_dir(), 'private worker only')
        scope(plan,plan_sha)
        require(feature_hash(keys,sources,features,roster_sha)==feature_sha,'feature binding')
        require(set(parameters)=={'linear','trees'} and digest(parameters)==parameter_sha,'parameter binding')
        from .frozen_routes import decisions
        from .method28 import choose
        # A canonical row order makes the secondary key explicit for tied global ranks.
        order=sorted(keys)
        rows=[features[k] for k in order]
        mod=[r[2] for r in rows]
        routes=decisions(order,[r[0] for r in rows],[r[1] for r in rows],mod,
                         [r[3:] for r in rows],parameters['linear'],parameters['trees'],plan['settings'])
        require(set(routes)==set(plan['legacy']), 'legacy coverage')
        bound={}
        def attach(name,mask,yes,no):
            require(len(mask)==len(order) and mask.dtype.kind=='b' and mask.ndim==1, 'decision type')
            bound[name]=tuple(yes if keep else no for keep in mask)
        for name,(mask,target) in routes.items():
            require(target==plan['legacy'][name], 'recipient')
            attach(name,mask,target,'A0')
        if plan['switches']:
            switches=choose(mod)
            require(list(switches)==plan['switches'], 'switch roster')
            for name,mask in switches.items():
                attach(name,mask,'n100k5','h100k5')
        self.order=tuple(order)
        self.arms=tuple(plan['arms'])
        self.direct=tuple(plan['direct'])
        self.routes=MappingProxyType(bound)
        self.signature=digest([plan_sha,roster_sha,feature_sha,parameter_sha,order,bound])

    def endpoints(self, arm, signature):
        require(signature==self.signature and arm in self.arms, 'unknown policy or seal')
        if arm in self.routes:
            return self.routes[arm]
        return (arm,)*len(self.order)

    def resolve(self, arm, columns, signature):
        """Join by clip ID. X is a score column only when the panel includes X."""
        require(set(columns)==set(self.direct), 'direct coverage')
        selected=self.endpoints(arm,signature)
        for name in set(selected):
            require(set(columns[name])==set(self.order),'incomplete direct column')
        return tuple(columns[target][key] for key,target in zip(self.order,selected,strict=True))
