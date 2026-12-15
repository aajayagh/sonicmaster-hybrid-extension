"""File dependency classification. No build or installation required."""
import unittest
from pathlib import Path

from .paper_inputs import classify,fingerprint


class InputAudit(unittest.TestCase):
    def setUp(self):
        self.root=Path('/draft')
        self.tex=Path('/locked')
        self.sys={'TEXMFDIST':Path('/system/dist'),'TEXMFROOT':Path('/system')}

    def entry(self,p):
        return classify(Path(p),self.root,self.sys,self.tex)

    def test_allowed(self):
        self.assertEqual(self.entry('/draft/main.tex'),('source','main.tex'))
        self.assertEqual(self.entry('/draft/generated/values.tex'),('source','generated/values.tex'))
        self.assertEqual(self.entry('/draft/main.bbl'),('intermediate','main.bbl'))
        self.assertEqual(self.entry('/locked/ieeeconf.cls'),('pinned','ieeeconf.cls'))
        self.assertEqual(self.entry('/system/texmf.cnf'),('system','TEXMFROOT/texmf.cnf'))
        self.assertEqual(self.entry('/system/dist/settings'),('system','TEXMFDIST/settings'))

    def test_reject_ambient_dependencies(self):
        for path in ('/local/myfile.sty','/draft/user-data/results.tex','/draft/empty-home/local.tex',
                     '/system/extra.sty','/locked/other.cls','/draft/generated/old.pdf',
                     '/draft/generated/subdir/values.tex','/locked/fonts/untracked.pfb'):
            with self.subTest(path=path),self.assertRaises(ValueError):
                self.entry(path)

    def test_file_signatures_include_names(self):
        self.assertEqual(fingerprint({'a':'1','b':'2'}),fingerprint({'b':'2','a':'1'}))
        self.assertNotEqual(fingerprint({'a':'1','b':'2'}),fingerprint({'b':'1','a':'2'}))
