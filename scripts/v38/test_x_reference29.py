"""Negative controls for the R29/R31 input reference, without executing score code."""
import copy
import unittest
from unittest.mock import patch

from . import x_reference29 as x, stage29, audit29
from .common import R, read
from .dispatch import encode, sha


class CheckInputReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(R.parent/'r29/protocol.json')
        cls.original = read(R.parent/'r26/result.json')['systems']['X']
        cls.full = x.reference(cls.spec)

    def test_only_missing_scalar(self):
        data, _, history = x.verified_prior(self.spec)
        self.assertEqual(history, self.spec['inputs']['history'])
        self.assertEqual(data['points']['X'], self.full)
        self.assertEqual(len(data['points']), 190)
        reduced = copy.deepcopy(data['points'])
        del reduced['X']['fad_clap']
        self.assertEqual(sha(encode(reduced)), history['points'])
        self.assertTrue(all(set(data['points'][k]) == {'pq','ssim','kl1000','fad_clap'}
                            for k in ('A0','M0','X','b100k5','h100k5')))

    def test_missing_changed_extra(self):
        for bad in (self.original, dict(self.full, pq=self.full['pq']+1e-12),
                    dict(self.full, another=0), dict(self.full, fad_clap=float('nan')),
                    dict(self.full, fad_clap=-1), dict(self.full, fad_clap=True)):
            with self.assertRaises(AssertionError):
                x.complete({'X':self.original}, bad)
        with self.assertRaises(AssertionError):
            x.complete({'X':self.full}, self.full)

    def test_receipt_or_weight_mismatch(self):
        for field in ('result','protocol','receipt','weights'):
            cfg = copy.deepcopy(self.spec)
            (cfg if field=='weights' else cfg['parent']['r25'])[field] = '0'*64
            with self.assertRaises(AssertionError):
                x.reference(cfg)

    def test_assembled_digest_required(self):
        with patch.object(x, 'reference', return_value=dict(self.full, fad_clap=self.full['fad_clap']+.01)):
            with self.assertRaises(AssertionError):
                x.verified_prior(self.spec)

    def test_consumer_paths(self):
        self.assertIs(stage29.verified_prior, x.verified_prior)
        self.assertIs(audit29.verified_prior, x.verified_prior)
