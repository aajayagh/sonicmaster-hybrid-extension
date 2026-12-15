"""No numeric evaluation. Test protocol and negative receipt cases with fake fields."""
import json
import unittest
import symtable
import builtins
from pathlib import Path

from . import screen08_dispatch as run
from .panel_join import digest,plan_check
from .screen08_audit import verify_result


class MarginalCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=run.read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()

    def setUp(self):
        s=self.spec
        cases=[dict(panel=s['panel_digests']['balance21'],sources=n,systems=184,direct=45,routed=139,
                    clips=n*7,draws=10000,omissions=n,groups=g,weights=10001+n+g,
                    rejected=s['invalid_cases'],worst_drift=0.,passed=True) for n,g in [(12,12),(40,20)]]
        rows=[dict(fixture=k,shape=v,arm=a,required_l1=0.,frequency_l1=0.,frame_l1=0.,solver_l1=0.,
                   steps=1,support=True,stereo_cross=0.) for k,v in s['matrix']['shapes'].items()
              for a in s['matrix']['roles']]
        self.sample=dict(stage='marginal_parity',seed=42,protocol=run.PROOF,proposed=None,
                         performance_scored=False,constructed_only=True,passed=True,cases=cases,
                         exact=dict(iterations=1,analytic_l1=0.,residual=0.,near_disconnected_stopped=True),
                         scaling=rows)

    def test_provenance(self):
        self.assertEqual(run.digest(run.RUN/'protocol.json'),run.PROOF)
        self.assertEqual(self.spec['payload'],{k:run.sha(v) for k,v in self.files.items()})
        self.assertEqual(set(self.files),set(run.CODE)|{'plans.json','scripts/v37/frozen_stats.py'})
        self.assertEqual(self.spec['prior_panel'],run.digest(run.RUN.parent/'screen07/result.json'))
        self.assertEqual(self.spec['r21_protocol'],run.digest(run.RUN.parent/'r21/protocol.json'))
        self.assertEqual(self.spec['payload']['scripts/v38/matrix21.py'],
                         run.read(run.RUN.parent/'r21/protocol.json')['inputs']['modules']['matrix21.py'])
        self.assertEqual(self.spec['compute']['ref'],run.REF)
        self.assertEqual(self.spec['compute']['owners'],[run.OWNER])
        self.assertEqual(self.spec['compute']['kernel_sources']+self.spec['compute']['dataset_sources'],[])
        self.assertEqual(self.spec['compute']['gpu_hours_max'],0)

    def test_scope(self):
        plan,=json.loads(self.files['plans.json'])
        plan_check(plan,self.spec['panel_digests']['balance21'])
        self.assertEqual(plan['protocol'],self.spec['r21_protocol'])
        self.assertEqual(plan['candidate'],'balance21')
        self.assertEqual([len(plan[w]) for w in ('arms','direct','routes')],[184,45,139])
        self.assertEqual(list(plan['routes'])[4],self.spec['paired_route'])
        self.assertEqual(digest(plan),self.spec['panel_digests']['balance21'])
        self.assertEqual(self.spec['matrix']['steps'],1024)
        self.assertEqual(self.spec['matrix']['required'],1e-6)
        self.assertEqual(self.spec['matrix']['solver'],2e-7)
        self.assertTrue(verify_result(self.sample,self.spec))

    def test_adverse_result_is_preserved(self):
        self.sample['exact']['near_disconnected_stopped']=False
        with self.assertRaisesRegex(ValueError,'inconsistent result'):
            verify_result(self.sample,self.spec)
        self.sample['passed']=False
        self.assertFalse(verify_result(self.sample,self.spec))

    def test_incomplete_case(self):
        self.sample['scaling'].pop()
        with self.assertRaisesRegex(ValueError,'matrix scope'):
            verify_result(self.sample,self.spec)

    def test_failed_axis(self):
        self.sample['scaling'][0]['frame_l1']=.01
        with self.assertRaisesRegex(ValueError,'axis record'):
            verify_result(self.sample,self.spec)

    def test_axis_ablation(self):
        self.sample['scaling'][1]['frame_l1']=.01
        self.assertTrue(verify_result(self.sample,self.spec))

    def test_invalid_waveform_use(self):
        self.sample['performance_scored']=True
        with self.assertRaisesRegex(ValueError,'scope'):
            verify_result(self.sample,self.spec)

    def test_no_unresolved_worker_symbols(self):
        def missing(scope,known):
            for v in scope.get_symbols():
                if v.is_global() and v.is_referenced() and v.get_name() not in known:
                    yield v.get_name()
            for t in scope.get_children():
                yield from missing(t,known)
        for f in Path('scripts/v38').glob('screen08_*.py'):
            syms=symtable.symtable(f.read_text(),str(f),'exec')
            defined={s.get_name() for s in syms.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
            self.assertFalse(list(missing(syms,defined|set(dir(builtins))|{'__name__','__file__'})))
