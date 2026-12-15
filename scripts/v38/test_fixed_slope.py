"""Static and metadata checks only. Do not run any statistic on the workstation."""
import unittest
from .fixed_slope import digest_order,validate


class LockTests(unittest.TestCase):
    def setUp(self):
        self.controls=['A0','M0','C']
        self.record='0'*64
        self.spec=dict(method='fixed_linear_contrasts_v1',candidate='candidate',
                       controls=digest_order(self.controls),development=self.record,
                       low='A0',high='M0',slope_hex='0x0.0p+0')

    def test_whole_roster(self):
        validate(self.spec,'candidate',self.controls,self.record)
        for invalid in (self.controls[:-1],self.controls[::-1],self.controls+['C'],self.controls+['candidate']):
            with self.assertRaises(ValueError):
                validate(self.spec,'candidate',invalid,self.record)

    def test_corrupt_or_ambiguous_binding(self):
        for change in (dict(low='C',high='C'),dict(high='other'),dict(candidate='other'),
                       dict(method='new'),dict(development='1'*64),dict(slope_hex='nan'),
                       dict(slope_hex='inf'),dict(slope_hex='0'),dict(alternative='C')):
            with self.assertRaises(ValueError):
                validate({**self.spec,**change},'candidate',self.controls,self.record)

    def test_registered_package_is_code_only(self):
        from . import screen05_dispatch as check
        from pathlib import Path
        import ast
        spec=check.read(check.RUN/'protocol.json')
        files=check.dependency_files()
        self.assertEqual(check.digest(check.RUN/'protocol.json'),check.PROOF)
        self.assertEqual(spec['payload'],{k:check.sha(v) for k,v in files.items()})
        self.assertEqual(len(files),6)
        self.assertTrue(all(k.endswith('.py') for k in files))
        self.assertEqual(spec['compute']['dataset_sources']+spec['compute']['kernel_sources'],[])
        worker=ast.parse(files['scripts/v38/screen05_worker.py'])
        keys={v.slice.value for v in ast.walk(worker) if isinstance(v,ast.Subscript) and
              isinstance(v.value,ast.Name) and v.value.id=='config' and isinstance(v.slice,ast.Constant)}
        self.assertTrue(keys<=spec.keys())
        audit=ast.parse(Path('scripts/v38/screen05_audit.py').read_text())
        fields={v.slice.value for v in ast.walk(audit) if isinstance(v,ast.Subscript) and
                isinstance(v.value,ast.Name) and v.value.id=='data' and isinstance(v.slice,ast.Constant)}
        self.assertTrue(fields<={'stage','seed','protocol','passed','constructed_only','performance_scored',
                               'proposed','cases'})


if __name__=='__main__':
    unittest.main()
