"""R29 metadata, package, gate and negative tests. No imports of signal-processing code."""
import ast
import builtins
import copy
import json
import symtable
import unittest
from unittest.mock import patch
from . import round29 as trial, stage29, control_roster
from .common import ROOT,digest,read
from .dispatch import encode,sha
from .audit29 import ARMS,P,BASE,comparison,check_spatial,check_interval
from .screen_offline import unpack
from .eligibility import ROUNDS
from .review_order import classify,ORDER


class StereoAllocation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=read(trial.RUN/'protocol.json')

    def test_design(self):
        spec=self.spec
        self.assertEqual(trial.PROOF,digest(trial.RUN/'protocol.json'))
        self.assertTrue(all(spec[k]==v for k,v in trial.identity().items()))
        self.assertEqual((spec['stats']['draws'],spec['stats']['seed'],spec['stats']['unit']),(10000,42,'source_id'))
        self.assertEqual(spec['renders'],['free29','flat29','project29'])
        self.assertEqual(spec['alternatives'],[P])
        self.assertEqual(spec['control_names'],trial.roster()+list(ARMS[:-1]))
        self.assertEqual(ROUNDS['r29'],(1,192))
        self.assertNotIn(P,spec['control_names'])
        self.assertFalse(set(trial.shape.RENDERS)&set(spec['control_names']))
        self.assertEqual(spec['parent']['r23'],{'protocol':trial.shape.PROOF})
        self.assertNotIn('train',spec)
        self.assertEqual(spec['compute']['jobs'],[trial.assignment(k) for k in trial.ROLES])
        self.assertEqual((spec['compute']['gpu_hours_max'],spec['compute']['cpu_hours_max']),(0,12))
        self.assertEqual(spec['metrics']['absolute_gate'],read(trial.old.RUN/'protocol.json')['metrics']['absolute_gate'])
        self.assertEqual(spec['counting']['prior_registered']+len(ARMS),207)

    def test_inference_boundary_and_frame_grid(self):
        src=(ROOT/'scripts/v38/method29.py').read_text()
        fun=next(x for x in ast.parse(src).body if isinstance(x,ast.FunctionDef) and x.name=='restore')
        self.assertEqual([a.arg for a in fun.args.args],['degraded','teacher','base','net','smoke'])
        for name in ('clean','tags','sample_id','source_id','score','read','pq','degradations'):
            self.assertNotIn(name,{n.id for n in ast.walk(fun) if isinstance(n,ast.Name)})
        model=ast.parse((ROOT/'scripts/extension/v4_models.py').read_text())
        stft=next(x for x in model.body if isinstance(x,ast.FunctionDef) and x.name=='stft_ms')
        fft,hop=[ast.literal_eval(x) for x in stft.args.defaults]
        self.assertEqual((fft//2+1,1320960//hop+1),(1025,2581))
        self.assertIn('center=True',ast.unparse(stft))
        self.assertIn('interpolate(gain)[0]',src)
        self.assertIn('db.shape==(1025,2581)',src)
        self.assertIn("commands(q,features(base)[0],'h100k5')",src)
        render=(ROOT/'scripts/v38/render29.py').read_text()
        self.assertLess(render.index('if sha(anchor)!=expected[sid]'),render.index('values,g2,diag,keep=restore('))
        self.assertLess(render.index("save(OUT/'exports.json'"),render.index('score(rows,ref,paths'))
        self.assertLess(render.index('score(rows,ref,paths'),render.index('after_export(rows,ref,paths,anchors,obs)'))

    def test_real_render_package(self):
        files,meta,code,card=trial.package('render','0'*40,self.spec)
        self.assertLess(len(code),900000)
        self.assertTrue(meta['is_private'])
        self.assertFalse(meta['enable_internet'] or meta['enable_gpu'] or meta['enable_tpu'])
        self.assertEqual(meta['kernel_sources'],trial.old.job(BASE)['kernels'])
        self.assertEqual(unpack(code),files)
        self.assertEqual(card['source']['network'],sha(files['network.npz']))
        self.assertEqual(len(json.loads(files['anchor.json'])),560)
        self.assertEqual(sha(files['anchor.json']),self.spec['inputs']['anchor'])
        for k,v in self.spec['inputs']['original_files'].items():
            self.assertEqual(sha(files[k]),v)
        self.assertFalse(any('23/' in name or 'summary29' in name for name in files))
        self.assertEqual(card['build'],sha(files['lock29.json']))

    def test_reducer_contract_with_placeholder_manifest(self):
        proof=dict(network_sha=self.spec['inputs']['fitboth'],payload={'spatial.json':'f'*64})
        fixture=encode(dict(render=proof['payload'],files={str(i):str(i)*64 for i in range(7)}))
        with patch.object(trial,'validate',return_value=proof),patch.object(stage29,'checked',return_value=fixture):
            files,meta,code,card=trial.package('summary','1'*40,self.spec)
        self.assertEqual(unpack(code),files)
        self.assertEqual(files['exports29.json'],fixture)
        self.assertEqual(card['source']['manifest'],sha(fixture))
        self.assertTrue(meta['is_private'])
        self.assertFalse(meta['kernel_sources'] or meta['enable_internet'] or meta['enable_gpu'])
        self.assertTrue(all(k.startswith(trial.REDUCER+'/') for k in meta['dataset_sources']))
        self.assertNotIn('network.npz',files)
        self.assertNotIn('anchor.json',files)
        for k,v in self.spec['inputs']['r25_modules'].items():
            self.assertEqual(sha(files[k]),v)
        summary=files['scripts/v38/summary29.py'].decode()
        self.assertIn('from scripts.v37.frozen_stats import interval, draw_weights, PooledFAD',summary)
        self.assertIn("paired(scores[a],scores[b],n,g)",summary)
        self.assertIn('main=compare(P,roster,scores,n)',summary)
        self.assertIn("if set(row)&REVERB",summary)
        self.assertIn("w.shape==(10101,560)",summary)
        self.assertIn("conditional_ci95",files['scripts/v38/summary.py'].decode())

    def test_historical_ledger_and_dependencies(self):
        original=control_roster.committed
        def lookup(run,field):
            if (run,field)==('r29','protocol'):
                return self.spec
            return original(run,field)
        with patch.object(control_roster,'committed',side_effect=lookup):
            table=control_roster.plan_outputs('r29')[P]
            weights=control_roster.frozen_weights('r29')
        self.assertEqual((table['comparators'],table['evaluated_policies'],table['routed']),(192,193,141))
        self.assertEqual(len(table['direct_outputs']),52)
        self.assertIn('waveform26',weights)
        self.assertEqual(weights['fitboth'],self.spec['inputs']['fitboth'])
        expected=set(trial.roster())
        old=read(trial.control.FOLDER/'scores25.bin')['values']
        routes=read(trial.control.FOLDER/'decisions25.bin')['targets']
        original=set(old)|set(routes)
        self.assertEqual((len(old),len(routes),len(original)),(41,139,180))
        self.assertEqual(expected-original,set(trial.shape.prior_round.RENDERS)|set(trial.direct.ARMS)|{'rise28','reverse28'})
        self.assertEqual(set(old[BASE]),{'pq','ssim'})
        self.assertEqual(set(old['h100k5']),{'pq','ssim'})
        self.assertIn('err',old['X'])
        self.assertEqual(len(self.spec['inputs']['history']['embeddings']),2)

    def test_selection_priority(self):
        rows={k:dict(complete=False,review_record=False,proposed=None,failures=None) for k in ORDER}
        rows['r29']=dict(complete=True,review_record=False,proposed=P,failures=[])
        self.assertIn('r23',classify(rows)[-1]['earlier_unresolved'])
        for role in ARMS[:-1]:
            rows['r29']['proposed']=role
            with self.assertRaises(ValueError):
                classify(rows)

    def test_matched_estimate_and_coverage(self):
        points={'A0':dict(pq=1.,ssim=.25),'flat29':dict(pq=2.,ssim=.5),P:dict(pq=1.5,ssim=.5)}
        q=dict(pq=1.5,mixture=dict(left='A0',right='flat29',prob_right=.5),estimate=.125,
               valid_draws=9500,undefined=500,supported=True,conditional_ci95=[.1,.2],
               conservative_lower=-2.,leave_source_out={str(i):None for i in range(80)})
        self.assertFalse(comparison(q,P,['A0','flat29'],points))
        for change in ({'estimate':-.125},{'pq':1.3},{'valid_draws':9499,'undefined':501},
                       {'mixture':dict(q['mixture'],prob_right=.2)},{'leave_source_out':{}}):
            with self.assertRaises(ValueError):
                comparison(dict(q,**change),P,['A0','flat29'],points)

    def test_spatial_direction_and_boundaries(self):
        item=dict(valid_draws=10000,ci95=[0.,0.],omissions=80,omit_min=0.,omit_max=0.,
                  estimate=0.,method='paired source BCa')
        desc=dict(max_power=1e-6,peak_db=4.000001,max_before=1e-6,distance=.02,
                  affected=1,clipped_samples=2)
        metrics=dict(covariance=item,width=item)
        data=dict(bands=560*24,contracted=100,retention=[0.,.1,.3,.6,1.],
                  diagnostics={k:dict(desc) for k in ARMS},
                  contrasts={BASE:metrics,**{k:dict(metrics,drift=item) for k in ARMS[:-1]}})
        check_spatial(data)
        for patch in ({'max_before':1.1e-6},{'max_power':2.e-6},{'distance':.1},{'affected':3}):
            bad=copy.deepcopy(data)
            bad['diagnostics'][P].update(patch)
            with self.assertRaises(ValueError):
                check_spatial(bad)
        with self.assertRaises(ValueError):
            check_interval(dict(item,valid_draws=9999))

    def test_static_names(self):
        for path in (ROOT/'scripts/v38').glob('*29.py'):
            block=symtable.symtable(path.read_text(),str(path),'exec')
            allowed={s.get_name() for s in block.get_symbols() if s.is_assigned() or s.is_imported()}
            def verify(t):
                for s in t.get_symbols():
                    if s.is_global() and s.is_referenced():
                        self.assertIn(s.get_name(),allowed|set(dir(builtins))|{'__name__','__file__'},path.name)
                for child in t.get_children():
                    verify(child)
            verify(block)
