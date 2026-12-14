"""Metadata-only preflights. Never invoke a model or access evaluation audio."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from .roster import ordered, registered, verify_teacher

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / 'artifacts/10_extension/v5/post_c3b/r05/external'
MEDLEY = ROOT / 'artifacts/v36/medley/sample_manifest.json'
PARITY = ROOT / 'artifacts/v36/parity/result.json'
TEACHER = ROOT / 'scripts/v37/teacher.py'
INFERENCE = ROOT / 'scripts/v36/inference.py'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def mock_receipt():
    # In-memory placeholders only. The actual teacher must pass all file hash checks on Kaggle.
    result = dict(config={**json.loads(PARITY.read_bytes())['config'], 'backend':'cuda'},
                  runner_sha256=digest(INFERENCE), code_sha256=digest(TEACHER), inputs={}, rows=[])
    for name, kind in [('corruptions.json', 'inputs'), ('c5.json','c5')]:
        result['inputs'][name] = digest(EXT/name)
        for row in json.loads((EXT/name).read_bytes())['rows']:
            result['rows'].append(dict(sample_id=row['sample_id'], input_sha256=row['input_sha256'],
                                       frames=1320960, kind=kind, sha256='0'*64))
    return result


class Preflight(unittest.TestCase):
    def test_all_cohorts_roundtrip_by_id(self):
        for group in ('independent','c5','medley'):
            with self.subTest(group=group):
                rows=registered(group,EXT,MEDLEY)
                pairs=[(r,r['sample_id']) for r in rows]
                self.assertEqual(ordered(group,reversed(pairs),lambda p:p[0]),pairs)
                for bad in [rows[1:], rows[:1]+rows[:-1]]:
                    with self.assertRaises(ValueError):
                        ordered(group,bad)

    def test_teacher_metadata(self):
        receipt=mock_receipt()
        verify_teacher(receipt,EXT,PARITY,TEACHER,INFERENCE)
        for key,value in [('kind','c5'),('frames',1323000),('input_sha256','bad'),
                          ('sample_id',receipt['rows'][1]['sample_id']),('sha256','short')]:
            with self.subTest(key=key):
                altered=copy.deepcopy(receipt)
                altered['rows'][0][key]=value
                with self.assertRaises(ValueError):
                    verify_teacher(altered,EXT,PARITY,TEACHER,INFERENCE)
        for key,value in [('seed',1),('backend','cpu'),('steps',9)]:
            with self.subTest(key=key):
                altered=copy.deepcopy(receipt)
                altered['config'][key]=value
                with self.assertRaises(ValueError):
                    verify_teacher(altered,EXT,PARITY,TEACHER,INFERENCE)


if __name__=='__main__':
    unittest.main()
