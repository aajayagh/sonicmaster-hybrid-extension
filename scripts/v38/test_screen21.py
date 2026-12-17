"""SC203 host validates synthetic *records*. Numerical code runs only on Kaggle."""
import unittest
from unittest.mock import patch

from . import screen21_dispatch as job
from . import screen21_audit as audit
from .dispatch import encode,sha


def record():
    cases=[]
    for k,n in job.PLANS:
        moving=int(k in ('wide','noise'))
        rows={m:dict(dense=0.,peak=0.,residual=0.,bound=0.,exchange=0.,pcm=0.,movement=moving,
                     clipped=int(k=='overload'),low_peak=0.,low_bound=0.,low_residual=0.,passed=True)
              for m in job.MODES}
        cases.append(dict(kind=k,n=n,frames=n//512+1,rows=rows,passed=True,excess=0.,no_op=0.,
                          improvement=moving))
    return dict(protocol=job.PROOF,stage='mel_response',cases=cases,passed=True,
                probes=dict.fromkeys(('geometry','endpoints','isolated','quiet','floor'),True),
                performance_scored=False,constructed_only=True,proposed=None)


class TestResponse(unittest.TestCase):
    def setUp(self):
        self.cfg=job.definition()
        self.data=record()

    def verify(self):
        return audit.verify_result(self.data,self.cfg,job.PROOF)

    def test_package_matches_registered_sources(self):
        self.assertEqual(job.OWNER,'maitvng')
        self.assertEqual(self.cfg['compute']['dataset_sources'],[])
        self.assertEqual(self.cfg['compute']['kernel_sources'],[])
        for update in (dict(tol=1.),dict(limit=6.),dict(compute={'internet':True})):
            with self.assertRaisesRegex(ValueError,'definition'):
                job.verify_sources(dict(self.cfg,registered_vn='synthetic',**update))
        files=job.dependency_files()
        self.assertEqual(self.cfg['payload'],{k:sha(v) for k,v in files.items()})
        files['screen.json']=encode(self.cfg)
        reg='a'*40
        proof=sha(files['screen.json'])
        files['binding.json']=encode(dict(protocol=proof,revision=reg,files={k:sha(v) for k,v in files.items()}))
        meta=dict(id=job.REF,title=job.SLUG,code_file='kernel.py',language='python',kernel_type='script',
                  is_private=True,enable_gpu=False,enable_internet=False,enable_tpu=False,
                  competition_sources=[],dataset_sources=[],kernel_sources=[])
        buf=job.prepare(files,meta,reg,proof)
        self.assertEqual(job.offline.unpack(buf),files)
        for update in (dict(dataset_sources=['audio']),dict(enable_gpu=True),dict(is_private=False),
                       dict(kernel_sources=['user/kernel']),dict(enable_internet=True)):
            with self.assertRaisesRegex(ValueError,'mounts'):
                job.prepare(files,dict(meta,**update),reg,proof)
        files[job.CODE[-1]]+=b'\n'
        with self.assertRaisesRegex(ValueError,'assembly'):
            job.prepare(files,meta,reg,proof)

    def test_preflight_changes_only_the_arithmetic_source(self):
        spec=job.read(job.REGISTRATION)
        self.assertEqual(job.digest(job.REGISTRATION),job.PROOF)
        job.verify_sources(spec)
        for update in (dict(tol=1.),dict(low=1.),dict(preflight={}),
                       dict(payload={**spec['payload'],job.CODE[-1]:'0'*64})):
            with self.assertRaisesRegex(ValueError,'screen definition'):
                job.verify_sources(dict(spec,**update))

    def test_complete_only(self):
        self.assertTrue(self.verify())
        case=self.data['cases'][-1]
        with patch.dict(case,improvement=0.),self.assertRaisesRegex(ValueError,'case decision'):
            self.verify()
        for k in ('residual','peak','dense','pcm','exchange','low_bound','low_residual','low_peak'):
            with self.subTest(key=k),patch.dict(case['rows']['coupled'],{k:1}),self.assertRaises(ValueError):
                self.verify()
        for k in ('excess','no_op','frames'):
            with patch.dict(case,{k:1.}),self.assertRaises(ValueError):
                self.verify()
        self.data['cases'].pop()
        with self.assertRaisesRegex(ValueError,'roster'):
            self.verify()

    def test_bounds_and_quiet_frames(self):
        for tag,edit in [('antiphase',dict(peak=1.e-9,bound=.01)),('identity',dict(movement=.01)),
                         ('silent',dict(peak=.1,bound=1.)),('overload',dict(clipped=0)),
                         ('wide',dict(movement=0.)),('noise',dict(low_bound=1.1e-5))]:
            case,=[c for c in self.data['cases'] if c['kind']==tag]
            with self.subTest(kind=tag),patch.dict(case['rows']['diagonal'],edit),self.assertRaises(ValueError):
                self.verify()

    def test_store_negative_findings(self):
        case=self.data['cases'][2]
        case['rows']['coupled'].update(dense=.001,passed=False)
        case['passed']=self.data['passed']=False
        self.assertFalse(self.verify())
        case['rows']['diagonal']['low_bound']=float('nan')
        with self.assertRaisesRegex(ValueError,'measurement'):
            self.verify()

    def test_do_not_resubmit(self):
        with patch.object(job,'packet',return_value={}),patch.object(job,'TICKET') as path, \
                patch.object(job,'authenticate') as auth:
            path.exists.return_value=True
            with self.assertRaisesRegex(ValueError,'allocated'):
                job.submit_once()
            auth.assert_not_called()
