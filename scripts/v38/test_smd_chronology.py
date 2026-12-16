"""Use invented metadata to verify the chronology screen."""
import unittest
from .smd_chronology import compare


def history(title, year='2011', name='Sergei Rachmaninoff'):
    return dict(canonical_composer=name,canonical_title=title,year=year)


class ChronologyTests(unittest.TestCase):
    files = {'Rachmaninov_Op036-01_001_20110315-SMD'}

    def test_unparsed_not_dropped_and_shared_credits_not_duplicated(self):
        result = compare(self.files,[history('Unknown',name='A / Rachmaninoff / Rachmaninov')])
        self.assertEqual(result['by_marker'],{'missing_marker':1})
        self.assertEqual(result['either']['pairs'],1)
        self.assertEqual(result['prior_work_rule']['pairs'],0)

    def test_disjoint_and_shared(self):
        result = compare(self.files,[history('Op. 36',year='2004'),history('Op. 36'),history('Op. 16'),
                                     history('WoO 36'), history('Op. 36',name='Bach')])
        self.assertEqual((result['same_year'],result['both']['pairs'],result['either']['pairs']),(4,1,4))
        self.assertEqual(result['by_marker'],dict(shared_marker=1,different_number=1,no_common_numbering=1))
        self.assertEqual(result['either']['smd_names'],1)

    def test_no_labels_shared(self):
        result = compare(self.files,[history('Unknown',name='Anonymous')])
        self.assertEqual(result['same_year'],1)
        self.assertEqual(result['either']['pairs'],0)

    def test_bad_year(self):
        with self.assertRaisesRegex(ValueError,'year field'):
            compare(self.files,[history('Op. 36','201')])
