"""Guard the distinction between point gaps, support and simultaneous lower bounds."""
import copy
import csv
import hashlib
import io
import json
import unittest

from . import common_tables as paper


class CommonControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = paper.DATA/'r30'
        cls.cfg = json.loads((base/'protocol.json').read_bytes())
        raw = (base/'result.json').read_bytes()
        proof = json.loads((base/'receipt.json').read_bytes())['proof']
        if hashlib.sha256(raw).hexdigest()!=proof['payload']:
            raise ValueError('R30 proof')
        cls.data = json.loads(raw)
        cls.original = (base/'projection.csv').read_bytes()

    def test_unrounded(self):
        raw = paper.export(self.data)
        self.assertEqual(self.original,raw)
        rows = list(csv.DictReader(io.StringIO(raw.decode())))
        self.assertEqual(len(rows),126)
        self.assertTrue(all((x['upper']=='')==(x['guaranteed']=='False') for x in rows))
        self.assertTrue(all(x['undefined_omissions']=='0' for x in rows))

    def test_interpretation(self):
        files,values = paper.summarize(self.cfg,self.data)
        self.assertEqual(len(files['r30_focus.tex'].splitlines()),6)
        self.assertEqual(len(files['r30_summary.tex'].splitlines()),3)
        self.assertEqual([values['Common'+k] for k in ('Positive','Negative','Matched','Uncertain')],
                         [3,22,30,12])
        self.assertEqual(values['CommonCandidates'],values['CommonMatched']+values['CommonUncertain'])
        self.assertEqual([values['Common'+k] for k in
                         ('IntervalPrior','IntervalAll','MedianPrior','MedianAll')],
                         ['0.002747','-0.001233','0.003340','-0.002426'])

    def test_stale_claims_and_unsupported_rows(self):
        for field in ('support','reason','omission','controls','missing','decision','upper'):
            modified = copy.deepcopy(self.data)
            row = next(x for x in modified['cases'] if x['arm']=='h100k5')
            if field=='support':
                row['common']['region']['guaranteed']=False
            elif field=='reason':
                modified['reasons'][row['arm']]='support'
            elif field=='omission':
                row['common']['omit'].pop()
            elif field=='controls':
                row['counts'][2]-=1
            elif field=='missing':
                modified['cases'].pop()
            elif field=='decision':
                modified['decision']['proposed']='h100k5'
            else:
                row['common']['region']['upper']=0.1
            with self.subTest(field=field),self.assertRaises(ValueError):
                paper.summarize(self.cfg,modified)
