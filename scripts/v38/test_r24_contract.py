"""R24 static checks and rejects. No analysis of outcome values on the coordinator."""
import ast
import builtins
import copy
import json
import symtable
import unittest
from collections import Counter

from . import round24 as run
from .audit24 import check_stat, positive
from .common import digest, read
from .dispatch import sha


class WithinRecordingContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()

    def test_source(self):
        self.assertEqual(digest(run.RUN/'protocol.json'),run.PROOF)
        run.verify_sources(self.spec)
        self.assertEqual(self.spec['payload'],{k:sha(v) for k,v in self.files.items()})
        self.assertEqual(self.spec['clean_manifest'],sha(self.files['plans.json']))
        self.assertEqual(self.spec['weights'],read(run.RUN.parent/'r22/result.json')['weights']['all'])
        for key,bad in (('pair',list(reversed(run.PAIR))),('margins',[0.0]),('weights','bad'),
                        ('alternatives',['power17']),('decision',{}),('anchors',[])):
            with self.assertRaises(AssertionError):
                run.verify_sources({**self.spec,key:bad})
        for key,bad in (('unit','clip'),('seed',1),('draws',1),('confidence',.5)):
            cfg=copy.deepcopy(self.spec)
            cfg['stats'][key]=bad
            with self.assertRaises(AssertionError):
                run.verify_sources(cfg)

    def test_fields(self):
        p=json.loads(self.files['plans.json'])
        self.assertEqual(set(p),{'groups','stereo','columns'})
        self.assertEqual(Counter(p['groups']),dict.fromkeys(range(80),7))
        self.assertEqual(len(set(p['stereo'])),81)
        self.assertEqual(set(p['columns']),set(run.PAIR))
        for rows in p['columns'].values():
            self.assertEqual(set(rows),{'absolute','covariance'})
            self.assertTrue(all(len(row)==560 and all(type(x) in (float,int) for x in row)
                                for row in rows.values()))

    def test_descriptive_only(self):
        p=dict(estimate=.25,ci95=[.1,.5],omit_min=.1,omit_max=.4,omit_nonpositive=0,less=3000,
               ties=10,numerator=1,denominator=4,method='paired source BCa',constant=False,
               valid_draws=10000,omissions=80)
        check_stat(p,False)
        self.assertTrue(positive(p))
        for bad in (dict(constant=True),dict(ci95=None),dict(ci95=[0,.5]),dict(omit_min=0)):
            self.assertFalse(positive({**p,**bad}))
        for bad in (dict(less=10000),dict(omit_nonpositive=2),dict(denominator=0),
                    dict(numerator=0),dict(valid_draws=9999),dict(omissions=47)):
            with self.assertRaises((RuntimeError,ValueError,AssertionError)):
                check_stat({**p,**bad},False)

    def test_package(self):
        self.assertEqual(set(self.files),{'plans.json','scripts/v37/frozen_stats.py',*run.CODE})
        def missing(t, known):
            for entry in t.get_symbols():
                if entry.is_global() and entry.is_referenced() and entry.get_name() not in known:
                    yield entry.get_name()
            for child in t.get_children():
                yield from missing(child, known)
        for name,body in self.files.items():
            if not name.endswith('.py'):
                continue
            table=symtable.symtable(body.decode(),name,'exec')
            known={v.get_name() for v in table.get_symbols()
                   if v.is_assigned() or v.is_imported() or v.is_namespace()}
            self.assertFalse(list(missing(table,known | set(dir(builtins)) | {'__file__','__name__'})))
            self.assertNotIn('requests',{a.name for x in ast.walk(ast.parse(body))
                                         if isinstance(x,ast.Import) for a in x.names})
