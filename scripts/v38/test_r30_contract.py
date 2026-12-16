"""Design-only checks. No observations, model import or bootstrap on the coordinator."""
import ast
import builtins
import copy
import symtable
import unittest
from unittest.mock import patch

from . import r30_lock as plan
from .common import read,digest
from .dispatch import sha

PROTOCOL_SHA='cb991fb51b38f6037dd11be0c917677d7ea69f31cff7de2b1355c742034635bf'


class FullFamily(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=read(plan.RUN/'protocol.json')
        cls.definition=plan.definition()

    def test_registration(self):
        self.assertEqual(digest(plan.RUN/'protocol.json'),PROTOCOL_SHA)
        self.assertEqual(self.spec,dict(**self.definition,registered_vn=self.spec['registered_vn']))
        self.assertEqual(self.spec['payload'],{k:sha(v) for k,v in plan.fixed_files().items()})
        self.assertEqual(self.spec['compute']['dataset_sources'],[plan.earlier.old.DATASET])
        self.assertEqual(self.spec['compute']['kernel_sources'],[])
        self.assertEqual(self.spec['decision'],dict(status='diagnostic_only',eligible=[],proposed=None))

    def test_declared_membership(self):
        c=self.spec
        self.assertEqual(set(c['reference']['studies'])|set(plan.TAGS),set(c['studies']))
        self.assertEqual(set(c['registrations']),set(plan.TAGS))
        self.assertEqual(len(set(c['extra_outputs'])),16)
        self.assertEqual(set(c['universe'])-set(c['direct'])-set(c['routed'])-set(c['extra_outputs']),
                         {'rise28','reverse28'})
        candidates=set()
        for tag,t in c['studies'].items():
            original=read(plan.RUN.parent/tag/'protocol.json')
            self.assertEqual(t,dict(candidates=original['alternatives'],controls=original['control_names']))
            self.assertTrue({'M0','A0'}<=set(t['controls']))
            self.assertFalse(set(t['controls'])&set(t['candidates']))
            self.assertFalse(candidates.intersection(t['candidates']))
            candidates.update(t['candidates'])
        pairs={(a,b) for a in candidates for b in c['universe'] if a!=b}
        self.assertEqual((len(candidates),len(pairs),2*len(pairs)),(42,8274,16548))
        self.assertEqual(c['focus'],['h100k5','n100k5'])

    def test_nested_panels(self):
        c=self.spec
        original=set()
        with_input=set()
        ref=set()
        for tag,t in c['studies'].items():
            for a in t['candidates']:
                narrow={(a,b) for b in t['controls']}
                plus=narrow|{(a,'X')}
                self.assertTrue(plus<={(a,b) for b in c['universe'] if b!=a})
                original.update(narrow)
                with_input.update(plus)
                if tag in c['reference']['studies']:
                    ref.update(plus)
        self.assertEqual((len(with_input),len(ref)),(4622,3694))
        self.assertTrue(original<with_input and ref<with_input)

    def test_immutable_decision(self):
        with patch.object(plan,'definition',return_value=self.definition):
            for key,field,value in (('compute','jobs',2),('compute','internet',True),('stats','seed',43),
                    ('stats','draws',9999),('counting','new_variants',1),('boundary','reselect',True),
                    ('decision','eligible',['h100k5']),('technical','lp_tolerance',.1),
                    ('reference','critical',0.),('registrations','r23',''),('payload','plans.json','')):
                bad=copy.deepcopy(self.spec)
                bad[key][field]=value
                with self.assertRaises(AssertionError):
                    plan.verify_design(bad)
            bad=copy.deepcopy(self.spec)
            bad['studies']['r29']['controls'].pop()
            with self.assertRaises(AssertionError):
                plan.verify_design(bad)

    def test_worker(self):
        path=plan.CODE[-1]
        src=plan.fixed_files()[path].decode()
        deps={node.module for node in ast.walk(ast.parse(src)) if isinstance(node,ast.ImportFrom)}
        self.assertFalse(any(x in str(deps) for x in ('torch','audio','render','requests')))
        root=symtable.symtable(src,path,'exec')
        known={s.get_name() for s in root.get_symbols() if s.is_assigned() or s.is_imported()}
        def validate(t):
            for symbol in t.get_symbols():
                if symbol.is_referenced() and symbol.is_global():
                    self.assertIn(symbol.get_name(),known|set(dir(builtins))|{'__name__'})
            for child in t.get_children():
                validate(child)
        validate(root)
