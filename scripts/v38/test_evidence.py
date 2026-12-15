"""Small offline regression tests for the public provenance checks."""
import unittest
from unittest.mock import patch

from . import evidence_links as refs
from . import run_index


class LocalLinks(unittest.TestCase):
    def test_portable(self):
        self.assertEqual(refs.target('docs/v38/a.md','../../artifacts/b.json#field'),'artifacts/b.json')
        self.assertIsNone(refs.target('docs/v38/a.md','https://example.org/x'))
        self.assertIsNone(refs.target('docs/v38/a.md','#section'))

    def test_nonportable(self):
        for link in ('../..//Users/local/x','file:///etc/example','/abs','%2Fabs','//host/path',
                     '../../../escape','../../%2e%2e/outside','a\\windows\\path'):
            with self.subTest(link=link), self.assertRaises(ValueError):
                refs.target('docs/v38/a.md',link)


class RunLedger(unittest.TestCase):
    def test_check_does_not_accept_tampering(self):
        real=run_index.record
        def different(path):
            data,revision,digest=real(path)
            if path.endswith('/r06/receipts.json'):
                data['jobs'][-1]['proof']['result_sha256']='0'*64
            return data,revision,digest
        with patch.object(run_index,'record',different):
            with self.assertRaisesRegex(ValueError,'result digest'):
                list(run_index.entries('r06'))

    def test_missing_lease_fails(self):
        git=run_index.git
        def omit(*args):
            if args==('show','HEAD:docs/v38/LEASE.md'):
                return b''
            return git(*args)
        with patch.object(run_index,'git',omit):
            with self.assertRaisesRegex(ValueError,'lease coverage'):
                list(run_index.entries('r06'))


if __name__=='__main__':
    unittest.main()
