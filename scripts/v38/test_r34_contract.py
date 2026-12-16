"""Verify only package bytes, metadata and invented audit rows. No local numerical work."""
import ast
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from . import audit34, r34_lock, round34 as trial, review_order
from .common import ROOT, digest, read
from .dispatch import encode, sha
from .eligibility import ROUNDS
from .screen_offline import unpack


class WaveformMoments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=trial.RUN/'protocol.json'
        cls.spec=(read(cls.path) if cls.path.exists() else dict(r34_lock.definition(),registered_vn='DRAFT'))

    def test_design(self):
        spec=self.spec
        self.assertEqual(spec,dict(r34_lock.definition(),registered_vn=spec['registered_vn']))
        if self.path.exists():
            self.assertEqual(trial.PROOF,digest(self.path))
        old=read(trial.round32.RUN/'protocol.json')
        for field in ('model','data','weights','metrics','stats','guard_order','guard_support','tolerances'):
            self.assertEqual(spec[field],old[field])
        self.assertEqual(spec['control_names'],old['control_names']+['common32','energy34','direct34'])
        self.assertEqual(spec['alternatives'],['lapped34'])
        self.assertEqual(ROUNDS['r34'],(1,207))
        self.assertEqual(review_order.LOCAL_ORDER,review_order.CURRENT_ORDER+('r34',))
        self.assertEqual(spec['counting']['prior_registered'],old['counting']['registered'])
        self.assertEqual(spec['counting']['registered'],217)
        self.assertEqual(spec['compute']['owners'],[trial.PRIMARY])
        self.assertEqual((spec['compute']['cpu_hours_max'],spec['compute']['gpu_hours_max']),(18,0))
        self.assertEqual(len(set(job['ref'] for job in spec['compute']['jobs'])),4)

    def package(self,role):
        old=Path.read_bytes
        def raw(path):
            if path==self.path and not path.exists():
                return encode(self.spec)
            return old(path)
        with patch.object(Path,'read_bytes',raw):
            files,meta,code,card=trial.package(role,'1'*40,self.spec)
        self.assertEqual(unpack(code),files)
        self.assertEqual(card['build'],sha(files['lock34.json']))
        self.assertEqual(card['source']['files'],{k:sha(v) for k,v in files.items() if k!='lock34.json'})
        self.assertEqual(meta['id'],trial.assignment(role)['ref'])
        self.assertEqual(json.loads(files['spec34.json']),self.spec)
        self.assertTrue(meta['is_private'])
        self.assertFalse(meta['enable_internet'] or meta['enable_gpu'] or meta['enable_tpu'])
        self.assertTrue(all(k.startswith(trial.PRIMARY+'/') for k in
                            [meta['id'],*meta['kernel_sources'],*meta['dataset_sources']]))
        for name,text in files.items():
            if not name.startswith('scripts/v38/') or not name.endswith('.py'):
                continue
            for node in ast.walk(ast.parse(text)):
                if isinstance(node,ast.ImportFrom) and node.level==1 and node.module:
                    self.assertIn('scripts/v38/'+node.module+'.py',set(files),name)
        return files,meta

    def test_render(self):
        for role in trial.GROUPS:
            files,meta=self.package(role)
            reference=trial.spatial.assignment('render')
            self.assertEqual(meta['kernel_sources'],reference['kernels'])
            self.assertEqual(meta['dataset_sources'],reference['datasets'])
            self.assertIn('scripts/v38/lapped34.py',files)
            self.assertNotIn('history34.json',files)
            self.assertNotIn('scripts/v38/summary34.py',files)
            for k,h in self.spec['inputs']['original_files'].items():
                self.assertEqual(sha(files[k]),h)

    def test_private_summary_contract(self):
        source=dict.fromkeys(('protocol','render','network','prior','manifest','fixed_exports'),'stub')
        def fake_hash(path):
            if path.name=='proof.json':
                return 'a'*64
            return digest(path)
        with patch.object(trial,'history',return_value=(source,{},b'index',b'points')), \
             patch.object(trial,'validate',return_value={}), patch.object(trial,'digest',side_effect=fake_hash):
            files,meta=self.package('summary')
        self.assertEqual(files['history34.json'],b'points')
        self.assertEqual(files['exports32.json'],b'index')
        self.assertEqual(meta['kernel_sources'],[trial.assignment(k)['ref'] for k in trial.GROUPS])
        self.assertEqual(meta['dataset_sources'],trial.store.plan('r32')['datasets'])
        self.assertFalse({'network.npz','anchor.json','residual.json'}&files.keys())
        self.assertEqual(sha(files['plans.json']),self.spec['inputs']['r25_manifest'])

    def test_sealed_solver_and_no_identifiers(self):
        root=ROOT/'scripts/v38'
        for stem in ('lapped34','method34'):
            tree=ast.parse((root/(stem+'.py')).read_text())
            inputs={a.arg for a in ast.walk(tree) if isinstance(a,ast.arg)}
            self.assertFalse({'sid','sample_id','source_id','clean','label','tags','scores','pq'}&inputs)
        old=(root/'screen20_worker.py').read_text()
        new=(root/'method34.py').read_text()
        self.assertEqual(old[old.index('def norm('):old.index('def case(')],
                         new[new.index('def norm('):new.index('def frames(')])
        self.assertIn('2580',(root/'method34.py').read_text())

    def test_moment_checks_and_zero_references(self):
        fields=('clean','base','width','peak_change')
        row=dict(estimate=0.,ci95=[-.1,.1],valid_draws=10000,omissions=80,
                 method='paired source BCa',omit_min=-.1,omit_max=.1)
        names=(trial.FIXED,*trial.ARMS)
        obs={k:dict(clipped=0,zero_truth=0,zero_base=0,means=dict.fromkeys(fields,0.),
                    counts=dict(blocks=2580*560,rank_one=0,fallback=0),
                    maxima=dict(block_energy=0.,objective=0.,global_gram=0.,block_gram=0.)) for k in names}
        contrasts={k:dict.fromkeys(fields,row) for k in names[:-1]}
        data=dict(arms=obs,lapped_minus=contrasts)
        obs['energy34']['maxima']['global_gram']=.2
        audit34.diagnostics(data)
        for key,bad in [('zero_base',1),('clipped',-1),('zero_truth',-1)]:
            with patch.dict(obs['lapped34'],{key:bad}),self.assertRaises(ValueError):
                audit34.diagnostics(data)
        for key in ('objective','block_gram','block_energy','global_gram'):
            with patch.dict(obs['lapped34']['maxima'],{key:1.}),self.assertRaises(ValueError):
                audit34.diagnostics(data)
        with patch.dict(row,estimate=.1),self.assertRaises(ValueError):
            audit34.diagnostics(data)
