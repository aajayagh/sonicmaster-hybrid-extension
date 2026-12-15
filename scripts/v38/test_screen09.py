"""Metadata-only tests. No score or signal calculations."""
from pathlib import Path
import builtins
import json
import symtable
import unittest
from .attribute_panel import schema,verify_rows,roster_hash
from . import screen08_dispatch as first,screen09_dispatch as current
from .screen09_audit import verify_result


class SparseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=current.read(current.RUN/'protocol.json')
        cls.payload=current.dependency_files()

    def setUp(self):
        self.keys=[str(i) for i in range(14)]
        self.sources=['A','B']*7
        self.labels={k:['small'] for k in self.keys}
        self.labels['0']=['g0','small']
        self.tags=['g'+str(i) for i in range(15)]
        self.roster=roster_hash(self.keys,self.sources)
        self.errors={k:{} for k in self.keys}
        self.errors['0']={'g0':0.}
        self.expected,self.signature=self.domain()

    def domain(self):
        return schema(self.keys,self.sources,self.labels,self.tags,{'small'},roster_sha=self.roster)

    def test_manifest(self):
        self.assertEqual(current.digest(current.RUN/'protocol.json'),current.PROOF)
        self.assertEqual(self.spec['payload'],{k:current.sha(v) for k,v in self.payload.items()})
        self.assertNotIn(current.OWNER,('aajayagh',first.OWNER))
        self.assertEqual(self.spec['compute']['owners'],[current.OWNER])
        self.assertEqual(current.REF,self.spec['compute']['ref'])
        self.assertEqual(set(self.payload),set(current.CODE)|{'scripts/v37/frozen_stats.py','plans.json'})
        self.assertFalse(self.spec['compute']['dataset_sources'] or self.spec['compute']['kernel_sources'])
        self.assertEqual([len(p['arms']) for p in json.loads(self.payload['plans.json'])],[174,179,184])
        current.verify_sources(self.spec)

    def test_sparse_semantics(self):
        rows,marker=verify_rows('A0',self.errors,self.expected,schema_sha=self.signature)
        self.assertEqual(rows[0]['g0'],0.)
        self.assertNotIn('g0',rows[1])
        self.assertNotEqual(marker,verify_rows('X',self.errors,self.expected,schema_sha=self.signature)[1])
        self.errors['0'].clear()
        self.assertEqual(rows[0]['g0'],0.)
        with self.assertRaisesRegex(ValueError,'missing'):
            verify_rows('A0',self.errors,self.expected,schema_sha=self.signature)

    def test_extra_or_invalid(self):
        for wrong in (-1.,float('nan'),float('inf'),True,None):
            self.errors['0']={'g0':wrong}
            with self.assertRaisesRegex(ValueError,'invalid error'):
                verify_rows('X',self.errors,self.expected,schema_sha=self.signature)
        self.errors['0']={'g0':1.}
        self.errors['1']={'g0':0.}
        with self.assertRaisesRegex(ValueError,'unexpected'):
            verify_rows('X',self.errors,self.expected,schema_sha=self.signature)

    def test_labels_must_be_bound(self):
        for bad in ([],['g0','g0'],['missing'],['small',None]):
            self.labels['0']=bad
            with self.assertRaises(ValueError):
                self.domain()
        self.labels['0']=['g1']
        self.assertNotEqual(self.signature,self.domain()[1])
        self.labels.pop('1')
        with self.assertRaisesRegex(ValueError,'tag keys'):
            self.domain()

    def test_all_scopes(self):
        s=self.spec
        cases=[dict(panel=s['panel_digests'][k],sources=n,systems=d[0],clips=7*n,routes=139,
                    fields_checked=d[0]*15,ratios_checked=30,draws=10000,sizes=[0,9,10,14,7],
                    rejected=s['invalid_cases'],worst=0.,passed=True)
               for k,d in s['dimensions'].items() for n in s['sizes']]
        record=dict(protocol=current.PROOF,stage=s['stage'],constructed_only=True,proposed=None,
                    performance_scored=False,seed=42,cases=cases,passed=True)
        self.assertTrue(verify_result(record,s))
        cases[0]['sizes'][1]=10
        with self.assertRaisesRegex(ValueError,'faults'):
            verify_result(record,s)

    def test_worker_symbols(self):
        def missing(scope,known):
            for symbol in scope.get_symbols():
                if symbol.is_global() and symbol.is_referenced() and symbol.get_name() not in known:
                    yield symbol.get_name()
            for nested in scope.get_children():
                yield from missing(nested,known)
        root=Path('scripts/v38')
        for path in [*root.glob('screen09_*.py'),root/'screen_offline.py',root/'attribute_panel.py']:
            table=symtable.symtable(path.read_text(),str(path),'exec')
            known={v.get_name() for v in table.get_symbols() if v.is_assigned() or v.is_imported() or v.is_namespace()}
            self.assertFalse(list(missing(table,known|set(dir(builtins))|{'__file__','__name__'})))
