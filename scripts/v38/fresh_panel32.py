"""R32 comparison design. No cohort, measurements or stored decision masks."""
from . import fresh_panel31 as prior
from .panel_join import digest, require

PARENT = '9291c46541b817f735c455a386e9ca1939276518d56a49cb712cb1ce03e9ac6a'
TRIAL = '9d7b4cbe2a26689f0dbf7bf457801eb662ca066eb77e8eab9df360d4ac8f3c1c'
ADDITIONS = ('mirror32', 'separate32', 'common32')


def check_plan(plan, plan_sha):
    require(digest(plan) == plan_sha, 'R32 plan digest')
    require(set(plan) == {'protocol', 'r31', 'direct', 'arms'} and plan['protocol'] == TRIAL,
            'unexpected R32 registration or input')
    old = plan['r31']
    prior.check_plan(old, PARENT)
    require(plan['arms'] == old['arms'] + list(ADDITIONS), 'R32 policy order')
    signals = set(old['direct']) | set(ADDITIONS)
    require(len(signals) == 64 and plan['direct'] == sorted(signals), 'R32 signal roster')
    require({'free29', 'project29', 'joint31'} <= signals and len(set(plan['arms'])) == 205,
            'R32 historical controls')


class Assignments32(prior.Assignments31):
    """Compute the 141 policies once, then bind all 64 direct outputs to this comparison."""
    def __init__(self, plan, keys, sources, features, parameters, *,
                 plan_sha, roster_sha, feature_sha, parameter_sha):
        check_plan(plan, plan_sha)
        super().__init__(plan['r31'], keys, sources, features, parameters, plan_sha=PARENT,
                         roster_sha=roster_sha, feature_sha=feature_sha, parameter_sha=parameter_sha)
        self.arms = tuple(plan['arms'])
        self.direct = tuple(plan['direct'])
        require(set(self.routes) == set(self.arms) - set(self.direct), 'routing changed')
        self.signature = digest([TRIAL, plan_sha, self.signature])


def from_git():
    """Read registered instructions only. Do not import any validation scores or clip IDs."""
    from .control_roster import registry, committed, SOURCES

    parent = prior.from_git()
    direct, routes, spec = registry('r32')
    check = committed('screen19', 'protocol')
    require(SOURCES['r32', 'protocol'][2] == TRIAL and
            SOURCES['screen19', 'protocol'][2] == spec['parent']['screen19']['protocol'],
            'unknown plan history')
    require(spec['parent']['r31']['protocol'] == check['trial'] == prior.TRIAL and
            check['plan'] == PARENT == digest(parent), 'parent binding')
    require(spec['alternatives'] == [ADDITIONS[-1]] and spec['renders'] == list(ADDITIONS),
            'candidate identity')
    old = parent['r29']
    require({k: v[1] for k, v in routes.items() if len(v) == 2} == old['legacy'] and
            [k for k,v in routes.items() if len(v) == 3] == old['switches'], 'decision recipients')
    require(routes['rise28'][1:] == ('n100k5', 'h100k5') and
            routes['reverse28'][1:] == ('h100k5', 'n100k5'), 'switch direction')
    plan = dict(protocol=TRIAL, r31=parent, arms=spec['control_names'] + spec['alternatives'],
                direct=sorted(direct))
    check_plan(plan, digest(plan))
    return plan


if __name__ == '__main__':
    manifest = from_git()
    print('Design only. No confirmation data.')
    print('Policies', len(manifest['arms']), 'direct', len(manifest['direct']), 'SHA', digest(manifest))
