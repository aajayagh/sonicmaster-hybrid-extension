"""R34 plan only. Carry the registered R32 policies forward without reading their scores."""
from . import fresh_panel32 as prior
from .panel_join import digest, require

PARENT = '8f3750148ecaccd1b007b5e604f86a31613ca125ccb06e46a283ea00bbbf2794'
TRIAL = 'fa0c04be7723dae2b5c897591c343ee4a5c7c0cbc306f35541ab8408725e82a8'
ADDITIONS = ('energy34','direct34','lapped34')


def check_plan(plan, plan_sha):
    require(digest(plan)==plan_sha and set(plan)=={'protocol','r32','direct','arms'}
            and plan['protocol']==TRIAL,'R34 plan digest or fields')
    old = plan['r32']
    prior.check_plan(old,PARENT)
    require(plan['arms']==old['arms']+list(ADDITIONS) and len(set(plan['arms']))==208,
            'R34 policy order')
    require(plan['direct']==sorted(set(old['direct'])|set(ADDITIONS)) and len(plan['direct'])==67,
            'R34 direct signal roster')


class Assignments34(prior.Assignments32):
    """Use the original decisions for this cohort, bound to the expanded set of columns."""
    def __init__(self, plan, keys, sources, features, parameters, *,
                 plan_sha, roster_sha, feature_sha, parameter_sha):
        check_plan(plan,plan_sha)
        super().__init__(plan['r32'],keys,sources,features,parameters,plan_sha=PARENT,
                         roster_sha=roster_sha,feature_sha=feature_sha,parameter_sha=parameter_sha)
        self.arms = tuple(plan['arms'])
        self.direct = tuple(plan['direct'])
        require(set(self.routes)==set(self.arms)-set(self.direct),'R34 route set')
        self.signature = digest([TRIAL,plan_sha,self.signature])


def from_git():
    from .control_roster import registry, SOURCES
    parent = prior.from_git()
    direct,routes,spec = registry('r34')
    require(SOURCES['r34','protocol'][2]==TRIAL and spec['parent']['r32']['protocol']==prior.TRIAL,
            'R34 protocol or predecessor')
    require(spec['alternatives']==[ADDITIONS[-1]] and spec['renders']==list(ADDITIONS),
            'R34 candidate')
    require(set(routes)==set(parent['arms'])-set(parent['direct']) and routes==registry('r32')[1],
            'R34 cannot change routing')
    plan = dict(protocol=TRIAL,r32=parent,direct=sorted(direct),arms=spec['control_names']+spec['alternatives'])
    check_plan(plan,digest(plan))
    return plan


if __name__=='__main__':
    manifest = from_git()
    print('Design only. Policies',len(manifest['arms']),'direct',len(manifest['direct']),'SHA',digest(manifest))
