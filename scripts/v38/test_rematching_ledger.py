"""Check that a retrospective paper section cannot change the decision count."""
import unittest
from unittest.mock import patch

from . import gap_tables, make_tables


class RematchingLedger(unittest.TestCase):
    def setUp(self):
        self.macros = dict(FullCount=2, ShapeControls=4, LedgerRegistered=13, LedgerOpen=1)
        self.phase = dict(prior_registered=13,registered=16,new_controls=2,new_candidates=1,
                          new_variants=3,prior_adjudicated_candidates=2)
        self.diagnostic = dict(alternatives=[],counting=dict(new_variants=0,controls=4))

    def generate(self, key='scRematchExample'):
        def records(tag,stem):
            self.assertEqual(stem,'protocol')
            return {'r32':dict(counting=self.phase),'r33':self.diagnostic}[tag]
        with patch.object(make_tables,'committed',side_effect=records) as reader, \
             patch.object(gap_tables,'reviewed',return_value=('table',{key:'6'})) as reviewed:
            out = make_tables.rematching_comparison(self.macros)
            reviewed.assert_called_once_with(load=reader,ledger=make_tables.SOURCES)
            return out

    def test_ledger_and_single_prefix(self):
        self.assertEqual(self.generate(),{'r33_rematch.tex':'table'})
        self.assertEqual(self.macros,dict(FullCount=2,ShapeControls=4,LedgerRegistered=16,
                                          LedgerOpen=4,RematchExample='6'))

    def test_changed_counting(self):
        for k in self.phase:
            with self.subTest(k=k):
                with patch.dict(self.phase,{k:self.phase[k]+1}), self.assertRaises(AssertionError):
                    self.generate()

    def test_new_candidate_or_control(self):
        self.diagnostic['alternatives'] = ['extra']
        with self.assertRaises(AssertionError):
            self.generate()
        self.diagnostic['alternatives'].clear()
        self.diagnostic['counting']['new_variants'] = 1
        with self.assertRaises(AssertionError):
            self.generate()

    def test_key_collision_or_wrong_prefix(self):
        self.macros['RematchExample']='already present'
        for key in ('scRematchExample','scFullCount','RematchExample'):
            with self.assertRaises(AssertionError):
                self.generate(key)
