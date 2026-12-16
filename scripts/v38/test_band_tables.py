"""Test the interpretation and source ledger using committed measurements only."""
import copy
import unittest

from . import band_tables as band, make_tables as paper


class BandPaper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = [paper.committed('r29', k) for k in ('protocol','result','receipts','guard_changes')]

    def test_numbers(self):
        spec,data,rec,changes = self.pair
        result = band.numbers(*self.pair)
        self.assertEqual(result['BandControls'],len(spec['control_names']))
        self.assertEqual(result['BandClipN'],data['guards']['project29']['clip']['n'])
        self.assertEqual(result['BandBound'],paper.fmt(data['matched']['project29']['simple']['conservative_lower'],6))

    def test_reject_stale_text(self):
        for key in ('clip','weights','flip','covariance','drift','lower'):
            spec,data,rec,changes = copy.deepcopy(self.pair)
            q = data['matched']['project29']['simple']
            if key=='clip':
                data['gates']['project29']['violations']=[]
            elif key=='weights':
                q['mixture']['left']='h100k5'
            elif key=='flip':
                changes['changes'][0]['omission']=0.1
            elif key=='lower':
                q['conservative_lower']=0
            else:
                data['spatial']['contrasts']['free29'][key]['ci95']=[-.001,.001]
            with self.subTest(key=key),self.assertRaises(ValueError):
                band.numbers(spec,data,rec,changes)

    def test_binding(self):
        macros=dict(FullCount=0,FullAbove=0,FullAbsolute=0,FullAnalyzed=0,LedgerOpen=3)
        files = band.append(macros,paper.committed,paper.SOURCES)
        self.assertEqual(set(files),{'r29_absolute.tex','r29_effects.tex','r29_matched.tex','r29_policies.csv'})
        self.assertEqual([macros[k] for k in ('FullCount','FullAbove','FullAbsolute','FullAnalyzed','LedgerOpen')],
                         [1,1,0,3,0])
        self.assertIn(('primary_reduction','transport'),paper.SOURCES)
        self.assertIn(('r29','guard_changes'),paper.SOURCES)
        with self.assertRaises(ValueError):
            band.append(macros,paper.committed,paper.SOURCES)

    def test_no_out_of_order_panel(self):
        with self.assertRaises(AssertionError):
            paper.generate(['r23'],('r29',))
