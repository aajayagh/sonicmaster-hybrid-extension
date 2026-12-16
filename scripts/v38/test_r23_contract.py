"""Review R23 configuration and bindings without processing audio or spectra."""
import ast
import builtins
from pathlib import Path
import symtable
import unittest
from unittest.mock import patch

from . import round23 as run
from . import test_r21_contract as shared
from .audit23 import comparisons
from .common import read, digest
from .dispatch import sha
from .eligibility import ROUNDS
from .component_claims import RULES


class PowerContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path('scripts/v38')
        cls.spec = read(run.RUN / 'protocol.json')

    def test_roster(self):
        spec = self.spec
        rev, prior = run.prior_round.protocol()
        self.assertEqual(digest(run.RUN / 'protocol.json'), run.PROOF)
        self.assertEqual(spec['inputs']['r21_registration'], rev)
        self.assertEqual(spec['inputs']['r21_protocol'], run.prior_round.PROOF)
        for name in ('metrics','data','stats','model','confirmation'):
            self.assertEqual(spec[name], prior[name])
        self.assertEqual(spec['alternatives'], ['shape23'])
        self.assertEqual(spec['control_names'], prior['control_names']+prior['alternatives']+spec['ablation'])
        self.assertEqual(len(set(spec['renders']) | set(spec['control_names'])), 189)
        self.assertEqual(ROUNDS['r23'], (1, 188))
        self.assertEqual(spec['counting']['registered_through_r23'], 199)
        self.assertEqual(spec['counting']['previous_registered'], prior['counting']['registered_through_r21'])
        self.assertEqual(spec['counting']['v38_rounds'], prior['counting']['v38_rounds']+2)
        arm, rules = RULES['r23']
        self.assertEqual(spec['importance']['effects'], {k:[arm,v] for k,v in rules.items()})

    def test_solver_and_observation_boundary(self):
        s = self.spec
        self.assertEqual(s['inputs']['modules']['frame_contrast.py'],
                         read(run.RUN.parent/'screen12/protocol.json')['payload']['scripts/v38/frame_contrast.py'])
        for name in ('protocol','receipt','result'):
            self.assertEqual(s['inputs']['screen12_'+name],digest(run.RUN.parent/'screen12'/(name+'.json')))
        self.assertTrue(read(run.RUN.parent/'screen12/result.json')['passed'])
        for module, h in s['inputs']['modules'].items():
            self.assertEqual(h, digest(self.root/module))
        src=(self.root/'method23.py').read_text()
        tree=ast.parse(src)
        method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='correct']
        self.assertEqual([v.arg for v in method.args.args], ['x','s','paired','model','mode','smoke'])
        for token in ('degradation','pq.json','score(','clean','source_id','sample_id','guard_errors'):
            self.assertNotIn(token, src)
        axes,=[ast.literal_eval(t.value) for t in tree.body if isinstance(t,ast.Assign)
               and isinstance(t.targets[0],ast.Name) and t.targets[0].id=='AXES']
        self.assertEqual({k:list(v) for k,v in axes.items()},s['shape']['axes'])
        self.assertEqual(s['shape']['axes'],{k:[k!='log23',k!='sum23'] for k in run.RENDERS})
        self.assertIn("'n100k5' if mode == 'median23' else 'h100k5'",src)
        self.assertIn("model(xlev, slev, 'fitboth')",src)
        render=(self.root/'render23.py').read_text()
        self.assertLess(render.index('assert constructed(kind)'),render.index('waveform,gap,drift=correct'))
        self.assertLess(render.index("save(OUT/'exports.json'"),render.index('score(rows,'))
        self.assertEqual(render.count('score(rows,'),1)

    def test_five_unsent_render_payloads(self):
        for key in run.RENDERS:
            files,meta=run.paths_for(key,self.spec)
            self.assertEqual(sha(files['spec23.json']),run.PROOF)
            self.assertEqual('network.npz' in files,key!='plain23')
            if key!='plain23':
                self.assertEqual(sha(files['network.npz']), self.spec['inputs']['fitboth'])
            self.assertEqual(meta['predictor'], self.spec['predictors'][key])
            for name in ('method13','method16','method23','frame_contrast','render23'):
                self.assertEqual(sha(files['scripts/v38/'+name+'.py']), self.spec['inputs']['modules'][name+'.py'])
            for name,data in files.items():
                if name.endswith('.py'):
                    compile(data,name,'exec')

    def test_conditional_launch(self):
        with patch.object(run, 'read', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                run.prior_clearance()
        src=(self.root/'round23.py').read_text().split('def submit(key',1)[1]
        self.assertLess(src.index('prior_clearance()'),src.index('kernels_push('))
        self.assertEqual(self.spec['compute']['jobs'],run.KEYS)
        self.assertEqual(len(set(run.KEYS)),14)
        for role in run.KEYS:
            plan=run.job(role)
            self.assertFalse(plan['gpu'])
            self.assertEqual(plan['ref'],plan['owner']+'/sc203-v38-r23-'+role+
                             ('-r2' if role in ('sum23','log23') else '-r1'))
            self.assertNotEqual(plan['owner'],'aajayagh')
            if role.startswith('part'):
                self.assertEqual(plan['owner'],run.READERS[plan['index']%4])
                self.assertEqual(plan['datasets'],[run.WAVES])
                self.assertFalse(plan['kernels'])
            else:
                self.assertEqual(plan['owner'],run.PRIMARY)
        self.assertEqual(run.job('summary')['datasets'],run.prior_round.job('summary')['datasets']+[run.TRANSFER])

    def test_direct_comparisons(self):
        text=(self.root/'summary23.py').read_text()
        self.assertIn("sha('lock21.json')==build['r21_pack']", text)
        self.assertIn("load('r21_reference.json')",text)
        self.assertIn("'r21-index.json',lock21",text)
        self.assertIn("scores['log23'][metric]-scores['h100k5'][metric]",text)
        for name in run.RENDERS:
            expected=comparisons(self.spec,name)
            self.assertEqual(len(expected),len(set(expected)))
            self.assertTrue({'balance21','frame21','h100k5'} <= set(expected))
            self.assertNotIn(name,expected)
        for a,b in self.spec['importance']['effects'].values():
            self.assertIn(b,comparisons(self.spec,a))

    def test_positive_and_boundary(self):
        for ok in (True,False):
            shared.SingleArmAudit.fixture(self,'r23','shape23',ok)

    def test_static_bindings(self):
        def unknown(table, known):
            for symbol in table.get_symbols():
                if symbol.is_global() and symbol.is_referenced() and symbol.get_name() not in known:
                    yield symbol.get_name()
            for sub in table.get_children():
                yield from unknown(sub,known)
        for path in self.root.glob('*23.py'):
            table=symtable.symtable(path.read_text(),str(path),'exec')
            defined={v.get_name() for v in table.get_symbols() if v.is_assigned() or v.is_imported() or v.is_namespace()}
            self.assertFalse(list(unknown(table,defined|set(dir(builtins))|{'__name__','__file__'})),path.name)
