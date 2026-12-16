"""Coordinator checks only. Never run synthetic scoring or routing on the Mac."""
import ast
import builtins
import copy
import json
import symtable
import unittest
from . import screen17_dispatch as run
from .common import read,digest
from .control_roster import plan_outputs
from .dispatch import sha
from .fresh_panel import scope,feature_hash,roster_hash
from .screen17_audit import verify_result


class FreshRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()
        cls.plans=json.loads(cls.files['plans.json'])

    def test_registered(self):
        self.assertEqual(digest(run.RUN/'protocol.json'),run.PROOF)
        run.verify_sources(self.cfg)
        self.assertEqual({k:sha(v) for k,v in self.files.items()},self.cfg['payload'])
        self.assertEqual(set(self.files),{'plans.json',*run.CODE})
        self.assertEqual(self.cfg['compute']['dataset_sources'],[])
        self.assertEqual(self.cfg['compute']['kernel_sources'],[])
        self.assertEqual((self.cfg['compute']['jobs'],self.cfg['compute']['gpu_hours_max']),(1,0))
        self.assertFalse(self.cfg['compute']['internet'])
        self.assertTrue(self.cfg['compute']['private'])
        self.assertEqual(len(self.cfg['invalid_cases']),14)
        for name in ('masks','predictions','linear.json','models.json','labels','_input.flac'):
            self.assertNotIn(name.encode(),self.files['plans.json'])

    def test_panels_from_git(self):
        for p in self.plans:
            scope(p,self.cfg['panels'][p['run']])
            row,=plan_outputs(p['run']).values()
            self.assertEqual(row['direct_outputs'],p['direct'])
            self.assertEqual(row['evaluated_policies'],len(p['arms']))
            self.assertEqual(row['routed'],len(p['legacy'])+len(p['switches']))

    def test_stale_scope(self):
        for plan in self.plans:
            for change in (dict(arms=plan['arms'][::-1]),dict(direct=plan['direct'][:-1]),
                           dict(masks={}),dict(legacy=dict(plan['legacy'],R1_matched_k5='X')),
                           dict(switches=['reverse28'])):
                wrong=dict(plan,**change)
                with self.assertRaises(ValueError):
                    scope(wrong,run.seal(wrong))

    def test_key_and_feature_contract(self):
        ids=[f'k{i}' for i in range(14)]
        src=['a','b']*7
        bound=roster_hash(ids,src)
        good={k:[0.]*33 for k in ids}
        original=feature_hash(ids,src,good,bound)
        self.assertEqual(feature_hash(ids,src,dict(reversed(list(good.items()))),bound),original)
        for wrong in (dict(good,extra=[]),dict(good,k0=[False]*33),dict(good,k0=[1.]*34),
                      dict(good,k0=[float('nan')]*33),dict(good,k0=[2.]*33)):
            with self.assertRaises(ValueError):
                feature_hash(ids,src,wrong,bound)
        with self.assertRaises(ValueError):
            feature_hash(ids,src[::-1],good,bound)

    def test_receipt_fail_closed(self):
        cases=[]
        for p in self.plans:
            for n in self.cfg['sizes']:
                m=7*n
                cases.append(dict(run=p['run'],sources=n,clips=m,plan=run.seal(p),
                    direct=len(p['direct']),policies=len(p['arms']),routes=len(p['legacy'])+len(p['switches']),
                    checked=2*m*len(p['arms']),split_disagreements={'R1_matched_k0':m,'R1_matched_k5':m},
                    rejected=run.FAULTS,passed=True))
        ok=dict(stage=self.cfg['stage'],protocol=run.PROOF,seed=42,cases=cases,
                constructed_only=True,performance_scored=False,proposed=None,passed=True)
        verify_result(ok,self.cfg)
        for edit in ({'cases':cases[:-1]},{'proposed':'shape23'},{'performance_scored':True}):
            with self.assertRaises(ValueError):
                verify_result(dict(ok,**edit),self.cfg)
        for edit in ({'checked':0},{'rejected':[]},{'plan':'stale'},{'split_disagreements':{}}):
            bad=copy.deepcopy(ok)
            bad['cases'][-1].update(edit)
            with self.assertRaises(ValueError):
                verify_result(bad,self.cfg)

    def test_names_and_inputs(self):
        for path in run.CODE[-2:]:
            tab=symtable.symtable(self.files[path].decode(),path,'exec')
            known={s.get_name() for s in tab.get_symbols() if s.is_assigned() or s.is_imported()}
            def walk(block):
                for symbol in block.get_symbols():
                    if symbol.is_global() and symbol.is_referenced():
                        self.assertIn(symbol.get_name(),known|set(dir(builtins))|{'__name__'})
                for child in block.get_children():
                    walk(child)
            walk(tab)
        tree=ast.parse(self.files[run.CODE[-2]])
        init=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='__init__')
        self.assertEqual([a.arg for a in init.args.args],['self','plan','keys','sources','features','parameters'])
