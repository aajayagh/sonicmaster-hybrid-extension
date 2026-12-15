"""Verify the R20 experiment description and payload structure, never execute a model."""
import ast
import builtins
import json
from pathlib import Path
import symtable
import unittest

from . import round20 as m
from .audit20 import comparisons
from .eligibility import ROUNDS


class AllocationPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path('scripts/v38')
        cls.spec=m.read(m.RUN/'protocol.json')
        cls.files,_=m.paths_for('fitpair',cls.spec)
        cls.train=ast.parse(cls.files['scripts/v38/train20.py'])
        cls.method=ast.parse(cls.files['scripts/v38/method20.py'])

    def test_locked_panel(self):
        s=self.spec
        self.assertEqual(m.PROOF,m.digest(m.RUN/'protocol.json'))
        rev,prior=m.prior_round.protocol()
        self.assertEqual(rev,s['inputs']['r18_registration'])
        self.assertEqual(m.prior_round.PROOF,s['inputs']['r18_protocol'])
        self.assertEqual(s['frozen_controls'],prior['control_names']+prior['alternatives'])
        self.assertEqual(s['control_names'],s['frozen_controls']+s['ablation'])
        self.assertEqual(s['alternatives'],['time20'])
        self.assertEqual(ROUNDS['r20'],(1,len(s['control_names'])))
        self.assertEqual(len(set(s['control_names']+s['alternatives'])),179)
        self.assertEqual(s['counting']['previous_registered'],prior['counting']['registered_through_r18'])
        self.assertEqual(s['counting']['registered_through_r20'],184+len(m.RENDERS))
        self.assertIn('0.025 for one candidate',s['matched']['support'])
        for k in ('model','data','metrics','stats','software','confirmation'):
            self.assertEqual(s[k],prior[k])
        for filename,sha in s['inputs']['modules'].items():
            self.assertEqual(m.digest(self.root/filename),sha)
        for a,b in s['importance']['effects'].values():
            self.assertIn(a,m.RENDERS)
            self.assertIn(b,comparisons(s,a))

    def test_learners_and_sources(self):
        spec=self.spec
        cfg=spec['train']
        self.assertEqual(set(self.files),{'scripts/extension/v4_models.py','scripts/v38/train20.py',
                                        'scripts/v38/method20.py','scripts/v38/method16.py','spec20.json','split.json'})
        for job in m.FITS:
            self.assertEqual(m.paths_for(job,spec)[0],self.files)
        split=json.loads(self.files['split.json'])
        self.assertEqual(set(split),{'train_sources','val_sources'})
        a,b=map(set,(split['train_sources'],split['val_sources']))
        self.assertTrue(a.isdisjoint(b))
        self.assertEqual((len(a),len(b)),(420,80))
        self.assertEqual(m.sha(self.files['split.json']),cfg['ids_sha256'])
        self.assertEqual(m.sha(self.files['scripts/extension/v4_models.py']),spec['inputs']['v4_models'])
        self.assertEqual(cfg['parameters'],(7+1)*24+5*(9*24+1)*24+(24+1))
        self.assertEqual((cfg['seed'],cfg['epochs'],cfg['batch'],cfg['clips']),(42,10,14,2940))
        for module in (self.method,self.train):
            fields={x.value for x in ast.walk(module) if isinstance(x,ast.Constant) and isinstance(x.value,str)}
            self.assertFalse(fields&{'pq','scores','degradation','degradations','tags','tags_for_scoring_only.json',
                                     'val_rows','risk','result.json','A0.json'})
        calls=[node for node in ast.walk(self.train) if isinstance(node,ast.Call)
               and isinstance(node.func,ast.Name) and node.func.id=='net']
        self.assertEqual({ast.unparse(node) for node in calls},
                         {'net((u, v), (r, t), role)','net((a, b), (c, d), role)'})
        self.assertEqual(self.files['scripts/v38/method16.py'],(self.root/'method16.py').read_bytes())

    def test_decoding_and_ablation(self):
        constants={k.targets[0].id:ast.literal_eval(k.value) for k in self.method.body
                   if isinstance(k,ast.Assign) and k.targets[0].id in ('TRAIN','USE')}
        self.assertEqual(constants['TRAIN'],m.FITS)
        self.assertEqual(constants['USE'],self.spec['predictors'])
        self.assertEqual(set(constants['USE']),set(m.RENDERS))
        self.assertIsNone(constants['USE']['mean20'])
        self.assertEqual(constants['USE']['free20'],constants['USE']['time20'])
        render=(self.root/'render20.py').read_text()
        self.assertIn("assert len(drifts)==(0 if kind=='free20' else 560)",render)
        self.assertLess(render.index('bind=sha'),render.index('    score('))
        self.assertLess(render.index('BASE_HASH'),render.index('    score('))
        for path in self.root.glob('*18.py'):
            compile(path.read_bytes(),str(path),'exec')

    def test_conservation_and_comparison(self):
        source=(self.root/'method20.py').read_text()
        self.assertIn('sum((1,3),keepdim=True)',source)
        self.assertIn('error<=1e-5',source)
        self.assertIn("if mode=='free20'",source)
        self.assertIn("out,drift=conserve(z,gain)",source)
        self.assertIn("target.log_softmax(-1)-base.log_softmax(-1)",source)
        self.assertEqual(self.spec['alternatives'],['time20'])
        self.assertTrue(set(self.spec['ablation'])<=set(self.spec['control_names']))
        self.assertEqual([k for k in self.spec['control_names'] if k in m.RENDERS],
                         ['free20','input20','teacher20','mean20'])

    def test_account_assignment(self):
        self.assertEqual(m.KEYS,self.spec['compute']['jobs'])
        self.assertEqual(tuple(self.spec['compute']['owners']),m.PROFILES)
        self.assertFalse(set(m.TRAINERS)&set(m.READERS))
        self.assertNotIn('aajayagh',m.PROFILES)
        plans=[m.job(key) for key in m.KEYS]
        self.assertEqual(len({j['ref'] for j in plans}),17)
        for j in plans:
            role=j['key']
            if role in m.FITS:
                self.assertTrue(j['gpu'])
                self.assertEqual(j['datasets'],[m.CROPS])
                self.assertEqual(j['kernels'],[])
                self.assertEqual(j['owner'],self.spec['train']['owners'][role])
            elif j['index'] is not None:
                self.assertEqual(j['owner'],m.READERS[j['index']%4])
                self.assertFalse(j['gpu'])
                self.assertEqual(j['datasets'],[m.WAVES])
            else:
                self.assertEqual(j['owner'],m.PRIMARY)
                self.assertFalse(j['gpu'])
        self.assertEqual(m.job('summary')['datasets'],m.prior_round.job('summary')['datasets']+[m.TRANSFER])

    def test_dependencies_and_names(self):
        def missing(t,known):
            for sym in t.get_symbols():
                if sym.is_referenced() and sym.is_global() and sym.get_name() not in known:
                    yield t.get_name(),sym.get_name()
            for child in t.get_children():
                yield from missing(child,known)
        for path in self.root.glob('*18.py'):
            table=symtable.symtable(path.read_text(),str(path),'exec')
            known={v.get_name() for v in table.get_symbols() if v.is_assigned() or v.is_imported() or v.is_namespace()}
            with self.subTest(path=path.name):
                self.assertFalse(list(missing(table,known|set(dir(builtins))|{'__file__','__name__'})))
        text=(self.root/'summary20.py').read_text()
        self.assertIn("sha('lock18.json')==build['r18_pack']",text)
        self.assertIn("len(controls) == 178",text)
        self.assertIn("compare(load('r18_reference.json'))",text)


if __name__=='__main__':
    unittest.main()
