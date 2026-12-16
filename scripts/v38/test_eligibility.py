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


class TestSingleCandidate(unittest.TestCase):
    # Minimal metadata fixtures for control flow. No signal data or saved measurements.
    def setUp(self):
        self.plan=committed('r20','protocol')
        self.assertEqual(self.plan['alternatives'],['time20'])
        roster=self.plan['control_names']+self.plan['alternatives']
        guards={str(i):dict(n=10,eligible=True,guard=0.) for i in range(15)}
        cohort={str(i):None for i in range(80)}
        match=dict(valid_draws=10000,undefined=0,leave_source_out=cohort,estimate=.01,
                   mixture=dict(left='M0',right='A0',prob_right=.5),supported=True,conservative_lower=.001)
        self.record=dict(version='r20',technical={'passed':True},sources=80,clips=560,seed=42,draws=10000,
            systems={k:dict(pq=1.,ssim=.5 if k=='time20' else .3,kl1000=1.) for k in roster},
            guards={'A0':guards,'time20':guards},leave_source_out={'time20':cohort},
            gates={'time20':dict(pq=True,ssim=True,kl=True,violations=[],passed=True)},
            matched={'time20':dict(simple=match)},
            decision=dict(status='review_required',proposed='time20',eligible=['time20']))

    def test_single_positive_does_not_require_cutoff_in_name(self):
        self.assertEqual(evaluate('r20',self.plan,self.record),({'time20':[]},'time20'))

    def test_finite_point_and_match(self):
        self.record['systems']['time20']['ssim']=float('inf')
        with self.assertRaisesRegex(ValueError,'nonfinite point'):
            evaluate('r20',self.plan,self.record)
        self.record['systems']['time20']['ssim']=.5
        self.record['matched']['time20']['simple']['estimate']=float('nan')
        with self.assertRaisesRegex(ValueError,'nonfinite matched point'):
            evaluate('r20',self.plan,self.record)

    def test_zero_is_not_a_positive_lower_bound(self):
        self.record['matched']['time20']['simple']['conservative_lower']=0.
        self.record['decision'].update(proposed=None,eligible=[])
        self.assertEqual(evaluate('r20',self.plan,self.record),({'time20':['adjusted_lower']},None))

    def test_ablation_cannot_become_the_sole_candidate(self):
        self.plan['alternatives']=['free20']
        with self.assertRaisesRegex(ValueError,'single candidate identity'):
            evaluate('r20',self.plan,self.record)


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


    def test_only_prospective_result_can_be_selected(self):
        from .control_roster import plan_outputs
        for name,count in [('r17',29),('r18',35),('r20',40)]:
            for arm,plan in plan_outputs(name).items():
                self.assertEqual(len(plan['direct_outputs']),count)
                self.assertEqual(plan['routed'],139)
                self.assertEqual(plan['evaluated_policies'],plan['comparators']+1)
                self.assertIn(arm,plan['direct_outputs'])
                self.assertEqual(plan['intermediate_only'],[])

    def test_crossed_and_direct_arms_remain_separate(self):
        from .control_roster import registry
        for name,n in [('r17',169),('r18',174),('r20',179)]:
            direct,routes,protocol=registry(name)
            self.assertEqual(len(routes),139)
            self.assertTrue(direct.isdisjoint(routes))
            self.assertEqual(len(direct)+len(routes),n)
            self.assertTrue(set(protocol['alternatives'])<=direct)
            self.assertEqual(len(protocol['control_names'])+len(protocol['alternatives']),n)


if __name__=='__main__':
    unittest.main()
