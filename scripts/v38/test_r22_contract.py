"""R22 integrity and display checks on the coordinator. No numerical analysis."""
import ast
import builtins
import copy
import json
import symtable
import unittest
from collections import Counter
from pathlib import Path

from . import round22 as run
from .audit22 import expected, supported, verify_interval
from .common import digest, read
from .dispatch import sha


class StereoContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(run.RUN / 'protocol.json')
        cls.files = run.dependency_files()

    def test_archived_parent(self):
        run.verify_sources(self.spec)
        self.assertEqual(digest(run.RUN / 'protocol.json'), run.PROOF)
        self.assertEqual({k: sha(v) for k, v in self.files.items()}, self.spec['payload'])
        self.assertEqual(self.spec['clean_manifest'], sha(self.files['plans.json']))
        self.assertEqual(self.spec['compute']['owners'], [run.OWNER])
        self.assertEqual(self.spec['compute']['ref'], run.REF)
        self.assertEqual(self.spec['compute']['dataset_sources'] + self.spec['compute']['kernel_sources'], [])
        self.assertEqual(len(self.spec['control_names']), 167)
        self.assertEqual(self.spec['alternatives'], [])
        altered = copy.deepcopy(self.spec)
        altered['pairs'][0].reverse()
        with self.assertRaises(AssertionError):
            run.verify_sources(altered)

    def test_fields_and_keys_only(self):
        t = json.loads(self.files['plans.json'])
        self.assertEqual(set(t), {'groups', 'stereo', 'columns'})
        self.assertEqual(Counter(t['groups']), dict.fromkeys(range(80), 7))
        self.assertEqual(len(t['stereo']), 81)
        self.assertEqual(len({t['groups'][i] for i in t['stereo']}), 47)
        self.assertEqual(set(t['columns']), {'e100k5', 'power17', 'b100k5', 'teacher17'})
        for arm, fields in t['columns'].items():
            sizes = {'absolute': 560, 'covariance': 560}
            if arm in ('e100k5', 'power17'):
                sizes['tagged_guard'] = 81
            self.assertEqual({k: len(v) for k, v in fields.items()}, sizes)
            self.assertTrue(all(type(x) in (int, float) for v in fields.values() for x in v))

    def test_secondary_cases_cannot_replace_primary(self):
        tasks = list(expected(self.spec))
        self.assertEqual(tasks[0], ('stereo', ['e100k5', 'power17'], 'absolute', 0.0))
        self.assertEqual(len(tasks), 8)
        self.assertEqual(sum(k[0] == 'all' for k in tasks), 3)
        self.assertEqual(sum(len(v) for v in self.spec['anchors'].values()), 13)
        for lo, constant, passed in [(0.51, False, True), (0.5, False, False),
                                     (0.1, False, False), (1, True, False), (None, False, False)]:
            self.assertEqual(supported(dict(ci95=None if lo is None else [lo, 1],
                                            constant=constant)), passed)

    def test_missing_draw_or_bad_range_is_rejected(self):
        row = dict(estimate=0.5, ci95=[0.2, 0.8], method='paired source BCa',
                   omit_min=0.4, omit_max=0.6, valid_draws=10000, omissions=47, constant=False)
        verify_interval(row, 47, True)
        for change in (dict(valid_draws=9999), dict(omissions=46), dict(ci95=[1, 0]),
                       dict(ci95=[0, 1.1]), dict(estimate=float('nan'))):
            with self.assertRaises((ValueError, AssertionError, RuntimeError)):
                verify_interval({**row, **change}, 47, True)

    def test_package_and_static_symbols(self):
        self.assertEqual(set(self.files), {'plans.json', 'scripts/v37/frozen_stats.py', *run.CODE})
        def missing(table, known):
            for entry in table.get_symbols():
                if entry.is_global() and entry.is_referenced() and entry.get_name() not in known:
                    yield entry.get_name()
            for child in table.get_children():
                yield from missing(child, known)
        for name, data in self.files.items():
            if not name.endswith('.py'):
                continue
            tree = ast.parse(data)
            table = symtable.symtable(data.decode(), name, 'exec')
            known = {v.get_name() for v in table.get_symbols()
                     if v.is_assigned() or v.is_imported() or v.is_namespace()}
            self.assertFalse(list(missing(table, known | set(dir(builtins)) | {'__file__', '__name__'})))
            self.assertNotIn('requests', {alias.name for n in ast.walk(tree)
                                         if isinstance(n, ast.Import) for alias in n.names})
        self.assertTrue(Path('scripts/v38/r22_worker.py').is_file())
