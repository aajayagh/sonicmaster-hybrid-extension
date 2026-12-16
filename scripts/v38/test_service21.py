"""No service calls. Verify rejection of stale admission evidence and duplicate leases."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from . import service21 as svc,round21 as p
from .common import read,digest
from .dispatch import sha


class SameInputs(unittest.TestCase):
    def setUp(self):
        self.row=read(svc.RECORD)
        self.code=b'example'
        self.params=dict(ref='owner/name',is_private=True,current_version_number=1,enable_gpu=False,
                         enable_tpu=False,enable_internet=False,model_data_sources=[],competition_data_sources=[],
                         dataset_data_sources=['d'],kernel_data_sources=['k2','k1'])

    def test_evidence(self):
        self.assertEqual(self.row['hold'],digest(p.RUN/'dispatch_hold.json'))
        self.assertEqual(self.row['later'],svc.receipt())
        self.assertEqual(self.row['scope'],svc.registered(svc.wave.assignment('render')))
        self.assertEqual(len(self.row['scope']['kernels']),6)
        for key,n in [('mean21',4),('inverse21',3)]:
            self.assertEqual(self.row['unchanged'][key],svc.historical(key))
            self.assertEqual(self.row['unchanged'][key]['denials'],n)
            self.assertEqual(self.row['scope'],svc.registered(p.job(key)))
            self.assertGreater(self.row['later']['bytes'],self.row['unchanged'][key]['bytes'])

    def test_identity(self):
        def verify(params,code):
            return svc.scope(SimpleNamespace(**params),'owner/name',code,sha(self.code))
        self.assertEqual(verify(self.params,self.code),dict(datasets=['d'],kernels=['k1','k2']))
        for field,bad in [('is_private',False),('current_version_number',2),('enable_gpu',True),
                          ('enable_tpu',True),('enable_internet',True),('model_data_sources',['extra']),
                          ('competition_data_sources',['extra']),('ref','owner/other')]:
            with self.assertRaises(ValueError):
                verify({**self.params,field:bad},self.code)
        with self.assertRaises(ValueError):
            verify(self.params,b'changed')

    def test_old_batch_cannot_be_replayed(self):
        for key in svc.ORDER:
            for mode in ({},{'admitted':True},{'renew':True},{'retry':True}):
                with patch.object(p,'authenticate',side_effect=AssertionError('network')):
                    with self.assertRaisesRegex(ValueError,'Original admission batch closed'):
                        p.submit(key,**mode)

    def test_no_duplicate_or_second_after_denial(self):
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as folder,patch.object(p,'LOCAL',Path(folder)), \
                patch.object(p,'protocol',side_effect=RuntimeError('past preflight')):
            with self.assertRaisesRegex(RuntimeError,'past preflight'):
                p.submit('mean21',service=True)
            p.restored('mean21').parent.mkdir()
            p.restored('mean21').touch()
            with self.assertRaises(AssertionError):
                p.submit('mean21',service=True)
            (p.LOCAL/'service-denied').mkdir()
            (p.LOCAL/'service-denied'/p.job('mean21')['slug']).touch()
            with self.assertRaises(AssertionError):
                p.submit('inverse21',service=True)
            with self.assertRaises(AssertionError):
                p.submit('band21',service=True)
