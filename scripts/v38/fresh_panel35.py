"""R35 plan only. Carry the registered R34 policies forward without reading their scores."""
from . import fresh_panel34 as prior
from .panel_join import digest, require

PARENT = '8dc225369dddf1bf1fbd0e3e4c53082da45c889072899e1950a11d5ecfa94424'
TRIAL = '14928765e26869511c50a2ca6ee32b2023878b937213558ae3bbad7c89c01c90'
ADDITIONS = ('mean35','linear35','share35')


def check_plan(plan, plan_sha):
    require(digest(plan)==plan_sha and set(plan)=={'protocol','r34','direct','arms'}
            and plan['protocol']==TRIAL,'R35 plan digest or fields')
    old = plan['r34']
    prior.check_plan(old,PARENT)
    require(plan['arms']==old['arms']+list(ADDITIONS) and len(set(plan['arms']))==211,
            'R35 policy order')
    require(plan['direct']==sorted(set(old['direct'])|set(ADDITIONS)) and len(plan['direct'])==70,
            'R35 direct signal roster')


class Assignments35(prior.Assignments34):
    """Use the original decisions for this cohort, bound to the expanded set of columns."""
    def __init__(self, plan, keys, sources, features, parameters, *,
                 plan_sha, roster_sha, feature_sha, parameter_sha):
        check_plan(plan,plan_sha)
        super().__init__(plan['r34'],keys,sources,features,parameters,plan_sha=PARENT,
                         roster_sha=roster_sha,feature_sha=feature_sha,parameter_sha=parameter_sha)
        self.arms = tuple(plan['arms'])
        self.direct = tuple(plan['direct'])
        require(set(self.routes)==set(self.arms)-set(self.direct),'R35 route set')
        self.signature = digest([TRIAL,plan_sha,self.signature])


def from_git():
    from .control_roster import registry, SOURCES
    parent = prior.from_git()
    direct,routes,spec = registry('r35')
    require(SOURCES['r35','protocol'][2]==TRIAL and spec['parent']['r34']['protocol']==prior.TRIAL,
            'R35 protocol or predecessor')
    require(spec['alternatives']==[ADDITIONS[-1]] and spec['renders']==list(ADDITIONS),
            'R35 candidate')
    require(set(routes)==set(parent['arms'])-set(parent['direct']) and routes==registry('r34')[1],
            'R35 cannot change routing')
    plan = dict(protocol=TRIAL,r34=parent,direct=sorted(direct),arms=spec['control_names']+spec['alternatives'])
    check_plan(plan,digest(plan))
    return plan


if __name__=='__main__':
    manifest = from_git()
    print('Design only. Policies',len(manifest['arms']),'direct',len(manifest['direct']),'SHA',digest(manifest))
