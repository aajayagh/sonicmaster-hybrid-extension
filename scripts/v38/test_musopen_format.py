"""Synthetic header and mocked HTTP boundary tests. Never open a sound file."""
from unittest import TestCase
from unittest.mock import patch,MagicMock

from . import musopen_format as fmt


class StreamInfoTests(TestCase):
    row=dict(name='album/x.flac',size='4000000')
    header=b'fLaC'+bytes([128,0,0,34])+bytes(10)+((44100<<44)|(1<<41)|(23<<36)|1323000).to_bytes(8,'big')

    def test_unset_checksum(self):
        fields,md5=fmt.parse(self.header+bytes(16))
        self.assertIsNone(md5)
        self.assertEqual(fields,dict(sample_rate=44100,channels=2,bits=24,samples_per_channel=1323000))
        self.assertEqual(fmt.parse(self.header+b'1'*16)[1],b'1'*16)

    def test_refuses_other_blocks(self):
        for data in (self.header,self.header+bytes(17),b'fLaC'+bytes([1])+self.header[5:]+bytes(16)):
            with self.assertRaises(ValueError):
                fmt.parse(data)

    def response(self):
        r=MagicMock()
        r.status_code=206
        r.is_redirect=False
        r.headers={'Content-Range':'bytes 0-41/4000000','Content-Length':'42'}
        r.raw.read.return_value=self.header+bytes(16)
        r.__enter__.return_value=r
        return r

    def test_limited_read(self):
        r=self.response()
        with patch.object(fmt.requests,'get',return_value=r) as get:
            self.assertEqual(fmt.request_header(self.row),self.header+bytes(16))
        self.assertEqual(get.call_args.kwargs['headers']['Range'],'bytes=0-41')
        self.assertTrue(get.call_args.kwargs['stream'])
        self.assertFalse(get.call_args.kwargs['allow_redirects'])
        r.raw.read.assert_called_once_with(42)

    def test_never_read_full_or_unverified_response(self):
        for field,value in [('status_code',200),('Content-Length','43'),('Content-Encoding','gzip'),
                            ('Content-Range','bytes 1-42/4000000'),('Location','https://example.org/other')]:
            r=self.response()
            if field=='status_code':
                r.status_code=value
            else:
                r.headers[field]=value
                r.is_redirect=field=='Location'
            with patch.object(fmt.requests,'get',return_value=r),self.assertRaises(ValueError):
                fmt.request_header(self.row)
            r.raw.read.assert_not_called()
