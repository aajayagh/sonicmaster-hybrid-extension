"""Only synthetic receipts and package inspection on the coordinator."""
from unittest import TestCase
from unittest.mock import patch
from . import screen22_dispatch as job
from . import screen22_audit as audit
from .dispatch import encode, sha


class TestSourcePanel(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = job.read(job.REGISTRATION)
        cls.files = job.dependency_files()

    def setUp(self):
        cases = []
        for name,p,d in [('r35',211,70),('r36',213,72)]:
            for n in [11,40]:
                cases.append(dict(panel=name,policies=p,direct=d,routes=141,sources=n,clips=n*7,
                                  lookups=p*15,dense=14*n*p,comparisons=120,rejected=audit.FAULTS,
                                  worst=1.e-10,passed=True))
        self.data = dict(stage='fresh_guard_parity',protocol=job.PROOF,seed=42,cases=cases,passed=True,
                         performance_scored=False,constructed_only=True,proposed=None)

    def verify(self):
        return audit.verify_result(self.data,self.spec,job.PROOF)

    def test_published_inputs(self):
        self.assertEqual(job.digest(job.REGISTRATION),job.PROOF)
        self.assertEqual(self.spec['payload'],{k:sha(v) for k,v in self.files.items()})
        self.assertIn('scripts/v37/frozen_stats.py',self.files)
        self.assertEqual(self.spec['generator'],{k:job.digest(job.ROOT/k) for k in job.SOURCES})
        with patch.object(job,'dependency_files',return_value=self.files):
            job.verify_sources(self.spec)
            for change in [dict(seed=9),dict(sizes=[11]),dict(tolerance=.1),dict(compute={})]:
                with self.assertRaisesRegex(ValueError,'definition'):
                    job.verify_sources(dict(self.spec,**change))

    def test_private_package(self):
        files = {**self.files,'screen.json':job.REGISTRATION.read_bytes()}
        rev = 'a'*40
        files['binding.json'] = encode(dict(protocol=job.PROOF,revision=rev,
                                            files={k:sha(v) for k,v in files.items()}))
        meta = dict(id=job.REF,title=job.SLUG,code_file='kernel.py',language='python',kernel_type='script',
                    is_private=True,enable_gpu=False,enable_internet=False,enable_tpu=False,
                    competition_sources=[],dataset_sources=[],kernel_sources=[])
        self.assertEqual(job.REF,'maitvng/sc203-v38-screen22-r1')
        self.assertEqual(job.offline.unpack(job.prepare(files,meta,rev,job.PROOF)),files)
        for change in [dict(is_private=False),dict(enable_internet=True),dict(enable_gpu=True),
                       dict(kernel_sources=['other']),dict(dataset_sources=['audio'])]:
            with self.assertRaisesRegex(ValueError,'mounts'):
                job.prepare(files,dict(meta,**change),rev,job.PROOF)
        files[job.GENERATED] += b'\n'
        with self.assertRaisesRegex(ValueError,'assembly'):
            job.prepare(files,meta,rev,job.PROOF)

    def test_exhaustive_coverage(self):
        self.assertTrue(self.verify())
        for change in [dict(panel='r35'),dict(direct=70),dict(routes=142),dict(clips=281),dict(dense=0),
                       dict(lookups=1),dict(comparisons=119),dict(rejected=audit.FAULTS[1:])]:
            with patch.dict(self.data['cases'][-1],change),self.assertRaises(ValueError):
                self.verify()
        self.data['cases'].reverse()
        with self.assertRaisesRegex(ValueError,'panel'):
            self.verify()

    def test_scope_and_holds(self):
        for key, val in [('performance_scored',True),('proposed','agree36'),('constructed_only',False)]:
            with patch.dict(self.data,{key:val}),self.assertRaisesRegex(ValueError,'scope'):
                self.verify()
        row = self.data['cases'][0]
        for v in (-1.,1.e-9,True,float('nan'),float('inf')):
            with patch.dict(row,worst=v),self.assertRaisesRegex(ValueError,'numerical'):
                self.verify()
        row.update(worst=1.e-9,passed=False)
        with self.assertRaisesRegex(ValueError,'decision'):
            self.verify()
        self.data['passed']=False
        self.assertFalse(self.verify())
