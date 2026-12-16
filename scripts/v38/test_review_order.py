"""Eligibility metadata only. No inference, private caches, or held-out sets."""
import unittest
from .review_order import classify,ORDER


def row(complete=False,proposal=None,review=False):
    return dict(complete=complete,proposed=proposal,review_record=review,
                failures=None if not complete else (['clip'] if proposal is None else []))


class OrderedEvidence(unittest.TestCase):
    def setUp(self):
        self.rows={k:row() for k in ORDER}
        self.rows['r20']=row(True,review=True)

    def test_later_pass_does_not_displace_unmeasured_controls(self):
        self.rows['r26']=row(True,'blend26')
        rows=classify(self.rows)
        self.assertEqual(rows[-1]['status'],'passed_checks')
        self.assertEqual(rows[-1]['earlier_unresolved'],['r21','r23'])
        self.assertEqual(rows[2]['earlier_unresolved'],['r21'])
        self.assertEqual(rows[1]['status'],'pending')

    def test_review_file_does_not_authorize_selection(self):
        self.rows['r21']=row(True,'balance21',True)
        self.rows['r23']=row(True,review=True)
        self.rows['r26']=row(True,'blend26')
        self.assertEqual(classify(self.rows)[-1]['earlier_unresolved'],['r21'])
        self.rows['r21']=row(True,review=False)
        self.assertEqual(classify(self.rows)[-1]['earlier_unresolved'],['r21'])
        self.rows['r21']=row(True,review=True)
        self.assertEqual(classify(self.rows)[-1]['earlier_unresolved'],[])

    def test_no_private_or_early_promotion(self):
        for bad in (row(False,'blend26'),row(True,'direct26'),dict(row(True,'blend26'),failures=['pq'])):
            with self.assertRaises(ValueError):
                classify(dict(self.rows,r26=bad))
        with self.assertRaises(ValueError):
            classify(dict(reversed(list(self.rows.items()))))
