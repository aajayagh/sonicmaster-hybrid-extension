"""Metadata checks for the one-shot execution boundary. No inference or measurement."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from .build_val import R
from .confirm_contract import PHASES, RESULTS, run_name, check_stage, validate_lock, digest
from .remote import CACHE


class ConfirmationTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory(dir=CACHE)
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.db=self.root/'independent'
        self.cache=self.root/'cache'
        self.jobs=self.cache/'receipts'
        self.db.mkdir()
        self.jobs.mkdir(parents=True)
        for name in ['protocol_A1.json','protocol_envA0.json','confirm_protocol.json','c3b']:
            (self.root/name).symlink_to((R/name).resolve())
        self.arm='c4_v3_learned_gamma1'
        c3=json.loads((R/'c3b/summary.json').read_bytes())['checkpoints'][self.arm]
        (self.root/'c3b_A1_selection.json').write_text(json.dumps({'decision':{'selected':None}}))
        (self.root/'env_result.json').write_text(json.dumps({'decision':{'kappa':0}}))
        names=['protocol_A1.json','protocol_envA0.json','confirm_protocol.json','c3b_A1_selection.json','env_result.json']
        self.lock=dict(arm=self.arm,kappa=0,seed=20261201,F='111',export='PCM_24',gamma_override=1.,
                       C4_authorized=False,inputs={name:digest(self.root/name) for name in names},
                       **{k:c3[k] for k in ('epoch','inference_config','checkpoint_sha256')})
        self.path=self.root/'candidate.json'
        self.path.write_text(json.dumps(self.lock))

    def stage(self,phase):
        check_stage(self.root,self.cache,phase,run_name(phase))

    def test_reject_second_pass_and_incomplete_aggregation(self):
        with self.assertRaises(ValueError):
            self.stage('column0')
        for phase in ['render','column2','column0','column3','column1','reduce']:
            result=self.db/RESULTS[PHASES.index(phase)]
            self.stage(phase)
            (self.jobs/run_name(phase)).touch()
            with self.assertRaises(ValueError):
                self.stage(phase)
            with self.assertRaises(ValueError):
                self.stage('reduce')
            result.parent.mkdir(exist_ok=True)
            result.touch()
        for phase in PHASES:
            with self.assertRaises(ValueError):
                self.stage(phase)
        with self.assertRaises(ValueError):
            run_name('extra')

    def test_candidate_drift(self):
        self.assertEqual(validate_lock(self.root),self.lock)
        for key,value in [('seed',20261202),('arm','other'),('F','000'),('kappa',1.),
                          ('gamma_override',None),('checkpoint_sha256','wrong'),('epoch',5),
                          ('C4_authorized',True),('inputs',{}),('export','PCM_16')]:
            self.path.write_text(json.dumps({**self.lock,key:value}))
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.stage('render')
        self.path.write_text(json.dumps(self.lock))
        (self.root/'env_result.json').write_text('{}')
        with self.assertRaises(ValueError):
            self.stage('render')


if __name__=='__main__':
    unittest.main()
