"""Review-table fixtures use existing metadata and never generate research measurements."""
import unittest
from copy import deepcopy

from .build_val import R
from .followup_tables import ARM_NAMES, extract, independent_roster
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
