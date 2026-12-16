"""Metadata checks for the original EXT eligibility reason."""
import unittest
from .r3_stems import short_version


class HistoricalFrameCount(unittest.TestCase):
    def setUp(self):
        self.row=dict(channels=2,sample_rate=44100,frames=1322999)
        self.reason='SOURCE_SHORTER_THAN_1323000_FRAMES'

    def test_boundary(self):
        case=dict(reason=self.reason,geometry=[self.row,self.row])
        self.assertEqual(short_version(case),1322999)
        for change in (dict(channels=1),dict(sample_rate=48000),dict(frames=1323000),
                       dict(frames=0),dict(frames=True),dict(frames=13.5)):
            with self.assertRaises(ValueError):
                short_version(dict(reason=self.reason,geometry=[dict(self.row,**change)]*2))

    def test_both_streams_and_original_reason(self):
        with self.assertRaises(ValueError):
            short_version(dict(reason='new',geometry=[self.row,self.row]))
        with self.assertRaises(ValueError):
            short_version(dict(reason=self.reason,geometry=[self.row,dict(self.row,frames=1243000)]))
