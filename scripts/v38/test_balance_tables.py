"""R35 paper plumbing, with synthetic measurements and the registered configuration only."""
import csv
import io
import unittest
from unittest.mock import patch

from . import balance_tables as bt
from .make_tables import FOLLOWUPS
from .test_audit35 import example
from .verify_paper import panel_package


class BalanceTables(unittest.TestCase):
    def test_format_policy_and_diagnostic_columns(self):
        cfg,data,rec=example()
        values,files=bt.describe(cfg,data,rec)
        self.assertEqual(values['BalanceHistory'],208)
        self.assertEqual(values['BalanceControls'],210)
        self.assertEqual(values['BalanceBound'],'-0.010000')
        self.assertEqual(values['BalanceHelpful'],0)
        self.assertEqual(values['BalanceEligible'],0)
        for name,n in (('effects',7),('matched',3),('absolute',8),('balance',3)):
            self.assertEqual(len(files['r35_'+name+'.tex'].splitlines()),n)
        policies=list(csv.DictReader(io.StringIO(files['r35_policies.csv'])))
        self.assertEqual(len(policies),211)
        self.assertEqual([p['system'] for p in policies if p['role']=='candidate'],['share35'])
        diag=list(csv.DictReader(io.StringIO(files['r35_diagnostics.csv'])))
        self.assertEqual(len(diag),9)
        self.assertEqual({(r['comparator'],r['metric']) for r in diag},
                         {(a,b) for a in bt.CONTROLS for b in bt.METRICS})
        for row in diag:
            self.assertEqual(row['comparator_saturated'],'' if row['comparator']=='free29' else '0')
        self.assertIn('[-0.010000, 0.010000]',files['r35_effects.tex'])

    def test_strict_upper_before_rounding_and_only_linear(self):
        cfg,data,rec=example()
        diag=data['diagnostics']
        for arm in bt.CONTROLS:
            diag['arms'][arm]['means']['balance_mae']=.01
            r=diag['share_minus'][arm]['balance_mae']
            r.update(estimate=-.01,ci95=[-.03,-.005])
        for upper,flag in ((0.,0),(-1e-10,1),(1e-10,0)):
            diag['share_minus']['linear35']['balance_mae']['ci95'][1]=upper
            vals,_=bt.describe(cfg,data,rec)
            self.assertEqual(vals['BalanceHelpful'],flag)
            self.assertEqual(vals['BalanceEligible'],0)
        r['estimate']=.01
        with self.assertRaisesRegex(ValueError,'direction'):
            bt.describe(cfg,data,rec)

    def test_shared_and_expanded_domain(self):
        cfg,data,rec=example()
        old=data['historical_comparison'][bt.P]
        old.update(estimate=None,mixture=None,valid_draws=9000,undefined=1000,supported=False)
        data['diagnostics']['support_audit'].update(both=9000,added=1000,higher=75,reversed=25,boundary=7)
        values,files=bt.describe(cfg,data,rec)
        self.assertEqual(values['BalanceOldGap'],r'\textemdash')
        self.assertEqual(values['BalanceHigher'],75)
        self.assertEqual(values['BalanceAdded'],1000)
        self.assertIn(r'Historical & \textemdash',files['r35_matched.tex'])
        old['leave_source_out']['2']=-.1
        with self.assertRaisesRegex(ValueError,'omission'):
            bt.describe(cfg,data,rec)

    def test_pooled_method_is_not_assumed(self):
        row=dict(estimate=-.09,valid_draws=10000,paired_percentile_ci95=[-.13,-.02],
                 method='paired source BCa',ci95=[-.12,-.04])
        values=bt.fad_fields(row,'Balance')
        self.assertEqual(values['BalanceFADInterval'],'[-0.120000, -0.040000]')
        self.assertNotIn('BalanceFADJack',values)
        self.assertEqual(values['BalanceFADMethod'],row['method'])
        other=dict(row,method='paired delete-group jackknife t',groups=20,bca_ci95=None,
                   jackknife_estimate=-.015,ci95=[-.025,-.005])
        v=bt.fad_fields(other,'Agreement')
        self.assertEqual(v['AgreementFADGroups'],20)
        self.assertEqual(v['AgreementFADJack'],'-0.015000')
        self.assertEqual(v['AgreementFADPoint'],'-0.090000')
        self.assertEqual(v['AgreementFADInterval'],v['AgreementFADJackCI'])
        for bad in [dict(row,groups=20),dict(row,ci95=None),dict(other,groups=1),dict(other,method='other'),
                    dict(other,jackknife_estimate=-1),dict(row,valid_draws=9999),dict(row,paired_percentile_ci95=None)]:
            with self.assertRaises(ValueError):
                bt.fad_fields(bad,'Balance')

    def test_fit_has_no_sampling_seed(self):
        cfg,_,rec=example()
        first=rec['jobs'][0]
        early=dict(jobs=[first],gpu_seconds=0,seed=None,fit=first['proof']['payload'],
                   cpu_worker_wall_seconds=first['proof']['elapsed'])
        v=bt.fit_values(cfg,early)
        self.assertEqual((v['BalanceProducts'],v['BalanceFrames']),(16,431))
        for k,value in (('seed',42),('fit','bad'),('gpu_seconds',1)):
            with self.assertRaises(ValueError):
                bt.fit_values(cfg,dict(early,**{k:value}))
        first['proof']['observations_per_band']-=1
        with self.assertRaisesRegex(ValueError,'dimensions'):
            bt.fit_values(cfg,early)

    def test_complete_followup_only(self):
        self.assertEqual(FOLLOWUPS['r35'],(*FOLLOWUPS['r34'],'r35'))
        raw=''.join(r'\datarows{r35_'+k+'}' for k in ('absolute','matched','effects','balance'))
        names=['r35_policies.csv','r35_diagnostics.csv']
        panel_package(raw,names,'r35','balance')
        for tex,files in ((raw,names[:1]),(raw+raw,names),('',names),(raw,[])):
            with self.assertRaises(ValueError):
                panel_package(tex,files,'r35','balance')

    def test_accounting_is_independent_of_descriptive_gains(self):
        cfg,data,rec=example()
        before=dict(LedgerOpen=0,LedgerRegistered=217,FullCount=45,FullAbsolute=29,
                    FullAbove=5,FullAnalyzed=197)
        fixture=dict(protocol=cfg,result=data,receipts=rec,training={},guard_changes={})
        def load(_,key):
            return fixture[key]
        with patch.multiple(bt,history=lambda *a:None,review_hash=lambda *a:None,
                            trace=lambda *a:None,fit_values=lambda *a:{}):
            for flag in (True,False):
                macros=before.copy()
                data['gates'][bt.P]['passed']=flag
                data['matched'][bt.P]['simple']['conservative_lower']=.001
                data['decision'].update(proposed=bt.P if flag else None,eligible=[bt.P] if flag else [])
                bt.append(macros,load,{})
                self.assertEqual(macros['BalanceEligible'],int(flag))
                self.assertEqual(macros['BalanceHelpful'],0)
                self.assertEqual(macros['FullCount'],46)
                self.assertEqual(macros['FullAbsolute'],29+flag)
                self.assertEqual(macros['FullAbove'],6)
                self.assertEqual(macros['LedgerRegistered'],220)
                self.assertEqual(macros['FullAnalyzed'],200)
                with self.assertRaisesRegex(ValueError,'precede'):
                    bt.append(macros,load,{})
