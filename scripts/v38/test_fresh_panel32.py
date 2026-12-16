"""Git membership and lookup checks only. Never execute the numerical worker on the coordinator."""
import copy
import json
from unittest import TestCase
from unittest.mock import patch

from . import control_roster, fresh_panel32 as panel


class R32Plan(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = panel.from_git()
        cls.seal = panel.digest(cls.plan)

    def test_membership(self):
        spec = control_roster.committed('r32','protocol')
        self.assertEqual(self.plan['arms'][:-1], spec['control_names'])
        self.assertEqual(self.plan['arms'][-1:], ['common32'])
        self.assertEqual(self.plan['direct'].count('free29'), 1)
        self.assertEqual(set(self.plan['direct']) - set(self.plan['r31']['direct']), set(panel.ADDITIONS))
        self.assertEqual(panel.digest(self.plan['r31']), control_roster.committed('screen19','protocol')['plan'])
        for key in ('scores','features','ids','sources','masks','tags','predictions'):
            self.assertNotIn('"'+key+'":', json.dumps(self.plan))

    def test_dependency_completeness(self):
        meta = control_roster.dependencies('r32')
        self.assertEqual(meta['stage'], 'design_only')
        self.assertEqual(meta['protocol'], panel.TRIAL)
        self.assertEqual(meta['models'], control_roster.frozen_weights('r31'))
        self.assertEqual(meta['plans'], {'common32': dict(comparators=204, evaluated_policies=205,
                            direct_outputs=self.plan['direct'], intermediate_only=[], routed=141)})

    def test_twice_sealed_errors(self):
        bad = copy.deepcopy(self.plan)
        bad['r31']['r29']['legacy']['R1_matched_k0'] = 'X'
        altered = self.plan['arms'][:]
        altered[-1], altered[-2] = altered[-2], altered[-1]
        for item in (bad, dict(self.plan, masks={}), dict(self.plan, arms=altered),
                     dict(self.plan, protocol=panel.prior.TRIAL),
                     dict(self.plan, direct=self.plan['direct'] + ['free29']),
                     dict(self.plan, direct=[k for k in self.plan['direct'] if k!='joint31']),
                     dict(self.plan, arms=self.plan['arms'][1:] + ['common32'])):
            with self.assertRaises(ValueError):
                panel.check_plan(item, panel.digest(item))
        with self.assertRaises(ValueError):
            panel.check_plan(self.plan, panel.PARENT)

    def test_legacy_bindings_rejected(self):
        def parent(obj, metadata, *args, **kw):
            self.assertEqual(kw['plan_sha'], panel.PARENT)
            self.assertEqual(metadata, self.plan['r31'])
            obj.signature = 'R31-signature'
            obj.order = ('one','two')
            obj.routes = dict.fromkeys(set(metadata['arms']) - set(metadata['direct']), ())
        with patch.object(panel.prior.Assignments31, '__init__', parent):
            obj = panel.Assignments32(self.plan, None, None, None, None, plan_sha=self.seal,
                                      roster_sha=None, feature_sha=None, parameter_sha=None)
        for arm in (*panel.ADDITIONS, 'free29', 'joint31'):
            self.assertEqual(obj.endpoints(arm, obj.signature), (arm, arm))
            with self.assertRaises(ValueError):
                obj.endpoints(arm, 'R31-signature')
        with self.assertRaises(ValueError):
            obj.resolve('common32', dict.fromkeys(self.plan['r31']['direct']), obj.signature)
        with self.assertRaises(ValueError):
            obj.resolve('common32', dict.fromkeys(obj.direct, {'one':'v'}), obj.signature)
