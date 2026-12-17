"""R36 publishing decisions on synthetic values only, including an unresolved predecessor."""
import csv
import io
import unittest
from unittest.mock import patch

from . import agreement_tables as tables
from .common import read
from .make_tables import FOLLOWUPS
from .round35 import RUN
from .test_audit36 import example
from .verify_paper import panel_package


class AgreementTables(unittest.TestCase):
    def test_all_policies_and_diagnostics(self):
        cfg,data,rec=example()
        v,files=tables.describe(cfg,data,rec)
        self.assertEqual((v['AgreementHistory'],v['AgreementControls']),(211,212))
        self.assertEqual((v['AgreementWindow'],v['AgreementNodes']),(2048,2581))
        self.assertEqual((v['AgreementZero'],v['AgreementSilent']),('20','5'))
        for name,n in (('absolute',7),('effects',6),('matched',3),('agreement',2)):
            self.assertEqual(len(files['r36_'+name+'.tex'].splitlines()),n)
        rows=list(csv.DictReader(io.StringIO(files['r36_policies.csv'])))
        self.assertEqual(len(rows),213)
        self.assertEqual([r['system'] for r in rows if r['role']=='candidate'],['agree36'])
        self.assertEqual([r['system'] for r in rows if r['role']=='ablation'],['uniform36'])
        self.assertEqual([r['role'] for r in rows if r['system']=='share35'],['historical'])
        diag=list(csv.DictReader(io.StringIO(files['r36_diagnostics.csv'])))
        self.assertEqual(len(diag),6)
        self.assertEqual({(d['comparator'],d['metric']) for d in diag},
                         {(k,v) for k in tables.CONTROLS for v in tables.MEASURES})

    def test_anonymous_archive_rejects_an_incomplete_agreement_panel(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from .build_paper import agreement_package
        _,files=tables.describe(*example())
        tex=''.join(r'\datarows{r36_'+k+'}' for k in ('absolute','matched','effects','agreement'))
        tex+=''.join(r'\scAgreement'+k+'{}' for k in
                     ('Both','Added','Neither','Higher','Reversed','Boundary','Bound','Pairs'))
        with TemporaryDirectory() as tmp:
            gen=Path(tmp)
            for name,content in files.items():
                (gen/name).write_text(content)
            self.assertEqual(agreement_package(gen,tex),{'r36_policies.csv','r36_diagnostics.csv'})
            for bad in (tex+tex,tex.replace('Pairs','Counts'),tex.replace('r36_effects','r35_effects')):
                with self.assertRaises(AssertionError):
                    agreement_package(gen,bad)
            for name,edit in (('r36_policies.csv',lambda s:s.replace('ablation','candidate')),
                              ('r36_policies.csv',lambda s:s.replace('uniform36','share35')),
                              ('r36_diagnostics.csv',lambda s:s.replace('width','nrmse')),
                              ('r36_agreement.tex',lambda s:s+s)):
                with self.subTest(file=name):
                    content=files[name]
                    (gen/name).write_text(edit(content))
                    with self.assertRaises(AssertionError):
                        agreement_package(gen,tex)
                    (gen/name).write_text(content)

    def test_strict_unrounded_upper_bound(self):
        cfg,data,rec=example()
        d=data['diagnostics']
        for name in tables.CONTROLS:
            d['arms'][name]['means']['nrmse']=.002
            row=d['agree_minus'][name]['nrmse']
            row.update(estimate=-.002,ci95=[-.01,-.001])
        for end,ok in ((1e-10,0),(0.,0),(-1e-10,1)):
            row['ci95'][1]=end
            v,_=tables.describe(cfg,data,rec)
            self.assertEqual(v['AgreementHelpful'],ok)
            self.assertEqual(v['AgreementEligible'],0)
        row['estimate']=.002
        with self.assertRaisesRegex(ValueError,'difference'):
            tables.describe(cfg,data,rec)

    def test_energy_counts_and_alignment(self):
        cfg,data,rec=example()
        d=data['diagnostics']
        q=d['arms']['uniform36']
        for field,key,new in ((d,'energy_pairs',559),(d,'maximum_energy_error',1.01e-10),
                              (q,'worst_budget',1.01e-10),(q['counts'],'zero',21),
                              (q['controller'],'variation',.101),(q,'clipped',-1),
                              (d['agree_minus']['free29']['width'],'omissions',79),
                              (cfg,'method',cfg['method'].replace('512','256'))):
            old=field[key]
            field[key]=new
            with self.subTest(key=key),self.assertRaises(ValueError):
                tables.describe(cfg,data,rec)
            field[key]=old

    def test_support_gain_is_distinct_from_reversal(self):
        cfg,data,rec=example()
        old=data['historical_comparison']['agree36']
        old.update(estimate=None,mixture=None,valid_draws=9000,undefined=1000,supported=False)
        data['diagnostics']['support_audit'].update(both=9000,added=1000,higher=75,reversed=25,boundary=7)
        v,f=tables.describe(cfg,data,rec)
        self.assertEqual(v['AgreementOldGap'],r'\textemdash')
        self.assertEqual((v['AgreementAdded'],v['AgreementReversed']),(1000,25))
        self.assertIn(r'Historical & \textemdash',f['r36_matched.tex'])
        old['leave_source_out']['2']=-.1
        with self.assertRaisesRegex(ValueError,'omission'):
            tables.describe(cfg,data,rec)

    def test_package_contract(self):
        self.assertEqual(FOLLOWUPS['r36'],(*FOLLOWUPS['r35'],'r36'))
        raw=''.join(r'\datarows{r36_'+k+'}' for k in ('absolute','matched','effects','agreement'))
        names=['r36_policies.csv','r36_diagnostics.csv']
        panel_package(raw,names,'r36','agreement')
        for tex,files in ((raw,names[:1]),(raw+raw,names),('',names),(raw,[])):
            with self.assertRaises(ValueError):
                panel_package(tex,files,'r36','agreement')

    def test_count_r35_exactly_once_and_retain_both_decisions(self):
        cfg,data,rec=example()
        before=dict(LedgerOpen=0,LedgerRegistered=220,FullCount=46,FullAbsolute=29,FullAbove=5,
                    FullAnalyzed=200,BalanceEligible=0)
        parent=read(RUN/'protocol.json')
        fixture=dict(protocol=cfg,result=data,receipts=rec,guard_changes={})
        def load(run,key):
            return parent if run=='r35' else fixture[key]
        with patch.multiple(tables,history=lambda *a:None,review_hash=lambda *a:None,trace=lambda *a:None):
            for pri in (0,1):
                for first,second in ((0,0),(1,0),(0,1),(1,1)):
                    m=dict(before,BalanceEligible=pri,FullAbsolute=29+pri,FullAbove=5+pri)
                    data['gates']['agree36']['passed']=bool(first)
                    data['matched']['agree36']['simple']['conservative_lower']=.000000001 if second else 0.
                    ok=first and second
                    data['decision'].update(proposed='agree36' if ok else None,eligible=['agree36'] if ok else [])
                    tables.append(m,load,{})
                    self.assertEqual((m['BalanceEligible'],m['AgreementEligible']),(pri,ok))
                    self.assertEqual((m['FullCount'],m['FullAnalyzed'],m['LedgerRegistered']),(47,202,222))
                    self.assertEqual((m['FullAbsolute'],m['FullAbove']),(29+pri+first,5+pri+second))
                    with self.assertRaisesRegex(ValueError,'precede'):
                        tables.append(m,load,{})
            for k in (45,47):
                with self.assertRaisesRegex(ValueError,'precede'):
                    tables.append(dict(before,FullCount=k),load,{})
            cfg['counting']['prior_adjudicated_candidates']=46
            with self.assertRaisesRegex(ValueError,'precede'):
                tables.append(before.copy(),load,{})
