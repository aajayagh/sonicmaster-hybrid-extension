from unittest import TestCase
from unittest.mock import patch
from . import screen23_audit as audit, screen23_dispatch as job
from .dispatch import sha, encode


def constructed():
    tests=dict.fromkeys(('plateau','silent','unique','drift','brent'),True)
    cases=[]
    for k,n in job.PLANS:
        move=int(k in ('wide','noise'))
        rows={m:dict(peak=move,residual=0.,pcm=0.,changed=move,over=int(k=='overload'),
                     target_error=0.,execution_error=0.) for m in job.MODES}
        errors=dict.fromkeys(('equivalent','brent','zero_sum','offset','idempotent','normal','pairs'),0.)
        cases.append(dict(kind=k,n=n,frames=n//512+1,errors=errors,peak=4*move,saturated=move,before=move,
                          rows=rows,delta_gain=move,delta_pcm=move,changed=move,delta_shape=move))
    return dict(stage='shape_command',protocol=job.PROOF,probes=tests,cases=cases,proposed=None,passed=True,
                constructed_only=True,performance_scored=False)


class TestShape(TestCase):
    def setUp(self):
        self.cfg=job.definition()
        self.data=constructed()

    def verify(self):
        return audit.verify_result(self.data,self.cfg,job.PROOF)

    def test_coverage(self):
        self.assertTrue(self.verify())
        for key in self.data['probes']:
            with patch.dict(self.data['probes'],{key:False}),self.assertRaisesRegex(ValueError,'decision'):
                self.verify()
        self.data['cases'].reverse()
        with self.assertRaisesRegex(ValueError,'roster'):
            self.verify()

    def test_clone_detected(self):
        for case in self.data['cases']:
            if case['kind'] not in ('wide','noise'):
                continue
            for values in (dict(delta_gain=1e-11),dict(delta_shape=0.),dict(delta_pcm=1e-8),
                           dict(changed=0,delta_pcm=0.),dict(saturated=0,peak=3.)):
                with patch.dict(case,values),self.assertRaisesRegex(ValueError,'decision'):
                    self.verify()

    def test_failed_result_is_recorded(self):
        c=self.data['cases'][1]
        for key in c['errors']:
            with patch.dict(c['errors'],{key:1e-8}),self.assertRaisesRegex(ValueError,'decision'):
                self.verify()
        c['errors']['zero_sum']=1e-4
        self.data['passed']=False
        self.assertFalse(self.verify())
        with patch.dict(c['errors'],brent=float('nan')),self.assertRaisesRegex(ValueError,'error record'):
            self.verify()

    def test_counts_and_modes(self):
        for c in self.data['cases']:
            with patch.dict(c,changed=-1),self.assertRaisesRegex(ValueError,'count'):
                self.verify()
            for m in job.MODES:
                for key in ('pcm','residual','peak','over'):
                    with patch.dict(c['rows'][m],{key:10**9}),self.assertRaises(ValueError):
                        self.verify()
                if c['kind']=='overload':
                    with patch.dict(c['rows'][m],over=0),self.assertRaisesRegex(ValueError,'decision'):
                        self.verify()

    def test_assemble_without_kaggle(self):
        self.assertEqual(job.OWNER,'maitvng')
        self.assertEqual(job.CODE[:len(job.parent.CODE)],job.parent.CODE)
        job.verify_sources(dict(self.cfg,registered_vn='constructed'))
        with self.assertRaisesRegex(ValueError,'definition'):
            job.verify_sources(dict(self.cfg,tol=1.,registered_vn='constructed'))
        f=job.dependency_files()
        self.assertEqual({k:sha(v) for k,v in f.items()},self.cfg['payload'])
        f['screen.json']=encode(self.cfg)
        h,rev=sha(f['screen.json']),'a'*40
        f['binding.json']=encode(dict(protocol=h,revision=rev,files={k:sha(v) for k,v in f.items()}))
        meta=dict(id=job.REF,title=job.SLUG,code_file='kernel.py',language='python',kernel_type='script',
                  is_private=True,enable_gpu=False,enable_internet=False,enable_tpu=False,
                  competition_sources=[],dataset_sources=[],kernel_sources=[])
        self.assertEqual(job.offline.unpack(job.prepare(f,meta,rev,h)),f)
        for value in (dict(dataset_sources=['song']),dict(kernel_sources=['run']),dict(enable_internet=True),
                      dict(enable_gpu=True),dict(is_private=False)):
            with self.assertRaisesRegex(ValueError,'mounts'):
                job.prepare(f,dict(meta,**value),rev,h)
        f[job.CODE[-1]]+=b'\n'
        with self.assertRaisesRegex(ValueError,'assembly'):
            job.prepare(f,meta,rev,h)

    def test_frozen_protocol(self):
        self.assertEqual(job.digest(job.REGISTRATION),job.PROOF)
        job.verify_sources(job.read(job.REGISTRATION))

    def test_no_resubmission(self):
        with patch.object(job,'packet',return_value={}),patch.object(job,'TICKET') as ticket, \
                patch.object(job,'authenticate') as auth:
            ticket.exists.return_value=True
            with self.assertRaisesRegex(ValueError,'allocated'):
                job.submit_once()
            auth.assert_not_called()
