"""Adversarial metadata fixtures only. No ZIP payload, music or scores."""
import copy
import io
import re
import zipfile
from unittest import TestCase

from . import album_catalog as a


class AlbumCatalog(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (a.CACHE/'directory.bin').read_bytes()
        cls.size = a.read(a.CACHE/'capture.json')['total']

    def test_record_identity(self):
        for tag, identity in a.RELEASES.items():
            z = a.read(a.old.SOURCE/f'r3-{tag}-17.json')
            c = a.read(a.old.SOURCE/f'r3-{tag}-datacite-17.json')['data']['attributes']
            for what in ['release','rights','credit']:
                bad = copy.deepcopy(c)
                if what=='release':
                    bad['doi'] = z['conceptdoi']
                elif what=='rights':
                    bad['rightsList'][0]['rightsIdentifier'] = 'cc0-1.0'
                else:
                    bad['creators'][0]['name'] = 'unknown'
                with self.subTest(tag=tag,what=what), self.assertRaises(ValueError):
                    a.identity(z,bad,*identity)

    def test_no_repeated_members_or_offset_drift(self):
        for bad,n in ((self.raw[1:],self.size),(self.raw,self.size+1),
                      (self.raw.replace(b'/01 - ',b'/02 - '),self.size),
                      (self.raw.replace(b'/02 - ',b'/../: '),self.size)):
            with self.assertRaises(ValueError):
                a.directory(bad,n)

    def test_missing_credits_and_ambiguous_title(self):
        titles = {'u':'Signal!', 'v':'Other'}
        aliases = {'u':[], 'v':[dict(name='McKenzie, Thomas')]}
        counts = a.flags(['Signal','SIGNAL'],{'u','v'},titles,aliases)
        self.assertEqual(counts,dict(sources=2,credited=1,title_pairs=2,flagged_history=1,artist_hits=1))

    def test_catalog_independent_lookup(self):
        """Check plain ASCII names by a second lookup without the directory reader's splits."""
        r = a.read(a.REPORT)
        self.assertEqual(a.inspect(),r)
        with zipfile.ZipFile(io.BytesIO(self.raw)) as f:
            names = [x.split(' - ',1)[1][:-4].lower() for x in f.namelist() if x.endswith('.wav')]
            self.assertEqual(len(names),10)
            self.assertEqual(len({m.CRC for m in f.infolist() if not m.is_dir()}),10)
        self.assertTrue(all(x.isascii() for x in names))
        titles,train,val = a.old.base.roster()
        credits = a.old.recheck(return_credits=True)
        for label,scope in [('train',train),('val',val)]:
            with self.subTest(label=label):
                self.assertFalse(any(re.sub('[^a-z0-9]','',title)==a.normalized(titles[sid])
                                     for title in names for sid in scope))
                self.assertFalse(any('mckenzie' in a.normalized(t['name'])
                                     for sid in scope for t in credits[sid]))
                self.assertEqual(r['comparison'][label]['artist_hits'],0)
        self.assertFalse(any(r[k] for k in ('rights_cleared','archive_checksum_verified',
                                            'signal_checked','cohort_selected','members_read')))
