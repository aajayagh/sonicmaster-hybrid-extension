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

    def test_prose(self):
        for k in 'DF':
            self.data['cases'][k].update(percentile95=[.01,1],bca95=[.02,1])
        self.data['decomposition']['reasons'].update(retuned=0,reoptimized=70)
        tables.check_interpretation(self.data)
        for section,code,k,v,why in [('diagnostic','D_pq','support',9999,'PQ difference'),
                                    ('diagnostic','F_pq','percentile95',None,'PQ difference'),
                                    ('cases','D','bca95',None,'interval interpretation'),
                                    ('cases','F','percentile95',[-1,1],'interval interpretation'),
                                    ('cases','M','bca95',[.1,1],'interval interpretation'),
                                    ('decomposition','reasons','retuned',1,'feasibility narrative')]:
            with self.subTest(code=code,k=k):
                data = deepcopy(self.data)
                data[section][code][k] = v
                with self.assertRaisesRegex(ValueError,why):
                    tables.check_interpretation(data)
