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
        for name in ('r09','r12','r14'):
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'no selectable policies'):
                trace(name)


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


if __name__=='__main__':
    unittest.main()
