"""Only constructed, anonymous catalog identities."""
import unittest
from .fma_full_checksums import summarize


class CatalogDuplicates(unittest.TestCase):
    def test_outside_license_and_different_crops(self):
        a = {1:'a', 2:'a', 3:'b', 4:'c', 5:'d'}
        b = {1:'q', 2:'a', 3:'g', 4:'g', 5:'b'}
        r = summarize(a, b, {1,3,4})
        self.assertEqual(r['license_fields']['full_shared_outside_scope'], 1)
        self.assertEqual(r['license_fields']['cross_id_other_span'], 2)
        self.assertEqual(r['license_fields']['full_only'], 1)
        self.assertEqual(r['license_fields']['crop_only'], 2)
        self.assertEqual(r['license_fields']['duplicate_in_either'], 3)
        self.assertEqual(r['all_tracks']['matching_full_and_crop'], 1)

    def test_do_not_count_one_id_as_two_tracks(self):
        r = summarize({1:'x'}, {1:'x'}, {1})['license_fields']
        self.assertEqual(r['cross_id_other_span'], 0)
        self.assertEqual(r['duplicate_in_either'], 0)

    def test_no_silent_intersection(self):
        for a,b,s in [({1:'x'},{2:'x'},{1}), ({1:'x'},{1:'x'},{1,2})]:
            with self.assertRaises(ValueError):
                summarize(a,b,s)

    def test_multiply_matched_key_counted_once_per_conflict(self):
        from .fma_full_flags import provenance
        metadata = {1:('a','artist','title','l'), 2:('a','artist','title','z'), 3:('b','b','t','z')}
        flags = provenance({1}, metadata, {1:{2,3,4}})
        self.assertEqual(flags['other_license_field'], 1)
        self.assertEqual(flags['other_id_outside_scope'], 1)
        self.assertEqual(flags['other_title'], 1)
        self.assertEqual(flags['missing_metadata'], 1)

    def test_self_matches_rejected(self):
        from .fma_full_flags import provenance
        with self.assertRaises(ValueError):
            provenance({1}, {1:('a','artist','title','l')}, {1:{1}})
