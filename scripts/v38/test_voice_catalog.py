"""Offline catalog tests. Read only reviewed metadata and ZIP directory bytes."""
import copy
import csv
import struct
from collections import Counter
from unittest import TestCase

from . import voice_catalog as v


def raw_members(key):
    """Read names and CRCs from fixed headers, independently of zipfile and the main parser."""
    raw = (v.CACHE/(key+'.zip.dir')).read_bytes()
    i = 0
    while raw[i:i+4]==b'PK\x01\x02':
        fields = struct.unpack_from('<4s6H3L5H2L',raw,i)
        width, extra, comment = fields[10:13]
        yield raw[i+46:i+46+width].decode('ascii'), fields[7], fields[9]
        i += 46+width+extra+comment
    if raw[i:i+4]!=b'PK\x06\x06' or i+98!=len(raw):
        raise ValueError('trailing or missing entries')


class VoiceCatalog(TestCase):
    @classmethod
    def setUpClass(cls):
        with (v.old.SOURCE/'r3-multivox-17-metadata.csv').open(encoding='utf-8-sig',newline='') as f:
            cls.rows = list(csv.DictReader(f))
        cls.catalog = {}
        for name in v.INDEX:
            p = v.CACHE/(name+'.zip.dir')
            mark = v.read(v.CACHE/(name+'.zip.json'))
            cls.catalog[name] = v.directory(p.read_bytes(),mark)
        cls.choir = sum((cls.catalog[k] for k in ('C1','C2','C3','C4')),[])
        cls.solo = cls.catalog['lm-ssd_v1']

    def test_directory_and_offsets(self):
        for key,entries in self.catalog.items():
            self.assertEqual([(a.filename,a.CRC,a.file_size) for a in entries],list(raw_members(key)))
        p = v.CACHE/'C1.zip.dir'
        info = v.read(v.CACHE/'C1.zip.json')
        bad = copy.deepcopy(info)
        bad['requests'][1]['range']=info['requests'][0]['range']
        for raw,mark in ((p.read_bytes(),bad),(p.read_bytes()[:-1],info)):
            with self.assertRaises(ValueError):
                v.directory(raw,mark)
        with self.assertRaises(ValueError):
            v.DirectoryOnly(p.read_bytes(),info['start']).seek(info['start']-1)

    def test_no_channel_or_performance_substitution(self):
        left = next(a for a in self.choir if '/audio_ORTF_L2_' in a.filename)
        shorter = [a for a in self.choir if a is not left]
        altered = copy.copy(left)
        altered.filename = altered.filename.replace('L2_','L_')
        for entries,rows in ((shorter,self.rows),(shorter+[altered],self.rows),
                              (self.choir+[left],self.rows),(self.choir,self.rows+[self.rows[0]])):
            with self.assertRaises(ValueError):
                v.choir(rows, entries)

    def test_multiple_conditions_are_not_new_songs(self):
        report = v.choir(self.rows,self.choir)
        self.assertEqual((report['pairs'], report['distinct_slots'], report['repeated_slots']),(154,147,7))
        self.assertEqual(report['second_suffix_pairs'],{'C4':7})
        self.assertEqual(Counter(r['Condition'] for r in self.rows if float(r['Duration'])>=30),
                         {'C1':28,'C2':26,'C3':26,'C4':24})
        self.assertEqual(report['length_label_at_least_30_rows'],104)
        self.assertEqual(report['literal_song_labels'],25)

    def test_a_and_b_must_share_the_take(self):
        mixes = [a for a in self.solo if '_MixB_' in a.filename]
        for entries in (self.solo+[mixes[0]], [a for a in self.solo if a is not mixes[0]]):
            with self.assertRaises(ValueError):
                v.singer(entries)
        names = [n for n,_,_ in raw_members('lm-ssd_v1')]
        self.assertEqual({n.replace('_MixA_', '_MixB_') for n in names if '_MixA_' in n},
                         {n for n in names if '_MixB_' in n})
        self.assertEqual(len(mixes),24)
        self.assertEqual(len({a.filename.split('_')[1] for a in mixes}),12)
        self.assertEqual(Counter(n.split('_')[-1] for n in names if '_MixA_' in n),
                         {'T1.wav':12,'T4.wav':12})

    def test_receipt_and_repeated_pickups(self):
        report = v.inspect()
        self.assertEqual(report,v.read(v.REPORT))
        self.assertTrue(all(not report[k] for k in ('audio_opened','cohort_selected','rights_cleared')))
        pairs = Counter((crc,size) for name,crc,size in raw_members('lm-ssd_v1') if '_GP_' in name)
        self.assertEqual((sum(pairs.values()),len(pairs)),(72,24))
        self.assertEqual(Counter(pairs.values()),{3:20,5:2,1:2})
        self.assertEqual(report['lmssd']['pickup_keys_spanning_conditions'],22)
