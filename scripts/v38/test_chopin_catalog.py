"""Synthetic catalog disagreements. Never import audio or use any quality scores."""
from unittest import TestCase
from . import chopin_catalog as m


class Catalog(TestCase):
    def test_opus_at_both_granularities(self):
        self.assertEqual(m.marker('Op. 28, Nos. 15 and 24'),(28,{15,24}))
        self.assertEqual(m.marker('Op. 28 - No. 24.flac'),(28,{24}))
        self.assertEqual(m.marker('op. posth. 72'),(72,set()))
        self.assertEqual(m.marker('Opus 07 no 1'),(7,{1}))
        self.assertIsNone(m.marker('No. 1, B. 23'))
        with self.assertRaises(ValueError):
            m.marker('Op. 1 and Op. 2')

    def test_mismatches(self):
        for x,y,k in [('Op. 1','OP. 1','same_opus_only'),('Op. 1','Op. 1 no. 1','one_number_missing'),
                      ('Op. 1','Op. 2','different_opus'),('Op. 1 no. 2','Op. 1 no. 3','different_number'),
                      ('Op. 1 no. 2','op. 1 No. 2','same_number'),('A','B','missing_both'),
                      ('A','Op. 3','title_only'),('Op. 3','B','filename_only')]:
            self.assertEqual(m.relation(m.marker(x),m.marker(y)),k)

    def test_one_pair_in_both_fields_counted_once(self):
        files=[dict(name='Op. 28 - No. 24',title='Op. 28 no. 21'),
               dict(name='Op. 28 - No. 15',title='Op. 28 no. 15')]
        history=[dict(canonical_composer=c,canonical_title=t) for c,t in [
            ('F. Chopin','Op. 28, Nos. 15 and 24'),('F. Chopin','Op. 28'),('Other','Op. 28 no. 15')]]
        result=m.compare(files,history)
        self.assertEqual(result['shared_opus']['union'],4)
        self.assertEqual(result['explicit_number'],dict(filename_pairs=2,title_pairs=1,common=1,union=2,
                                                         files=2,history=1))
        self.assertEqual(result,m.compare(files[::-1],history[::-1]))

    def test_file_scope(self):
        row=dict(name='Op. 24 no. 3.flac',title='Op. 24 no. 3',artist='X',creator='X',size=12,
                 format='Flac',length='29.999',sha1='b'*40,md5='0'*32,source='original')
        self.assertEqual(m.summarize([row])['at_least_30_seconds'],0)
        self.assertEqual(m.summarize([dict(row,length='30')])['at_least_30_seconds'],1)
        for key,bad in [('length','nan'),('source','derivative'),('sha1','no'),('artist','Y')]:
            with self.assertRaises(ValueError):
                m.summarize([dict(row,**{key:bad})])
        with self.assertRaises(ValueError):
            m.summarize([row,row])
