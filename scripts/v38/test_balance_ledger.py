"""Only fictional packet metadata. No fitted coefficients or validation outcomes."""
from copy import deepcopy
import unittest
from . import round35 as trial
from .common import read
from .dispatch import encode,sha
from .run_index import validate_balance_schedule
from .test_audit35 import fake_training
from .audit35 import fit_record
from .control_roster import bind_balance


class FitLineage(unittest.TestCase):
    def setUp(self):
        self.cfg=cfg=read(trial.RUN/'protocol.json')
        self.reg='1'*40
        jobs=[]
        for i,plan in enumerate(cfg['compute']['jobs']):
            role=plan['role']
            files={'spec35.json':trial.PROOF}
            src=dict(role=role,protocol=trial.PROOF,revision=self.reg,files=files)
            if role=='fit':
                p=dict(fake_training(cfg),revision=self.reg)
                files.update({'scripts/extension/v4_models.py':cfg['inputs']['original_files']['scripts/extension/v4_models.py'],
                              'split.json':cfg['train']['ids_sha256']})
                for k in trial.MODULES['fit']:
                    path='scripts/v38/'+k+'.py'
                    files[path]=cfg['inputs']['files'][path]
                model=p['payload']
            else:
                src.update(fit=model)
                p=dict(role=role,revision=self.reg,gpu=False,elapsed=1.,protocol=trial.PROOF)
                if role in trial.GROUPS:
                    files['balance35.json']=model
                    p.update(fit=model,arms=cfg['groups'][role])
            p['build']=sha(encode(src))
            remote=dict(ref=plan['ref'],sha256='a'*64,private=True,gpu=False,internet=False,version=1)
            jobs.append(dict(proof=p,source=src,remote=remote,time=f'2026-12-17T17:0{i}:00+07:00',
                             ack=f'2026-12-17T17:0{i}:01+07:00'))
        a,b=cfg['compute']['jobs'][-1]['datasets']
        self.rec=dict(gpu_seconds=0,jobs=jobs,protocol=trial.PROOF,fit=model,
                      crop_acl=dict(dataset_id=14232926,private=True,collaborators=0,owner=trial.PRIMARY),
                      stage=dict(target=b),prior_stage=dict(target=a))
        self.older={'jobs':[dict(remote=dict(ref=k['ref'])) for k in
                            read(trial.round34.RUN/'protocol.json')['compute']['jobs']]}

    def validate(self):
        validate_balance_schedule(self.cfg,self.rec,self.reg,self.older)

    def test_five_workers(self):
        self.validate()
        self.rec['jobs'].pop(2)
        with self.assertRaisesRegex(ValueError,'roster'):
            self.validate()

    def test_schedule_and_mounts(self):
        self.validate()
        for index,key in ((0,'ack'),(3,'ack')):
            job=self.rec['jobs'][index]
            old=job[key]
            job[key]='2026-12-17T18:00:00+07:00'
            with self.assertRaises(ValueError):
                self.validate()
            job[key]=old
        self.older['jobs'][0]['remote']['ref']='other'
        with self.assertRaisesRegex(ValueError,'mounts'):
            self.validate()

    def test_reject_wrong_role_or_fit(self):
        worker=self.rec['jobs'][2]
        worker['proof']['fit']='2'*64
        with self.assertRaisesRegex(ValueError,'renderer'):
            self.validate()
        worker['proof']['fit']=self.rec['fit']
        worker['source']['files']['balance35.json']='2'*64
        with self.assertRaisesRegex(ValueError,'signed package'):
            self.validate()
        worker['proof']['build']=sha(encode(worker['source']))
        with self.assertRaisesRegex(ValueError,'renderer'):
            self.validate()

    def test_early_receipt(self):
        def check(item):
            return bind_balance(self.cfg,item,self.reg,trial.PROOF)
        fit=self.rec['jobs'][0]
        entry=fit_record(self.reg,self.cfg,fit,self.rec['crop_acl'])
        self.assertEqual(check(entry),self.rec['fit'])
        for key,wrong in (('fit','x'),('protocol_commit','wrong'),('seed',42)):
            with self.assertRaises(ValueError):
                check(dict(entry,**{key:wrong}))
        for key,value in (('gpu',True),('private',False),('internet',True),('version',2)):
            broken=deepcopy(entry)
            broken['jobs'][0]['remote'][key]=value
            with self.assertRaises(ValueError):
                check(broken)
        fit['source']['files']['split.json']='unrelated'
        with self.assertRaises(ValueError):
            check(entry)
