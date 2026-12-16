"""Plan for a possible independent R31 comparison. Reads no audio or outcomes.

The two synthetic checks in screen17 share every legacy policy. R31
has nine additional direct signals relative to R29, and *no* new routing
rules. Run the original assignment algorithm once over the full new roster.
"""
from .fresh_panel import Assignments, scope
from .panel_join import digest, require


# Independently committed in screen17/protocol.json. Do not take these
# digests from the transferable plan that they are used to verify.
SHAPE = 'c915df56a5266412e5d395f98d1726f531c58ac6e8d1e9598b9b69c97c754f35'
SPATIAL = '3665229312ef9757ce328ab7e396d2db1930347a91517b23ea911f52143e566e'
TRIAL = '8109ae90d615a2514a8284a68e8b43224c281a05b4c8c481a61b54214f7314c5'
ADDITIONS = ('local31', 'damp31', 'edge31', 'joint31')


def check_plan(plan, plan_sha):
    """Validate comparison membership before constructing the first decision."""
    require(digest(plan) == plan_sha, 'independent plan digest')
    require(set(plan) == {'protocol', 'r23', 'r29', 'arms', 'direct'}, 'unexpected plan field')
    require(plan['protocol'] == TRIAL, 'R31 registration')
    shape, spatial = plan['r23'], plan['r29']
    scope(shape, SHAPE)
    scope(spatial, SPATIAL)
    require(shape['legacy'] == spatial['legacy'] and shape['settings'] == spatial['settings'],
            'incompatible frozen decisions')
    old = set(shape['arms']) | set(spatial['arms'])
    require(len(old) == 198 and old.isdisjoint(ADDITIONS), 'comparison history')
    require(plan['arms'] == sorted(old) + list(ADDITIONS), 'order or eligibility changed')
    signals = set(shape['direct']) | set(spatial['direct']) | set(ADDITIONS)
    require(plan['direct'] == sorted(signals) and len(signals) == 61, 'direct roster')
    routes = set(spatial['legacy']) | set(spatial['switches'])
    require(signals.isdisjoint(routes) and set(plan['arms']) == signals | routes,
            'missing or overlapping roles')


class Assignments31(Assignments):
    """Recompute every route from features before attaching the nine new direct outputs."""

    def __init__(self, plan, keys, sources, features, parameters, *,
                 plan_sha, roster_sha, feature_sha, parameter_sha):
        check_plan(plan, plan_sha)
        # The parent requires a private worker, complete source groups, a sealed
        # feature table, and frozen parameter hashes. It accepts no saved masks.
        super().__init__(plan['r29'], keys, sources, features, parameters,
                         plan_sha=SPATIAL, roster_sha=roster_sha,
                         feature_sha=feature_sha, parameter_sha=parameter_sha)
        self.arms = tuple(plan['arms'])
        self.direct = tuple(plan['direct'])
        require(set(self.routes) == set(self.arms) - set(self.direct), 'routes changed')
        # An R29 decision signature alone cannot authorize a lookup in this comparison.
        self.signature = digest([TRIAL, plan_sha, self.signature])


def from_git():
    """Coordinator only. No metadata or weights from an evaluation cohort."""
    from .control_roster import registry, SOURCES
    from .screen17_dispatch import plans

    shape, spatial = plans()
    direct, routes, trial = registry('r31')
    require(SOURCES['r31', 'protocol'][2] == TRIAL, 'unrecognized protocol')
    for tag, parent in (('r23', shape), ('r29', spatial)):
        require(trial['parent'][tag]['protocol'] == parent['protocol'], 'unregistered parent')
    require(trial['parent']['r30']['protocol'] == SOURCES['r30', 'protocol'][2], 'history identity')
    require(trial['alternatives'] == [ADDITIONS[-1]], 'candidate eligibility')
    require({k: v[1] for k, v in routes.items() if len(v) == 2} == spatial['legacy'],
            'legacy targets')
    require([k for k, v in routes.items() if len(v) == 3] == spatial['switches'], 'switch identities')
    plan = dict(protocol=TRIAL, r23=shape, r29=spatial, direct=sorted(direct),
                arms=trial['control_names'] + trial['alternatives'])
    check_plan(plan, digest(plan))
    return plan


if __name__ == '__main__':
    manifest = from_git()
    print('Design only. No confirmation data.')
    print('Policies', len(manifest['arms']), 'direct', len(manifest['direct']), 'SHA', digest(manifest))
