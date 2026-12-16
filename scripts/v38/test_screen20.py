"""Construct only receipt dictionaries. No synthetic audio or numerical experiment on the host."""
import unittest
from unittest.mock import patch
from . import screen20_dispatch as job, screen20_audit as audit, screen_offline
from .dispatch import sha


def mock_record():
    cases=[]
    for kind,n in job.PLANS:
        rows={role:dict(blocks=n//512,rank_one=0,fallback=0,global_gram=0.,block_gram=0.,
                        block_energy=0.,objective=0.,pcm=0.,exchange=0.,
                        clipped=int(kind=='overload'),after_export=0.,passed=True,
                        identity=0. if kind in ('identity','silent') else None,
                        movement=float(kind in ('wide','noise'))) for role in job.MODES}
        cases.append(dict(kind=kind,n=n,replay=0.,passed=True,rows=rows))
    return dict(protocol=job.PROOF,stage='lapped_stereo',cases=cases,passed=True,
                probes=dict.fromkeys(('polar','silent','unavailable','mono','deficient'),True),
                performance_scored=False,constructed_only=True,proposed=None)


class LappedTest(unittest.TestCase):
    def setUp(self):
        self.cfg=job.definition()

    def test_locked_scope(self):
        self.assertEqual(job.OWNER,'maitvng')
        self.assertEqual(self.cfg['compute']['dataset_sources'],[])
        self.assertEqual(self.cfg['compute']['kernel_sources'],[])
        self.assertEqual(self.cfg['payload'],{k:sha(v) for k,v in job.dependency_files().items()})
        with self.assertRaises(ValueError):
            screen_offline.submit(job)
        for change in (dict(pre=1.),dict(block=2048),dict(compute={'internet':True})):
            with self.assertRaises(ValueError):
                job.verify_sources(dict(self.cfg,registered_vn='stub',**change))

    def test_coverage(self):
        data=mock_record()
        self.assertTrue(audit.verify_result(data,self.cfg))
        for item in ('objective','global_gram','exchange','pcm','block_gram','block_energy','fallback'):
            row=data['cases'][-1]['rows']['lapped']
            with self.subTest(item=item),patch.dict(row,{item:1}),self.assertRaises(ValueError):
                audit.verify_result(data,self.cfg)
        data['cases'].pop()
        with self.assertRaises(ValueError):
            audit.verify_result(data,self.cfg)

    def test_negative_results_retained(self):
        data=mock_record()
        case=data['cases'][-1]
        case['rows']['direct'].update(passed=False,block_gram=.04)
        data['passed']=case['passed']=False
        self.assertFalse(audit.verify_result(data,self.cfg))
        case['rows']['direct']['block_gram']=float('nan')
        with self.assertRaises(ValueError):
            audit.verify_result(data,self.cfg)

    def test_no_duplicate_or_unacknowledged_dispatch(self):
        with patch.object(job,'packet',return_value={}),patch.object(job,'TICKET') as path, \
                patch.object(job,'authenticate') as auth:
            path.exists.return_value=True
            with self.assertRaises(ValueError):
                job.submit_once()
            auth.assert_not_called()
