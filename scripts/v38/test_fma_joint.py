"""Synthetic categorical fields, no data selection."""
import unittest
from .fma_joint_fields import summarize,URLS
from .openmic_scope import partition


class MetadataIntersection(unittest.TestCase):
    def test_no_additive_artist_count(self):
        both=(True,True,False,False)
        result=summarize([(1,'a',URLS[0],both,False),(1,'a',URLS[1],both,False)])
        self.assertEqual(result['both']['artist_ids'],1)
        self.assertEqual(result['both']['tracks'],2)
        self.assertEqual(result['both_unique_artist_key_without_text_or_flags']['name_keys'],1)

    def test_whole_subset_name_conflicts(self):
        both=(True,True,False,False)
        values=[(1,'same',URLS[0],both,False),(2,'same',URLS[0],(False,)*4,True),
                (3,'x',URLS[1],both,True),(4,'y',URLS[0],(True,True,True,False),False)]
        outcome=summarize(values)
        self.assertEqual(outcome['both']['tracks'],3)
        self.assertEqual(outcome['both_without_text']['tracks'],2)
        self.assertEqual(outcome['both_without_text_or_flags']['tracks'],1)
        self.assertEqual(outcome['both_unique_artist_key_without_text_or_flags']['tracks'],0)
        self.assertEqual(outcome['no_indicators']['tracks'],1)

    def test_unknown_field_is_not_absence(self):
        with self.assertRaises(ValueError):
            summarize([(1,'ok',URLS[0],(True,True,None,False),False)])

    def test_prefixes_are_not_label_rows(self):
        self.assertEqual(partition('000007_100\n000003_0\n'),{3,7})
        for invalid in ('','000007_100\n000007_990','000007,voice','no_file.ogg','007_0'):
            with self.assertRaises(ValueError):partition(invalid)
