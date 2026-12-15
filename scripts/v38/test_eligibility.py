"""Regression checks on copies of the archived R13 record."""
import unittest

from .eligibility import evaluate, trace
from .make_tables import committed


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.spec=committed('r13','protocol')
        self.data=committed('r13','result')

    def check_failure(self,reason):
        with self.assertRaisesRegex(ValueError,reason):
            evaluate('r13',self.spec,self.data)

    def test_observed_positive_gap_does_not_select(self):
        why,first=trace('r13')
        self.assertGreater(self.data['matched']['y40k5']['simple']['estimate'],0)
        self.assertEqual(why['y40k5'],['adjusted_lower'])
        self.assertIsNone(first)

    def test_no_control_promotion(self):
        self.data['decision']['proposed']='paired'
        self.check_failure('promotion mismatch')

    def test_thresholds(self):
        self.spec['metrics']['absolute_gate']['guard_n_min']+=1
        self.check_failure('threshold drift')

    def test_missing_omission(self):
        self.data['matched']['y40k5']['simple']['leave_source_out'].popitem()
        self.check_failure('source roster')

    def test_technical_hold(self):
        self.data['technical']['passed']=False
        self.check_failure('technical hold')

    def test_no_diagnostic_candidate(self):
        for name in ('r09','r12','r14','r19'):
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'no selectable policies'):
                trace(name)


class PositiveBoundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from .make_tables import ROOT, DATA
        import json
        root=ROOT/DATA/'r16'
        cls.plan=json.loads((root/'protocol.json').read_bytes())
        cls.result=json.loads((root/'result.json').read_bytes())
        cls.influence=json.loads((root/'influence.json').read_bytes())

    def test_full_panel_and_margin_are_both_required(self):
        reasons,first=evaluate('r16',self.plan,self.result)
        self.assertIsNone(first)
        self.assertEqual(reasons,{'n100k5':['pq','airy','boom'],'h100k5':['clip']})
        for arm in self.plan['alternatives']:
            gap=self.result['matched'][arm]['simple']
            self.assertGreater(gap['conservative_lower'],0)
            self.assertTrue(gap['supported'])
        weak=self.result['matched']['n100k5']['m1']
        self.assertIsNone(weak['estimate'])
        self.assertFalse(weak['supported'])

    def test_omitting_a_recording_cannot_promote(self):
        self.assertTrue(self.influence['all_sources_retained'])
        flip,=self.influence['flips']
        arm=flip['arm']
        self.assertTrue(self.result['leave_source_out'][arm][flip['source']]['passed'])
        self.assertFalse(self.result['gates'][arm]['passed'])
        self.assertEqual(self.result['decision']['eligible'],[])
        self.assertEqual(self.result['guards'][arm][flip['tag']]['guard'],flip['full'])
        self.assertEqual(self.result['guards'][arm][flip['tag']]['leave_source_out'][flip['source']],
                         flip['omission'])


class ProspectiveRoster(unittest.TestCase):
    def test_intermediate_does_not_become_candidate(self):
        from .control_roster import dependencies
        plans=dependencies('r15')['plans']
        self.assertEqual(len(plans),5)
        for k,v in plans.items():
            self.assertEqual(v['intermediate_only'],[] if k=='g100k5' else ['g100k5'])
            self.assertEqual(len(v['direct_outputs']),20)
            self.assertEqual(v['evaluated_policies'],155)

    def test_direct_quantile_names_are_distinct(self):
        from .control_roster import dependencies, registry
        direct,routes,spec=registry('r16')
        for tag in ('h','n'):
            self.assertIn(tag+'100k5',direct)
            self.assertEqual(routes[tag+'80k5'],('modulation','k05'))
        plans=dependencies('r16')['plans']
        for arm,v in plans.items():
            self.assertEqual(len(v['direct_outputs']),24)
            self.assertEqual(v['routed'],139)
            self.assertEqual(set(v['direct_outputs'])&set(spec['alternatives']),{arm})
            self.assertFalse(v['intermediate_only'])


    def test_crossed_and_direct_arms_remain_separate(self):
        from .control_roster import registry
        for name,n in [('r17',169),('r18',174)]:
            direct,routes,protocol=registry(name)
            self.assertEqual(len(routes),139)
            self.assertTrue(direct.isdisjoint(routes))
            self.assertEqual(len(direct)+len(routes),n)
            self.assertTrue(set(protocol['alternatives'])<=direct)
            self.assertEqual(len(protocol['control_names'])+len(protocol['alternatives']),n)


if __name__=='__main__':
    unittest.main()
