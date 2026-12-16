"""Offline transport tests. No API writes or evaluation of measured audio."""
import inspect
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from . import primary_store as store, primary_phase as phase, primary_summary as run
from . import primary_diagnostic, round32, stage32
from .common import PRIMARY, read
from .dispatch import encode, sha
from .screen_offline import unpack


class SingleAccount(unittest.TestCase):
    def test_registry(self):
        plans = [store.plan(tag) for tag in store.TRIALS]
        self.assertEqual(len(set(p['ref'] for p in plans)),4)
        for p in plans:
            self.assertEqual(p['ref'].split('/'),[PRIMARY,p['old_ref'].split('/')[1]])
            self.assertTrue(all(x.startswith(PRIMARY+'/') for x in p['datasets']))
            self.assertEqual(p['datasets'][0],store.destination(store.round25.DATASET))
        self.assertEqual(primary_diagnostic.study,store.round30)
        for bad in ('other/sc203-v38-r29-summary-r1',store.round25.OWNER+'/other',
                    store.round25.OWNER+'/sc203-v38-../x',PRIMARY+'/sc203-v38-r31-summary-r1'):
            with self.assertRaises(ValueError):
                store.destination(bad)

    def test_prior(self):
        src,info,proof = store.reference('r25')
        data = store.files(src,'r25')
        self.assertEqual(proof,store.round25.PROOF)
        self.assertEqual(info['id'],store.destination(store.round25.DATASET))
        self.assertEqual(len(data),30)
        self.assertEqual(data['r25-index.json'],read(store.round25.VERIFIED)['manifest'])
        for tag in ('r29','r31','r32'):
            cfg = read(store.TRIALS[tag].RUN/'protocol.json')
            self.assertEqual(data['r25-index.json'],cfg['inputs']['r25_manifest'])

    def test_metadata_only(self):
        for tag in run.AUDITS:
            original = store.TRIALS[tag].assignment('summary')
            meta = dict(id=original['ref'],title=original['slug'],dataset_sources=original['datasets'],
                        is_private=True,kernel_sources=[],enable_gpu=False,enable_internet=False)
            job,new = run.route(tag,original,meta)
            self.assertEqual({k for k in meta if meta[k]!=new[k]},{'id','dataset_sources'})
            self.assertEqual({k for k in job if job[k]!=original[k]},{'owner','ref','datasets'})
            changes = dict(is_private=False,kernel_sources=['x'],enable_gpu=True,enable_internet=True,
                           dataset_sources=meta['dataset_sources'][::-1],competition_sources=['x'])
            for k,v in changes.items():
                with self.assertRaises(ValueError):
                    run.route(tag,original,{**meta,k:v})
            with self.assertRaises(ValueError):
                run.route(tag,dict(original,role='render'),meta)

    def test_r29_unchanged_bytes(self):
        trial = store.round29
        cfg = read(trial.RUN/'protocol.json')
        proof = dict(network_sha=cfg['inputs']['fitboth'],payload={'spatial.json':'e'*64})
        manifest = encode(dict(render=proof['payload'],files={str(i):str(i)*64 for i in range(7)}))
        with patch.object(trial,'validate',return_value=proof),patch.object(store.stage29,'checked',return_value=manifest):
            files,meta,code,pin = trial.package('summary','2'*40,cfg)
        job,_ = run.route('r29',pin['job'],meta)
        self.assertEqual(unpack(code),files)
        self.assertEqual(pin['sha'],sha(code))
        self.assertEqual(job['entry'],pin['job']['entry'])
        self.assertEqual(sha(files['plans.json']),cfg['inputs']['r25_manifest'])
        self.assertEqual(sha(files['lock29.json']),pin['build'])

    def test_phase_unchanged(self):
        for name in ('prepare','checked','frozen'):
            self.assertEqual(inspect.getsource(getattr(phase,name)),inspect.getsource(getattr(stage32,name)))
        self.assertIs(phase.combine,stage32.combine)
        self.assertEqual(inspect.getsource(phase.package),inspect.getsource(round32.package))
        self.assertEqual(inspect.getsource(phase.files_for),
                         inspect.getsource(round32.files_for).replace('        from .stage32 import checked\n',''))
        self.assertEqual(inspect.getsource(phase.previous),
                         inspect.getsource(stage32.previous).replace('read(stage.VERIFIED)',
                            "read(study.RUN/'receipts.json')['stage']"))
        self.assertEqual(inspect.getsource(phase.ready),inspect.getsource(stage32.ready).replace(
            "study.validate('summary')","prior_proof(study)"))

    def test_other_sessions_and_queue(self):
        def capacity(n,g,active=None):
            jobs = {PRIMARY+'/external'+str(i):'QUEUED' for i in range(n+g)}
            def get_kernel(req):
                meta = SimpleNamespace(ref=req.user_name+'/'+req.kernel_slug,current_version_number=2,
                                       enable_gpu=int(req.kernel_slug[8:])>=n,enable_tpu=False)
                return SimpleNamespace(metadata=meta)
            from contextlib import nullcontext
            kernels = SimpleNamespace(kernels_api_client=SimpleNamespace(get_kernel=get_kernel))
            api = SimpleNamespace(build_kaggle_client=lambda:nullcontext(SimpleNamespace(kernels=kernels)))
            return run.capacity(api,jobs,dict(active=n+g if active is None else active,owner=PRIMARY,
                                              quota=dict(available_hours=0)))
        self.assertEqual(capacity(4,2),(4,2))
        for args in ((5,0),(0,3),(1,1,0)):
            with self.assertRaises(ValueError):
                capacity(*args)
