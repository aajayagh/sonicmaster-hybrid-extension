"""Verify the R18 experiment description and payload structure, never execute a model."""
import ast
import builtins
import json
from pathlib import Path
import symtable
import unittest

from . import round18 as m
from .audit18 import comparisons
from .eligibility import ROUNDS


class FilterPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path('scripts/v38')
        cls.spec=m.read(m.RUN/'protocol.json')
        cls.files,_=m.paths_for('fitphase',cls.spec)
        cls.train=ast.parse(cls.files['scripts/v38/train18.py'])
        cls.method=ast.parse(cls.files['scripts/v38/method18.py'])

    def test_locked_panel(self):
        s=self.spec
        self.assertEqual(m.PROOF,m.digest(m.RUN/'protocol.json'))
        rev,prior=m.prior_round.protocol()
        self.assertEqual(rev,s['inputs']['r17_registration'])
        self.assertEqual(m.prior_round.PROOF,s['inputs']['r17_protocol'])
        self.assertEqual(s['frozen_controls'],prior['control_names']+prior['alternatives'])
        self.assertEqual(s['control_names'],s['frozen_controls']+s['ablation'])
        self.assertEqual(s['alternatives'],['f100k5'])
        self.assertEqual(ROUNDS['r18'],(1,len(s['control_names'])))
        self.assertEqual(len(set(s['control_names']+s['alternatives'])),174)
        self.assertEqual(s['counting']['previous_registered'],prior['counting']['registered_through_r17'])
        self.assertEqual(s['counting']['registered_through_r18'],179+len(m.RENDERS))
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
        self.assertEqual(set(self.files),{'scripts/extension/v4_models.py','scripts/v38/train18.py',
                                        'scripts/v38/method18.py','spec18.json','split.json'})
        for job in m.FITS:
            self.assertEqual(m.paths_for(job,spec)[0],self.files)
        split=json.loads(self.files['split.json'])
        self.assertEqual(set(split),{'train_sources','val_sources'})
        a,b=map(set,(split['train_sources'],split['val_sources']))
        self.assertTrue(a.isdisjoint(b))
        self.assertEqual((len(a),len(b)),(420,80))
        self.assertEqual(m.sha(self.files['split.json']),cfg['ids_sha256'])
        self.assertEqual(m.sha(self.files['scripts/extension/v4_models.py']),spec['inputs']['v4_models'])
        self.assertEqual(cfg['parameters'],(7+1)*24+5*(9*24+1)*24+(24+1)*4)
        self.assertEqual((cfg['seed'],cfg['epochs'],cfg['batch'],cfg['clips']),(42,10,14,2940))
        for module in (self.method,self.train):
            fields={x.value for x in ast.walk(module) if isinstance(x,ast.Constant) and isinstance(x.value,str)}
            self.assertFalse(fields&{'pq','scores','degradation','degradations','tags','tags_for_scoring_only.json',
                                     'val_rows','risk','result.json','A0.json'})
        calls=[node for node in ast.walk(self.train) if isinstance(node,ast.Call)
               and isinstance(node.func,ast.Name) and node.func.id=='net']
        self.assertEqual([ast.unparse(node.args[0]) for node in calls],['record[:, :4]'])

    def test_decoding_and_ablation(self):
        constants={k.targets[0].id:ast.literal_eval(k.value) for k in self.method.body
                   if isinstance(k,ast.Assign) and k.targets[0].id in ('TRAIN','USE')}
        self.assertEqual(constants['TRAIN'],m.FITS)
        self.assertEqual(constants['USE'],self.spec['predictors'])
        self.assertEqual(set(constants['USE']),set(m.RENDERS))
        self.assertIsNone(constants['USE']['simple18'])
        self.assertEqual(constants['USE']['direct18'],constants['USE']['f100k5'])
        render=(self.root/'render18.py').read_text()
        self.assertIn("if kind!='direct18'",render)
        self.assertLess(render.index('bind=sha'),render.index('    score('))
        self.assertLess(render.index('BASE_HASH'),render.index('    score('))
        for path in self.root.glob('*18.py'):
            compile(path.read_bytes(),str(path),'exec')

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
        text=(self.root/'summary18.py').read_text()
        self.assertIn("sha('lock17.json')==build['r17_pack']",text)
        self.assertIn("len(controls) == 173",text)
        self.assertIn("compare(load('r17_reference.json'))",text)


if __name__=='__main__':
    unittest.main()
