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
