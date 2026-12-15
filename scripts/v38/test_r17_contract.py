"""Preflight registration, dependency hashes, imports, accounts and staging. No signal execution."""
import ast
import builtins
import json
from pathlib import Path
import symtable
import unittest

from . import round17 as trial
from .audit17 import comparisons
from .eligibility import ROUNDS


class StereoProtocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=trial.read(trial.RUN/'protocol.json')
        cls.root=Path('scripts/v38')
        cls.files,cls.extra=trial.paths_for(trial.RENDERS[0],cls.spec)

    def test_prior_panel(self):
        s=self.spec
        self.assertEqual(trial.digest(trial.RUN/'protocol.json'),trial.PROOF)
        rev,prior=trial.levels.protocol()
        self.assertEqual(s['inputs']['r16_registration'],rev)
        self.assertEqual(s['inputs']['r16_protocol'],trial.levels.PROOF)
        self.assertEqual(s['inputs']['r16_recovery'],trial.levels.RECOVERY_HASH)
        for key in ('data','model','metrics','stats','software','confirmation'):
            self.assertEqual(s[key],prior[key])
        self.assertEqual(s['frozen_controls'],prior['control_names']+prior['alternatives'])
        self.assertEqual(s['control_names'],s['frozen_controls']+s['ablation'])
        self.assertEqual(s['alternatives'],['b100k5','e100k5'])
        self.assertEqual(s['renders'],s['alternatives']+s['ablation'])
        self.assertEqual(ROUNDS[s['run_id']],(len(s['alternatives']),len(s['control_names'])))
        self.assertEqual(len(set(s['control_names']+s['alternatives'])),169)
        self.assertTrue({'A0','M0','neg','g100k5','h100k5','n100k5'}<=set(s['control_names']))
        self.assertEqual(s['counting']['previous_registered'],prior['counting']['registered_through_r16'])
        self.assertEqual(s['counting']['registered_through_r17'],s['counting']['previous_registered']+len(s['renders']))
        self.assertEqual(s['matched']['support'],prior['matched']['support'])
        self.assertIn('167',s['matched']['scientific_pass'])
        for filename,h in s['inputs']['modules'].items():
            self.assertEqual(trial.digest(self.root/filename),h)

    def test_component_matrix(self):
        t=ast.parse((self.root/'method17.py').read_text())
        shape=next(ast.literal_eval(v.value) for v in t.body if isinstance(v,ast.Assign)
                   and v.targets[0].id=='COMPONENTS')
        self.assertEqual(json.loads(json.dumps(shape)),self.spec['components'])
        self.assertEqual(shape['b100k5'],('full','polarity'))
        self.assertEqual(shape['e100k5'],('power','polarity'))
        self.assertEqual(shape['reverse17'],('polarity','full'))
        self.assertEqual(shape['teacher17'],('full','teacher'))
        self.assertEqual(shape['power17'],('power','full'))
        for a,b in self.spec['importance']['effects'].values():
            self.assertIn(a,trial.RENDERS)
            self.assertIn(b,comparisons(self.spec,a))
        self.assertTrue(all(len(set(comparisons(self.spec,a)))==10 for a in trial.RENDERS))

    def test_scoring_separation(self):
        t=ast.parse(self.files['scripts/v38/method17.py'])
        forbidden={'label','degradations','tags','score','pq','reference','clean','sample_id','source_id',
                   'covariance','spatial17','ratio','evaluate','measure','load','read','open','guard_errors'}
        names={v.id for v in ast.walk(t) if isinstance(v,ast.Name)}
        fields={v.value for v in ast.walk(t) if isinstance(v,ast.Constant) and isinstance(v.value,str)}
        fields.update(v.arg for v in ast.walk(t) if isinstance(v,ast.arg))
        self.assertFalse((names|fields)&forbidden)
        render=self.files['scripts/v38/render17.py'].decode()
        self.assertLess(render.index('seal=sha'),render.index('    score('))
        self.assertLess(render.index('    score('),render.index('    measure('))
        self.assertNotIn('model.forward',render)
        summary=(self.root/'summary17.py').read_text()
        self.assertLess(summary.index('eligible.sort('),summary.index('spatial=spatial_summary('))
        self.assertIn("sha('lock16.json')==build['r16_pack']",summary)

    def test_frozen_render_package(self):
        s=self.spec
        self.assertEqual(self.extra['views_sha'],trial.views.check_views()['payload'])
        self.assertEqual(self.extra['model_sha'],s['inputs']['residual'])
        self.assertEqual(trial.views.audit('views')['sha'],s['inputs']['r15_kernel'])
        self.assertEqual({f:trial.sha(self.files[f]) for f in s['inputs']['frozen_files']},
                         s['inputs']['frozen_files'])
        for role in trial.RENDERS:
            self.assertEqual(trial.paths_for(role,s),(self.files,self.extra))
        for path,raw in self.files.items():
            if path.endswith('.py'):
                compile(raw,path,'exec')
        self.assertFalse({'network.npz','tags_for_scoring_only.json','result.json'}&self.files.keys())

    def test_ownership(self):
        s=self.spec
        self.assertEqual(trial.KEYS,s['compute']['jobs'])
        self.assertEqual((len(trial.KEYS),s['compute']['gpu_hours_max'],s['compute']['cpu_hours_max']),(14,0,40))
        self.assertEqual(tuple(s['compute']['owners']),trial.PROFILES)
        self.assertNotIn('aajayagh',trial.PROFILES)
        plans=[trial.job(k) for k in trial.KEYS]
        self.assertEqual(len({j['ref'] for j in plans}),len(plans))
        for j in plans:
            self.assertFalse(j['gpu'])
            if j['index'] is not None:
                self.assertEqual(j['owner'],trial.PROFILES[1+j['index']%4])
                self.assertEqual(j['datasets'],[trial.WAVES])
                self.assertFalse(j['kernels'])
            else:
                self.assertEqual(j['owner'],trial.PRIMARY)
                if j['key'] in trial.RENDERS:
                    self.assertEqual(j['kernels'],trial.views.job('g100k5')['kernels'])
                else:
                    self.assertEqual(j['datasets'],trial.levels.job('summary')['datasets']+[trial.TRANSFER])
        self.assertEqual(trial.levels.job('onlyx16')['slug'],'sc203-v38-r16-onlyx16-r2')

    def test_all_names_bound(self):
        def unbound(t,known):
            for sym in t.get_symbols():
                if sym.is_referenced() and sym.is_global() and sym.get_name() not in known:
                    yield (t.get_name(),sym.get_name())
            for child in t.get_children():
                yield from unbound(child,known)
        for p in sorted(self.root.glob('*17.py')):
            with self.subTest(file=p.name):
                tree=symtable.symtable(p.read_text(),str(p),'exec')
                known={v.get_name() for v in tree.get_symbols() if v.is_assigned() or v.is_imported() or v.is_namespace()}
                self.assertEqual(list(unbound(tree,known|set(dir(builtins))|{'__name__','__file__'})),[])


if __name__=='__main__':
    unittest.main()
