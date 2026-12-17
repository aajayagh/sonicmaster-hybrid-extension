"""Run packet and provenance checks without signals, training or a network connection."""
import ast
import json
from pathlib import Path
import unittest
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from . import r36_lock, round36 as trial, review_order
from .common import digest, read
from .dispatch import encode, sha
from .eligibility import ROUNDS
from .screen_offline import unpack


class TemporalAgreement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=trial.RUN/'protocol.json'
        cls.spec=(read(cls.path) if cls.path.exists() else dict(r36_lock.definition(),registered_vn='DRAFT'))

    def test_frozen_fields(self):
        spec=self.spec
        self.assertEqual(spec,dict(r36_lock.definition(),registered_vn=spec['registered_vn']))
        if self.path.exists():
            self.assertEqual(trial.PROOF,digest(self.path))
        prev=read(trial.round35.RUN/'protocol.json')
        for field in ('model','data','weights','metrics','stats','guard_order','guard_support','tolerances'):
            self.assertEqual(spec[field],prev[field])
        self.assertEqual(spec['control_names'],prev['control_names']+['share35','uniform36'])
        self.assertEqual(spec['alternatives'],['agree36'])
        self.assertEqual(ROUNDS['r36'],(1,212))
        self.assertEqual(review_order.AGREEMENT_ORDER,review_order.BALANCE_ORDER+('r36',))
        self.assertEqual(spec['counting']['prior_registered'],prev['counting']['registered'])
        self.assertEqual(spec['counting']['registered'],222)
        self.assertEqual(spec['compute']['owners'],[trial.PRIMARY])
        self.assertEqual((spec['compute']['cpu_hours_max'],spec['compute']['gpu_hours_max']),(16,0))
        self.assertEqual(len({job['ref'] for job in spec['compute']['jobs']}),3)

    def packet(self,role):
        original=Path.read_bytes
        proofs={trial.paths(k)[-1]/'proof.json' for k in trial.GROUPS}
        def raw(path):
            if path==self.path and not path.exists():
                return encode(self.spec)
            if path in proofs:
                return ('unmeasured '+str(path.parent.name)).encode()
            return original(path)
        # Use only identities for the three pending outputs. No R35 scores.
        earlier,hashes,index,packet=trial.round35.history(read(trial.round35.RUN/'protocol.json'))
        evidence=json.loads(packet)
        evidence['points'].update({a:{} for a in trial.round35.ARMS})
        previous={k:sha(k.encode()) for k in trial.round35.GROUPS}
        result=(earlier,dict(protocol=trial.round35.PROOF),previous,index,encode(evidence))
        with patch.object(Path,'read_bytes',raw),patch.object(trial,'validate'),patch.object(
                trial,'history',return_value=result):
            files,meta,code,card=trial.package(role,'1'*40,self.spec)
        self.assertEqual(unpack(code),files)
        self.assertEqual(card['build'],sha(files['lock36.json']))
        self.assertEqual(card['source']['files'],{k:sha(v) for k,v in files.items() if k!='lock36.json'})
        self.assertEqual(meta['id'],trial.assignment(role)['ref'])
        self.assertEqual(json.loads(files['spec36.json']),self.spec)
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
        return files,meta,card

    def test_inputs(self):
        path=Path(__file__).with_name('method36.py')
        trees={t.name:t for t in ast.parse(path.read_text()).body if isinstance(t,ast.FunctionDef)}
        method=trees['mix']
        self.assertEqual([a.arg for a in method.args.args],['teacher','proposal','views','arm','verify'])
        self.assertEqual({t.name for t in ast.walk(ast.parse(path.read_text()))
                          if isinstance(t,ast.alias)}, {'Path','numpy'})
        forbidden={'pq','ssim','train','source_id','labels','tags','clean','assets','sample_id','read','load'}
        self.assertFalse({n.id for n in ast.walk(ast.parse(path.read_text())) if isinstance(n,ast.Name)} & forbidden)
        for name in ('coefficients','mix','probes'):
            self.assertEqual(trees[name].body[0].value.func.id,'guard')
        with self.assertRaises(AssertionError):
            trial.assignment('fit')

    def test_history_requires_committed_review(self):
        trap=Mock(side_effect=lambda p,_: (_ for _ in ()).throw(ValueError('no review'))
                  if p.name=='SELF_REVIEW_R35.md' else 'stub')
        with patch.object(trial,'git',return_value='a'*40), patch.object(
                trial.round30,'committed',trap), self.assertRaisesRegex(ValueError,'no review'):
            trial.history(self.spec)
        self.assertEqual([c.args[0].name for c in trap.call_args_list],
                         ['protocol.json','training.json','result.json','receipts.json','SELF_REVIEW_R35.md'])

    def test_render(self):
        for role in trial.GROUPS:
            files,meta,card=self.packet(role)
            old=trial.spatial.assignment('render')
            self.assertEqual(meta['kernel_sources'],old['kernels'])
            self.assertEqual(meta['dataset_sources'],old['datasets'])
            self.assertNotIn('fit',card['source'])
            self.assertNotIn('balance35.json',files)
            self.assertNotIn('history36.json',files)
            self.assertNotIn('scripts/v38/method35.py',files)
            self.assertNotIn('scripts/v38/summary36.py',files)
            self.assertNotIn('train',self.spec)
            for k,h in self.spec['inputs']['original_files'].items():
                self.assertEqual(sha(files[k]),h)

    def test_reduction_provenance(self):
        files,meta,card=self.packet('summary')
        self.assertEqual(set(json.loads(files['history36.json'])['points']),set(self.spec['control_names'][:-1]))
        self.assertEqual(sha(files['exports32.json']),card['source']['r32']['manifest'])
        self.assertEqual(meta['kernel_sources'],[m.assignment(k)['ref'] for m in
                         (trial.round34,trial.round35,trial) for k in m.GROUPS])
        self.assertEqual(meta['dataset_sources'],trial.store.plan('r32')['datasets'])
        self.assertEqual(card['source']['r34'],self.spec['inputs']['previous'])
        self.assertEqual(len(set(card['source']['render'].values())),2)
        self.assertEqual(len(set(card['source']['r35'].values())),3)
        self.assertEqual(card['source']['prior']['protocol'],self.spec['parent']['r35']['protocol'])
        self.assertNotIn('balance35.json',files)
        self.assertNotIn('scripts/v38/render36.py',files)

    def test_only_registered_choice(self):
        rows={k:dict(complete=False,review_record=False,proposed=None,failures=None)
              for k in review_order.AGREEMENT_ORDER}
        self.assertEqual(review_order.classify(rows)[-1]['status'],'pending')
        rows['r36'].update(complete=True,proposed='uniform36',failures=[])
        with self.assertRaises(ValueError):
            review_order.classify(rows)

class SupplyContract(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        local=root/'r36'
        for key in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
            (root/(key+'.md')).touch()
        self.ledger=root/'LEASE.md'
        self.api=Mock()
        self.api.kernels_push.return_value=SimpleNamespace(error='')
        self.spec=r36_lock.definition()
        self.jobs={r:trial.assignment(r) for r in trial.ROLES}
        self.present={}
        self.archive=Mock()
        for k,manifest in [('r25',self.spec['inputs']['r25_manifest']),('r32','registered')]:
            target=next(t for t in self.jobs['summary']['datasets'] if k in t)
            self.present[k]=dict(target=target,manifest=manifest)
        self.archive.verified.side_effect=lambda tag,api:self.present[tag]
        self.current={}
        self.pins={}
        def prior(role):
            return tuple(root/(key+role) for key in ('package','pin','lease','ack','out'))
        for m in (trial.round34,trial.round35):
            for k in m.GROUPS:
                _,pin,lease,ack,_=prior(k)
                h='archived-'+k
                pin.write_bytes(encode(dict(sha=h)))
                for p in (lease,ack):
                    p.write_bytes(encode(dict(job_sha=h)))
                self.pins[pin]=pin.read_bytes()
                self.current[m.assignment(k)['ref']]=(None,'COMPLETE')
        patched=patch.multiple(trial,D=root,LOCAL=local,check=Mock(),
            protocol=Mock(return_value=('version',self.spec)),audit=lambda role:read(trial.paths(role)[1]),
            authenticate=Mock(return_value=self.api),verify_unassigned=Mock(),
            assignment=self.jobs.__getitem__,store=self.archive,state=Mock(return_value='COMPLETE'),service21=Mock(),
            primary_summary=SimpleNamespace(capacity=lambda *_:(0,0)),validate=lambda role:dict(elapsed=1),
            inventory=Mock(return_value=(self.current,{},dict(time='now',owner=trial.PRIMARY,active=0,
                             quota=dict(available_hours=0.0)))))
        patched.start()
        self.addCleanup(patched.stop)
        for m in (trial.round34,trial.round35):
            earlier=patch.object(m,'paths',prior)
            earlier.start()
            self.addCleanup(earlier.stop)
        for role,job in self.jobs.items():
            folder,pin,*_=trial.paths(role)
            folder.mkdir(parents=True)
            pin.parent.mkdir(parents=True,exist_ok=True)
            code,meta=folder/'kernel.py',folder/'kernel-metadata.json'
            code.write_bytes(b'# fixture')
            meta.write_bytes(encode(dict(id=job['ref'])))
            pin.write_bytes(encode(dict(sha=digest(code),metadata=digest(meta),
                                 source=dict(revision='version',r32=dict(manifest='registered')))))

    def test_order_and_once(self):
        import io,contextlib
        for role,job in self.jobs.items():
            folder,pin,ticket,ack,out=trial.paths(role)
            def before_submit(path):
                self.assertEqual(folder,Path(path))
                self.assertEqual(self.ledger.read_text().count(job['ref']),1)
                self.assertEqual(read(ticket)['job_sha'],read(pin)['sha'])
                self.assertFalse(ack.exists())
                return SimpleNamespace(error='')
            self.api.kernels_push.side_effect=before_submit
            with contextlib.redirect_stdout(io.StringIO()):
                trial.submit(role)
            self.assertFalse(out.exists())
            self.assertEqual(read(ack)['ref'],job['ref'])
            self.assertNotIn('crop_acl',read(ack))
            self.current[job['ref']]=(None,'COMPLETE')
            with self.assertRaises(AssertionError):
                trial.submit(role)
        self.assertEqual(self.api.kernels_push.call_count,3)
        self.assertEqual(self.pins,{k:k.read_bytes() for k in self.pins})

    def test_fail_closed(self):
        ref=trial.round35.assignment('share')['ref']
        self.current[ref]=(None,'ERROR')
        with self.assertRaises(AssertionError):
            trial.submit('agree')
        self.current[ref]=(None,'RUNNING')
        with self.assertRaises(AssertionError):
            trial.submit('summary')
        self.current[self.jobs['uniform']['ref']]=(None,'QUEUED')
        with self.assertRaises(AssertionError):
            trial.submit('uniform')
        (trial.paths('agree')[0]/'kernel-metadata.json').write_bytes(
            encode(dict(id=self.jobs['agree']['ref'],is_private=False)))
        with self.assertRaises(AssertionError):
            trial.submit('agree')
        self.present['r32']['manifest']='not-registered'
        with self.assertRaises(AssertionError):
            trial.submit('summary')
        self.assertFalse(self.ledger.read_text())
        self.assertFalse(any(trial.paths(k)[2].exists() for k in self.jobs))
        self.api.kernels_push.assert_not_called()

    def test_mixed_receipt(self):
        path=trial.round35.paths('share')[3]
        path.write_bytes(encode(dict(job_sha='incorrect')))
        with self.assertRaises(AssertionError):
            trial.submit('agree')
        self.assertFalse(self.ledger.read_text())
        self.api.kernels_push.assert_not_called()
