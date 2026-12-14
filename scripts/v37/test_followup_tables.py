"""Review-table fixtures use existing metadata and never generate research measurements."""
import unittest
from copy import deepcopy

from .build_val import R
from .followup_tables import (
    ARM_NAMES,
    diagnostics,
    extract,
    independent_roster,
    stability,
)
from .roster import registered
from .verify_panel import OVERRIDE, load


class ReviewTables(unittest.TestCase):
    def test_keep_signed_effects_and_w2_center(self):
        d = load(R/'c3b_A1_selection.json')
        scores, effects, guards = extract(d, 'fixture', 'test')
        self.assertEqual(len(scores), 54)
        self.assertEqual(len(guards), 120)
        name = OVERRIDE + '_minus_A0'
        row, = [r for r in effects if (r['group'], r['contrast'], r['metric']) == ('all', name, 'fad_clap')]
        expected = d['groups']['all']['paired_contrasts'][name]['fad_clap']
        self.assertEqual(row['jackknife_center'], expected['jackknife_estimate'])
        self.assertEqual(row['estimate'], expected['estimate'])
        self.assertEqual([row['low95'], row['high95']], expected['ci95'])
        self.assertTrue(all(r['reverb_msd'] is None for r in scores if r['group'] != 'reverb'))

    def test_empty_guard_has_no_verdict(self):
        empty = {'sources': 0, 'n': 0, 'eligible': False}
        data = {'groups': {}, 'guards': {'M0_blind': {'attributes': {'vocal': empty}}}}
        _, _, rows = extract(data, 'blind', 'test')
        self.assertEqual(rows[0]['teacher'], 'A0_blind')
        self.assertIsNone(rows[0]['guard'])
        self.assertIsNone(rows[0]['violated'])
        self.assertFalse(rows[0]['eligible'])
        empty['violated'] = False
        with self.assertRaises(ValueError):
            extract(data, 'blind', 'test')

    def test_c5_quantiles_are_separate_from_the_mean_interval(self):
        effect = {'estimate': .2, 'ci95': [.1, .4], 'method': 'paired source BCa', 'valid_draws': 10000}
        group = {'sources': 17, 'clips': 17, 'seed': 42, 'draws': 10000,
                 'systems': {}, 'paired_contrasts': {},
                 'diagnostics': {'gate_one': {'mean': effect, 'p10_p50_p90': [.01, .15, .5]}}}
        tables = diagnostics({'groups': {'real': group}}, 'c5', 'test')
        row, = tables['diagnostics']
        self.assertEqual([row[k] for k in ('mean', 'low95', 'high95', 'p10', 'p50', 'p90')],
                         [.2, .1, .4, .01, .15, .5])
        self.assertEqual(row['report_sha256'], 'test')

    def test_unavailable_seam_differs_from_zero(self):
        zero = {'estimate': 0., 'ci95': None, 'method': 'paired source BCa', 'valid_draws': 10000}
        signals = {'teacher': None, 'output': zero, 'output_minus_teacher': None}
        paired = {'sources': 10, 'seams': {'20s/phase_distance/p95': signals}}
        tables = diagnostics({'rows': [], 'paired': paired}, 'long', 'test')
        teacher, output, difference = tables['seams']
        self.assertIsNone(teacher['estimate'])
        self.assertEqual(output['estimate'], 0.)
        self.assertEqual(output['quantile'], 'p95')
        self.assertIsNone(difference['estimate'])
        self.assertIsNone(difference['valid_draws'])

    def test_seed_stability_retains_original_order_and_reported_sd(self):
        seeds = ['20261201', '20261202', '20261203']
        data = {'deployment_seed': 20261201, 'systems': seeds, 'groups': {}, 'by_group': {}}
        for label, n, m in [('all', 80, 560), ('reverb', 79, 214)]:
            keys = ['pq', 'ssim', 'kl1000', 'fad_clap']
            if label == 'reverb':
                keys.append('reverb_msd')
            arms = {arm: dict.fromkeys(keys, value)
                    for arm, value in zip(['A0', *seeds], [.9, .4, .2, .3], strict=True)}
            data['groups'][label] = {'sources': n, 'clips': m, 'systems': arms}
            data['by_group'][label] = {k: {'mean': .3, 'sd': .1} for k in keys}
        rows = stability(data, 'fixture')
        self.assertEqual(len(rows), 9)
        self.assertEqual([rows[0]['seed_' + s] for s in seeds], [.4, .2, .3])
        self.assertEqual([rows[0][k] for k in ('A0', 'mean_three_seeds', 'sample_sd_three_seeds')], [.9, .3, .1])
        self.assertEqual((rows[-1]['metric'], rows[-1]['sources'], rows[-1]['clips']), ('reverb_msd', 79, 214))
        with self.assertRaisesRegex(ValueError, 'seed order'):
            stability({**data, 'systems': seeds[::-1]}, 'fixture')
        data['by_group']['all']['pq']['mean'] = .5
        with self.assertRaisesRegex(ValueError, 'outside'):
            stability(data, 'fixture')

    def test_roster_drift(self):
        rows = registered('independent', R/'external', None)
        tags = set(load(R/'c3b_A1_selection.json')['guards'][OVERRIDE]['attributes'])
        rev = {'small', 'big', 'real', 'mix'}
        groups = {name: [] for name in ('all', 'single', 'double', 'triple', 'reverb', 'non_reverb')}
        tagged = {tag: [] for tag in tags}
        for row in rows:
            src, labels = row['source_id'], row['degradations']
            groups['all'].append(src)
            groups[('single', 'double', 'triple')[len(labels)-1]].append(src)
            groups['reverb' if rev.intersection(labels) else 'non_reverb'].append(src)
            for tag in tags.intersection(labels):
                tagged[tag].append(src)
        fields = {name: {'sources': len(set(ids)), 'clips': len(ids), 'systems': dict.fromkeys(ARM_NAMES),
                         'paired_contrasts': dict.fromkeys(('candidate_minus_A0', 'base_ctf_minus_A0',
                                                            'candidate_minus_base_ctf'))}
                  for name, ids in groups.items()}
        attrs = {tag: {'n': len(ids), 'sources': len(set(ids)), 'leave_source_out': dict.fromkeys(ids),
                       'eligible': len(ids) >= 10, 'guard': 0. if ids else None}
                 for tag, ids in tagged.items()}
        guard = {'attributes': attrs, 'violations': []}
        data = {'groups': fields, 'guards': {'candidate': guard, 'base_ctf': deepcopy(guard)}}
        independent_roster(rows, data, tags)
        self.assertEqual(attrs['vocal']['n'], 0)
        with self.assertRaises(ValueError):
            independent_roster(rows[:-1], data, tags)
        attrs['clip']['leave_source_out'].popitem()
        with self.assertRaises(ValueError):
            independent_roster(rows, data, tags)
