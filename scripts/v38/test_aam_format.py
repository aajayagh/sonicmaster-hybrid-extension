"""Only fixed-size synthetic file headers. No audio data."""
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from . import aam_format as headers


class AamMetadataTests(unittest.TestCase):
    def blob(self,n,depth,rate,samples):
        value=(rate<<44)|((n-1)<<41)|((depth-1)<<36)|samples
        return b'fLaC\x00\x00\x00\x22'+bytes(10)+struct.pack('>Q',value)

    def test_stream_fields(self):
        for n,b,hz,frames in [(1,24,44100,1000000),(2,16,48000,513),(8,32,96000,2**35+3)]:
            raw=self.blob(n,b,hz,frames)
            self.assertEqual(headers.format_fields(raw),
                dict(sample_rate=hz,channels=n,bits=b,samples_per_channel=frames))
            self.assertEqual(headers.format_fields(raw[:4]+b'\x80'+raw[5:]),headers.format_fields(raw))

    def test_reject_metadata_past_size(self):
        raw=self.blob(1,24,44100,10)
        for s in (raw[:-1],raw+b'\0',b'xxxx'+raw[4:],raw[:4]+b'\x01'+raw[5:],
                  raw[:7]+b'\x21'+raw[8:],self.blob(1,24,44100,0)):
            with self.assertRaises(ValueError):headers.format_fields(s)

    def test_local_header(self):
        entry=SimpleNamespace(header_offset=61,flag_bits=0,compress_type=0,file_size=100,
                              compress_size=100,CRC=55,filename='0001_mix.flac')
        h=struct.pack('<4s5H3I2H',b'PK\x03\x04',20,0,0,0,0,55,100,100,len(entry.filename),28)
        self.assertEqual(headers.location(entry,h),61+30+len(entry.filename)+28)
        entry.compress_type=8
        with self.assertRaises(ValueError):headers.location(entry,h)

    def test_refuse_full_http_reply_before_body_read(self):
        with patch.object(headers.requests,'get') as get:
            response=get.return_value.__enter__.return_value
            response.status_code=200
            with self.assertRaises(ValueError):
                headers.block(dict(key='mock.zip',size=50000),55,26)
            response.raw.read.assert_not_called()
            with self.assertRaises(ValueError):
                headers.block(dict(key='mock.zip',size=50000),55,1000)
            self.assertEqual(get.call_count,1)
