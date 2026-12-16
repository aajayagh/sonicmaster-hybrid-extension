"""Catalog checks with invented entries and publication-bound metadata. No audio reads."""
import copy
import csv
import unittest

from . import smd_repertoire as audit


def prior(name, title, year='2011'):
    return dict(canonical_composer=name, canonical_title=title, year=year)


class CatalogComparison(unittest.TestCase):
    def test_numeric_boundaries(self):
        for a,b in [('Op010-01','Etude Op. 10 No. 8'), ('BWV849-02','WTC, BWV 849'),
                    ('KV265','K. 265'), ('HobXVINo52-01','Hob. XVI:52'),
                    ('Hob017No4','Hob. XVII:4'), ('WoO080','WoO 80'), ('SZ080-02','Sz. 80')]:
            self.assertEqual(audit.terms(a), audit.terms(b))
            self.assertTrue(audit.terms(a))
        self.assertFalse(audit.terms('Op010') & audit.terms('Op. 100'))
        self.assertFalse(audit.terms('HobXVINo52') & audit.terms('Hob. XVII:52'))

    def test_composer_required(self):
        self.assertTrue(audit.identities('Rachmaninov','Op039No1') &
                        audit.identities('Composer / S. Rachmaninoff','Op. 39'))
        self.assertFalse(audit.identities('Brahms','Op010No1') &
                         audit.identities('Chopin','Op. 10'))
        self.assertFalse(audit.identities('Ravel','JeuxDEau') &
                         audit.identities('Liszt',"Le jeux d'eau a la Villa d'Este"))
        self.assertFalse(audit.identities('Bach','Prelude and Fugue'))
        self.assertTrue(audit.identities('Liszt','KonzertetuedeNo2LaLeggierezza') &
                        audit.identities('Franz Liszt','Concert Etude "La Leggierezza"'))

    def test_many_to_many_and_missing_markers(self):
        names = ['Chopin_Op010-03_001_20100110-SMD','Chopin_Op010-04_002_20110110-SMD']
        refs = [prior('Chopin','Op. 10 No. 8'),prior('Chopin','Op. 10 No. 1','2013'),
                prior('Brahms','Op. 10'),prior('Chopin','Etude')]
        hit = audit.compare(audit.labels(names),refs)
        self.assertEqual(hit,dict(history_entries=4,history_with_marker=3,smd_names=2,
                                 history_names=2,pairs=4,pairs_same_year=1,by_marker_type={'op':2}))
        self.assertEqual(hit,audit.compare(audit.labels(names[::-1]),refs[::-1]))
        with self.assertRaises(ValueError):
            audit.labels(['Composer_Name_001_20110110-SMD'])

    def test_metadata_must_match_record_for_record(self):
        rows = audit.read(audit.PRIOR)['rows']
        with audit.SOURCE.open(newline='') as stream:
            official = list(csv.DictReader(stream))
        audit.verify_history(rows,official)
        for key,value in [('canonical_title','changed'),('year','1900'),('role','other'),
                          ('source_id',rows[-1]['source_id']),('audio_filename','substituted')]:
            bad = copy.deepcopy(rows)
            bad[0][key] = value
            with self.assertRaises(ValueError):
                audit.verify_history(bad,official)

    def test_literal_crosscheck_of_both_margins(self):
        # An independent count from manually inspected label fragments.
        names = audit.smd.catalog_keys((audit.smd.SOURCE/'smd-piano-site.html').read_text())
        rows = audit.read(audit.PRIOR)['rows']
        keys = [('Beethoven_Op031','Beethoven','Op. 31 No. 2'),
                ('Brahms_Op005','Brahms','Op. 5'),
                ('Chopin_Op010','Chopin','Op. 10 No.'),
                ('Chopin_Op028','Chopin','Op. 28, Nos.'),
                ('Liszt_KonzertetuedeNo2','Liszt','La Leggierezza')]
        checked = audit.inspect()
        for role in ('confirm','C5','union'):
            first,second,pairs = set(),set(),set()
            for prefix,surname,part in keys:
                for name in names:
                    if name.startswith(prefix):
                        for i,row in enumerate(rows):
                            if role!='union' and row['role']!=role:
                                continue
                            if row['canonical_composer'].endswith(surname) and part in row['canonical_title']:
                                first.add(name)
                                second.add(i)
                                pairs.add((name,i))
            same = sum(name.split('_')[-1][:4]==rows[i]['year'] for name,i in pairs)
            result = checked['overlap'][role]
            self.assertEqual((len(first),len(second),len(pairs),same),
                             tuple(result[k] for k in ('smd_names','history_names','pairs','pairs_same_year')))
        self.assertFalse(any(checked[k] for k in
                         ('cohort_selected','performance_scores_used','audio_checked','rights_cleared')))
