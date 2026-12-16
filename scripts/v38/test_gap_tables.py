"""Check the draft fragments with test receipts, independent of submissions and credentials."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from . import gap_tables as tables
from .common import read
from .test_r33_recovery import fixture, job


class Fragments(unittest.TestCase):
    def setUp(self):
        self.spec = read(job.REGISTRATION)
        self.data = fixture(self.spec)

    def test_presentation(self):
        rows, macros = tables.format_gaps(self.data)
        self.assertEqual(len(rows.splitlines()),4)
        self.assertIn('9970 & 20',rows)
        self.assertIn(r'\textemdash',rows)
        self.assertEqual(macros['scRematchUnavailable'],'30')
        self.assertEqual(macros['scRematchReversals'],'100')
        self.assertEqual(macros['scRematchLosses'],'200')

    def test_inconsistent_metadata(self):
        for path in (('decomposition','support_lost'),('decomposition','losses'),
                     ('decomposition','reversals'),('cases','M','nonpositive')):
            data = deepcopy(self.data)
            ref = data
            for k in path[:-1]:
                ref = ref[k]
            ref[path[-1]] += 1
            with self.assertRaises(ValueError):
                tables.format_gaps(data)

    def test_incomplete_review(self):
        with patch.object(tables,'review_hash',side_effect=ValueError('review missing')):
            with self.assertRaisesRegex(ValueError,'review missing'):
                tables.reviewed(lambda *_: self.fail('must check review first'),{})

    def test_different_estimands(self):
        self.data['cases']['M']['bca95'] = None
        rows, _ = tables.format_gaps(self.data)
        self.assertIn(r'\textemdash',rows.splitlines()[-1])
        self.data['cases']['E']['bca95'] = [-1,1]
        with self.assertRaises(ValueError):
            tables.format_gaps(self.data)
