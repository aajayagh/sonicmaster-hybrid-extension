"""Long-track importer tests with fabricated metadata only."""
import unittest
from copy import deepcopy

from .build_longqa import PROTOCOL
from .build_val import R
from .verify_long_report import verify_summary, verify_windows, window_counts
from .verify_panel import load


class TestLongReport(unittest.TestCase):
    def setUp(self):
        self.spec = load(R/PROTOCOL)
        frame_count = 21 * 44100
        self.row = {'frames': frame_count, 'sha256': 'a' * 64, 'u_chunks': [.5], 'u_eff': .5}
        for sec, n, nearby in ((4, 6, 12), (20, 1, 2)):
            for signal in self.spec['signals']:
                grid = self.row[f'{signal}_{sec}s'] = {'n': n}
                for key, count in [('at_join', n), ('nearby', nearby)]:
                    grid[key] = {metric: {'n': count, 'undefined': 0, 'median': .2, 'p95': .5}
                                 for metric in self.spec['metrics']}

    def test_controls_and_final_start(self):
        self.assertEqual(window_counts(21 * 44100, 4, 44100), {'at_join': 6, 'nearby': 12})
        self.assertEqual(window_counts(20 * 44100, 4, 44100), {'at_join': 4, 'nearby': 8})
        self.assertEqual(window_counts(20 * 44100 + 1024, 20, 44100), {'at_join': 1, 'nearby': 1})
        verify_windows(self.row, self.spec)
        for field, value in [('n', 1), ('undefined', 1), ('p95', .1), ('p95', 2.5), ('median', float('nan'))]:
            wrong = deepcopy(self.row)
            wrong['output_4s']['nearby']['phase_distance'][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                verify_windows(wrong, self.spec)

    def test_paired_directions_and_missing_values(self):
        def record(value):
            return {'estimate': value, 'method': 'paired source BCa', 'ci95': None, 'valid_draws': 10000}

        ids = [str(i) for i in range(10)]
        rows = [dict(deepcopy(self.row), id=key) for key in ids]
        report = {
            'ids': ids, 'sources': 10, 'draws': 10000, 'seed': 42,
            'measures': {name: record(.5) for name in ('rtf', 'v5_rtf', 'u_eff', 'u_p90_minus_p10')},
            'seams': {
                f'{g}/{m}/{q}': {'teacher': record(.3), 'output': record(.2), 'input': record(.1),
                                 'output_minus_teacher': record(-.1)}
                for g in self.spec['grids'] for m in self.spec['metrics'] for q in self.spec['summaries']
            },
        }
        verify_summary(rows, self.spec, report)
        for field, value in [('ids', ids[::-1]), ('seed', 0), ('sources', 9), ('draws', 9999)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_summary(rows, self.spec, {**report, field: value})
        item = report['seams']['4s/phase_distance/p95']
        item['output_minus_teacher'] = record(.1)
        with self.assertRaisesRegex(ValueError, 'direction'):
            verify_summary(rows, self.spec, report)
        item['output_minus_teacher'] = record(-.1)
        rows[0]['teacher_4s']['nearby']['phase_distance'].update(n=0, undefined=12, median=None, p95=None)
        verify_windows(rows[0], self.spec)
        with self.assertRaisesRegex(ValueError, 'undefined phase'):
            verify_summary(rows, self.spec, report)
        for key in ('median', 'p95'):
            report['seams'][f'4s/phase_distance/{key}'].update(teacher=None, output_minus_teacher=None)
        verify_summary(rows, self.spec, report)
        report['measures']['u_eff']['valid_draws'] = 1
        with self.assertRaisesRegex(ValueError, 'draw count'):
            verify_summary(rows, self.spec, report)
