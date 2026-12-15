"""Read-only structure and provenance tests. The arithmetic audit runs on Kaggle."""
import ast
import builtins
import csv
import io
import json
from pathlib import Path
import symtable
import unittest
from . import screen10_dispatch as run
from .screen10_audit import verify_result


class ReviewerInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=run.read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()
        cls.inputs=json.loads(cls.files['plans.json'])

    def test_locked_aggregates(self):
        self.assertEqual(run.digest(run.RUN/'protocol.json'),run.PROOF)
        self.assertEqual(self.data['payload'],{k:run.sha(v) for k,v in self.files.items()})
        self.assertEqual(set(self.files),{'scripts/v38/replay_points.py','scripts/v38/screen10_worker.py','plans.json'})
        run.verify_sources(self.data)
        self.assertEqual(self.data['compute']['ref'],run.REF)
        self.assertEqual(self.data['compute']['owners'],[run.OWNER])
        self.assertNotEqual(run.OWNER,'aajayagh')
        self.assertFalse(self.data['compute']['kernel_sources'] or self.data['compute']['dataset_sources'])
        self.assertEqual(self.data['draws'],0)

    def test_complete_rows(self):
        self.assertEqual(set(self.inputs['tables']),set('UDMQWYVLC'))
        for k,table in self.inputs['tables'].items():
            meta=self.inputs['meta']['studies'][k]
            self.assertEqual(meta['csv_sha256'],run.sha(table.encode()))
            rows=list(csv.DictReader(io.StringIO(table)))
            self.assertEqual(len(rows),self.data['panels'][k]['points'])
            self.assertEqual({r['arm']:r['role'] for r in rows},meta['roles'])
            self.assertEqual(meta['roles'].keys(),meta['ratios'].keys())
            self.assertEqual(len(meta['tags']),15)
            self.assertEqual(len(meta['counts']),15)
            self.assertEqual(meta['absolute_gate']['guard_n_min'],10)
            self.assertEqual(meta['absolute_gate']['guard_ratio_max'],'0.05')
            self.assertEqual(meta['min_draws'],9500)
            self.assertEqual(meta['draws'],10000)
            self.assertFalse(any('None' in v or len(v)!=15 for v in meta['ratios'].values()))

    def test_anonymous_script(self):
        source=self.files['scripts/v38/replay_points.py'].decode()
        tree=ast.parse(source)
        names={mod.name for node in ast.walk(tree) if isinstance(node,ast.Import) for mod in node.names}
        names.update(v.module for v in ast.walk(tree) if isinstance(v,ast.ImportFrom))
        self.assertEqual(names,{'csv','hashlib','io','json','fractions','pathlib'})
        self.assertNotRegex(source,r'/[Uu]sers/|https?://|@|(?i:sc203|maitvng|aajayagh)')
        self.assertNotIn('combinations(',source)
        self.assertNotIn('eval(',source)

    def test_no_unresolved_symbols(self):
        def missing(block,names):
            for sym in block.get_symbols():
                if sym.is_global() and sym.is_referenced() and sym.get_name() not in names:
                    yield sym.get_name()
            for child in block.get_children():
                yield from missing(child,names)
        root=Path('scripts/v38')
        for path in [*root.glob('screen10_*.py'),root/'replay_bundle.py',root/'replay_points.py']:
            table=symtable.symtable(path.read_text(),str(path),'exec')
            defined={v.get_name() for v in table.get_symbols() if v.is_assigned() or v.is_imported() or v.is_namespace()}
            self.assertFalse(list(missing(table,defined|set(dir(builtins))|{'__file__','__name__'})))

    def test_incomplete_panel(self):
        data=dict(protocol=run.PROOF,stage=self.data['stage'],performance_scored=False,
                  constructed=True,proposed=None,panels={})
        with self.assertRaisesRegex(ValueError,'panel coverage'):
            verify_result(data,self.data)
