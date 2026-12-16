"""Only Git metadata and lookup bindings. No model or signal execution."""
import copy
import json
import unittest
from unittest.mock import patch
from . import fresh_panel31 as panel
from .make_tables import committed


class IndependentRoster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = panel.from_git()
        cls.seal = panel.digest(cls.plan)

    def test_frozen_parents(self):
        spec = committed('screen17', 'protocol')
        self.assertEqual(spec['panels'], dict(r23=panel.SHAPE, r29=panel.SPATIAL))
        self.assertEqual(self.plan['arms'][:-4], committed('r30', 'protocol')['universe'])
        self.assertEqual(self.plan['arms'][-4:], committed('r31', 'protocol')['renders'])
        self.assertEqual(len(self.plan['arms']), 202)
        self.assertEqual(set(self.plan['direct']) - set(self.plan['r29']['direct']),
                         set(panel.ADDITIONS) | set(committed('r23', 'protocol')['renders']))
        self.assertTrue({'X', 'M0', 'A0', 'project29', 'shape23'} <= set(self.plan['direct']))
        for field in ['masks', 'tags', 'predictions', 'sources', 'scores', 'features', 'ids']:
            self.assertNotIn('"'+field+'":', json.dumps(self.plan))

    def test_order_and_membership(self):
        for field in ('arms', 'direct'):
            for values in (self.plan[field][:-1], self.plan[field][::-1],
                           self.plan[field][1:]+['joint31']):
                bad = dict(self.plan, **{field: values})
                with self.assertRaises(ValueError):
                    panel.check_plan(bad, panel.digest(bad))
        with self.assertRaises(ValueError):
            panel.check_plan(self.plan, panel.SPATIAL)

    def test_resealed_changes_fail(self):
        wrong = copy.deepcopy(self.plan)
        wrong['r29']['legacy']['R1_matched_k0'] = 'X'
        changed = copy.deepcopy(self.plan)
        changed['r23']['arms'].reverse()
        for item in [wrong, changed, dict(self.plan, masks={}),
                     dict(self.plan, protocol=self.plan['r29']['protocol'])]:
            with self.assertRaises(ValueError):
                panel.check_plan(item, panel.digest(item))

    def test_stale_signature_and_partial_columns(self):
        # Stub the worker boundary. Exercise only ID lookup, without executing
        # the worker, creating a decision mask or synthesizing measurements.
        def bound(obj, plan, *args, **kw):
            self.assertEqual(kw['plan_sha'], panel.SPATIAL)
            obj.signature = 'previous'
            obj.order = ('first', 'second')
            obj.routes = dict.fromkeys(set(plan['legacy']) | set(plan['switches']), ())
        with patch.object(panel.Assignments, '__init__', bound):
            obj = panel.Assignments31(self.plan, None, None, None, None, plan_sha=self.seal,
                                      roster_sha=None, feature_sha=None, parameter_sha=None)
        for arm in panel.ADDITIONS:
            self.assertEqual(obj.endpoints(arm, obj.signature), (arm, arm))
        with self.assertRaises(ValueError):
            obj.endpoints('joint31', 'previous')
        with self.assertRaises(ValueError):
            obj.resolve('joint31', dict.fromkeys(self.plan['r29']['direct']), obj.signature)
        with self.assertRaises(ValueError):
            obj.resolve('joint31', dict.fromkeys(obj.direct, {'first': 'id'}), obj.signature)
