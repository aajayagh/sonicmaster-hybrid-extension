"""Check R26 registration and code boundaries. No torch or signal processing on the host."""
import ast
import builtins
import json
import random
import symtable
import unittest
from unittest.mock import patch
from . import round26 as trial
from .common import ROOT,read,digest
from .dispatch import sha
from .screen_offline import unpack


class WaveformInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=read(trial.RUN/'protocol.json')

    def test_contract(self):
        self.assertEqual(trial.PROOF,digest(trial.RUN/'protocol.json'))
        self.assertTrue(all(self.spec[k]==v for k,v in trial.identity().items()))
        self.assertEqual(self.spec['stats']['seed'],42)
        self.assertEqual(self.spec['train']['parameters'],57568)
        self.assertEqual(self.spec['train']['batch']*self.spec['train']['steps'],2940*16)
        self.assertEqual(self.spec['alternatives'],['blend26'])
        self.assertEqual(len(set(self.spec['control_names'])),182)
        self.assertEqual(self.spec['control_names'][-3:],['X','direct26','linear26'])
        self.assertFalse(set(self.spec['alternatives'])&set(self.spec['control_names']))
        self.assertEqual(self.spec['compute']['jobs'],[trial.assignment(k) for k in trial.ROLES])
        self.assertEqual(self.spec['parent']['r25']['result'],digest(trial.control.RUN/'result.json'))

    def test_fit_scope(self):
        files,meta,code,card=trial.package('fit','0'*40,self.spec)
        self.assertEqual(set(files),{'scripts/v38/method26.py','scripts/v38/train26.py',
                                     'split.json','spec26.json','lock26.json'})
        self.assertEqual(meta['dataset_sources'],[trial.CROPS])
        self.assertFalse(meta['enable_internet'] or meta['kernel_sources'])
        self.assertTrue(meta['enable_gpu'] and meta['is_private'])
        self.assertEqual(unpack(code),files)
        self.assertEqual(card['build'],sha(files['lock26.json']))
        source=files['scripts/v38/train26.py'].decode()
        self.assertIn("x=f['x']",source)
        for forbidden in ["f['s']","meta['val_rows']",'score_pq','guard_errors','a0_path','labels']:
            self.assertNotIn(forbidden,source)
        skeleton=ast.parse(files['scripts/v38/method26.py'])
        direct=next(n for n in skeleton.body if getattr(n,'name','')=='direct')
        self.assertEqual([a.arg for a in direct.args.args],['net','x'])

    def test_render_package_capacity(self):
        # Incompressible dummy bytes for packaging only. No model, arrays or computation.
        blob=random.Random(42).randbytes(4*57568+22000)
        from pathlib import Path
        original=Path.read_bytes
        reader=lambda p:blob if p.name=='network.npz' else original(p)
        with patch.object(trial,'closed'),patch.object(trial,'validate',return_value={'payload':sha(blob)}), \
                patch.object(Path,'read_bytes',reader):
            files,meta,code,card=trial.package('render','0'*40,self.spec)
        self.assertLess(len(code),900000)
        self.assertTrue(meta['is_private'])
        self.assertFalse(meta['enable_internet'] or meta['enable_gpu'])
        self.assertEqual(unpack(code),files)
        self.assertEqual(card['source']['network'],sha(blob))

    def test_distinct_panels_and_ledger(self):
        from .control_roster import plan_outputs
        from .eligibility import waveform_record
        from .make_tables import committed
        plan=plan_outputs('r26')['blend26']
        self.assertEqual((plan['comparators'],plan['evaluated_policies'],plan['routed']),(182,183,139))
        self.assertEqual(len(plan['direct_outputs']),44)
        self.assertIn('X',plan['direct_outputs'])
        self.assertNotIn('balance21',plan['direct_outputs'])
        self.assertNotIn('shape23',plan['direct_outputs'])
        old=committed('r20','result')
        fields={k:old['systems'][k] for k in ('A0','M0')}
        fields.update({k:{} for k in ('X',*trial.ARMS)})
        compact=dict(systems=fields,leave_source_out={k:[None]*80 for k in fields})
        result=waveform_record(self.spec,compact,old)
        self.assertEqual(len(result['systems']),183)
        self.assertEqual(len(compact['systems']),6)
        altered=dict(compact,systems={**fields,'M0':fields['A0']})
        with self.assertRaisesRegex(ValueError,'anchor drift'):
            waveform_record(self.spec,altered,old)

    def test_no_extra_control_or_unsupported_pass(self):
        from .audit26 import matched
        v=dict(valid_draws=10000,undefined=0,conservative_lower=.001,supported=True,
               estimate=.002,conditional_ci95=[.001,.003],leave_source_out={str(i):0. for i in range(80)},
               mixture=dict(left='A0',right='direct26',prob_right=.25))
        self.assertTrue(matched(v,self.spec['control_names']))
        self.assertFalse(matched(dict(v,conservative_lower=0.),self.spec['control_names']))
        with self.assertRaises(ValueError):
            matched(v,['A0','M0'])
        with self.assertRaises(ValueError):
            matched(dict(v,valid_draws=9499,undefined=501),self.spec['control_names'])

    def test_guard_omission_boundary(self):
        from .audit26 import validate_omissions,interval_bounds
        ref=dict(pq=True,ssim=True,kl=True,violations=[],passed=True)
        rows=[dict(ref) for _ in range(80)]
        table=dict(clip=dict(eligible=True,guard=.05,leave_source_out={'6':None,'7':.051}),
                   sparse=dict(eligible=False,guard=1.,leave_source_out={}))
        for i in (6,7):
            rows[i].update(violations=['clip'],passed=False)
        validate_omissions(table,rows)
        for i in (6,7):
            with self.assertRaises(ValueError):
                validate_omissions(table,[ref if j==i else r for j,r in enumerate(rows)])
        for bad in ([.2,.1],[float('nan'),1.],None):
            with self.assertRaises(ValueError):
                interval_bounds(bad,False)

    def test_rendering_undefined_cells(self):
        from .report26 import comparison_rows,omission_rows,failures,num,band,table
        sample=dict(pq=True,ssim=True,kl=True,violations=[],passed=True)
        old={'leave_source_out':{str(i):None for i in range(80)}}
        spec=dict(leave_source_out={'blend26':[sample]*80},matched={'blend26':{'simple':old}},
                  historical_comparison={k:old for k in trial.ARMS},
                  m1_comparison={k:old for k in trial.ARMS})
        self.assertEqual(len(list(comparison_rows(spec))),7)
        self.assertEqual(list(omission_rows(spec))[-1],[79,None,True,True,True,'',True])
        self.assertEqual(failures(dict(sample,pq=False,violations=['airy'])),'pq, airy')
        self.assertEqual(band(None),num(None))
        with self.assertRaises(ValueError):
            table(['header'],[['a','b']])

    def test_static_names(self):
        for path in (ROOT/'scripts/v38').glob('*26.py'):
            block=symtable.symtable(path.read_text(),str(path),'exec')
            allowed={s.get_name() for s in block.get_symbols() if s.is_assigned() or s.is_imported()}
            def verify(t):
                for s in t.get_symbols():
                    if s.is_global() and s.is_referenced():
                        self.assertIn(s.get_name(),allowed|set(dir(builtins))|{'__name__','__file__'},path.name)
                for child in t.get_children():
                    verify(child)
            verify(block)
