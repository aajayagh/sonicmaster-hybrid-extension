"""Check R26 metadata and error-path validation without running the constructed numerical worker."""
import ast
import copy
import json
import unittest
from . import screen13_dispatch as run
from .screen13_audit import verify_result
from .input_attribute_panel import verify_input_role
from .dispatch import sha


class TestInputRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=run.read(run.RUN/'protocol.json')
        cls.plan=run.plan()

    def test_frozen(self):
        run.verify_sources(self.spec)
        self.assertEqual(run.PROOF,run.digest(run.RUN/'protocol.json'))
        files=run.dependency_files()
        self.assertEqual(json.loads(files['plans.json']),[self.plan])
        self.assertEqual({k:sha(v) for k,v in files.items()},self.spec['payload'])
        self.assertFalse(any(k.endswith(('.wav','.flac','.npz','.npy','.pt')) for k in files))
        self.assertEqual(set(self.plan['direct'])|set(self.plan['routes']),set(self.plan['arms']))
        self.assertEqual(self.plan['arms'][-4:],['X','direct26','linear26','blend26'])
        for version in ([12,40],[80],[12,12,80]):
            with self.assertRaises(AssertionError):
                run.verify_sources(dict(self.spec,sizes=version))
        worker=ast.parse(files['scripts/v38/screen13_worker.py'])
        calls={n.func.id for n in ast.walk(worker) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
        self.assertTrue({'InputAttributePanel','AttributePanel','verify_input_role'}<=calls)

    def test_incompatible_bindings(self):
        p=self.plan
        a,d,r=p['arms'],p['direct'],p['routes']
        verify_input_role(a,d,r,d,d)
        for wrong in [(a,d+['X'],r,d,d),(a,d,r,d+['copy'],d),
                      (a,d,r,d,[v for v in d if v!='X']),
                      (a,d,{**r,'R1_train_k0':'X'},d,d),
                      ([v for v in a if v!='X']+['X'],d,r,d,d)]:
            with self.assertRaises(ValueError):
                verify_input_role(*wrong)

    def test_fault_coverage(self):
        cfg=self.spec
        cases=[dict(panel=cfg['panel_digests']['blend26'],sources=n,clips=7*n,systems=183,routes=139,
                    fields_checked=2745,ratios_checked=105,input_columns=1,immutable=True,
                    sizes=[0,9,10,14,7],draws=10000,rejected=run.FAULTS,worst=0.,passed=True)
               for n in cfg['sizes']]
        result=dict(protocol=run.PROOF,stage=cfg['stage'],cases=cases,seed=42,
                    constructed_only=True,performance_scored=False,proposed=None,passed=True)
        verify_result(result,cfg)
        for k,v in [('rejected',run.FAULTS[:-1]),('systems',184),('ratios_checked',30),
                    ('input_columns',2),('immutable',False),('worst',float('nan')),('worst',2e-10)]:
            bad=copy.deepcopy(result)
            bad['cases'][1][k]=v
            with self.assertRaises(ValueError):
                verify_result(bad,cfg)
