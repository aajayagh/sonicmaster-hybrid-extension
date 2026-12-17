"""Ledger isolation, role checks and precedence using fictional receipts."""
import unittest
from . import round36 as trial
from .common import read
from .dispatch import encode, sha
from .run_index import validate_agreement_schedule


class AgreementLedger(unittest.TestCase):
    def setUp(self):
        self.cfg=cfg=read(trial.RUN/'protocol.json')
        self.reg='1'*40
        jobs=[]
        for i,plan in enumerate(cfg['compute']['jobs']):
            role=plan['role']
            files={'spec36.json':trial.PROOF}
            src=dict(role=role,protocol=trial.PROOF,revision=self.reg,files=files)
            proof=dict(role=role,revision=self.reg,gpu=False,elapsed=1.,protocol=trial.PROOF)
            if role in trial.GROUPS:
                src['network']=cfg['inputs']['fitboth']
                proof.update(arms=cfg['groups'][role])
            else:
                files['history36.json']='4'*64
            proof['build']=sha(encode(src))
            remote=dict(ref=plan['ref'],sha256='b'*64,private=True,gpu=False,internet=False,version=1)
            jobs.append(dict(proof=proof,source=src,remote=remote,time=f'2026-12-17T18:0{i}:00+07:00',
                             ack=f'2026-12-17T18:0{i}:02+07:00'))
        a,b=cfg['compute']['jobs'][-1]['datasets']
        self.rec=dict(gpu_seconds=0,jobs=jobs,protocol=trial.PROOF,stage=dict(target=b),prior_stage=dict(target=a))
        self.older=[{'jobs':[dict(remote=dict(ref=k['ref']),ack='2026-12-17T17:00:00+07:00')
                             for k in read(t.RUN/'protocol.json')['compute']['jobs']]}
                    for t in (trial.round34,trial.round35)]

    def verify(self):
        validate_agreement_schedule(self.cfg,self.rec,self.reg,*self.older)

    def test_order(self):
        self.verify()
        self.older[-1]['jobs'][-1]['ack']='2026-12-17T18:03:00+07:00'
        with self.assertRaisesRegex(ValueError,'order'):
            self.verify()

    def test_no_fit_weights_in_method(self):
        job=self.rec['jobs'][1]
        job['source']['files']['balance35.json']='f'*64
        with self.assertRaisesRegex(ValueError,'signed package'):
            self.verify()
        job['proof']['build']=sha(encode(job['source']))
        with self.assertRaisesRegex(ValueError,'predictor'):
            self.verify()

    def test_mounts(self):
        self.cfg['compute']['jobs'][-1]['kernels'][0]='other'
        with self.assertRaisesRegex(ValueError,'mounts'):
            self.verify()

    def test_reducer_may_not_score_early(self):
        self.rec['jobs'][0]['ack']='2026-12-17T18:05:00+07:00'
        with self.assertRaisesRegex(ValueError,'order'):
            self.verify()

    def test_all_private(self):
        for j in self.rec['jobs']:
            j['remote']['private']=False
            with self.assertRaisesRegex(ValueError,'identity'):
                self.verify()
            j['remote']['private']=True
        self.verify()
