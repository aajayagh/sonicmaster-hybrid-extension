"""Mock values only. No R32 output, music, bootstrap or synthesis on the host."""
import unittest
from .phase_tables import describe
from .test_followup_tables import fixture


def stub(zero,upper,passed=False):
    cfg, data, q = fixture('r32')
    arm, = cfg['alternatives']
    eligible = [arm] if passed else []
    data.update(sources=80, clips=560, seed=42, decision=dict(status='review_required',
                proposed=arm if passed else None,eligible=eligible))
    data['gates'][arm]['passed'] = passed
    if passed:
        q.update(valid_draws=10000,undefined=0,estimate=.001,conservative_lower=.0005,
                 conditional_ci95=[.0005,.0015])
    diag = data['diagnostics']
    for row in diag['arms'].values():
        row['weightless'] = zero
    diag['arms']['free29']['means']['ipd'] = .55
    diag['common_minus']['free29']['ipd'].update(estimate=-.05,ci95=[-.08,upper])
    return cfg,data


class PhaseNarrative(unittest.TestCase):
    def test_strict_unrounded_bound_and_all_clips(self):
        for zero,hi,outcome in [(0,-1.e-9,1),(0,0.,0),(0,.02,0),(1,-.01,0)]:
            vals,rows = describe(*stub(zero,hi))
            self.assertEqual(vals['PhaseLowerCost'],outcome)
            self.assertEqual(vals['PhaseEligible'],0)
            self.assertEqual([r.split(' ')[0] for r in rows.splitlines()],
                             ['free29','mirror32','separate32'])

    def test_eligibility_does_not_require_lower_phase_cost(self):
        values,_ = describe(*stub(1,.1,True))
        self.assertEqual((values['PhaseLowerCost'],values['PhaseEligible']),(0,1))

    def test_bad_receipt_or_bad_direction(self):
        for fault in ('role','count','missing','selection','sign','negative','seed'):
            cfg,data = stub(0,-.02)
            diag = data['diagnostics']
            contrast = diag['common_minus']['free29']['ipd']
            if fault=='role':
                cfg['alternatives'] = ['mirror32']
            elif fault=='count':
                diag['arms']['separate32']['weightless'] = 1
            elif fault=='missing':
                contrast['ci95'] = None
            elif fault=='selection':
                data['decision']['proposed'] = 'common32'
            elif fault=='sign':
                contrast['estimate'] = .05
            elif fault=='negative':
                diag['arms']['mirror32']['clipped'] = -1
            else:
                data['seed'] = 7
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                describe(cfg,data)
