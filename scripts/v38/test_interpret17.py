"""Control flow only. Constructed interval cases have no relationship to unfinished runs."""
import copy
import unittest
from .interpret17 import assessments


class Interpretation(unittest.TestCase):
    def setUp(self):
        def row(span):
            return dict(ci95=span,valid_draws=10000,omissions=47)
        terms=dict(excess_loss=row([1,2]),raw_f_minus_p=row([-2,-1]),b100k5_error_vs_g=row([-2,-1]))
        self.item=dict(version='r17',technical=dict(passed=True),
            spatial={'stereo':dict(sources=47,clips=81,summaries=terms)},
            paired_contrasts={'e100k5_minus_b100k5':{'ssim':row([1,2])}},
            decision={'eligible':[],'proposed':None})

    def test_diagnostic_cannot_promote(self):
        stored=copy.deepcopy(self.item)
        actual=assessments(self.item)
        self.assertTrue(actual['consistent_with_cancellation'])
        self.assertFalse(actual['power_pooling_support'])
        self.assertEqual(self.item,stored)

    def test_all_three_strict_signs(self):
        for key in self.item['spatial']['stereo']['summaries']:
            for span in (None,[0,1],[-1,0],[-1,1]):
                local=copy.deepcopy(self.item)
                local['spatial']['stereo']['summaries'][key]['ci95']=span
                with self.subTest(key=key,span=span):
                    self.assertFalse(assessments(local)['consistent_with_cancellation'])

    def test_paired_power_needs_both_conditions(self):
        self.item['decision']['eligible']=['e100k5']
        self.assertTrue(assessments(self.item)['power_pooling_support'])
        self.item['paired_contrasts']['e100k5_minus_b100k5']['ssim']['ci95']=[0,1]
        self.assertFalse(assessments(self.item)['power_pooling_support'])

    def test_all_clips_cannot_replace_the_stereo_cohort(self):
        self.item['spatial']['stereo'].update(sources=80,clips=560)
        with self.assertRaises(ValueError):
            assessments(self.item)


if __name__=='__main__':
    unittest.main()
