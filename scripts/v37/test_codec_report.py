"""Metadata only. A failed codec smoke or inconsistent pair must never produce a report."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from . import build_codec_report as report
from .build_val import R


class CodecReportTests(unittest.TestCase):
    def test_no_reduction_when_parity_fails(self):
        with patch.object(report, 'load', return_value={'passed': False}), self.assertRaisesRegex(ValueError, 'parity'):
            report.inputs(R)

    def test_pairing_and_interval_provenance(self):
        samples = {'all': (80, 560), 'a0_win': (12, 17)}
        groups = {k: {'sources': m, 'clips': n, 'reduction': 0., 'ci95': [-.01, .01]} for k, (m, n) in samples.items()}
        effect = {'estimate': 0., 'valid_draws': 10000, 'method': 'paired source BCa', 'ci95': [-.02, .02]}
        data = {'groups': {}, 'inputs': {'codec.csv': 'fixture'}}
        for name, (m, n) in samples.items():
            data['groups'][name] = {
                'sources': m, 'clips': n, 'draws': 10000, 'seed': 42, 'original_percentile': [-.01, .01],
                'relative_improvement': effect, 'T_minus_S': effect, 'loss': dict.fromkeys(('X', 'S', 'T'), effect),
                'leave_source_out': {str(i): 0. for i in range(m)},
                'pre_export': {arm: {'above_one': 0, 'at_lag_limit': 0, 'peak': effect,
                                    'phase_cosine': effect, 'abs_lag_samples': effect} for arm in ('N', 'S', 'T')},
            }
        with patch.object(report, 'inputs', return_value=({}, data['inputs'])), \
             patch.object(report, 'load', return_value={'groups': groups}):
            report.verify_report(R, data)
            for k, v in [('seed', 43), ('clips', 16), ('pre_export', {}), ('leave_source_out', {}),
                         ('loss', {}), ('original_percentile', [-.02, .02]),
                         ('relative_improvement', {**effect, 'estimate': .1}),
                         ('relative_improvement', {**effect, 'method': 'percentile'})]:
                wrong = deepcopy(data)
                wrong['groups']['a0_win'][k] = v
                with self.subTest(k=k), self.assertRaises(ValueError):
                    report.verify_report(R, wrong)
