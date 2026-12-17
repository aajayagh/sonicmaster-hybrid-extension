"""Run packet and provenance checks without signals, training or a network connection."""
import ast
import copy
import json
from pathlib import Path
import unittest
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from . import r35_lock, round35 as trial, review_order
from .common import digest, read
from .dispatch import encode, sha
from .eligibility import ROUNDS
from .screen_offline import unpack


class MidSideStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=trial.RUN/'protocol.json'
        cls.spec=(read(cls.path) if cls.path.exists() else dict(r35_lock.definition(),registered_vn='DRAFT'))

    def test_frozen_fields(self):
        spec=self.spec
        self.assertEqual(spec,dict(r35_lock.definition(),registered_vn=spec['registered_vn']))
        if self.path.exists():
            self.assertEqual(trial.PROOF,digest(self.path))
        prev=read(trial.round34.RUN/'protocol.json')
        for field in ('model','data','weights','metrics','stats','guard_order','guard_support','tolerances'):
            self.assertEqual(spec[field],prev[field])
        self.assertEqual(spec['control_names'],prev['control_names']+['lapped34','mean35','linear35'])
        self.assertEqual(spec['alternatives'],['share35'])
        self.assertEqual(ROUNDS['r35'],(1,210))
        self.assertEqual(review_order.BALANCE_ORDER,review_order.LOCAL_ORDER+('r35',))
        self.assertEqual(spec['counting']['prior_registered'],prev['counting']['registered'])
        self.assertEqual(spec['counting']['registered'],220)
        self.assertEqual(spec['compute']['owners'],[trial.PRIMARY])
        self.assertEqual((spec['compute']['cpu_hours_max'],spec['compute']['gpu_hours_max']),(24,0))
        self.assertEqual(len({job['ref'] for job in spec['compute']['jobs']}),5)

    def packet(self,role):
        original=Path.read_bytes
        weights=trial.paths('fit')[-1]/'balance35.json'
        proofs={trial.paths(k)[-1]/'proof.json' for k in trial.GROUPS}
        def raw(path):
            if path==self.path and not path.exists():
                return encode(self.spec)
            if path==weights:
                return b'fake weights'
            if path in proofs:
                return ('unmeasured '+str(path.parent.name)).encode()
            return original(path)
        with patch.object(Path,'read_bytes',raw),patch.object(
                trial,'validate',return_value={'payload':sha(b'fake weights')}):
            files,meta,code,card=trial.package(role,'1'*40,self.spec)
        self.assertEqual(unpack(code),files)
        self.assertEqual(card['build'],sha(files['lock35.json']))
        self.assertEqual(card['source']['files'],{k:sha(v) for k,v in files.items() if k!='lock35.json'})
        self.assertEqual(meta['id'],trial.assignment(role)['ref'])
        self.assertEqual(json.loads(files['spec35.json']),self.spec)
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

    def test_fit_isolated(self):
        files,meta,_=self.packet('fit')
        self.assertEqual(meta['dataset_sources'],[trial.edges.CROPS])
        self.assertEqual(meta['kernel_sources'],[])
        self.assertEqual(set(files),{'lock35.json','spec35.json','split.json','scripts/extension/v4_models.py',
                           *('scripts/v38/'+k+'.py' for k in ('method16','train16','method35','train35'))})
        split=json.loads(files['split.json'])
        x,y=map(set,(split['train_sources'],split['val_sources']))
        self.assertEqual((len(x),len(y),len(x&y)),(420,80,0))
        self.assertEqual(sha(files['split.json']),self.spec['train']['ids_sha256'])
        for name in ['method35','train35']:
            tree=ast.parse(files['scripts/v38/'+name+'.py'])
            forbidden={'pq','ssim','score','tags','val_rows','prompt','degradation','guard_errors'}
            self.assertFalse({t.id for t in ast.walk(tree) if isinstance(t,ast.Name)} & forbidden)
            self.assertFalse({t.value for t in ast.walk(tree) if isinstance(t,ast.Constant)} & forbidden)

    def test_render(self):
        for role in trial.GROUPS:
            files,meta,card=self.packet(role)
            old=trial.spatial.assignment('render')
            self.assertEqual(meta['kernel_sources'],old['kernels'])
            self.assertEqual(meta['dataset_sources'],old['datasets'])
            self.assertEqual(card['source']['fit'],sha(files['balance35.json']))
            self.assertNotIn('history35.json',files)
            self.assertNotIn('scripts/v38/train35.py',files)
            for k,h in self.spec['inputs']['original_files'].items():
                self.assertEqual(sha(files[k]),h)

    def test_reduction_provenance(self):
        files,meta,card=self.packet('summary')
        self.assertEqual(set(json.loads(files['history35.json'])['points']),set(self.spec['control_names'][:-2]))
        self.assertEqual(sha(files['exports32.json']),card['source']['r32']['manifest'])
        self.assertEqual(meta['kernel_sources'],[m.assignment(k)['ref'] for m in
                         (trial.round34,trial) for k in m.GROUPS])
        self.assertEqual(meta['dataset_sources'],trial.store.plan('r32')['datasets'])
        self.assertEqual(card['source']['previous'],self.spec['inputs']['previous'])
        self.assertEqual(len(set(card['source']['render'].values())),3)
        self.assertNotIn('balance35.json',files)
        self.assertNotIn('scripts/v38/render35.py',files)
        self.assertEqual(card['source']['prior']['result'],self.spec['parent']['r34']['result'])

    def test_fitting_receipt_failures(self):
        shape=self.spec['train']['dimensions']
        model={name:[[0]*n for _ in range(64)] for name,n in shape.items()}
        trial.verify_weights(model,shape)
        for variant in ('missing','extra','size','nonfinite','boolean'):
            bad=copy.deepcopy(model)
            if variant=='missing':
                del bad['linear35']
            elif variant=='extra':
                bad['mean35']=[]
            elif variant=='size':
                bad['share35'][-1].pop()
            else:
                bad['linear35'][0][4]=float('nan') if variant=='nonfinite' else True
            with self.subTest(variant=variant),self.assertRaises(AssertionError):
                trial.verify_weights(bad,shape)

    def test_only_registered_choice(self):
        rows={k:dict(complete=False,review_record=False,proposed=None,failures=None)
              for k in review_order.BALANCE_ORDER}
        self.assertEqual(review_order.classify(rows)[-1]['status'],'pending')
        rows['r35'].update(complete=True,proposed='linear35',failures=[])
        with self.assertRaises(ValueError):
            review_order.classify(rows)

class SupplyContract(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        local=root/'r35'
        for key in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
            (root/(key+'.md')).touch()
        self.ledger=root/'LEASE.md'
        self.api=Mock()
        self.api.kernels_push.return_value=SimpleNamespace(error='')
        self.spec=r35_lock.definition()
        self.jobs={r:trial.assignment(r) for r in trial.ROLES}
        self.present={}
        self.archive=Mock()
        self.priv=Mock(return_value=dict(dataset_id=14232926,private=True,collaborators=0,owner=trial.PRIMARY))
        for k,manifest in [('r25',self.spec['inputs']['r25_manifest']),('r32','registered')]:
            target=next(t for t in self.jobs['summary']['datasets'] if k in t)
            self.present[k]=dict(target=target,manifest=manifest)
        self.archive.verified.side_effect=lambda tag,api:self.present[tag]
        self.current={}
        self.pins={}
        def prior(role):
            return (None,root/('archived-'+role))
        for k in trial.round34.GROUPS:
            p=prior(k)[1]
            p.write_bytes(encode(dict(sha='archived-'+k)))
            self.pins[p]=p.read_bytes()
            self.current[trial.round34.assignment(k)['ref']]=(None,'COMPLETE')
        patched=patch.multiple(trial,D=root,LOCAL=local,check=Mock(),
            protocol=Mock(return_value=('version',self.spec)),audit=lambda role:read(trial.paths(role)[1]),
            authenticate=Mock(return_value=self.api),verify_unassigned=Mock(),private_crops=self.priv,
            assignment=self.jobs.__getitem__,store=self.archive,state=Mock(return_value='COMPLETE'),service21=Mock(),
            primary_summary=SimpleNamespace(capacity=lambda *_:(0,0)),validate=lambda role:dict(elapsed=1),
            inventory=Mock(return_value=(self.current,{},dict(time='now',owner=trial.PRIMARY,active=0,
                             quota=dict(available_hours=0.0)))))
        patched.start()
        self.addCleanup(patched.stop)
        earlier=patch.object(trial.round34,'paths',prior)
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
            self.assertEqual('crop_acl' in read(ack),role=='fit')
            self.current[job['ref']]=(None,'COMPLETE')
            with self.assertRaises(AssertionError):
                trial.submit(role)
        self.assertEqual(self.api.kernels_push.call_count,5)
        self.assertEqual(self.pins,{k:k.read_bytes() for k in self.pins})
        self.priv.assert_called_once()

    def test_fail_closed(self):
        self.priv.side_effect=AssertionError('unexpected reader')
        with self.assertRaises(AssertionError):
            trial.submit('fit')
        self.current[self.jobs['fit']['ref']]=(None,'RUNNING')
        with self.assertRaises(AssertionError):
            trial.submit('linear')
        self.current[self.jobs['fit']['ref']]=(None,'COMPLETE')
        self.current[self.jobs['share']['ref']]=(None,'QUEUED')
        with self.assertRaises(AssertionError):
            trial.submit('share')
        (trial.paths('mean')[0]/'kernel-metadata.json').write_bytes(
            encode(dict(id=self.jobs['mean']['ref'],is_private=False)))
        with self.assertRaises(AssertionError):
            trial.submit('mean')
        self.present['r32']['manifest']='not-registered'
        with self.assertRaises(AssertionError):
            trial.submit('summary')
        self.assertFalse(self.ledger.read_text())
        self.assertFalse(any(trial.paths(k)[2].exists() for k in self.jobs))
        self.api.kernels_push.assert_not_called()
