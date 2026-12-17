"""Offline catalog tests. Never open audio or form a list of recordings to score."""
from collections import Counter
from itertools import combinations
from unittest import TestCase

from . import bach_catalog as audit
from .common import read


class BachCatalog(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read(audit.REPORT)
        cls.files = {}
        for key in audit.ITEMS:
            doc = read(audit.old.SOURCE/key)
            cls.files[key[3:-8]] = [f for f in doc['files'] if f['source']=='original'
                                    and f['name'].lower().endswith(('.mp3','.flac'))]

    def test_replay(self):
        self.assertEqual(self.report,audit.inspect())
        self.assertFalse(any(self.report[k] for k in ('rights_verified','cohort_selected','audio_accessed')))

    def test_file_checks_using_extension_and_inverted_index(self):
        seen = {}
        for tag,files in self.files.items():
            self.assertEqual(len(files),self.report['editions'][tag]['files'])
            for f in files:
                seen.setdefault((f['sha1'],f['md5'],int(f['size'])),set()).add(tag)
        hits = Counter(a+' / '+b for entries in seen.values() for a,b in combinations(sorted(entries),2))
        self.assertEqual(hits,{k:v for k,v in self.report['matching_file_records'].items() if v})
        self.assertEqual(hits,{'ogv-catalog / ogv-cc':31,'fugue-cc / fugue-peer':20})

    def test_work_flags_by_literal_lookup(self):
        history = read(audit.rep.PRIOR)['rows']
        matches = [(i,j) for i,f in enumerate(self.files['wtc-catalog'])
                   for j,h in enumerate(history) if f['title'][-7:] in h['canonical_title']]
        union = self.report['work_markers']['union']
        self.assertEqual((len(matches),len({i for i,j in matches}),len({j for i,j in matches})),
                         (union['pairs'],union['titles_flagged'],union['history_rows']))
        self.assertEqual(len(matches),14)

    def test_prevent_double_counting(self):
        groups = self.report['grouped_variations']
        self.assertEqual([k for k,v in groups.items() if not v],['ogv-peer'])
        self.assertTrue(all(v in ([],[[27,28]]) for v in groups.values()))
        example = sorted(self.files['ogv-cc'],key=lambda f:int(f['track']))
        with self.assertRaises(ValueError):
            audit.boundaries(example[:27]+example[28:])
        parts = self.files['wtc-master']
        self.assertEqual(Counter(r['title'][0] for r in parts),dict.fromkeys('1234',11))
        with self.assertRaises(ValueError):
            audit.parts(parts[1:]+parts[1:2])

    def test_untrusted_credit_and_license(self):
        item = next(iter(audit.ITEMS))
        album = read(audit.old.SOURCE/item)
        for field,value in (('creator','unknown'),('licenseurl','https://invalid.example/')):
            wrong = dict(album,metadata=dict(album['metadata'],**{field:value}))
            with self.assertRaises(ValueError):
                audit.original_audio(wrong,audit.ITEMS[item])
