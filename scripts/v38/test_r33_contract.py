"""Check the design, frozen inputs and coordinator only. No off-Kaggle inference or bootstrap."""
import base64
import json
import unittest
import zlib
from unittest.mock import patch

from . import round33 as run
from .common import digest, read
from .dispatch import encode, sha


class R33Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(run.RUN/'protocol.json')
        cls.raw = run.verified_attachment(cls.spec, False)

    def test_legacy_panel(self):
        p = self.spec
        self.assertEqual(digest(run.RUN/'protocol.json'), run.PROOF)
        run.verify_sources(p)
        old = read(run.RUN.parent/'r23/protocol.json')
        self.assertEqual(p['control_names'], old['control_names'])
        self.assertEqual([p['target']],old['alternatives'])
        self.assertNotIn('X',p['control_names'])
        self.assertEqual(p['decision'], dict(status='diagnostic_only',eligible=[],proposed=None))
        self.assertEqual(p['alternatives'], [])
        self.assertEqual(len(p['control_names']),188)
        self.assertEqual(set(p['parent']),set(run.design.PARENTS))
        self.assertEqual(set(p['attachment']['sources']), {'r21','r23'})

    def test_order_and_omissions(self):
        extra = json.loads(self.raw)
        ids = run.design.source.index()
        self.assertEqual(sha(encode(ids)),extra['order'])
        self.assertEqual(set(extra), {'reference','means','new','order','parents'})
        self.assertEqual(len(extra['new']),10)
        self.assertEqual(set(extra['means']),set(self.spec['control_names']) | {'shape23'})
        self.assertEqual(len(extra['reference']['matched']),83)
        for col in extra['new'].values():
            self.assertEqual(set(col),{'pq','ssim'})
            self.assertTrue(all(len(v)==560 for v in col.values()))
        for name in ids + run.design.source.order(ids):
            self.assertNotIn(encode(name),self.raw)

    def test_corrupt_bindings(self):
        spec = self.spec
        record = spec['attachment']
        with patch.object(run.design,'attachment',return_value=(
                self.raw,record,spec['extra_outputs'],spec['order'])):
            for key, val in [('order','f'*64),('attachment',dict(record,sha='0'*64)),
                             ('attachment',dict(record,size=0)),('extra_outputs',spec['extra_outputs'][:-1])]:
                with self.assertRaises(AssertionError):
                    run.verified_attachment(dict(spec,**{key:val}),False)

    def test_no_alternative_or_holdout(self):
        p = self.spec
        with patch.object(run.design,'definition',return_value={k:v for k,v in p.items() if k!='registered_vn'}):
            for key, value in [('alternatives',['shape23']),('fixed',dict(p['fixed'],prob_right=1)),
                               ('control_names',p['control_names']+['X']),('weights','0'*64),
                               ('data',dict(p['data'],split='other')),('decision',dict(p['decision'],eligible=['sum23']))]:
                with self.assertRaises(AssertionError):
                    run.verify_sources(dict(p,**{key:value}))

    def test_frozen_worker_and_size(self):
        files = run.dependency_files()
        self.assertEqual({k:sha(v) for k,v in files.items()},self.spec['payload'])
        files['screen.json'] = (run.RUN/'protocol.json').read_bytes()
        files['extra.json'] = self.raw
        self.assertEqual(sha(self.raw),self.spec['attachment']['sha'])
        packed = base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
        self.assertLess(len(packed),850000)
        self.assertEqual(run.design.base.OWNER,run.OWNER)
        self.assertEqual(self.spec['compute']['dataset_sources'],[run.design.base.old.DATASET])
        self.assertTrue(self.spec['compute']['private'])
        self.assertFalse(self.spec['compute']['internet'])
