"""Compile the package and test metadata with invented receipts. No numerical operations."""
import ast
import copy
import json
import unittest

from . import screen15_dispatch as job
from .common import read, digest
from .dispatch import sha
from .screen15_audit import verify_result


class Contract(unittest.TestCase):
    def setUp(self):
        self.cfg=read(job.RUN/'protocol.json')

    def test_registration(self):
        cfg=self.cfg
        job.verify_sources(cfg)
        self.assertEqual(digest(job.RUN/'protocol.json'),job.PROOF)
        files=job.dependency_files()
        self.assertEqual(set(files),set(job.CODE)|{'plans.json'})
        self.assertEqual(cfg['plans'],json.loads(files['plans.json']))
        self.assertEqual(len({r[0] for r in cfg['plans']}),15)
        self.assertEqual(len(set(cfg['invalid'])),8)
        self.assertEqual(cfg['payload'],{k:sha(v) for k,v in files.items()})
        c=cfg['compute']
        self.assertEqual(c['dataset_sources']+c['kernel_sources'],[])
        self.assertTrue(c['private'] and not c['internet'])
        self.assertEqual((c['jobs'],c['cpu_hours_max'],c['gpu_hours_max']),(1,1,0))
        self.assertNotEqual(job.OWNER,'aajayagh')
        for k in job.CODE:
            for node in ast.walk(ast.parse(files[k])):
                if isinstance(node,ast.Import):
                    self.assertLessEqual({v.name for v in node.names},{'hashlib','json','time','numpy'})
                if isinstance(node,ast.ImportFrom):
                    self.assertIn(node.module,{'pathlib','scipy.linalg','threadpoolctl','covariance_gain'})
        for token in (b'pq.json',b'clean.flac',b'source_id',b'guard_errors',b'method23',b'input.flac'):
            self.assertNotIn(token,files[job.CODE[0]]+files[job.CODE[1]])

    def mock_receipt(self):
        items=[]
        for name,n in self.cfg['plans']:
            errors=dict.fromkeys(('energy','covariance','qr','exchange','gain','permuted','repeat','silent'),0.)
            if name not in ('real_pair','sparse','tonal','diffuse','wide'):
                errors['expected']=0.
            items.append(dict(kind=name,count=n,rank=1,db=4.,retained=.75 if name=='saturating' else 1.,
                              spread=1.,correction=.2,errors=errors,cast=0.,ok=True))
        return dict(stage='covariance_parity',protocol=job.PROOF,cases=items,rejected=self.cfg['invalid'],
                    proposed=None,performance_scored=False,constructed_only=True,passed=True)

    def test_reject_wrong_scope_and_incomplete_coverage(self):
        data=self.mock_receipt()
        self.assertTrue(verify_result(data,self.cfg))
        for k,v in (('protocol',''),('cases',data['cases'][1:]),('passed',False),('proposed','x'),
                    ('constructed_only',False),('rejected',data['rejected'][:-1]),('performance_scored',True)):
            with self.assertRaises(ValueError):
                verify_result(dict(data,**{k:v}),self.cfg)

    def test_error_and_invariance_checks(self):
        for field,v in [('db',4.01),('cast',1.1e-6),('spread',0.),('correction',0.),
                        ('rank',4),('retained',.7),('ok',False)]:
            obj=self.mock_receipt()
            obj['cases'][-2][field]=v
            with self.assertRaises(ValueError):
                verify_result(obj,self.cfg)
        obj=self.mock_receipt()
        for metric in obj['cases'][0]['errors']:
            for value in (-1.,1.1e-8,float('nan')):
                bad=copy.deepcopy(obj)
                bad['cases'][0]['errors'][metric]=value
                with self.assertRaises(ValueError):
                    verify_result(bad,self.cfg)
        obj['cases'][0]['errors']['energy']=2e-8
        obj['cases'][0]['ok']=obj['passed']=False
        self.assertFalse(verify_result(obj,self.cfg))
