"""Test report wiring with the registered names and entirely invented values."""
import csv
import io
import unittest
from unittest.mock import patch

from .common import R, read
from . import followup_tables as tables


def fixture(tag):
    cfg = read(R.parent/tag/'protocol.json')
    arm, = cfg['alternatives']
    focus = (*tables.REFERENCES, *cfg['renders'])
    systems = {k: dict(pq=0., ssim=0.) for k in cfg['control_names']+[arm]}
    gates = {k: dict(passed=False, violations=[]) for k in focus}
    for key in focus:
        systems[key].update(kl1000=0., fad_clap=0.)
    pair = {k:dict(estimate=0., valid_draws=10000, ci95=[-.1,.1]) for k in tables.METRICS}
    pair['fad_clap']['paired_percentile_ci95'] = [-.2,.3]
    missing = dict(estimate=None, mixture=None, valid_draws=0, undefined=10000,
                   supported=False, conservative_lower=-2., conditional_ci95=None)
    q = dict(estimate=0., mixture=dict(left='A0', right='M0', prob_right=.7),
             valid_draws=9500, undefined=500, supported=True,
             conservative_lower=-2., conditional_ci95=[-.01,.02])
    data = dict(systems=systems, gates=gates, draws=10000, matched={arm:dict(simple=q)},
                historical_comparison={arm:missing.copy()}, m1_comparison={arm:missing.copy()},
                paired_contrasts={arm+'_minus_'+k:pair for k in focus[:-1]})
    return cfg, data, q


class FollowupTables(unittest.TestCase):
    def test_rosters_roles_and_missing_historical_fields(self):
        for tag, count in (('r29',193),('r31',202)):
            spec, data, _ = fixture(tag)
            out = tables.format_panel(spec,data)
            rows = list(csv.DictReader(io.StringIO(out[tag+'_policies.csv'])))
            self.assertEqual(len(rows), count)
            self.assertTrue(all(None not in row and None not in row.values() for row in rows))
            candidate, = (r for r in rows if r['role']=='candidate')
            self.assertEqual(candidate['system'], spec['alternatives'][0])
            self.assertEqual([r['system'] for r in rows if r['role']=='ablation'], sorted(spec['renders'][:-1]))
            old, = (r for r in rows if r['system']=='X')
            self.assertEqual([old[k] for k in ('kl1000','fad_clap','absolute_pass','matched_ssim')], ['']*4)
            self.assertEqual(candidate['absolute_pass'],'False')
            self.assertEqual(candidate['matched_ssim'],'0.0')
            self.assertEqual(candidate['conditional_low'],'-0.01')
            self.assertEqual(candidate['conservative_lower'],'-2.0')
            self.assertIn(r'\textemdash',out[tag+'_matched.tex'])
            self.assertEqual(len(out[tag+'_absolute.tex'].splitlines()),4+len(spec['renders']))
            lines = out[tag+'_effects.tex'].splitlines()
            self.assertEqual(len(lines),3+len(spec['renders']))
            self.assertTrue(all('[-0.200000, 0.300000]' in row for row in lines))

    def test_missing_point_is_not_a_zero(self):
        spec, data, q = fixture('r31')
        q.update(estimate=None, mixture=None, supported=False)
        out = tables.format_panel(spec,data)
        candidate, = (r for r in csv.DictReader(io.StringIO(out['r31_policies.csv'])) if r['role']=='candidate')
        self.assertEqual(candidate['matched_ssim'],'')
        self.assertEqual(candidate['support'],'9500')
        self.assertEqual(candidate['supported'],'False')
        self.assertEqual(candidate['conditional_low'],'-0.01')

    def test_no_post_hoc_support_or_control(self):
        for change in (dict(mixture=None), dict(estimate=float('nan')), dict(valid_draws=9999),
                       dict(supported=False), dict(conditional_ci95=None), dict(conditional_ci95=[1.,-1.]),
                       dict(mixture=dict(left='project29',right='M0',prob_right=.5))):
            spec, data, q = fixture('r29')
            q.update(change)
            with self.assertRaises(ValueError):
                tables.format_panel(spec,data)
        spec, data, _ = fixture('r29')
        data['paired_contrasts']['project29_minus_A0']['fad_clap']['paired_percentile_ci95'] = None
        with self.assertRaises(ValueError):
            tables.format_panel(spec,data)

    def test_no_open_before_review(self):
        with patch.object(tables,'git',return_value=b''), patch.object(tables,'trace') as trace:
            with self.assertRaises(ValueError):
                tables.committed_panel('r29')
            trace.assert_not_called()
