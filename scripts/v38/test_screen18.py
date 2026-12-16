"""Receipt-only tests. Do not import the numerical implementation on the host."""
import ast
import copy
import unittest

from . import screen18_dispatch as job
from .common import digest, read
from .dispatch import sha
from .screen18_audit import verify_result


class SharedPhase(unittest.TestCase):
    def setUp(self):
        self.spec = read(job.RUN/'protocol.json')

    def test_scope_and_manifest(self):
        job.verify_sources(self.spec)
        self.assertEqual(job.PROOF, digest(job.RUN/'protocol.json'))
        self.assertEqual(self.spec['compute'], dict(owners=[job.OWNER], ref=job.REF, jobs=1,
            cpu_hours_max=1, gpu_hours_max=0, private=True, internet=False, kernel_sources=[], dataset_sources=[]))
        files = job.dependency_files()
        self.assertEqual({p: sha(data) for p, data in files.items()}, self.spec['payload'])
        self.assertEqual(self.spec['parent']['protocol'], job.prior.PROOF)
        self.assertEqual(self.spec['plans'], read(job.prior.RUN/'protocol.json')['plans'])
        self.assertEqual(self.spec['modes'], ['fixed', 'joint', 'mirror', 'independent'])
        self.assertEqual(len(self.spec['plans'])*len(job.MODES), 48)
        for name in job.CODE[-2:]:
            src = files[name]
            for forbidden in (b'clean.flac', b'pq.json', b'network.npz', b'source_id', b'/kaggle/input'):
                self.assertNotIn(forbidden, src)
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import):
                    self.assertLessEqual({v.name for v in node.names}, {'json', 'time', 'numpy', 'torch', 'soundfile'})
                if isinstance(node, ast.ImportFrom):
                    self.assertIn(node.module, ('pathlib', 'threadpoolctl', 'scripts.extension.v4_models',
                        'phase_step', 'screen16_worker', 'spatial_gain'))

    def fixture(self):
        cases = []
        for label, n in self.spec['plans']:
            row = dict(objective=0., power=0., cross=0., ordering=0., residual=0., change=0., exchange=0.,
                       identity=0. if label in ('identity', 'silent') else None, clip_count=int(label=='overload'),
                       pcm=0., after_inverse=0., after_export=0., passed=True)
            cases.append(dict(kind=label, n=n, chord=0., replay=0., passed=True,
                              modes={m: row.copy() for m in job.MODES}))
        return dict(stage='shared_phase', protocol=job.PROOF, constructed_only=True, proposed=None,
                    performance_scored=False, cases=cases, probes=dict.fromkeys(job.MODES, True), passed=True)

    def test_missing_or_changed_scope(self):
        good = self.fixture()
        self.assertTrue(verify_result(good, self.spec))
        for k, v in [('protocol', ''), ('proposed', 'joint'), ('performance_scored', True),
                     ('constructed_only', False), ('cases', good['cases'][:-1]), ('probes', {}),
                     ('probes', dict(good['probes'], joint=1))]:
            with self.assertRaises(ValueError):
                verify_result(dict(good, **{k:v}), self.spec)
        good['cases'][-1]['modes'].pop('independent')
        with self.assertRaises(ValueError):
            verify_result(good, self.spec)

    def test_false_pass(self):
        good = self.fixture()
        for kind, mode, k, v in [('wide', None, 'chord', .001), ('tones', None, 'replay', .001),
                ('mono', 'joint', 'objective', .001), ('noise', 'mirror', 'ordering', .001),
                ('antiphase', 'independent', 'power', .001), ('left', 'joint', 'cross', .001),
                ('identity', 'independent', 'identity', None), ('silent', 'joint', 'after_export', .001),
                ('moving', 'fixed', 'change', .001), ('bursts', 'joint', 'residual', True),
                ('wide', 'mirror', 'exchange', 2e-5), ('delayed', 'independent', 'pcm', 1e-6),
                ('overload', 'mirror', 'clip_count', 0), ('mono', 'fixed', 'after_inverse', float('nan'))]:
            data = copy.deepcopy(good)
            case, = [c for c in data['cases'] if c['kind']==kind]
            obj = case['modes'][mode] if mode else case
            obj[k] = v
            with self.assertRaises(ValueError, msg=(kind, mode, k)):
                verify_result(data, self.spec)

    def test_descriptive_items_and_real_failures(self):
        data = self.fixture()
        case = data['cases'][-1]
        case['modes']['independent'].update(cross=.8, after_export=.9)
        case['modes']['joint'].update(change=.5, after_inverse=.6)
        self.assertTrue(verify_result(data, self.spec))
        case['modes']['joint'].update(cross=.8, passed=False)
        data['passed'] = case['passed'] = False
        self.assertFalse(verify_result(data, self.spec))
        data = self.fixture()
        data['probes']['joint'] = data['passed'] = False
        self.assertFalse(verify_result(data, self.spec))
