"""Metadata-only checks. No network calls and no access to music files."""
import bz2
import struct
import unittest
import zlib
from types import SimpleNamespace
from unittest.mock import patch

from .fma_checksums import decode, parse
from .fma_directory import bounds, get, URL


class RangeProtocol(unittest.TestCase):
    def test_no_body_without_range_and_etag(self):
        entry=dict(name='fma_large.zip',length='140',etag='"a"')
        for status,span,etag in [(200,'bytes 42-139/140','"a"'),(206,'bytes 41-139/140','"a"'),
                                 (206,'bytes 42-139/140','"b"'),(302,'bytes 42-139/140','"a"')]:
            with self.subTest(status=status,span=span), patch('requests.get') as req:
                r=req.return_value.__enter__.return_value
                r.status_code=status
                r.headers={'Content-Range':span,'ETag':etag}
                with self.assertRaises(ValueError):
                    get(URL,entry,42,139)
                r.raw.read.assert_not_called()

    def test_wrong_boundaries(self):
        n=8_000_000_000
        z=struct.pack('<4sQ2H2L4Q',b'PK\x06\x06',44,45,45,0,0,2,2,150,n-248)
        locator=struct.pack('<4sLQL',b'PK\x06\x07',0,n-98,1)
        footer=struct.pack('<4s4H2LH',b'PK\x05\x06',0,0,2,2,150,0xffffffff,0)
        self.assertEqual(bounds(z+locator+footer,n),(2,150,n-248))
        for data in (z+locator+footer[:-2],z+locator+footer[:-2]+b'\x01\x00',z+locator[1:]+footer):
            with self.assertRaises(ValueError):
                bounds(data,n)
        with self.assertRaises(ValueError):
            bounds(z+locator+footer,n-1)

    def test_checksum_format(self):
        good=b'd'*40+b'  100/100001.mp3\n'
        self.assertEqual(parse(good),{100001:'d'*40})
        for row in [good*2,good.replace(b'100/',b'101/'),good.replace(b'100/',b'../'),good[1:]]:
            with self.assertRaises(ValueError):
                parse(row)

    def test_only_exact_text_member(self):
        text=b'a'*40+b'  000/000001.mp3\n'
        data=bz2.compress(text)
        fname='fma_small/checksums'
        info=SimpleNamespace(filename=fname,header_offset=42,file_size=len(text),compress_size=len(data),
                             compress_type=12,CRC=zlib.crc32(text))
        head=struct.pack('<4s5H3L2H',b'PK\x03\x04',46,0,12,0,0,info.CRC,len(data),len(text),len(fname),0)
        raw=head+fname.encode()+data
        self.assertEqual(decode(raw,info,len(raw)+42),text)
        for unsafe in (raw.replace(b'checksums',b'wrongname'),raw+b'0',raw[:-1]):
            with self.assertRaises(ValueError):
                decode(unsafe,info,len(unsafe)+42)


class CatalogVocalFields(unittest.TestCase):
    def test_indicators_are_distinct(self):
        from .fma_voice_fields import describe,indicator
        rows=[(True,False,False,True),(False,True,True,False),(True,True,False,False),
              (False,False,False,False),(False,False,True,False)]
        meta=describe(rows)
        self.assertEqual([meta[k] for k in ('both','flag_only','genre_only','neither')],[1,1,1,2])
        self.assertEqual(meta['instrumental_with_language_or_lyricist'],2)
        self.assertEqual(meta['none_of_the_four'],1)
        self.assertFalse(indicator('0'))
        self.assertTrue(indicator('1'))
        for value in ('','true','2','instrumental',None):
            with self.assertRaises(ValueError):
                indicator(value)

    def test_unknown_fields_are_not_converted_to_boolean(self):
        from .fma_voice_fields import describe
        with self.assertRaises(ValueError):
            describe([(False,None,False,False)])


if __name__=='__main__':
    unittest.main()
