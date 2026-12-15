"""Offline contract checks. No feature extraction or numerical replay."""
import ast
import base64
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import zlib

from . import screen06_dispatch as trial
from .screen06_audit import verify_result


class ObservedControlChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=trial.read(trial.RUN/'protocol.json')
        cls.files=trial.dependency_files()

    def test_registration_and_pins(self):
        self.assertEqual(trial.digest(trial.RUN/'protocol.json'),trial.PROOF)
        self.assertEqual({k:trial.sha(v) for k,v in self.files.items()},self.spec['payload'])
        for prior,h in self.spec['prior'].items():
            self.assertEqual(trial.digest(trial.RUN.parent/prior/'result.json'),h)
        self.assertEqual(self.spec['clean_manifest'],trial.sha(self.files['roster06.json']))
        self.assertEqual(self.spec['versions'],json.loads(self.files['runtime.json'])['versions'])
        self.assertEqual(self.spec['compute']['owners'],[trial.OWNER])
        self.assertEqual(self.spec['compute']['kernel_sources'],[trial.round07.RENDER])
        self.assertEqual(self.spec['compute']['dataset_sources'],[trial.round07.VAL])
        self.assertEqual(self.spec['compute']['ref'],trial.REF)
        self.assertEqual(self.spec['compute']['gpu_hours_max'],0)
        raw=trial.encode({k:base64.b64encode(v).decode() for k,v in self.files.items()})
        self.assertLess(len(base64.b64encode(zlib.compress(raw,9))),800000)

    def test_names_paths_and_observation_boundary(self):
        rows=json.loads(self.files['roster06.json'])
        self.assertEqual(len(rows),560)
        self.assertEqual(len({r['id'].rsplit('_',1)[0] for r in rows}),80)
        for r in rows:
            self.assertEqual(set(r),{'id','x','s','x_sha','s_sha','m0_sha'})
            self.assertEqual(r['x'],'references/'+r['id']+'_input.flac')
            self.assertTrue(r['s'].startswith('a0_gt_s') and r['s'].endswith('/'+r['id']+'.flac'))
            self.assertNotIn('..',Path(r['s']).parts)
        self.assertEqual(set(json.loads(self.files['conditioning.json'])),{'u','p0','p1'})
        values=json.loads(self.files['archived06.json'])
        self.assertEqual(len(values),560)
        self.assertTrue(all(len(r)==6 for r in values))
        code=ast.parse(self.files['scripts/v38/observed06.py'])
        names={x.id for x in ast.walk(code) if isinstance(x,ast.Name)}
        names.update(x.value for x in ast.walk(code) if isinstance(x,ast.Constant) and isinstance(x.value,str))
        self.assertFalse(names&{'clean','id','sample_id','source_id','label','degradations',
                               'pq','guard_errors','open','read','np.load','archived06.json'})
        worker=self.files['scripts/v38/screen06_worker.py'].decode()
        self.assertLess(worker.index('actual=assign(fresh)'),worker.index("read('archived06.json')"))
        self.assertNotIn('align_teacher',worker)

    def test_hold_on_decision_change_or_drift(self):
        ok=dict(stage='spectral_parity',seed=42,protocol=trial.PROOF,proposed=None,performance_scored=False,
                recordings=80,clips=560,local_rules=133,mel_transforms=3,versions=self.spec['versions'],
                matrix_sha256='1'*64,max_abs=[0.]*6,mismatches={},passed=True)
        verify_result(ok,self.spec)
        for changes in (dict(mismatches={'p25k5':1}),dict(max_abs=[0.]*5+[2e-6])):
            with self.assertRaises(ValueError):
                verify_result(dict(ok,**changes),self.spec)
            verify_result(dict(ok,passed=False,**changes),self.spec)
        for changes in (dict(proposed='time20'),dict(performance_scored=True),dict(clips=559),
                        dict(max_abs=[0.]*5),dict(matrix_sha256='missing'),dict(local_rules=139)):
            with self.assertRaises(ValueError):
                verify_result(dict(ok,**changes),self.spec)


class ReductionCapacity(unittest.TestCase):
    def test_spare_capacity(self):
        with patch.object(Path, 'is_file', return_value=False):
            self.assertTrue(trial.available(3, 2))
            self.assertFalse(trial.available(4, 0))
        with patch.object(Path, 'is_file', return_value=True):
            self.assertTrue(trial.available(4, 2))
            self.assertFalse(trial.available(5, 0))
            self.assertFalse(trial.available(1, 3))

    def test_reserve_during_the_current_rounds(self):
        for tag in ('r17', 'r18', 'r20', 'r21'):
            with patch.object(Path, 'is_file', lambda f: tag not in f.parts):
                self.assertFalse(trial.available(4, 0))


if __name__ == '__main__':
    unittest.main()
