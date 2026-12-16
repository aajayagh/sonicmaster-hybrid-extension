"""Check the recorded signed-difference failure and prevent publication of stale conclusions."""
import copy
import hashlib
import json
import unittest

from . import signed_tables, make_tables, followup_tables


class SignedComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = make_tables.DATA/'r31'
        cls.args = [json.loads((base/(name+'.json')).read_bytes()) for name in
                    ('protocol','result','receipts','guard_changes')]
        _, _, receipt, guard = cls.args
        if hashlib.sha256((base/'result.json').read_bytes()).hexdigest()!=guard['result'] or (
                guard['result']!=receipt['jobs'][-1]['proof']['payload']):
            raise ValueError('unverified R31')

    def test_inclusion(self):
        spec, data, _, _ = self.args
        self.assertEqual(make_tables.FOLLOWUPS['r31'],('r29','r30','r31'))
        values = signed_tables.numbers(*self.args)
        self.assertEqual(values['SignedControls'],201)
        self.assertEqual(values['SignedHistory'],198)
        self.assertEqual(values['SignedGap'],'-0.001817')
        table = followup_tables.format_panel(spec,data)
        self.assertEqual(len(table['r31_policies.csv'].splitlines()),203)
        self.assertEqual(len(table['r31_effects.tex'].splitlines()),7)

    def test_stale_text(self):
        for case in ('ablation','positive','historical','clip','mix','weight','supported','status'):
            spec,data,rec,guards = copy.deepcopy(self.args)
            q = data['matched']['joint31']['simple']
            if case=='ablation':
                data['paired_contrasts']['joint31_minus_local31']['ssim']['ci95']=[-.1,.2]
            elif case=='positive':
                for f in (q,data['historical_comparison']['joint31']):
                    f['leave_source_out']['0']=0.
            elif case=='historical':
                data['historical_comparison']['joint31']['estimate']=0.
            elif case=='clip':
                guards['changes'][0]['passed_points_if_omitted']=False
            elif case=='mix':
                for f in (q,data['historical_comparison']['joint31']):
                    f['mixture']['left']='A0'
            elif case=='weight':
                rec['jobs'][0]['proof']['payload']='0'*64
            elif case=='supported':
                data['m1_comparison']['joint31']['supported']=True
            else:
                data['decision']['proposed']='joint31'
            with self.subTest(case=case),self.assertRaises(ValueError):
                signed_tables.numbers(spec,data,rec,guards)

    def test_missing_study(self):
        with self.assertRaises(AssertionError):
            make_tables.generate(['r33'],('r29','r31'))
