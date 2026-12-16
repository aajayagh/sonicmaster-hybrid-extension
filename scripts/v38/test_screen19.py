"""R31 transfer manifest and synthetic receipt tests on the coordinator."""
import ast
import builtins
import copy
import json
import symtable
import unittest

from . import screen19_dispatch as job
from .common import digest, read
from .screen19_audit import verify_result


class OutputBinding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = read(job.RUN/'protocol.json')

    def test_registration(self):
        self.assertEqual(digest(job.RUN/'protocol.json'),job.PROOF)
        job.verify_sources(self.cfg)
        self.assertEqual(self.cfg['plan'],self.cfg['clean_manifest'])
        self.assertEqual(self.cfg['trial'],job.TRIAL)
        self.assertEqual(len(set(self.cfg['invalid_cases'])),15)
        self.assertEqual(self.cfg['compute'],dict(owners=[job.OWNER],ref=job.REF,jobs=1,
            cpu_hours_max=1,gpu_hours_max=0,private=True,internet=False,kernel_sources=[],dataset_sources=[]))
        for n,w in job.FIXTURES:
            self.assertLess(n*7*61*w,2**24)

    def test_static_worker_boundaries(self):
        files = job.dependency_files()
        plan = json.loads(files['plans.json'])
        self.assertEqual(plan['arms'][-4:],['local31','damp31','edge31','joint31'])
        self.assertEqual(len(plan['direct']),61)
        for k in job.CODE[-2:]:
            body = files[k].decode()
            for token in ('/kaggle/input','clean.flac','weights.npz','pq.json','sample_id'):
                self.assertNotIn(token,body)
            def inspect(name_table):
                defined = {s.get_name() for s in root.get_symbols() if s.is_assigned() or s.is_imported()}
                for symbol in name_table.get_symbols():
                    if symbol.is_global() and symbol.is_referenced():
                        self.assertIn(symbol.get_name(), defined|set(dir(builtins))|{'__name__'})
                for child in name_table.get_children():
                    inspect(child)
            root = symtable.symtable(body,k,'exec')
            inspect(root)
            for node in ast.walk(ast.parse(body)):
                if isinstance(node,ast.Import):
                    self.assertLessEqual({m.name for m in node.names},{'numpy','time','json'})

    def test_bad_coverage(self):
        cells = [dict(sources=n,fields=w,clips=7*n,low=7*n-7*n//3,checked=7*n*w*202,
                      direct=61,policies=202,routes=141,rejected=job.FAULTS,passed=True) for n,w in job.FIXTURES]
        good = dict(stage='output_binding',protocol=job.PROOF,proposed=None,performance_scored=False,
                    constructed_only=True,seed=42,cases=cells,passed=True)
        verify_result(good,self.cfg)
        for change in ({'performance_scored':True},{'proposed':'joint31'},{'protocol':'old'},{'cases':cells[:-1]}):
            with self.assertRaises(ValueError):
                verify_result(dict(good,**change),self.cfg)
        for change in ({'fields':2},{'direct':52},{'policies':193},{'low':0},{'checked':0},
                       {'rejected':job.FAULTS[:-1]}, {'passed':False}):
            bad = copy.deepcopy(good)
            bad['cases'][-1].update(change)
            with self.assertRaises(ValueError):
                verify_result(bad,self.cfg)
