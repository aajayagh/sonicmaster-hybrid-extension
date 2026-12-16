"""Contract checks on metadata and packages only. No signal, torch, inference or scoring imports."""
import ast
import builtins
import copy
import hashlib
import json
from pathlib import Path
import symtable
import unittest
from unittest.mock import patch

from . import round31 as run,stage31,control_roster as roster,r31_lock
from .audit31 import diagnostics,training_access
from .common import read,digest,ROOT
from .dispatch import encode,sha
from .eligibility import ROUNDS
from .review_order import ORDER,classify
from .screen_offline import unpack


class LevelContrast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.file=run.RUN/'protocol.json'
        if cls.file.exists():
            cls.spec=read(cls.file)
            cls.draft=False
        else:
            assert run.PROOF=='DRAFT_PENDING_REGISTRATION'
            cls.spec=dict(r31_lock.definition(),registered_vn='DRAFT')
            cls.draft=True

    def package(self,role,network=None):
        old=Path.read_bytes
        def raw(p):
            if p==self.file and self.draft:
                return json.dumps(self.spec,indent=2).encode()
            if p==run.paths('fit')[-1]/'network.npz' and network is not None:
                return network
            return old(p)
        with patch.object(Path,'read_bytes',raw):
            files,meta,code,pin=run.package(role,'1'*40,self.spec)
        self.assertEqual(files,unpack(code))
        self.assertLess(len(code),900000)
        self.assertEqual(sha(files['lock31.json']),pin['build'])
        self.assertEqual(pin['source']['files'],{k:sha(v) for k,v in files.items() if k!='lock31.json'})
        self.assertTrue(meta['is_private'])
        self.assertFalse(meta['enable_internet'] or meta['enable_tpu'])
        self.assertIs(meta['enable_gpu'],role=='fit')
        return files,meta,pin

    def test_registration(self):
        expected=r31_lock.definition()
        self.assertEqual(self.spec,dict(expected,registered_vn=self.spec['registered_vn']))
        if not self.draft:
            self.assertEqual(digest(self.file),run.PROOF)
        self.assertEqual(run.count_parameters(),26457)
        t=self.spec['train']
        self.assertEqual((t['seed'],t['clips'],t['steps'],t['epochs'],t['batch']),(42,2940,2100,10,14))
        self.assertEqual(t['parameters'],run.count_parameters())
        self.assertEqual(t['clips']*t['epochs'],t['steps']*t['batch'])
        self.assertEqual(t['quantiles'],[.25,.5,.75])
        self.assertEqual(t['permutation_sha'],run.levels.check_fit('fitboth')['permutation_sha'])
        self.assertEqual(self.spec['counting']['prior_registered']+4,self.spec['counting']['registered'])
        self.assertEqual(self.spec['alternatives'],['joint31'])
        self.assertEqual(self.spec['compute']['jobs'],[run.assignment(k) for k in run.ROLES])
        self.assertEqual((self.spec['stats']['draws'],self.spec['stats']['seed']),(10000,42))
        self.assertEqual(ROUNDS['r31'],(1,201))
        self.assertEqual(self.spec['metrics'],read(run.spatial.RUN/'protocol.json')['metrics'])
        self.assertEqual(set(self.spec['parent']['r29']),{'protocol','x_reference'})
        for key in ('r23','r30'):
            self.assertEqual(set(self.spec['parent'][key]),{'protocol'})

    def test_history_and_full_set(self):
        real=roster.committed
        def lookup(tag,key):
            if tag=='r31' and key=='protocol':
                return self.spec
            return real(tag,key)
        with patch.object(roster,'committed',side_effect=lookup):
            plans=roster.plan_outputs('r31')
        self.assertEqual(list(plans),['joint31'])
        plan=plans['joint31']
        self.assertEqual((len(plan['direct_outputs']),plan['comparators'],plan['routed']),(61,201,141))
        self.assertFalse(plan['intermediate_only'])
        self.assertTrue({*run.shape.RENDERS,*run.spatial.ARMS}<=set(plan['direct_outputs']))
        self.assertEqual(self.spec['control_names'][:-3],read(run.panel.RUN/'protocol.json')['universe'])

    def test_fit_scope(self):
        with patch.object(run.panel,'bound_files',side_effect=AssertionError),patch.object(run,'closed',side_effect=AssertionError):
            files,meta,pin=self.package('fit')
        self.assertFalse(meta['kernel_sources'])
        self.assertEqual(meta['dataset_sources'],[run.CROPS])
        self.assertEqual(set(files),{'spec31.json','lock31.json','split.json','scripts/extension/v4_models.py',
                         'scripts/v38/method16.py','scripts/v38/train16.py','scripts/v38/train31.py',
                         'scripts/v38/method31.py'})
        split=json.loads(files['split.json'])
        train,val=map(set,(split['train_sources'],split['val_sources']))
        self.assertEqual((len(train),len(val)),(420,80))
        self.assertTrue(train.isdisjoint(val))
        self.assertEqual(sha(files['split.json']),self.spec['train']['ids_sha256'])
        self.assertNotIn('render',pin['source'])
        self.assertEqual(pin['job']['entry'],'scripts.v38.train31')

    def test_both_render_packages(self):
        payload=hashlib.shake_256(b'opaque package size test').digest(120000)
        for role in run.GROUPS:
            with patch.object(run,'closed'),patch.object(run,'validate',return_value=dict(payload=sha(payload))):
                files,meta,pin=self.package(role,payload)
            self.assertEqual(meta['kernel_sources'],run.levels.job('h100k5')['kernels'])
            self.assertNotIn(run.CROPS,meta['dataset_sources'])
            self.assertEqual(pin['source']['network'],sha(payload))
            self.assertEqual(pin['source']['role'],role)
            self.assertEqual(sha(files['paired.json']),self.spec['inputs']['paired_exports'])
            self.assertNotIn('scripts/v38/train31.py',files)
            self.assertEqual(len(json.loads(files['paired.json'])),560)
            self.assertIn('scripts/v38/gradient31.py',files)
            for k,h in self.spec['inputs']['original_files'].items():
                self.assertEqual(sha(files[k]),h)

    def test_summary_scope(self):
        meta=dict(prior='f'*64,network='d'*64,render={role:{'spectral.json':role} for role in run.GROUPS})
        def proof(role):
            return dict(payload=meta['network'] if role=='fit' else meta['render'][role])
        real=run.digest
        with patch.object(run,'closed'),patch.object(run,'validate',side_effect=proof), \
             patch.object(stage31,'checked',return_value=encode(meta)), \
             patch.object(run,'digest',side_effect=lambda p:meta['prior'] if p==run.panel.BIND else real(p)):
            files,card,proofs=self.package('summary')
        self.assertEqual(card['dataset_sources'],[run.control.DATASET,run.TRANSFER])
        self.assertFalse(card['kernel_sources'])
        self.assertEqual(proofs['source']['manifest'],sha(encode(meta)))
        self.assertEqual(proofs['source']['render'],meta['render'])
        for name in ('network.npz','paired.json','split.json','residual.json','scripts/v38/method31.py'):
            self.assertNotIn(name,files)
        self.assertEqual(sha(files['plans.json']),self.spec['inputs']['r25_manifest'])
        for key,h in self.spec['inputs']['r25_modules'].items():
            self.assertEqual(sha(files[key]),h)

    def test_missing_manifest_fails_before_reading_outputs(self):
        with patch.object(stage31,'read',return_value=self.spec), \
             patch.object(run.panel,'bound_files',side_effect=FileNotFoundError),patch.object(stage31,'validate') as v:
            with self.assertRaises(FileNotFoundError):
                stage31.frozen()
            v.assert_not_called()
        with patch.object(run,'closed',side_effect=FileNotFoundError),patch.object(run,'anchors') as v:
            with self.assertRaises(FileNotFoundError):
                self.package('local')
            v.assert_not_called()

    def test_inference_inputs_and_grid(self):
        src=(ROOT/'scripts/v38/method31.py').read_text()
        tree=ast.parse(src)
        fn=next(t for t in tree.body if getattr(t,'name','')=='correct')
        self.assertEqual([x.arg for x in fn.args.args],['x','s','paired','model','role','smoke'])
        self.assertTrue({n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}.isdisjoint(
            {'tags','clean','sample_id','source_id','score','pq','degradations'}))
        groups=ast.literal_eval(next(t for t in tree.body if isinstance(t,ast.Assign)).value)
        self.assertEqual(groups,run.GROUPS)
        model=ast.parse((ROOT/'scripts/extension/v4_models.py').read_text())
        stft=next(t for t in model.body if getattr(t,'name','')=='stft_ms')
        fft,hop=[ast.literal_eval(x) for x in stft.args.defaults]
        self.assertEqual((fft//2+1,1320960//hop+1,220500//hop+1),(1025,2581,431))
        render=(ROOT/'scripts/v38/render31.py').read_text()
        self.assertLess(render.index('direct_error=constructed()'),render.index('rows,ref,a0,assets,_=verify()'))
        self.assertLess(render.index('if sha(probe)!=prior[sid]'),render.index('values,gap,diag=correct('))
        self.assertLess(render.index("save(OUT/'exports.json'"),render.index('score(rows,ref,paths'))

    def test_fit_proof_rejects_changed_parameters(self):
        cfg=self.spec
        p=dict(cfg['train'],**cfg['fit_software'],role='fit',sources=420,gpu=True,exact_reload=True,
               payload='a'*64,peak_vram=1,history=[[1.,2.,3.]]*10)
        run.verify_fit(p,cfg,p['payload'])
        for diff in (dict(exact_reload=False),dict(steps=2101),dict(history=[1.]*9),
                     dict(history=[[1.,float('nan'),2.]]*10),dict(epochs=9),dict(sources=421),
                     dict(permutation_sha='0'*64),dict(parameters=26307),dict(payload='b'*64)):
            with self.assertRaises(AssertionError):
                run.verify_fit(dict(p,**diff),cfg,p['payload'])

    def test_solver_evidence(self):
        row=dict(mean_cycle_rms=.2,max_normal_error=0.,cells=560*64*2581,max_raw=2.,mean_request_rms=.2,limited=0)
        rows={k:dict(row) for k in run.ARMS}
        diagnostics(rows)
        for err in (dict(mean_cycle_rms=33),dict(limited=1),dict(max_normal_error=2e-9),dict(cells=560),dict(max_raw=float('inf')),
                    dict(mean_request_rms=3.),dict(limited=-1)):
            changes=copy.deepcopy(rows)
            changes['local31'].update(err)
            with self.assertRaises(ValueError):
                diagnostics(changes)

    def test_access_boundaries(self):
        actions=['grant-intent','grant','readback','revoke-intent','revoke','denied']
        def verify(rows):
            with patch('scripts.v38.audit31.read',side_effect=lambda p:next(r for r in rows if run.marker(r['action'])==p)):
                training_access(rows,dict(time=3,ack=4))
        rows=[dict(action=action,time=t,protocol=run.PROOF,run_id='r31',scope='crops',resource=run.CROPS,
                   private=True,reader=run.TRAINER,role='READER',verified=True,can_read=t==2,http=403,
                   before=0,readers=int(t==1),signature='x') for t,action in zip([0,1,2,5,6,7],actions)]
        verify(rows)
        for key,bad in (('http',404),('can_read',True),('role','WRITER')):
            changed=copy.deepcopy(rows)
            changed[-1][key]=bad
            with self.assertRaises(ValueError):
                verify(changed)
        with self.assertRaises(ValueError):
            verify(rows[:-1])

    def test_earlier_study_priority(self):
        self.assertEqual(ORDER[-2:],('r29','r31'))
        rows={name:dict(complete=False,review_record=False,proposed=None,failures=None) for name in ORDER}
        rows['r31'].update(complete=True,proposed='joint31',failures=[])
        self.assertIn('r23',classify(rows)[-1]['earlier_unresolved'])
        rows['r31']['proposed']='edge31'
        with self.assertRaises(ValueError):
            classify(rows)

    def test_static_names(self):
        for path in (ROOT/'scripts/v38').glob('*31.py'):
            block=symtable.symtable(path.read_text(),str(path),'exec')
            allowed={s.get_name() for s in block.get_symbols() if s.is_assigned() or s.is_imported()}
            def verify(t):
                for symbol in t.get_symbols():
                    if symbol.is_global() and symbol.is_referenced():
                        self.assertIn(symbol.get_name(),allowed|set(dir(builtins))|{'__name__','__file__'},path.name)
                for child in t.get_children():
                    verify(child)
            verify(block)
