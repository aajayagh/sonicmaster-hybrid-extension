"""R21 receipt and protocol tests only. Arithmetic validation runs in Kaggle."""
import ast
import builtins
import copy
from pathlib import Path
import symtable
import unittest
from unittest.mock import patch

from . import round21 as trial
from .audit import validate_results
from .audit21 import comparisons
from .eligibility import ROUNDS,evaluate


class MarginalContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=trial.read(trial.RUN/'protocol.json')
        cls.root=Path('scripts/v38')

    def test_inputs(self):
        p=self.spec
        rev,prev=trial.prior_round.protocol()
        self.assertEqual(trial.PROOF,trial.digest(trial.RUN/'protocol.json'))
        self.assertEqual(p['inputs']['r20_registration'],rev)
        self.assertEqual(p['inputs']['r20_protocol'],trial.prior_round.PROOF)
        self.assertEqual(p['frozen_controls'],prev['control_names']+prev['alternatives'])
        self.assertEqual(p['control_names'],p['frozen_controls']+p['ablation'])
        self.assertEqual(p['alternatives'],['balance21'])
        self.assertEqual(ROUNDS['r21'],(len(p['alternatives']),len(set(p['control_names']))))
        self.assertEqual(len(set(p['control_names']+p['alternatives'])),184)
        self.assertEqual(p['counting']['previous_registered'],prev['counting']['registered_through_r20'])
        self.assertEqual(p['counting']['registered_through_r21'],194)
        self.assertEqual(trial.predictors(),{'fitboth':p['inputs']['fitboth']})
        for name in ('data','stats','software','model','metrics','confirmation'):
            self.assertEqual(p[name],prev[name])
        self.assertNotIn('train',p)
        self.assertEqual(p['compute']['gpu_hours_max'],0)
        for name,expected in p['inputs']['modules'].items():
            self.assertEqual(trial.digest(self.root/name),expected)

    def test_signal_boundary(self):
        text=(self.root/'method21.py').read_text()
        tree=ast.parse(text)
        method,=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='correct']
        self.assertEqual([a.arg for a in method.args.args],['x','s','paired','model','mode','smoke'])
        for word in ('degradation','score(','source_id','sample_id','pq.json','clean.flac','guard_errors'):
            self.assertNotIn(word,text)
        self.assertIn("commands(q,base,'n100k5')",text)
        self.assertIn("model(xlev,slev,'fitboth')",text)
        self.assertIn("mode=='inverse21'",text)
        render=(self.root/'render21.py').read_text()
        self.assertLess(render.index('assert constructed()'),render.index('waveform,gap,drift=correct'))
        self.assertLess(render.index("save(OUT/'exports.json'"),render.index('score(rows,'))
        self.assertEqual(render.count('score(rows,'),1)

    def test_axis_definitions(self):
        p=self.spec['scaling']
        text=(self.root/'matrix21.py').read_text()
        self.assertIn("BOTH=('balance21','mean21','inverse21')",text)
        self.assertIn("'band21':(True,False),'frame21':(False,True)",text)
        self.assertEqual(p['axes'],{k:[k!='frame21',k!='band21'] for k in trial.RENDERS})
        vals={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body
              if isinstance(n,ast.Assign) and n.targets[0].id in ('LIMIT','TOL')}
        self.assertEqual(vals,{'LIMIT':p['max_iterations'],'TOL':p['internal_l1_max']})
        self.assertEqual(p['output_l1_max'],1e-6)

    def test_packages_without_running_worker(self):
        for arm in trial.RENDERS:
            files,extra=trial.paths_for(arm,self.spec)
            self.assertEqual(extra['predictor'],self.spec['predictors'][arm])
            self.assertEqual('network.npz' in files,arm!='mean21')
            if arm!='mean21':
                self.assertEqual(trial.sha(files['network.npz']),self.spec['inputs']['fitboth'])
            self.assertEqual(trial.sha(files['spec21.json']),trial.PROOF)
            for key in ('method13','method16','matrix21','method21','render21'):
                self.assertEqual(trial.sha(files['scripts/v38/'+key+'.py']),self.spec['inputs']['modules'][key+'.py'])
            self.assertFalse(any('train21' in k for k in files))
            for name,raw in files.items():
                if name.endswith('.py'):
                    compile(raw,name,'exec')

    def test_same_payload_after_unscored_cpu_failure(self):
        from .diagnostic21 import wrap
        plan=trial.correction()
        failed=trial.read(trial.RUN/'failure_mean21.json')
        self.assertEqual(failed['first_index'],0)
        self.assertEqual(failed['scored'],0)
        self.assertEqual(failed['output_files'],0)
        self.assertNotEqual(failed['observed'],failed['expected'])
        self.assertEqual(failed['rejected']['http'],429)
        self.assertEqual(plan['role'],'mean21')
        self.assertEqual(trial.job('mean21')['ref'],plan['ref'])
        self.assertEqual(trial.pin_file('mean21').name,'mean21-r2.json')
        source=trial.LOCAL/'packages'/plan['old_ref'].split('/')[-1]/'kernel.py'
        replacement=wrap(source.read_text()).encode()
        self.assertEqual(trial.sha(replacement),plan['new_hash'])
        self.assertEqual(trial.unpack(replacement),trial.unpack(source.read_bytes()))
        self.assertEqual(trial.sha(trial.unpack(replacement)['lock21.json']),plan['build'])
        self.assertNotIn('network.npz',trial.unpack(replacement))
        with self.assertRaises(AssertionError):
            wrap(replacement.decode())
        with self.assertRaises(AssertionError):
            wrap(source.read_text().replace('scripts.v38.render21','scripts.v38.render20'))

    def test_two_unaccepted_requests(self):
        job=trial.job('inverse21')
        pin={'sha':'signed'}
        tickets=[dict(ref=job['ref'],owner=job['owner'],gpu=False,job_sha='signed',time=t) for t in ('T01','T03')]
        refusals=[dict(ref=job['ref'],job_sha='signed',http=429,attempt=n,retry_after=None,time=t)
                  for n,t in enumerate(('T02','T04'),1)]
        lines=[job['ref']+' signed '+v['time'] for v in tickets]
        trial.check_denials(job,pin,*tickets,*refusals,lines)
        repaired=trial.job('mean21')
        bound=[dict(v,ref=repaired['ref']) for v in tickets+refusals]
        amended=[x.replace(job['ref'],repaired['ref']) for x in lines]
        trial.check_denials(repaired,pin,*bound,amended)
        with self.assertRaises(AssertionError):
            trial.check_denials(repaired,pin,*tickets,*refusals,lines)
        with self.assertRaises(AssertionError):
            trial.check_denials({**repaired,'ref':repaired['ref'][:-1]+'1'},pin,*bound,amended)
        for change in (dict(http=503),dict(ref='another/job'),dict(attempt=1),
                       dict(job_sha='other'),dict(retry_after='3600'),dict(time='T02')):
            with self.assertRaises(AssertionError):
                trial.check_denials(job,pin,*tickets,refusals[0],{**refusals[1],**change},lines)
        for bad in (lines[:1],lines*2):
            with self.assertRaises(AssertionError):
                trial.check_denials(job,pin,*tickets,*refusals,bad)

    def test_absent_reservation_does_not_clear_a_live_session(self):
        ref=trial.job('inverse21')['ref']
        with self.assertRaises(AssertionError):
            trial.verify_denied_inverse(None,{ref:['snapshot','RUNNING']})

    def test_admission_history(self):
        from .run_index import check_admission
        ref='owner/sc203-v38-r21-mean21-r2'
        signal=dict(ref='owner/sc203-v38-screen06-r1',job_sha='screen',acknowledged='2026-10')
        original=['2026-01','2026-03','2026-05']
        card=dict(remote=dict(ref=ref,sha256='frozen'),admission=signal,prior_leases=original,
                  time='2026-11',ack='2026-12')
        for i,name in enumerate(('rejected','rejected_again','rejected_third')):
            card[name]=dict(http=429,ref=ref,job_sha='frozen',retry_after=None,attempt=i+1,
                            time=f'2026-0{2*i+2}')
        lease=[f'- {stamp} {ref} · CPU frozen' for stamp in original+[card['time']]]
        check_admission(card,lease,signal)
        for field,bad in [('ref','other'),('job_sha','other'),('attempt',2),('http',403),
                          ('time','2026-11'),('retry_after',300)]:
            altered=copy.deepcopy(card)
            altered['rejected_third'][field]=bad
            with self.assertRaises(ValueError):
                check_admission(altered,lease,signal)
        for bad in [lease[1:],lease+[lease[0]]]:
            with self.assertRaises(ValueError):
                check_admission(card,bad,signal)
        with self.assertRaises(ValueError):
            check_admission(card,lease,{**signal,'ref':'other/changed'})

    def test_lease_and_sources(self):
        self.assertEqual(self.spec['compute']['jobs'],trial.KEYS)
        self.assertEqual(len(set(trial.KEYS)),14)
        self.assertEqual(trial.PROFILES,tuple(self.spec['compute']['owners']))
        for key in trial.KEYS:
            plan=trial.job(key)
            self.assertFalse(plan['gpu'])
            suffix='-r2' if key=='mean21' else '-r1'
            self.assertEqual(plan['ref'],plan['owner']+'/sc203-v38-r21-'+key+suffix)
            self.assertNotEqual(plan['owner'],'aajayagh')
            if key.startswith('part'):
                self.assertEqual(plan['owner'],trial.READERS[plan['index']%4])
                self.assertEqual(plan['datasets'],[trial.WAVES])
                self.assertFalse(plan['kernels'])
            else:
                self.assertEqual(plan['owner'],trial.PRIMARY)
        self.assertEqual(trial.job('summary')['datasets'],trial.prior_round.job('summary')['datasets']+[trial.TRANSFER])
        self.assertEqual(trial.job('summary')['kernels'],trial.prior_round.job('summary')['kernels'])

    def test_comparisons_and_parent(self):
        data=(self.root/'summary21.py').read_text()
        self.assertIn("sha('lock20.json')==build['r20_pack']",data)
        self.assertIn("load('r20_reference.json')",data)
        self.assertIn("from .summary20 import join_fad as previous_fad",data)
        self.assertIn("'r20-index.json',lock20",data)
        for a,b in self.spec['importance']['effects'].values():
            self.assertIn(b,comparisons(self.spec,a))
        for arm in trial.RENDERS:
            self.assertEqual(len(comparisons(self.spec,arm)),15)
        self.assertIn("scores['frame21'][metric]-scores['n100k5'][metric]",data)

    def test_dependency_names(self):
        def missing(block,names):
            for symbol in block.get_symbols():
                if symbol.is_referenced() and symbol.is_global() and symbol.get_name() not in names:
                    yield symbol.get_name()
            for nested in block.get_children():
                yield from missing(nested,names)
        for path in self.root.glob('*21.py'):
            table=symtable.symtable(path.read_text(),str(path),'exec')
            known={v.get_name() for v in table.get_symbols() if v.is_assigned() or v.is_imported() or v.is_namespace()}
            with self.subTest(path=path.name):
                self.assertFalse(list(missing(table,known|set(dir(builtins))|{'__file__','__name__'})))


class SingleArmAudit(unittest.TestCase):
    """Fictitious receipt fields. Check the common audit as well as the eligibility reader."""
    def fixture(self,name,key,passed):
        spec=trial.read(trial.RUN.parent/name/'protocol.json')
        self.assertEqual(spec['alternatives'],[key])
        cohort={str(i):None for i in range(80)}
        guards={str(i):dict(n=10,sources=10,eligible=True,guard=0.,violated=False,
                            leave_source_out=cohort) for i in range(15)}
        match=dict(valid_draws=10000,undefined=0,leave_source_out=cohort,estimate=.1,
                   mixture=dict(left='M0',right='A0',prob_right=.5),supported=True,
                   conservative_lower=.001 if passed else 0.)
        selection=dict(status='review_required',eligible=[key] if passed else [],proposed=key if passed else None)
        arms=spec['control_names']+[key]
        values={k:dict(pq=1.,ssim=.5 if k==key else .3,kl1000=1.,fad_clap=.4) for k in arms}
        sample=dict(version=name,protocol='fake',technical=dict(passed=True,checks=5,drifts={}),
                    sources=80,clips=560,seed=42,draws=10000,systems=values,
                    guards={a:guards for a in arms},leave_source_out={a:cohort for a in arms},
                    gates={a:dict(pq=True,ssim=a==key,kl=True,violations=[],passed=a==key) for a in arms},
                    matched={key:dict(simple=match)},decision=selection,paired_contrasts={})
        for a in arms:
            for b in ('A0','M0','t50k0'):
                if a!=b:
                    sample['paired_contrasts'][a+'_minus_'+b]={m:dict(valid_draws=10000,ci95=None,
                        estimate=.2 if a==key and m=='ssim' else 0.) for m in values[a]}
        def stub(path):
            if path.name=='env_result.json':
                return {'guards':{'M2':{'attributes':guards}}}
            self.assertEqual(path.name,'pq.json')
            return {'ids':[s+'_deg1' for s in cohort]}
        with patch('scripts.v38.audit.read',side_effect=stub):
            validate_results(sample,spec,proof='fake',version=name,arms=arms)
            self.assertEqual(evaluate(name,spec,sample)[1],selection['proposed'])
            bad=copy.copy(sample)
            bad['decision']=dict(selection,proposed='M0')
            with self.assertRaisesRegex(ValueError,'selection violation'):
                validate_results(bad,spec,proof='fake',version=name,arms=arms)

    def test_positive_and_boundary(self):
        for name,key in [('r18','f100k5'),('r20','time20'),('r21','balance21')]:
            for passed in (True,False):
                with self.subTest(name=name,passed=passed):
                    self.fixture(name,key,passed)
