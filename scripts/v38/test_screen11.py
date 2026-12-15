"""Contract checks only. No rank computation, bootstrap or scoring on the coordinator."""
import builtins
import copy
import symtable
import unittest
from . import screen11_dispatch as job
from .common import digest, read
from .dispatch import sha
from .screen11_audit import check_record


class RankCheck(unittest.TestCase):
    def test_inputs(self):
        s = read(job.RUN / 'protocol.json')
        self.assertEqual(digest(job.RUN / 'protocol.json'), job.PROOF)
        files = job.dependency_files()
        self.assertEqual({k: sha(v) for k, v in files.items()}, s['payload'])
        self.assertEqual(s['clean_manifest'], s['payload']['plans.json'])
        self.assertEqual(set(files), set(job.CODE) | {'scripts/v37/frozen_stats.py', 'plans.json'})
        self.assertEqual(s['compute']['dataset_sources'] + s['compute']['kernel_sources'], [])
        self.assertEqual(s['compute']['ref'], job.REF)
        for label, h in s['parent'].items():
            self.assertEqual(h, digest(job.RUN.parent / 'r22' / (label + '.json')))

    def test_tamper(self):
        old = dict(estimate=0.75, ci95=[0.5, 1])
        row = dict(point=0.75, less=4900, ties=200, early_less=4900, early_ties=200,
                   valid_draws=10000, omissions=47, max_drift=0, span_change=0, replay=True,
                   ci95=[0.5, 1], early_ci95=[0.5, 1], published=[0.5, 1])
        check_record(row, old, 47, 1e-12)
        for bad in (dict(ties=-1), dict(less=9900), dict(early_less=10001), dict(omissions=46),
                    dict(point=float('nan')), dict(ci95=[0.4, 1]), dict(replay=False), dict(valid_draws=9999)):
            with self.assertRaises(ValueError):
                check_record({**copy.deepcopy(row), **bad}, old, 47, 1e-12)

    def test_worker_symbols(self):
        def unbound(block, known):
            for symbol in block.get_symbols():
                if symbol.is_global() and symbol.is_referenced() and symbol.get_name() not in known:
                    yield symbol.get_name()
            for child in block.get_children():
                yield from unbound(child, known)
        name = 'scripts/v38/screen11_worker.py'
        src = job.dependency_files()[name].decode()
        block = symtable.symtable(src, name, 'exec')
        known = {s.get_name() for s in block.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
        self.assertFalse(list(unbound(block, known | set(dir(builtins)) | {'__name__', '__file__'})))
