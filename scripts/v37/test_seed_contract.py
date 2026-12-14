"""Metadata fixtures only. No training, submissions or model access."""
import copy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .build_val import R
from .remote import CACHE
from .seed_contract import SEEDS, allow_replication, validate_training


class SeedMetadata(unittest.TestCase):
    def test_rejects_drift(self):
        protocol=json.loads((R/'protocol_A1.json').read_bytes())
        split=json.loads((R.parents[1]/'clean_retrain/clean_splits.json').read_bytes())
        release=protocol['release']
        radar=next(info for info in release['checkpoints'] if info['arm']=='standalone_u')
        record=dict(job=SEEDS[0],epoch=6,checkpoint_sha256='a'*64,trainers={'stage2.py':'fixture'},train_seconds=1,
            split_sha256=release['split_sha256'],manifest_sha256=release['crop_manifest_sha256'],
            radar=dict(checkpoint_sha256=radar['sha256'],u_deadzone_lo=.2557595819234848,u_deadzone_hi=.5646280527114867),
            groups={k+'_rows':sha256(('\n'.join(sorted(split[k+'_sources']))+'\n').encode()).hexdigest() for k in ['train','val']})
        validate_training(record,SEEDS[0],protocol,split)
        for key,value in [('job',20261201),('epoch',5),('epoch',21),('split_sha256','none'),('manifest_sha256','short'),
                          ('trainers',{'radar.py':'not allowed'}),('checkpoint_sha256','not a hash')]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_training({**record,key:value},SEEDS[0],protocol,split)
        altered=copy.deepcopy(record)
        altered['radar']['u_deadzone_hi']=0.
        with self.assertRaises(ValueError):
            validate_training(altered,SEEDS[0],protocol,split)

    def test_restrict_packages(self):
        with TemporaryDirectory(dir=CACHE) as tmp:
            cache=Path(tmp)
            (cache/'receipts').mkdir()
            (cache/'packages').symlink_to(CACHE/'packages')
            with patch('scripts.v37.confirm_contract.validate_lock',return_value={'arm':'c4_v3_learned_gamma1','seed':20261201}):
                for seed in SEEDS:
                    slug=f'sc203-v37-seed{seed}-r1'
                    allow_replication(R,cache,slug)
                    (cache/'receipts'/slug).touch()
                    with self.assertRaises(ValueError):
                        allow_replication(R,cache,slug)
                for invalid in ['sc203-v37-seed20261204-r1','sc203-v37-seed20261202-r2']:
                    with self.assertRaises(ValueError):
                        allow_replication(R,cache,invalid)
            with patch('scripts.v37.confirm_contract.validate_lock',return_value={'arm':'c4_gamma1_fixed','seed':20261201}):
                with self.assertRaises(ValueError):
                    allow_replication(R,cache,'sc203-v37-seed20261202-r1')


    def test_pooled_seed_scope(self):
        from .seed_contract import pooled_training
        from .pool_contract import READER,PREFLIGHT
        with TemporaryDirectory(dir=CACHE) as tmp:
            root=Path(tmp)
            marker=root/('grant-seed-'+READER+'.json')
            lease=dict(owner='maitvng',reader=READER,action='grant',phase='verified',role='READER',
                       private=True,dataset='sc203-v5-c3-clean-5s',seeds=list(SEEDS))
            marker.write_text(json.dumps(lease))
            for seed in SEEDS:
                slug=f'sc203-v37-seed{seed}-r1'
                src=json.loads((CACHE/'packages'/slug/'kernel-metadata.json').read_bytes())
                dest=pooled_training(slug,READER,root,src,R)
                self.assertEqual(dest['kernel_sources'],[READER+'/'+PREFLIGHT])
                self.assertEqual(dest['dataset_sources'],src['dataset_sources'])
                for key,v in [('enable_internet',True),('is_private',False),('dataset_sources',[]),
                              ('kernel_sources',['wrong']),('model_sources',['unregistered'])]:
                    with self.subTest(key=key),self.assertRaises(ValueError):
                        pooled_training(slug,READER,root,{**src,key:v},R)
                with self.assertRaises(ValueError):
                    pooled_training(slug,'aajayagh',root,src,R)
            marker.write_text(json.dumps({**lease,'action':'revoke'}))
            with self.assertRaises(ValueError):
                pooled_training(slug,READER,root,src,R)


if __name__=='__main__':
    unittest.main()
