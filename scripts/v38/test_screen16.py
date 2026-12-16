"""Tests of dispatch bindings and acceptance logic with invented records only."""
import ast
import copy
import unittest

from . import screen16_dispatch as job
from .common import digest, read
from .dispatch import sha
from .screen16_audit import verify_result


class RoundTrip(unittest.TestCase):
    def setUp(self):
        self.spec=read(job.RUN/'protocol.json')

    def test_manifest(self):
        cfg=self.spec
        job.verify_sources(cfg)
        self.assertEqual(job.PROOF,digest(job.RUN/'protocol.json'))
        files=job.dependency_files()
        self.assertEqual(cfg['payload'],{k:sha(v) for k,v in files.items()})
        self.assertEqual(len(files),5)
        self.assertEqual(cfg['parent']['protocol'],job.previous.PROOF)
        self.assertEqual(cfg['modes'],['free','constant','projected'])
        self.assertEqual(len({k for k,n in cfg['plans']}),12)
        self.assertEqual(cfg['plans'][-1],['wide',1320960])
        self.assertEqual(cfg['compute']['kernel_sources']+cfg['compute']['dataset_sources'],[])
        self.assertFalse(cfg['compute']['internet'])
        self.assertTrue(cfg['compute']['private'])
        for k in job.CODE[1:]:
            tree=ast.parse(files[k])
            for token in (b'pq.json',b'clean.flac',b'guard_errors',b'source_id',b'network.npz',b'R23'):
                self.assertNotIn(token,files[k])
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):
                    self.assertLessEqual({v.name for v in node.names},
                                         {'numpy','torch','soundfile','json','hashlib','time'})
                if isinstance(node,ast.ImportFrom):
                    self.assertIn(node.module,{'pathlib','scripts.extension.v4_models','covariance_gain',
                                               'threadpoolctl','spatial_gain','io'})

    def mock(self):
        cases=[]
        for name,n in self.spec['plans']:
            row=dict(energy=0.,covariance=0.,peak_db=3.9,exchange=0.,pcm_error=0.,passed=True,
                     identity=0. if name in ('silent','identity') else None,
                     clip_count=int(name=='overload'),after_inverse=.2,after_export=0. if name=='silent' else .4)
            cases.append(dict(kind=name,n=n,contracted=0,min_alpha=1.,passed=True,
                              modes={mode:row.copy() for mode in job.MODES}))
        return dict(protocol=job.PROOF,stage=self.spec['stage'],constructed_only=True,
                    performance_scored=False,proposed=None,cases=cases,passed=True)

    def test_absent_or_unsafe_results(self):
        data=self.mock()
        self.assertTrue(verify_result(data,self.spec))
        for key,value in (('cases',data['cases'][:-1]),('passed',False),('protocol',''),
                          ('performance_scored',True),('proposed','x'),('constructed_only',False)):
            with self.assertRaises(ValueError):
                verify_result(dict(data,**{key:value}),self.spec)
        for name,key,v in [('silent','after_export',.1),('identity','identity',None),
                           ('identity','identity',1.1e-5),('overload','clip_count',0),
                           ('wide','pcm_error',1e-6),('wide','covariance',1.1e-6),
                           ('mono','energy',1.1e-6),('tones','exchange',1.1e-5),
                           ('delayed','peak_db',4.1),('moving','after_inverse',float('nan'))]:
            obj=copy.deepcopy(data)
            item,=[c for c in obj['cases'] if c['kind']==name]
            item['modes']['projected'][key]=v
            with self.assertRaises(ValueError):
                verify_result(obj,self.spec)

    def test_do_not_promote_diagnostic_to_gate(self):
        data=self.mock()
        last=data['cases'][-1]
        last['modes']['free']['covariance']=.9
        last['modes']['projected']['after_export']=.9
        self.assertTrue(verify_result(data,self.spec))
        last['modes']['constant']['covariance']=.1
        data['passed']=last['passed']=last['modes']['constant']['passed']=False
        self.assertFalse(verify_result(data,self.spec))
