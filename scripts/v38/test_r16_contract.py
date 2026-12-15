"""Preflight the R16 registration and its dependency on R15. No signal processing."""
import ast
import builtins
import symtable
import hashlib
import json
import unittest
from pathlib import Path

from . import round16 as trial


class Roster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=trial.read(trial.RUN/'protocol.json')
        cls.methods=ast.parse(Path('scripts/v38/method16.py').read_bytes())

    def test_unbound_worker_and_coordinator_names(self):
        # A successful compile cannot catch a missing import in a nested grant handler.
        root=Path('scripts/v38')
        def unbound(block,known):
            for sym in block.get_symbols():
                if sym.is_referenced() and sym.is_global() and sym.get_name() not in known:
                    yield (block.get_name(),sym.get_name())
            for child in block.get_children():
                yield from unbound(child,known)
        for p in sorted(root.glob('*1[56].py')):
            with self.subTest(file=p.name):
                table=symtable.symtable(p.read_text(),str(p),'exec')
                known={v.get_name() for v in table.get_symbols()
                       if v.is_assigned() or v.is_imported() or v.is_namespace()}
                self.assertEqual(list(unbound(table,known|set(dir(builtins))|{'__file__','__name__'})),[])

    def test_protocol(self):
        s=self.spec
        self.assertEqual(trial.digest(trial.RUN/'protocol.json'),trial.PROOF)
        rev,old=trial.views.protocol()
        self.assertEqual(s['inputs']['r15_registration'],rev)
        self.assertEqual(s['inputs']['r15_protocol'],trial.views.PROOF)
        for k in ('metrics','data','stats','software','model'):
            self.assertEqual(s[k],old[k])
        self.assertEqual(s['frozen_controls'],old['control_names']+old['alternatives'])
        self.assertEqual(s['control_names'],s['frozen_controls']+s['ablation'])
        self.assertEqual(s['alternatives'],['n100k5','h100k5'])
        self.assertEqual(set(s['renders']),set(s['ablation']+s['alternatives']))
        self.assertEqual(len(set(s['control_names']+s['alternatives'])),164)
        self.assertIn('0.025/2',s['matched']['support'])
        self.assertIn('162',s['matched']['scientific_pass'])
        for name,h in s['inputs']['modules'].items():
            self.assertEqual(trial.digest(Path('scripts/v38')/name),h)
        self.assertEqual(trial.digest(trial.previous.collected('paired')/'exports.json'),s['inputs']['paired_exports'])

    def test_training(self):
        s=self.spec
        t=s['train']
        files,_=trial.paths_for('fitboth',s)
        self.assertEqual(set(files),{'spec16.json','split.json','scripts/v38/train16.py',
                                     'scripts/v38/method16.py','scripts/extension/v4_models.py'})
        for key in trial.FITS:
            self.assertEqual(trial.paths_for(key,s)[0],files)
        split=json.loads(files['split.json'])
        a,b=map(set,(split['train_sources'],split['val_sources']))
        self.assertEqual((len(a),len(b)),(420,80))
        self.assertTrue(a.isdisjoint(b))
        def roster(ids):
            return hashlib.sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()
        self.assertEqual(roster(a),t['train_sha'])
        self.assertEqual(roster(f'{sid}_deg{n}' for sid in a for n in range(1,8)),t['samples_sha'])
        self.assertEqual(t['parameters'],(7+1)*24+5*(24*9+1)*24+(24+1)*3)
        self.assertEqual(t['clips']%t['batch'],0)
        self.assertEqual(t['epochs']*t['clips']//t['batch'],2100)
        self.assertEqual(t['crop_frames']//512+1,431)
        self.assertEqual(sum([2]*16+[6]*16+[16]*16+[40]*15+[41]),1025)
        for path,raw in files.items():
            if not path.endswith('.py'):
                continue
            compile(raw,path,'exec')
            if path.startswith('scripts/v38/'):
                literals={x.value for x in ast.walk(ast.parse(raw)) if isinstance(x,ast.Constant)
                          and isinstance(x.value,str)}
                self.assertTrue(literals.isdisjoint({'pq','scores','degradation','val_rows','A0.json',
                                                     'result.json','tags_for_scoring_only.json'}))
        defs={x.targets[0].id:ast.literal_eval(x.value) for x in self.methods.body if isinstance(x,ast.Assign)
              and isinstance(x.targets[0],ast.Name) and x.targets[0].id in ('USE','TRAIN')}
        self.assertEqual(defs['USE'],s['predictors'])
        self.assertEqual(defs['TRAIN'],trial.FITS)

    def test_resources(self):
        s=self.spec
        self.assertEqual(trial.KEYS,s['compute']['jobs'])
        self.assertEqual(len({trial.job(k)['ref'] for k in trial.KEYS}),17)
        self.assertEqual([k for k in trial.KEYS if trial.job(k)['gpu']],list(trial.FITS))
        self.assertFalse(set(trial.READERS)&set(trial.TRAINERS))
        for key in trial.KEYS:
            job=trial.job(key)
            self.assertNotEqual(job['owner'],'aajayagh')
            if key in trial.FITS:
                self.assertEqual(job['owner'],s['train']['owners'][key])
                self.assertEqual(job['datasets'],[trial.CROPS])
                self.assertFalse(job['kernels'])
            elif key.startswith('part'):
                self.assertEqual(job['owner'],trial.READERS[int(key[-1])%4])
                self.assertEqual(job['datasets'],[trial.WAVES])
                self.assertFalse(job['kernels'])
            else:
                self.assertEqual(job['owner'],trial.PRIMARY)
                self.assertNotIn(trial.CROPS,job['datasets'])
        prior=trial.views.job('summary')
        summary=trial.job('summary')
        self.assertEqual(prior['kernels'],summary['kernels'])
        self.assertEqual(prior['datasets']+[trial.TRANSFER],summary['datasets'])
        self.assertEqual((len(summary['kernels']),len(summary['datasets'])),(11,9))

    def test_concurrent_roles_reject_unknown_or_training(self):
        from .shared_capacity import concurrent_cpu
        for other,key in [('r16','fitboth'),('r16','fits'),('r16','part0')]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                concurrent_cpu(None,trial.job(key)['ref'],other)
        with self.assertRaises(ValueError):
            concurrent_cpu(None,trial.views.job('views')['ref'],'r15')
        with self.assertRaises(ValueError):
            concurrent_cpu(None,trial.PRIMARY+'/sc203-v38-r16-unknown-r1','r16')

    def test_early_receipts(self):
        from .audit15 import extraction
        from .training16 import inspect
        vr,_=trial.views.protocol()
        rev,spec=trial.protocol()
        self.assertEqual(extraction(vr),trial.read(trial.views.RUN/'extraction.json'))
        self.assertEqual(inspect(rev,spec),trial.read(trial.RUN/'training.json'))

    def test_recovery_does_not_change_payload(self):
        from .diagnostic16 import diagnostic_wrapper
        plan=trial.correction()
        self.assertEqual(trial.job('onlyx16')['ref'],plan['ref'])
        first=trial.LOCAL/'packages'/plan['old_ref'].split('/')[-1]/'kernel.py'
        adapter=diagnostic_wrapper(first.read_text()).encode()
        self.assertEqual(trial.sha(adapter),plan['new_hash'])
        self.assertEqual(trial.unpack(adapter),trial.unpack(first.read_bytes()))
        self.assertNotEqual(trial.pin_file('onlyx16'),trial.LOCAL/'pins/onlyx16.json')
        self.assertTrue(all(trial.job(k)['slug'].endswith('-r1') for k in trial.KEYS if k!='onlyx16'))

    def test_prior_package(self):
        old=trial.unpack((trial.PREV/'packages'/trial.previous.job('summary')['slug']/'kernel.py').read_bytes())
        names=set(old)|{'spec15.json','utility15.json','lock15.json','scripts/v38/worker15.py',
                        'scripts/v38/summary15.py','r13_reference.json'}
        new={'spec16.json','ids16.json','lock16.json','scripts/v38/worker16.py',
             'scripts/v38/summary16.py','r15_reference.json'}
        self.assertFalse(names&new)
        for file in ('worker16.py','summary16.py'):
            for node in ast.walk(ast.parse((Path('scripts/v38')/file).read_bytes())):
                if not isinstance(node,ast.ImportFrom):
                    continue
                path=('scripts/v38/' if node.level else '')+node.module.replace('.','/')+'.py'
                if path.startswith('scripts/'):
                    self.assertIn(path,names|new)
                    tree=ast.parse(old[path] if path in old else Path(path).read_bytes())
                    defs={getattr(n,'name','') for n in tree.body}
                    defs.update(n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store))
                    defs.update(k.asname or k.name for n in tree.body
                                if isinstance(n,(ast.Import,ast.ImportFrom)) for k in n.names)
                    for entry in node.names:
                        self.assertIn(entry.name,defs,path)


if __name__=='__main__':
    unittest.main()
