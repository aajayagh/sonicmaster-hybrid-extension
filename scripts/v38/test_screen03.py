"""Metadata-only tests for the corrected parity packet."""
import ast
import json
import unittest
from unittest.mock import patch

from . import screen03_dispatch as dispatch


class DecisionPacket(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=dispatch.verify_amendment()
        cls.payload=dispatch.dependency_files()

    def test_exact_failure(self):
        f=dispatch.read(dispatch.RUN/'failure.json')
        self.assertEqual(f['remote']['ref'],self.spec['repair']['prior_ref'])
        self.assertEqual(f['output_files'],0)
        self.assertIsNone(f['worker_seconds'])
        self.assertNotEqual(f['remote']['ref'],dispatch.REF)
        self.assertEqual(self.spec['repair']['failure'],dispatch.digest(dispatch.RUN/'failure.json'))
        self.assertEqual(dispatch.digest(dispatch.RUN/'repair.json'),dispatch.PROOF)

    def test_only_alias_and_provenance(self):
        prior=dispatch.read(dispatch.RUN/'protocol.json')
        self.assertEqual(self.spec['payload'],prior['payload'])
        self.assertEqual(self.spec['clean_manifest'],prior['cue_sha256'])
        self.assertEqual(self.spec['clean_manifest'],dispatch.sha(self.payload['cues.json']))
        self.assertEqual({k:dispatch.sha(v) for k,v in self.payload.items()},prior['payload'])
        self.assertEqual(self.spec['routes'],prior['routes'])
        self.assertEqual(self.spec['sizes'],prior['sizes'])

    def test_fail_closed_for_unrelated_changes(self):
        read=dispatch.read
        def edited(path):
            data=read(path)
            if path.name=='repair.json':
                data['seed']=0
            return data
        with patch.object(dispatch,'read',edited),self.assertRaises(AssertionError):
            dispatch.verify_amendment()

    def test_configuration_contract(self):
        code=self.payload['scripts/v38/screen03_worker.py']
        tree=ast.parse(code)
        keys={q.slice.value for q in ast.walk(tree) if isinstance(q,ast.Subscript) and
              isinstance(q.value,ast.Name) and q.value.id=='cfg' and isinstance(q.slice,ast.Constant)}
        self.assertFalse(keys-set(self.spec))
        self.assertEqual(keys-set(dispatch.read(dispatch.RUN/'protocol.json')),{'clean_manifest'})
        signals=json.loads(self.payload['cues.json'])
        self.assertEqual(set(signals),{'u','d','change','p0','p1'})
        self.assertEqual({len(v) for v in signals.values()},{560})
        self.assertEqual(len(json.loads(self.payload['archives.json'])),20)
        self.assertEqual(len(self.spec['routes']),139)
        self.assertEqual(len(self.spec['threshold_rules']),48)


if __name__=='__main__':
    unittest.main()
