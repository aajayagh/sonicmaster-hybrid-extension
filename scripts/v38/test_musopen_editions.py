"""Test directory-only constraints, including wrapped positions and ambiguous titles."""
from copy import deepcopy
import hashlib
import unittest
from zipfile import ZipInfo

from . import musopen_editions as ed
from .common import read


class DiscAudit(unittest.TestCase):
    def test_escaping_and_unicode(self):
        path='x/A /Più.m4a'
        a=ZipInfo(path.encode('utf-8').decode('cp437'))
        b=ZipInfo('y/A_/Più.flac')
        b.flag_bits=2048
        self.assertEqual(ed.match([a],[b]),dict(exact_stems=0,trimmed_folder_stems=1))
        with self.assertRaisesRegex(ValueError,'collision'):
            ed.match([a,b],[b])

    def test_directory_only(self):
        for i in (0,2,3):
            raw=(ed.PRIVATE/f'dvd-{i}.dir').read_bytes()
            meta=read(ed.PRIVATE/f'dvd-{i}.json')
            self.assertEqual(len(ed.directory(raw,meta)),145)
            bad=deepcopy(meta)
            bad['requests'][0]['status']=200
            with self.assertRaisesRegex(ValueError,'range'):
                ed.directory(raw,bad)
            with self.assertRaisesRegex(ValueError,'fingerprint'):
                ed.directory(raw[1:],meta)

    def test_reject_wrong_legacy_offset(self):
        data=bytearray((ed.PRIVATE/'dvd-0.dir').read_bytes())
        data[-6]^=1
        meta=read(ed.PRIVATE/'dvd-0.json')
        meta['sha256']=hashlib.sha256(data).hexdigest()
        with self.assertRaisesRegex(ValueError,'position'):
            ed.directory(bytes(data),meta)

    def test_record_counts(self):
        x=ed.inspect()
        self.assertEqual(x['stems'],dict(exact_stems=137,trimmed_folder_stems=145))
        self.assertEqual(x['zip_vs_listing'],dict(files=71,byte_length_crc32=71))
        self.assertEqual(x['zip_vs_previous'],dict(files=145,byte_length_crc32=0))
