"""Metadata and package checks. No decomposition, resampling or numerical replay here."""
import ast
import base64
import copy
import json
from pathlib import Path
import unittest
import zlib

from . import round19 as run
from .influence19_inputs import SYSTEMS


class InfluencePreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=run.read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()

    def test_bindings(self):
        s=self.spec
        self.assertEqual(run.digest(run.RUN/'protocol.json'),run.PARENT)
        self.assertEqual(s['payload'],{k:run.sha(v) for k,v in self.files.items()})
        self.assertEqual(s['data']['anonymous_table'],s['payload']['errors19.json'])
        self.assertEqual(s['compute']['kernel_sources']+s['compute']['dataset_sources'],[])
        self.assertEqual(s['compute']['owners'],[run.OWNER])
        self.assertEqual(s['compute']['ref'],run.read(run.FILE)['repair']['old_ref'])
        old=run.read(run.RUN.parent/'r16/result.json')
        self.assertEqual(set(old['systems']),set(s['systems']))
        for name,h in s['parent_hashes'].items():
            self.assertEqual(h,run.digest(run.RUN.parent/'r16'/(name+'.json')))
        self.assertEqual(set(s['control_names']),set(s['systems'])-set(s['r16_comparison']))
        self.assertEqual(s['direct'],SYSTEMS)
        self.assertEqual((len(s['direct']),len(s['systems']),len(s['control_names'])),(9,164,162))

    def test_no_source_identity_or_audio(self):
        table=json.loads(self.files['errors19.json'])
        self.assertEqual(len(table),15)
        self.assertEqual(set(table),set(self.spec['cohorts']))
        self.assertEqual(self.spec['cohorts']['clip'],[63,96])
        for tag,row in table.items():
            n,count=self.spec['cohorts'][tag]
            self.assertEqual(len(row['index']),count)
            self.assertEqual(set(row['index']),set(range(n)))
            self.assertEqual(set(row['errors']),set(SYSTEMS)|{'X'})
            self.assertTrue(all(len(v)==count for v in row['errors'].values()))
            self.assertTrue(all(len(v)==n+1 for v in row['archive'].values()))
        self.assertEqual(set(self.files),{'scripts/v37/frozen_stats.py','scripts/v36/summarize_scores.py',
                                         'scripts/v38/worker19.py','errors19.json'})
        compressed=base64.b64encode(zlib.compress(run.encode({k:base64.b64encode(v).decode()
                                                              for k,v in self.files.items()}),9))
        self.assertLess(len(compressed),800000)

    def test_repair_seals_parent_and_uses_pcm_export(self):
        spec=run.read(run.FILE)
        self.assertEqual(run.digest(run.FILE),run.PROOF)
        run.verify_repair(spec)
        files=run.dependency_files(run.PANEL)
        self.assertEqual({k:run.sha(v) for k,v in files.items()},spec['payload'])
        run.check_repair(self.files['errors19.json'],files['errors19.json'])
        self.assertEqual(spec['compute']['ref'],run.REF)
        self.assertNotEqual(spec['compute']['ref'],self.spec['compute']['ref'])
        self.assertEqual(run.digest(run.PANEL),spec['repair']['panel_spectral'])
        wrong=json.loads(files['errors19.json'])
        wrong['clip']['errors']['X'][0]=None
        with self.assertRaises(AssertionError):
            run.check_repair(self.files['errors19.json'],run.encode(wrong))
        changed=copy.deepcopy(spec)
        changed['tolerance']=1.
        with self.assertRaises(AssertionError):
            run.verify_repair(changed)

    def test_reject_archive_disagreement(self):
        from .audit19 import archived_check
        src=dict(undefined=0,loo_undefined=0,ci95=[-.2,.1],sources=2,leave_source_out={'a':.03,'b':.07})
        row=dict(valid_draws=10000,ci95=[-.2,.1],omit_min=.03,omit_max=.07,dominant_omitted=.03)
        archived_check(row,src,1e-9)
        for k,v in (('valid_draws',9999),('ci95',None),('ci95',[-.1,.1]),('omit_min',0.),
                    ('omit_max',1.),('dominant_omitted',.05)):
            with self.subTest(k=k),self.assertRaises(ValueError):
                archived_check({**row,k:v},src,1e-9)

    def test_worker_fields(self):
        tree=ast.parse(self.files['scripts/v38/worker19.py'])
        keys={v.slice.value for v in ast.walk(tree) if isinstance(v,ast.Subscript) and
              isinstance(v.value,ast.Name) and v.value.id=='cfg' and isinstance(v.slice,ast.Constant)}
        self.assertTrue(keys<=set(self.spec),keys-set(self.spec))
        self.assertTrue(set(['systems','direct','metrics','cohorts','extra','tolerance'])<=keys)
        for filename in ('round19','audit19','worker19','influence19_inputs'):
            path=Path('scripts/v38')/(filename+'.py')
            compile(path.read_bytes(),str(path),'exec')


if __name__=='__main__':
    unittest.main()
