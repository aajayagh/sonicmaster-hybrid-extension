"""R36 plan only. Carry the registered R35 policies forward without reading their scores."""
from . import fresh_panel35 as prior
from .panel_join import digest, require

PARENT = 'dfa9a03a828a8b956de6b3b0c80a0f0d0b676eff47a2a09b4ac62fd28d7283c7'
TRIAL = 'af2d34f7f4e950a94cb2a48faae26b6660b6c6dddef39fa367c73d7aee584fa2'
ADDITIONS = ('uniform36','agree36')


def check_plan(plan, plan_sha):
    require(digest(plan)==plan_sha and set(plan)=={'protocol','r35','direct','arms'}
            and plan['protocol']==TRIAL,'R36 plan digest or fields')
    old = plan['r35']
    prior.check_plan(old,PARENT)
    require(plan['arms']==old['arms']+list(ADDITIONS) and len(set(plan['arms']))==213,
            'R36 policy order')
    require(plan['direct']==sorted(set(old['direct'])|set(ADDITIONS)) and len(plan['direct'])==72,
            'R36 direct signal roster')


class Assignments36(prior.Assignments35):
    """Use the original decisions for this cohort, bound to the expanded set of columns."""
    def __init__(self, plan, keys, sources, features, parameters, *,
                 plan_sha, roster_sha, feature_sha, parameter_sha):
        check_plan(plan,plan_sha)
        super().__init__(plan['r35'],keys,sources,features,parameters,plan_sha=PARENT,
                         roster_sha=roster_sha,feature_sha=feature_sha,parameter_sha=parameter_sha)
        self.arms = tuple(plan['arms'])
        self.direct = tuple(plan['direct'])
        require(set(self.routes)==set(self.arms)-set(self.direct),'R36 route set')
        self.signature = digest([TRIAL,plan_sha,self.signature])


def from_git():
    from .control_roster import registry, SOURCES
    parent = prior.from_git()
    direct,routes,spec = registry('r36')
    require(SOURCES['r36','protocol'][2]==TRIAL and spec['parent']['r35']['protocol']==prior.TRIAL,
            'R36 protocol or predecessor')
    require(spec['alternatives']==[ADDITIONS[-1]] and spec['renders']==list(ADDITIONS),
            'R36 candidate')
    require(set(routes)==set(parent['arms'])-set(parent['direct']) and routes==registry('r35')[1],
            'R36 cannot change routing')
    plan = dict(protocol=TRIAL,r35=parent,direct=sorted(direct),arms=spec['control_names']+spec['alternatives'])
    check_plan(plan,digest(plan))
    return plan


if __name__=='__main__':
    manifest = from_git()
    print('Design only. Policies',len(manifest['arms']),'direct',len(manifest['direct']),'SHA',digest(manifest))
