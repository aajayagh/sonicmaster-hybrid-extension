"""Static checks and constructed receipt controls. Never run the spectral solver locally."""
import ast
import copy
import json
import unittest
from . import screen12_dispatch as job
from .common import read, digest
from .dispatch import sha
from .screen12_audit import verify_result


class ShapeContract(unittest.TestCase):
    def setUp(self):
        self.spec = read(job.RUN / 'protocol.json')

    def test_isolation_and_manifest(self):
        job.verify_sources(self.spec)
        self.assertEqual(job.PROOF, digest(job.RUN / 'protocol.json'))
        f = job.dependency_files()
        self.assertEqual({k: sha(x) for k, x in f.items()}, self.spec['payload'])
        self.assertEqual(json.loads(f['plans.json']), self.spec['plans'])
        self.assertEqual(len(set(self.spec['plans'])), 12)
        self.assertEqual(set(f), {*job.CODE, 'plans.json'})
        self.assertEqual(self.spec['compute']['ref'], job.REF)
        self.assertEqual(self.spec['compute']['kernel_sources'] + self.spec['compute']['dataset_sources'], [])
        self.assertFalse(self.spec['compute']['internet'])
        for k in job.CODE:
            tree = ast.parse(f[k])
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertTrue(all(v.name in ('numpy', 'json', 'time', 'math', 'hashlib') for v in node.names))
                if isinstance(node, ast.ImportFrom):
                    self.assertIn(node.module, ('pathlib', 'scipy.special', 'scipy.optimize', 'threadpoolctl', 'frame_contrast'))
        core = f['scripts/v38/frame_contrast.py']
        for token in (b'guard_errors', b'pq.json', b'source_id', b'clean', b'clip_id', b'load_audio'):
            self.assertNotIn(token, core)

    def test_receipt_failures(self):
        rows = []
        for name in self.spec['plans']:
            n, m = (32, 1025) if name == 'full_width' else (16, 73)
            kind = ('out_of_range' if name == 'large_shift' else 'degenerate' if name in
                    ('uniform', 'collapsed', 'silence', 'singleton') else 'solved')
            counts = dict(solved=0, out_of_range=0, degenerate=0)
            counts[kind] = n
            rows.append(dict(kind=name, frames=n, bins=m, counts=counts, db=0., cast=0., ok=True,
                             changed=int(name in ('mixed', 'full_width')),
                             errors=dict.fromkeys(('brent','energy','geometric','permuted','scale','stereo'), 0.)))
        data = dict(protocol=job.PROOF, stage=self.spec['stage'], cases=rows, constructed_only=True,
                    proposed=None, passed=True, performance_scored=False, out_of_range_exercised=True,
                    rejected=self.spec['invalid'])
        self.assertTrue(verify_result(data, self.spec))
        for change in (dict(cast=1e-4), dict(db=9.), dict(changed=0), dict(frames=2)):
            local = copy.deepcopy(data)
            local['cases'][-1].update(change)
            with self.assertRaises(ValueError):
                verify_result(local, self.spec)
        self.assertFalse(verify_result({**data, 'rejected':[], 'passed':False}, self.spec))
