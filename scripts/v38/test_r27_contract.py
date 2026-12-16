"""Metadata and binding checks. The LP and bootstrap execute only on the registered CPU."""
import ast
import builtins
import copy
import symtable
import unittest
from unittest.mock import patch

from . import round27 as run
from .audit27 import check_projection
from .credit_components import linked
from .common import read,digest
from .dispatch import sha


class FixedPanels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()

    def test_private_payload(self):
        self.assertEqual(run.PROOF,digest(run.RUN/'protocol.json'))
        run.verify_sources(self.cfg)
        self.assertEqual(self.cfg['payload'],{k:sha(v) for k,v in self.files.items()})
        self.assertEqual(self.cfg['compute']['dataset_sources'],[run.old.DATASET])
        self.assertEqual(self.cfg['compute']['kernel_sources'],[])
        self.assertEqual(self.cfg['clean_manifest'],read(run.old.RUN/'protocol.json')['clean_manifest'])
        self.assertEqual(self.cfg['weights'],read(run.old.RUN/'result.json')['weights'])
        self.assertEqual(self.cfg['decision'],dict(status='diagnostic_only',eligible=[],proposed=None))

    def test_mutations(self):
        base=run.requirements()
        with patch.object(run,'requirements',return_value=base):
            for field,key,value in (('stats','draws',100),('stats','scale_floor',0),
                    ('compute','dataset_sources',[]),('compute','jobs',2),('compute','internet',True),
                    ('decision','proposed','h100k5'),('boundary','reselect',True),('technical','constructed',17)):
                bad=copy.deepcopy(self.cfg)
                bad[field][key]=value
                with self.assertRaises(AssertionError):
                    run.verify_sources(bad)
            bad=copy.deepcopy(self.cfg)
            bad['studies']['r17']['controls'].pop()
            with self.assertRaises(AssertionError):
                run.verify_sources(bad)

    def test_projected_support(self):
        ref=dict(estimate=.2,omit=[.2]*80)
        region=dict(possible=True,guaranteed=False,lower=.1,upper=None)
        row=dict(region=region,lp_error=0.,point=.2,omit=ref['omit'],positive=False,omit_positive_fixed_width=[])
        check_projection(row,ref,self.cfg['technical'])
        for field,value in (('positive',True),('lp_error',1.),('point',None),('omit',[.1]*80),
                            ('omit_positive_fixed_width',[80]),('region',dict(region,lower=.3)),
                            ('region',dict(region,guaranteed=True)),('region',dict(region,lower=float('nan')))):
            with self.assertRaises(ValueError):
                check_projection({**row,field:value},ref,self.cfg['technical'])
        check_projection(dict(row,positive=True,region=dict(region,guaranteed=True,upper=.3)),ref,self.cfg['technical'])

    def test_worker_names(self):
        for path in run.CODE[-2:]:
            src=self.files[path].decode()
            modules=[n.module or '' for n in ast.walk(ast.parse(src)) if isinstance(n,ast.ImportFrom)]
            self.assertFalse(any(k in n for k in ('torch','audio','render') for n in modules))
            st=symtable.symtable(src,path,'exec')
            known={s.get_name() for s in st.get_symbols() if s.is_imported() or s.is_assigned()}
            def walk(tab):
                for s in tab.get_symbols():
                    if s.is_referenced() and s.is_global():
                        self.assertIn(s.get_name(),known|set(dir(builtins))|{'__name__'})
                for child in tab.get_children():
                    walk(child)
            walk(st)

    def test_transitive_credit_links(self):
        def token(name,code=''):
            return dict(name=name,artist=code)
        sample={1:[token('  A ','1'),token('B','1')],2:[token('a')],3:[token('c','1')],4:[],5:[token('b')]}
        data=linked(sample,{1},{2,3,4,5})
        self.assertEqual(data['credit']['repeated_in_val'],0)
        self.assertEqual(data['joint']['val_per_component'],{'3':1})
        self.assertEqual(data['joint']['unknown_val'],1)
        self.assertEqual(data['joint']['shared_components'],1)
        with self.assertRaises(AssertionError):
            linked(sample,{1,2},{2,3,4,5})
