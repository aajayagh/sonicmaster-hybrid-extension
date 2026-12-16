"""Verify the R32 registration, transport, isolation and decision metadata without running DSP."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from . import audit32, r32_lock, round32 as trial, stage32
from .common import ROOT, read, digest
from .dispatch import encode, sha
from .eligibility import ROUNDS
from .review_order import CURRENT_ORDER, classify
from .screen_offline import unpack


class PhaseControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.file=trial.RUN/'protocol.json'
        cls.draft=not cls.file.exists()
        if cls.draft:
            assert trial.PROOF=='DRAFT_PENDING_REGISTRATION'
            cls.spec=dict(r32_lock.definition(),registered_vn='DRAFT')
        else:
            cls.spec=read(cls.file)

    def package(self,role):
        old=Path.read_bytes
        def raw(p):
            if p==self.file and self.draft:
                return json.dumps(self.spec,indent=2).encode()
            return old(p)
        with patch.object(Path,'read_bytes',raw):
            files,meta,code,pin=trial.package(role,'1'*40,self.spec)
        self.assertEqual(files,unpack(code))
        self.assertLess(len(code),900000)
        self.assertEqual(json.loads(files['spec32.json']),self.spec)
        self.assertEqual(sha(files['lock32.json']),pin['build'])
        self.assertEqual(pin['source']['files'],{k:sha(v) for k,v in files.items() if k!='lock32.json'})
        self.assertTrue(meta['is_private'])
        self.assertFalse(meta['enable_internet'] or meta['enable_tpu'] or meta['enable_gpu'])
        self.assertEqual(meta['id'],trial.assignment(role)['ref'])
        self.assertEqual(trial.assignment(role)['owner'],trial.OWNERS[role])
        self.assertNotIn('aajayagh',meta['id'])
        return files,meta,pin

    def test_registration(self):
        spec=self.spec
        self.assertEqual(r32_lock.definition(),{k:v for k,v in spec.items() if k!='registered_vn'})
        if not self.draft:
            self.assertEqual(digest(self.file),trial.PROOF)
        base=read(trial.spatial.RUN/'protocol.json')
        prior=read(trial.edges.RUN/'protocol.json')
        self.assertEqual(spec['control_names'],prior['control_names']+['joint31','mirror32','separate32'])
        self.assertEqual(len(set(spec['control_names'])),204)
        self.assertEqual(spec['alternatives'],['common32'])
        self.assertNotIn('common32',spec['control_names'])
        self.assertTrue({'A0','M0','X','free29','flat29','project29'}<=set(spec['control_names']))
        self.assertEqual(ROUNDS['r32'],(1,204))
        self.assertEqual((spec['counting']['prior_registered'],spec['counting']['registered']),(211,214))
        for k in ('metrics','stats','data','weights','model','guard_order','guard_support','tolerances'):
            self.assertEqual(base[k],spec[k])
        self.assertEqual([j['role'] for j in spec['compute']['jobs']],list(trial.ROLES))
        self.assertEqual((spec['compute']['cpu_hours_max'],spec['compute']['gpu_hours_max']),(18,0))
        self.assertEqual(sorted(k for group in trial.GROUPS.values() for k in group),sorted(trial.ARMS))
        self.assertNotIn(trial.FIXED,trial.ARMS)

    def test_render_payloads(self):
        base=read(trial.spatial.RUN/'protocol.json')
        source=trial.spatial.assignment('render')
        for role in trial.GROUPS:
            files,meta,pin=self.package(role)
            self.assertEqual(meta['kernel_sources'],source['kernels'])
            self.assertEqual(meta['dataset_sources'],source['datasets'])
            self.assertEqual(pin['source']['network'],base['inputs']['fitboth'])
            for k,h in base['inputs']['original_files'].items():
                self.assertEqual(sha(files[k]),h)
            for k in ('screen18_worker','screen16_worker','phase_step','method16','method32','render32'):
                self.assertIn('scripts/v38/'+k+'.py',files)
            self.assertFalse({'exports32.json','plans.json','scripts/v38/summary32.py'}&files.keys())
            self.assertEqual(trial.assignment(role)['entry'],'scripts.v38.render32')

    def test_summary_separates_roles(self):
        payload={r:{'spectral.json':r} for r in trial.GROUPS}
        def proof(role):
            return dict(payload=payload[role])
        manifest=encode(dict(render=payload,network=self.spec['inputs']['fitboth'],
                             prior={'r29':{},'r31':{}},fixed_exports='e'*64))
        with patch.object(trial,'validate',side_effect=proof),patch.object(stage32,'checked',return_value=manifest):
            files,meta,pin=self.package('summary')
        self.assertEqual(meta['dataset_sources'],[trial.control.DATASET,trial.TRANSFER])
        self.assertEqual(meta['kernel_sources'],[])
        self.assertEqual(pin['source']['render'],payload)
        self.assertEqual(pin['source']['fixed_exports'],'e'*64)
        self.assertEqual(pin['source']['manifest'],sha(manifest))
        self.assertFalse({'network.npz','anchor.json','residual.json','scripts/v38/method32.py'}&files.keys())
        for k,h in self.spec['inputs']['r25_modules'].items():
            self.assertEqual(sha(files[k]),h)
        self.assertIn('scripts/v38/summary32.py',files)

    def test_ordering(self):
        rows={k:dict(complete=False,review_record=False,proposed=None,failures=None) for k in CURRENT_ORDER}
        rows['r32'].update(complete=True,proposed='common32',failures=[])
        self.assertEqual(classify(rows)[-1]['earlier_unresolved'][-2:],['r29','r31'])
        for name in ('mirror32','separate32','free29'):
            rows['r32']['proposed']=name
            with self.assertRaises(ValueError):
                classify(rows)

    def test_no_pooling_without_full_history(self):
        with patch.object(stage32,'ready',side_effect=FileNotFoundError),patch.object(stage32.stage31,'checked') as old:
            with self.assertRaises(FileNotFoundError):
                stage32.previous(self.spec)
            old.assert_not_called()

    def test_join_requires_both_fixed_digests(self):
        ids=['a','b']
        src={'a':'1'*64,'b':'2'*64}
        parts={}
        for role,arms in trial.GROUPS.items():
            hashes={i:{k:src[i] for k in (trial.FIXED,*arms)} for i in ids}
            rows={i:{k:dict(clipped=0,zero_weight=False,ipd=.4) for k in (trial.FIXED,*arms)} for i in ids}
            parts[role]=(hashes,rows)
        self.assertEqual(set(stage32.combine(ids,src,parts)),{trial.FIXED,*trial.ARMS})
        for role in trial.GROUPS:
            for field,value in [('ipd',.4001),('clipped',1),('zero_weight',True)]:
                bad=deepcopy(parts)
                bad[role][1]['b'][trial.FIXED][field]=value
                with self.assertRaises(AssertionError):
                    stage32.combine(ids,src,bad)
            bad=deepcopy(parts)
            bad[role][0]['b'][trial.FIXED]=src['a']
            with self.assertRaises(AssertionError):
                stage32.combine(ids,src,bad)
        del parts['shared']
        with self.assertRaises(AssertionError):
            stage32.combine(ids,src,parts)

    def test_admission_predecessors_and_slots(self):
        jobs=[(trial.spatial,'render'),(trial.edges,'local'),(trial.edges,'joint')]
        current={m.assignment(k)['ref']:[['fake'], 'RUNNING'] for m,k in jobs}
        live={k:v[1] for k,v in current.items()}
        snap=dict(owner=trial.PRIMARY,active=3)
        with patch.object(trial,'verify_remote',return_value={'private':True}):
            trial.earlier_jobs(None,current)
            self.assertEqual(trial.admitted(None,trial.PRIMARY,'shared',live,snap),(3,0))
            current[next(iter(current))][1]='ERROR'
            with self.assertRaises(AssertionError):
                trial.earlier_jobs(None,current)
            with self.assertRaises(AssertionError):
                trial.admitted(None,trial.PRIMARY,'shared',live,{**snap,'active':4})
            for ref in (trial.assignment('shared')['ref'],trial.PRIMARY+'/sc203-v38-unknown'):
                with self.assertRaises(AssertionError):
                    trial.admitted(None,trial.PRIMARY,'shared',{**live,ref:'QUEUED'},{**snap,'active':4})

    def test_diagnostic_limits(self):
        fields=('ipd','covariance','width','residual','peak_change')
        arms={a:dict(means={k:0. for k in fields},maxima=dict(cross=0.,power=0.,ordering=0.,
                  objective=0.,peak_change=0.),clipped=0,weightless=0) for a in (trial.FIXED,*trial.ARMS)}
        arms['mirror32']['maxima']['chord']=0.
        arms['separate32']['maxima']['cross']=.5
        cell=dict(estimate=0.,method='paired source BCa',ci95=[0.,0.],valid_draws=10000,
                  omit_min=0.,omit_max=0.,omissions=80)
        differences={a:{k:dict(cell) for k in fields} for a in arms if a!='common32'}
        rows=dict(arms=arms,common_minus=differences)
        audit32.diagnostics(rows)
        for arm,k in [('mirror32','chord'),('common32','cross'),('free29','peak_change')]:
            bad=deepcopy(rows)
            bad['arms'][arm]['maxima'][k]=.001
            with self.assertRaises(ValueError):
                audit32.diagnostics(bad)
        differences['free29']['ipd']['estimate']=.01
        with self.assertRaises(ValueError):
            audit32.diagnostics(rows)

    def test_scope_of_inference(self):
        src=(ROOT/'scripts/v38/method32.py').read_text()
        tree=ast.parse(src)
        f=next(n for n in tree.body if getattr(n,'name',None)=='render_phases')
        self.assertEqual([x.arg for x in f.args.args],['x','teacher','base','net','arms','smoke'])
        self.assertFalse({'sample_id','source_id','tag','pq','label','clean'}&{n.id for n in ast.walk(tree) if isinstance(n,ast.Name)})
        code=(ROOT/'scripts/v38/render32.py').read_text()
        self.assertLess(code.index('seal=sha('),code.index('score(rows,'))
        self.assertLess(code.index('score(rows,'),code.index("save(OUT/'diagnostics.json'"))
        self.assertIn("fixed[sid]=dest",code)
        self.assertIn("score(rows,ref,paths,list(arms)",code)
        self.assertIn("if arm==FIXED:",code)
        for name in trial.SUPPORT:
            file=ROOT/'scripts/v38'/(name+'.py')
            compile(file.read_bytes(),str(file),'exec')
