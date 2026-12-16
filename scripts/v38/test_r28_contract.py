"""Metadata, provenance and routing interface tests. No data-driven decisions run here."""
import ast
import builtins
import copy
import json
import symtable
import unittest
from unittest.mock import patch
from . import round28 as run
from . import stage28 as stage
from .common import read,digest
from .dispatch import sha
from .eligibility import switch_record


class BetweenProcessors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()

    def test_protocol_and_budget(self):
        run.verify_sources(self.spec)
        self.assertEqual(digest(run.RUN/'protocol.json'),run.PROOF)
        self.assertEqual(self.spec['payload'],{k:sha(v) for k,v in self.files.items()})
        self.assertEqual(self.spec['extra_manifest'],sha(stage.frozen()[1]))
        self.assertEqual(self.spec['compute']['dataset_sources'],[run.anchor.DATASET,stage.STORAGE])
        self.assertTrue(all(x.startswith(run.OWNER+'/') for x in self.spec['compute']['dataset_sources']))
        self.assertEqual(self.spec['compute']['kernel_sources'],[])
        self.assertEqual(self.spec['compute']['gpu_hours_max'],0)
        self.assertEqual(self.spec['data']['split_sha'],read(stage.LIBRARY/'protocol.json')['data']['split_sha'])

    def test_historical_roster(self):
        prior=read(run.RUN.parent/'r20/result.json')
        labels=self.spec['control_names']
        self.assertEqual(set(labels[:-2]),set(prior['systems']))
        self.assertEqual(labels[-2:],['X','reverse28'])
        self.assertEqual(len(set(labels)),181)
        self.assertTrue({'h100k5','n100k5','M0','A0'}<=set(labels))
        self.assertEqual(self.spec['alternatives'],['rise28'])
        self.assertNotIn('rise28',labels)
        self.assertEqual(self.spec['counting']['new_waveforms'],0)

    def test_metadata_only_pack(self):
        files,index=stage.frozen()
        self.assertEqual(set(files),{'rows28.bin','n100k5.bin','h100k5.bin'}|
                         {f'part{i}-{k}.bin' for i in range(8) for k in ['indices',*stage.FIXED]})
        self.assertEqual({k:sha(v) for k,v in files.items()},json.loads(index)['files'])
        self.assertEqual(json.loads(index)['parents'],self.spec['exports'])
        self.assertEqual(json.loads(index)['order'],read(run.anchor.FOLDER/'r25-index.json')['provenance']['source_order'])
        self.assertFalse(any(v in files['rows28.bin'] for v in (b'source_id',b'sample_id',b'_deg',b'.flac',b'artist')))
        self.assertEqual(set(json.loads(files['rows28.bin'])),set(run.FIXED))

    def test_binding_mutations(self):
        original=run.requirements()
        with patch.object(run,'requirements',return_value=original):
            for key,value in [('arms',list(run.FIXED)),('alternatives',['reverse28']),
                      ('control_names',self.spec['control_names'][:-1]),('feature','utility'),
                      ('weights','x'),('extra_manifest','bad'),('method','reversed')]:
                with self.assertRaises(AssertionError):
                    run.verify_sources(dict(self.spec,**{key:value}))
            for key,field,new in [('stats','seed',43),('compute','private',False),('compute','internet',True),
                                  ('compute','jobs',2),('compute','dataset_sources',[run.anchor.DATASET])]:
                copy_spec=copy.deepcopy(self.spec)
                copy_spec[key][field]=new
                with self.assertRaises(AssertionError):
                    run.verify_sources(copy_spec)

    def test_interface_and_order(self):
        m=ast.parse(self.files['scripts/v38/method28.py'])
        fn,=[node for node in m.body if isinstance(node,ast.FunctionDef) and node.name=='choose']
        self.assertEqual([v.arg for v in fn.args.args],['change_db'])
        self.assertFalse(fn.args.kwonlyargs or fn.args.kwarg or fn.args.vararg or fn.args.defaults)
        self.assertEqual([n.names[0].name for n in m.body if isinstance(n,ast.Import)],['numpy'])
        worker=self.files['scripts/v38/r28_worker.py'].decode()
        self.assertEqual(worker.count('router.choose('),1)
        self.assertLess(worker.index("router.choose(cue['modulation'])"),worker.index("load(anchor/'scores25.bin')"))
        self.assertLess(worker.index('v.flags.writeable=False'),worker.index("load(extra/'rows28.bin')"))
        for path in run.CODE[-2:]:
            st=symtable.symtable(self.files[path].decode(),path,'exec')
            known={s.get_name() for s in st.get_symbols() if s.is_imported() or s.is_assigned()}
            def walk(table):
                for s in table.get_symbols():
                    if s.is_referenced() and s.is_global():
                        self.assertIn(s.get_name(),known|set(dir(builtins))|{'__name__'})
                for c in table.get_children():
                    walk(c)
            walk(st)

    def test_malformed_receipt(self):
        prior=read(run.RUN.parent/'r20/result.json')
        old={k:prior['systems'][k] for k in ('A0','M0',*run.FIXED)}
        row=dict(systems={**old,'X':{},'rise28':{},'reverse28':{}},leave_source_out={})
        with self.assertRaises(ValueError):
            switch_record(self.spec,row,prior)
        row['leave_source_out']={k:[{} for _ in range(80)] for k in row['systems']}
        self.assertEqual(len(switch_record(self.spec,row,prior)['systems']),182)
        row['systems'].pop('reverse28')
        with self.assertRaises(ValueError):
            switch_record(self.spec,row,prior)
