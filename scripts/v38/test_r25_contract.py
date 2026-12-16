"""Metadata-only tests. Numerical tests run in the registered private worker."""
import ast
import builtins
import copy
import json
import symtable
import unittest
from unittest.mock import patch

from . import round25 as run
from .audit25 import check_match
from .common import read,digest
from .dispatch import sha
from .r25_inputs import numerical, ROUNDS


class InputPanelContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()

    def test_provenance(self):
        self.assertEqual(run.PROOF,digest(run.RUN/'protocol.json'))
        run.verify_sources(self.cfg)
        self.assertEqual(self.cfg['payload'],{k:sha(v) for k,v in self.files.items()})
        data,info=numerical()
        self.assertEqual(len(data),29)
        self.assertEqual(json.loads(self.files['plans.json']),
                         dict(files={k:sha(v) for k,v in data.items()},provenance=info))
        self.assertEqual(info['rounds'],self.cfg['parent'])
        self.assertEqual(info['original_summary'],self.cfg['original_summary']['sha256'])
        self.assertEqual(len(info['fad_anchors']),8)
        self.assertTrue(all(k.endswith('.bin') and '/' not in k for k in data))
        self.assertEqual(json.loads(data['scores25.bin'])['sources'],[i for i in range(80) for _ in range(7)])

    def test_panel(self):
        s=self.cfg
        self.assertEqual(tuple(s['studies']),ROUNDS)
        self.assertEqual([len(v['controls']) for v in s['studies'].values()],
                         [11,49,69,95,110,130,154,162,167,173,178])
        arms=set()
        for p in s['studies'].values():
            self.assertFalse(set(p['controls'])&set(p['candidates']))
            self.assertTrue({'A0','M0'}<=set(p['controls']))
            self.assertNotIn('X',p['controls']+p['candidates'])
            arms.update(p['candidates'])
        self.assertEqual(len(arms),37)
        self.assertEqual((len(s['direct']),len(s['routed'])),(41,139))
        self.assertEqual(s['model']['export'],'PCM_24')
        self.assertEqual(s['stats']['unit'],'source_id')
        self.assertEqual(s['original_positive'],sorted(run.POSITIVE))

    def test_corruptions(self):
        with patch.object(run,'requirements',return_value=run.requirements()):
            for field,value in (('alternatives',['X']),('weights','bad'),('model',{}),('decision',{})):
                with self.assertRaises(AssertionError):
                    run.verify_sources({**self.cfg,field:value})
            for field,value in (('dataset_sources',[]),('dataset_sources',['other/name']),
                                ('internet',True),('jobs',2),('private',False)):
                bad=copy.deepcopy(self.cfg)
                bad['compute'][field]=value
                with self.assertRaises(AssertionError):
                    run.verify_sources(bad)
            cfg=copy.deepcopy(self.cfg)
            cfg['studies']['r18']['controls'].reverse()
            with self.assertRaises(AssertionError):
                run.verify_sources(cfg)

    def test_undefined_is_not_a_pass(self):
        row=dict(estimate=None,valid_draws=10000,undefined=0,omit=[None]*80,pq=.5,conditional_ci95=[.2,.3],
                 conservative_lower=.1,supported=False,mixture=None,hull_error=None)
        self.assertFalse(check_match(row,['A0','M0'],1e-9))
        with self.assertRaises(ValueError):
            check_match({**row,'supported':True},['A0','M0'],1e-9)
        mix=dict(left='X',right='A0',prob_right=.4)
        defined=dict(row,estimate=.2,hull_error=0.,supported=True,mixture=mix)
        with self.assertRaises(ValueError):
            check_match(defined,['A0','M0'],1e-9)
        self.assertTrue(check_match(defined,['A0','M0','X'],1e-9))

    def test_scope(self):
        source=self.files['scripts/v38/r25_worker.py'].decode()
        modules=[n.module for n in ast.walk(ast.parse(source)) if isinstance(n,ast.ImportFrom)]
        self.assertFalse(any('audio' in n or 'render' in n or 'torch' in n for n in modules))
        table=symtable.symtable(source,'r25_worker.py','exec')
        globals_={s.get_name() for s in table.get_symbols() if s.is_imported() or s.is_assigned()}
        def walk(tab):
            for s in tab.get_symbols():
                if s.is_referenced() and s.is_global():
                    self.assertIn(s.get_name(),globals_|set(dir(builtins))|{'__name__'})
            for child in tab.get_children():
                walk(child)
        walk(table)
