"""Tests use catalog columns and synthetic names. No campaign labels or audio."""
from collections import Counter
import io
import zipfile
from unittest import TestCase

from . import deam_history as deam


class DeamHistory(TestCase):
    def test_preserve_field_boundary_and_aliases(self):
        known = {'a':[{'name':'A B'},{'name':'a-b'}], 'b':[]}
        entries = {1:(('ab','c'), None), 2:(('a','bc'),None), 3:(('ab','c'), None)}
        report = deam.against_sources(entries, set(known), {'a':'C', 'b':'c'}, known)
        self.assertEqual((report['credited'],report['title_pairs'],report['artist_pairs'],
                          report['both_pairs'],report['both_rows']), (1,4,2,2,2))
        self.assertEqual(deam.compare(entries,{('ab','c')})['paired_ext_keys'],1)

    def test_corroboration_requires_same_pair(self):
        records = {1:(('x','y'),('q','r')), 2:(('x','y'),None), 3:(('q','r'),('q','r'))}
        r = deam.compare(records, {('x','y'), ('q','r')})
        self.assertEqual((r['paired_rows'],r['filename_matches'],r['corroborated_rows'],
                          r['disagreeing_names']), (3,2,1,1))

    def test_variable_width_and_numeric_filename(self):
        header = 'id,Filename,title,artist,album,genre,\n'
        rows = [f'{i},123,"Two, words",Artist,Album,Genre,'+',extra'*(i%4)+'\n'
                for i in range(2001,2059)]
        data = deam.parse(2015, io.StringIO(header+''.join(rows)))
        self.assertEqual(Counter(data.values()),{(('artist','twowords'), None):58})
        for text in [header+''.join(rows[:-1]),header+''.join(rows[:-1]+rows[:1]),
                     header.replace('title,artist','artist,title')+''.join(rows),
                     header+''.join(rows).replace('2002,123,','2002,a_b_c,'),
                     header+''.join(rows).replace('2002,123,','2002,,')]:
            with self.assertRaises(ValueError):
                deam.parse(2015,io.StringIO(text))

    def test_reject_unregistered_member_before_reading(self):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, 'w') as z:
            z.writestr('metadata/', b'')
            for year in deam.COLUMNS:
                z.writestr(f'metadata/metadata_{year}.csv', b'invalid')
            z.writestr('unknown', b'')
        with self.assertRaisesRegex(ValueError,'unexpected ZIP content'):
            deam.catalog(raw)
