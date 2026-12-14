"""Review published Medley measurements without accessing the private score cache."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from . import build_oodreport as study
from .verify_panel import load


class MedleyReportTests(unittest.TestCase):
    def setUp(self):
        self.data = load(study.R/'medley/medley_descriptive.json')
        # Stub only the cache-dependent byte verification. On import real hashes are mandatory.
        files = patch.object(study, 'inputs', return_value=({}, self.data['inputs']))
        files.start()
        self.addCleanup(files.stop)

    def test_grouping(self):
        study.verify_report(study.R, self.data)
        for key, value in [('sources', 16), ('clips', 15), ('draws', 2000), ('paired_contrasts', {})]:
            bad = deepcopy(self.data)
            bad['pooled'][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                study.verify_report(study.R, bad)

    def test_reject_missing_song_and_wrong_contrast(self):
        for field in ('song', 'paired', 'direction', 'system'):
            bad = deepcopy(self.data)
            if field == 'song':
                bad['songs'].popitem()
            elif field == 'paired':
                bad['pooled']['paired_contrasts']['candidate_minus_A0']['pq']['estimate'] = 0.
            elif field == 'direction':
                bad['songs']['LizNelson_Rainfall']['candidate_minus_A0']['pq'] *= -1
            else:
                bad['pooled']['systems']['A0']['ssim'] = 0.
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.verify_report(study.R, bad)
