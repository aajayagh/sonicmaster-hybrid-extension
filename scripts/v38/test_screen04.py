"""Check metadata and code structure only. Never execute model or numerical tests here."""
import ast
import base64
import builtins
import json
from pathlib import Path
import symtable
import unittest
import zlib

from . import screen04_dispatch as check
from .screen04_inputs import dependency_files
from .screen04_audit import verify_result


class ActivationPreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=check.read(check.RUN/'protocol.json')
        cls.files=dependency_files()

    def test_package_and_mounts(self):
        s=self.s
        self.assertEqual(check.PROOF,check.digest(check.RUN/'protocol.json'))
        self.assertEqual(s['compute']['owners'],[check.OWNER])
        self.assertEqual(s['compute']['ref'],check.REF)
        self.assertEqual(s['compute']['kernel_sources'],[check.OWNER+'/sc203-v37-assets-r1',
                                                        check.OWNER+'/sc203-v37-ref-r1'])
        self.assertEqual(s['compute']['dataset_sources'],[check.OWNER+'/sc203-v36-val-a0-gt'])
        self.assertEqual(s['payload'],{k:check.sha(v) for k,v in self.files.items()})
        self.assertEqual(s['clean_manifest'],check.sha(self.files['roster04.json']))
        self.assertEqual(s['routes'],check.rules()[0])
        self.assertEqual(s['threshold_rules'],check.rules()[1])
        self.assertLess(s['compute']['soft_stop_seconds'],3600*s['compute']['gpu_hours_max'])
        self.assertLess(s['compute']['gpu_hours_max'],s['compute']['minimum_quota'])
        packed=base64.b64encode(zlib.compress(check.encode({k:base64.b64encode(v).decode()
                                                            for k,v in self.files.items()}),9))
        self.assertLess(len(packed),840000)

    def test_no_reference_or_text_paths(self):
        roster=json.loads(self.files['roster04.json'])
        self.assertEqual(len(roster),560)
        self.assertEqual(len({r[0] for r in roster}),560)
        for x,h,s,g in roster:
            self.assertTrue(x.endswith('_input.flac') and s.endswith('.flac'))
            self.assertNotIn('_clean',x+s)
            self.assertRegex(h+g,r'^[0-9a-f]{128}$')
        self.assertEqual(set(json.loads(self.files['local04.json'])),{'d','change'})
        self.assertNotIn('cues.json',self.files)
        self.assertEqual(len(json.loads(self.files['check04.json'])),8)
        network=self.files['scripts/v38/activations04.py'].decode()
        self.assertFalse(any(w in network for w in ('forward_track','_decode_blind_route','clean','label','risk','pq')))
        worker=self.files['scripts/v38/screen04_worker.py'].decode()
        self.assertLess(worker.index('fresh=frozen_routes.decisions'),worker.index("prior=read('reference04.json')"))
        self.assertNotIn('forward_track',worker)
        self.assertNotIn('v37.worker',worker)

    def test_names_and_registered_lookups(self):
        def walk(tree,known):
            for sym in tree.get_symbols():
                if sym.is_referenced() and sym.is_global() and sym.get_name() not in known:
                    yield (tree.get_name(),sym.get_name())
            for child in tree.get_children():
                yield from walk(child,known)
        for p in [*Path('scripts/v38').glob('screen04*.py'),Path('scripts/v38/activations04.py')]:
            tree=symtable.symtable(p.read_text(),str(p),'exec')
            known={s.get_name() for s in tree.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
            self.assertFalse(list(walk(tree,known|set(dir(builtins))|{'__name__','__file__'})))
        worker=ast.parse(self.files['scripts/v38/screen04_worker.py'])
        keys={e.slice.value for e in ast.walk(worker) if isinstance(e,ast.Subscript) and
              isinstance(e.value,ast.Name) and e.value.id=='cfg' and isinstance(e.slice,ast.Constant)}
        self.assertTrue(keys<=self.s.keys(),keys-self.s.keys())

    def test_cutoff_cannot_pass(self):
        stub=dict(stage='activation_parity',seed=42,protocol=check.PROOF,proposed=None,performance_scored=False,
                  clips=0,channels=30,checks=0,complete=False,sources=None,passed=False,diagnostics=None,rules=0)
        verify_result(stub,self.s)
        for field,value in [('passed',True),('performance_scored',True),('complete',True),('rules',139)]:
            with self.assertRaises((ValueError,AssertionError,RuntimeError)):
                verify_result({**stub,field:value},self.s)
