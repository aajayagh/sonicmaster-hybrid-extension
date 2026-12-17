"""Test report wiring with the registered names and entirely invented values."""
import copy
import csv
import io
import unittest
from unittest.mock import patch

from .common import R, read
from . import followup_tables as tables


def fixture(tag):
    cfg = read(R.parent/tag/'protocol.json')
    arm, = cfg['alternatives']
    extra = ('free29',) if tag in ('r32','r34') else ()
    focus = (*tables.REFERENCES, *extra, *cfg['renders'])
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
    if tag=='r32':
        keys = ('ipd','width','covariance','peak_change','residual')
        names = ('free29',*cfg['renders'])
        summaries = {k:dict(means=dict.fromkeys(keys,.5),weightless=2,clipped=0) for k in names}
        contrasts = {arm:{k:dict(estimate=0.,ci95=[-.1,.1],valid_draws=10000,
                              omissions=80,omit_min=-.2,omit_max=.2) for k in keys} for arm in names[:-1]}
        data['diagnostics'] = dict(arms=summaries,common_minus=contrasts)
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

    def test_fixed_reference_and_descriptive_endpoints(self):
        spec, data, _ = fixture('r32')
        out = tables.format_panel(spec,data)
        rows = list(csv.DictReader(io.StringIO(out['r32_diagnostics.csv'])))
        self.assertEqual(len(rows),15)
        self.assertEqual(len({(r['metric'],r['comparator']) for r in rows}),15)
        self.assertTrue(all(r['zero_weight_clips']=='2' for r in rows))
        self.assertIn('free29 & ',out['r32_effects.tex'])
        self.assertIn('free29 & ',out['r32_absolute.tex'])
        self.assertEqual(len(out['r32_effects.tex'].splitlines()),7)
        policies = list(csv.DictReader(io.StringIO(out['r32_policies.csv'])))
        self.assertEqual(len(policies),205)
        self.assertEqual([r['system'] for r in policies if r['role']=='candidate'],['common32'])
        self.assertEqual([r['role'] for r in policies if r['system']=='free29'],['historical'])
        base = data['diagnostics']['common_minus']['free29']['ipd']
        base['ci95'] = None
        missing = tables.format_panel(spec,data)['r32_diagnostics.csv']
        first = next(csv.DictReader(io.StringIO(missing)))
        self.assertEqual((first['low'],first['high']),('',''))
        for change in (dict(omissions=79),dict(valid_draws=9999),dict(estimate=.125),
                       dict(ci95=[1.,-1.]),dict(omit_min=float('nan'))):
            bad = copy.deepcopy(data)
            bad['diagnostics']['common_minus']['free29']['ipd'].update(change)
            with self.assertRaises(ValueError):
                tables.format_panel(spec,bad)
        data['diagnostics']['arms']['free29']['weightless'] = 0
        with self.assertRaises(ValueError):
            tables.format_panel(spec,data)

    def test_phase_receipts_pin_the_two_reviewed_predecessors(self):
        spec, data, _ = fixture('r32')
        hist, sources, records = {}, {}, {}
        sources['r29','x_reference'] = ('','',spec['parent']['r29']['x_reference'])
        for run in ('r29','r31'):
            cfg, _, _ = fixture(run)
            records[run,'protocol'] = cfg
            records[run,'receipts'] = dict(stage=dict(manifest=run+'-manifest'))
            records[run,'result'] = dict(technical=dict(manifest=run+'-manifest'),
                                         systems=dict(free29=dict(data['systems']['free29'])))
            h = dict(protocol=spec['parent'][run]['protocol'],result=run+'-result',receipts=run+'-receipts')
            sources.update({(run,k):('','',v) for k,v in h.items()})
            hist[run] = dict(h,manifest=run+'-manifest',review=run+'-review')
        source = dict(prior=hist,network=spec['inputs']['fitboth'],fixed_exports='f'*64)
        rec = dict(prior=hist,network=source['network'],jobs=[dict(source=source)])
        data['technical'] = copy.deepcopy(source)
        with patch.object(tables,'trace'), patch.object(tables,'review_hash',side_effect=lambda k:k+'-review'), \
             patch.object(tables,'committed',side_effect=lambda k,f:records[k,f]), \
             patch.dict(tables.SOURCES,sources):
            tables.phase_history(spec,data,rec)
            for name in ('r29','r31'):
                with patch.dict(records[name,'protocol']['inputs']['history'],order='changed'):
                    with self.assertRaises(ValueError):
                        tables.phase_history(spec,data,rec)
            with patch.dict(records['r31','protocol']['inputs'],order='changed'):
                with self.assertRaises(ValueError):
                    tables.phase_history(spec,data,rec)
            for run in ('r29','r31'):
                for key in ('manifest','result','review','receipts','protocol'):
                    modified = copy.deepcopy(data)
                    modified['technical']['prior'][run][key] = 'new'
                    other = copy.deepcopy(rec)
                    other['prior'] = other['jobs'][-1]['source']['prior'] = modified['technical']['prior']
                    with self.assertRaises(ValueError):
                        tables.phase_history(spec,modified,other)
            data['systems']['free29']['fad_clap'] += 1.
            with self.assertRaises(ValueError):
                tables.phase_history(spec,data,rec)

    def test_no_open_before_review(self):
        with patch.object(tables,'git',return_value=b''), patch.object(tables,'trace') as trace:
            for name in ('r29','r31','r32'):
                with self.assertRaises(ValueError):
                    tables.committed_panel(name)
            trace.assert_not_called()
