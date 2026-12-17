"""Verify the 208 policy names, fixed resources and rejection of an old signature."""
from copy import deepcopy
import json
from unittest import TestCase
from unittest.mock import patch

from . import control_roster, fresh_panel34 as panel


class WaveformPlan(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = panel.from_git()
        cls.seal = panel.digest(cls.plan)

    def test_order_and_allowed_fields(self):
        old = self.plan['r32']
        self.assertEqual(panel.digest(old),panel.PARENT)
        self.assertEqual(self.plan['arms'][:-3],old['arms'])
        self.assertEqual(self.plan['arms'][-3:],['energy34','direct34','lapped34'])
        self.assertEqual(len(self.plan['direct']),67)
        self.assertEqual(len(set(self.plan['arms'])),208)
        for key in ('scores','features','ids','sources','masks','tags','predictions'):
            self.assertNotIn('"'+key+'":',json.dumps(self.plan))

    def test_no_new_fit(self):
        info = control_roster.dependencies('r34')
        self.assertEqual(info['stage'],'design_only')
        self.assertEqual(info['protocol'],panel.TRIAL)
        self.assertEqual(info['models'],control_roster.frozen_weights('r32'))
        self.assertEqual(info['plans'],{'lapped34':dict(comparators=207,evaluated_policies=208,
                         direct_outputs=self.plan['direct'],intermediate_only=[],routed=141)})

    def test_recomputed_hash_cannot_change_roster(self):
        old = deepcopy(self.plan)
        old['r32']['r31']['r29']['legacy']['R1_matched_k0'] = 'X'
        arms = self.plan['arms'][:]
        arms[-1],arms[-2] = arms[-2],arms[-1]
        for invalid in (old,dict(self.plan,scores={}),dict(self.plan,arms=arms),
                        dict(self.plan,protocol=panel.prior.TRIAL),
                        dict(self.plan,direct=self.plan['r32']['direct']),
                        dict(self.plan,direct=self.plan['direct']+['free29'])):
            with self.assertRaises(ValueError):
                panel.check_plan(invalid,panel.digest(invalid))
        with self.assertRaises(ValueError):
            panel.check_plan(self.plan,panel.PARENT)

    def test_prior_signature_invalid(self):
        def parent(obj,metadata,*args,**kw):
            self.assertEqual(metadata,self.plan['r32'])
            self.assertEqual(kw['plan_sha'],panel.PARENT)
            obj.signature = 'previous'
            obj.order = ('one','two')
            obj.routes = dict.fromkeys(set(metadata['arms'])-set(metadata['direct']),())
        with patch.object(panel.prior.Assignments32,'__init__',parent):
            obj = panel.Assignments34(self.plan,None,None,None,None,plan_sha=self.seal,
                                      roster_sha=None,feature_sha=None,parameter_sha=None)
        for name in (*panel.ADDITIONS,'common32','free29','b100k5'):
            self.assertEqual(obj.endpoints(name,obj.signature),(name,name))
            with self.assertRaises(ValueError):
                obj.endpoints(name,'previous')
        with self.assertRaises(ValueError):
            obj.resolve('lapped34',dict.fromkeys(self.plan['r32']['direct']),obj.signature)
        with self.assertRaises(ValueError):
            obj.resolve('lapped34',dict.fromkeys(obj.direct,{'one':'v'}),obj.signature)
