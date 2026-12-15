"""Read-only contract checks. Do not import Kaggle workers or materialize any score."""
import ast
import unittest
from pathlib import Path

from .audit15 import DIRECT, comparison_grid
from .round15 import (KEYS, PREV, PROFILES, RENDERS, job, previous,
                      protocol, read, sha, unpack)


class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.spec=protocol()
        path=PREV/'packages'/previous.job('summary')['slug']/'kernel.py'
        cls.previous=unpack(path.read_bytes())

    def test_isolated_resources(self):
        spec=self.spec
        self.assertEqual(KEYS,spec['compute']['jobs'])
        self.assertEqual([job(k)['gpu'] for k in KEYS],[True]+[False]*14)
        self.assertEqual(len({job(k)['ref'] for k in KEYS}),len(KEYS))
        for i in range(8):
            part=job('part'+str(i))
            self.assertEqual(part['owner'],PROFILES[1+i%4])
            self.assertFalse(part['kernels'])
            self.assertEqual(len(part['datasets']),1)
            self.assertNotIn(part['datasets'][0],job('summary')['datasets'])
        for k in RENDERS:
            self.assertEqual(job(k)['owner'],job('views')['owner'])
            self.assertIn(job('views')['ref'],job(k)['kernels'])
            self.assertNotIn(job(k)['ref'],job('summary')['kernels'])

    def test_grid(self):
        spec=self.spec
        arms=spec['alternatives']+spec['control_names']
        rows=comparison_grid(spec)
        self.assertEqual([r[-1] for r in rows],spec['alternatives'])
        self.assertEqual(rows[-1],DIRECT)
        self.assertEqual(len({a for row in rows for a in row}),45)
        self.assertEqual(len(arms),159)
        self.assertEqual(len(set(arms)),159)
        for r in rows:
            self.assertTrue(set(r[:-1])<=set(spec['control_names']))
        old=read(previous.RUN/'result.json')
        self.assertEqual(set(old['systems']),set(spec['frozen_controls']))
        extra={f'{c}{t}k5' for c in spec['modes'] for t in spec['cutoffs']}
        routed=set(old['coverage'])|extra
        self.assertTrue(routed.isdisjoint(DIRECT))
        self.assertEqual(len(routed),139)
        self.assertEqual(set(arms)-set(old['systems']),set(RENDERS)|extra)

    def test_reducer(self):
        old=self.previous
        files={'spec15.json','utility15.json','lock15.json','r13_reference.json',
               'scripts/v38/worker15.py','scripts/v38/summary15.py'}
        self.assertTrue(files.isdisjoint(old))
        for i in ('10','11','13'):
            self.assertEqual(sha(old['lock'+i+'.json']),self.spec['inputs']['r'+i+'_pack'])
        self.assertEqual(sha(old['build.json']),self.spec['inputs']['r08_pack'])
        for name in sorted(f for f in files if f.endswith('.py')):
            for node in ast.walk(ast.parse(Path(name).read_bytes())):
                if not isinstance(node,ast.ImportFrom):
                    continue
                path=('scripts/v38/' if node.level else '')+node.module.replace('.','/')+'.py'
                if not path.startswith('scripts/'):
                    continue
                self.assertIn(path,set(old)|files)
                tree=ast.parse(old[path] if path in old else Path(path).read_bytes())
                defs={getattr(n,'name','') for n in tree.body}
                defs.update(n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store))
                defs.update(k.asname or k.name for n in tree.body
                            if isinstance(n,(ast.Import,ast.ImportFrom)) for k in n.names)
                for entry in node.names:
                    self.assertIn(entry.name,defs,path)


if __name__=='__main__':
    unittest.main()
