"""Metadata only. Use opaque byte fixtures for private transport and account isolation."""
import io
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from .build_val import R
from .pool_contract import READER, MIX, SCORES, JOBS, digest, mounts, prevent_duplicate, validate_package
from .pool_mount import unpack
from .score_mount import restore
from .stage_val_pool import plan


class ValPoolTest(unittest.TestCase):
    def test_scope(self):
        data=plan()
        self.assertEqual(len(data),1200)
        self.assertEqual(len({s for s in data if s.startswith('references/')}),640)
        self.assertEqual(len({s for s in data if s.startswith('a0_gt_s')}),560)

    def test_exact_resources(self):
        jobs=json.loads((R/'val_pool_packages.json').read_bytes())['jobs']
        self.assertEqual(set(jobs),JOBS)
        for slug in jobs:
            meta=dict(id=READER+'/'+slug,is_private=True,**mounts(slug))
            validate_package(slug,meta,READER)
            self.assertEqual(jobs[slug]['inputs'],meta['dataset_sources']+meta['kernel_sources'])
            for key,value in [('enable_internet',not meta['enable_internet']),('is_private',False),
                              ('enable_gpu',not meta['enable_gpu']),('dataset_sources',['different']),
                              ('kernel_sources',['different']),('model_sources',['extra'])]:
                with self.subTest(job=slug,key=key),self.assertRaises(ValueError):
                    validate_package(slug,{**meta,key:value},READER)
            with self.assertRaises(ValueError):
                validate_package(slug,meta,'aajayagh')
        with self.assertRaises(ValueError):
            mounts('sc203-v37-seed20261202-r1')

    def test_codec_and_tail_assignments(self):
        from .pool_contract import TAIL,CODEC_ONLY,CODEC_READER,ASSETS,DATASET,PREFLIGHT
        for owner,slug in ((READER,TAIL),(CODEC_READER,CODEC_ONLY)):
            meta=dict(id=owner+'/'+slug,is_private=True,**mounts(slug))
            validate_package(slug,meta,owner)
            with self.assertRaises(ValueError):
                validate_package(slug,meta,CODEC_READER if owner==READER else READER)
        self.assertEqual(mounts(TAIL),dict(kernel_sources=[READER+'/'+PREFLIGHT,READER+'/'+MIX],
            dataset_sources=[DATASET],enable_gpu=False,enable_internet=False))
        self.assertEqual(mounts(CODEC_ONLY)['dataset_sources'],[DATASET,ASSETS])

    def test_duplicate_across_owners(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'receipts').mkdir()
            for slug in (MIX,*SCORES):
                alternate=slug.rsplit('-r',1)[0]+'-r1'
                ref='maitvng/'+alternate
                (root/'receipts'/alternate).write_text(json.dumps(dict(ref=ref)))
                for state in ['QUEUED','RUNNING','COMPLETE','UNKNOWN']:
                    (root/'inventory.json').write_text(json.dumps({ref:[[],state]}))
                    with self.assertRaises(RuntimeError):
                        prevent_duplicate(slug,root)
                (root/'inventory.json').write_text(json.dumps({ref:[[],'ERROR']}))
                prevent_duplicate(slug,root)

    def test_archive_both_mount_styles(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/'auto'/'references'/'fixture'
            src.parent.mkdir(parents=True)
            src.write_bytes(b'fixture')
            arc=root/'archive.tar'
            with tarfile.open(arc,'x') as stream:
                info=tarfile.TarInfo('references/fixture')
                info.size=len(src.read_bytes())
                stream.addfile(info,io.BytesIO(src.read_bytes()))
            data=dict(files={'references/fixture':digest(src)},archive_sha256=digest(arc))
            self.assertEqual(unpack(root,root/'manual',arc.name,data), root/'manual')
            self.assertEqual(unpack(root/'auto',root/'unused',arc.name,data),root/'auto')
            src.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                unpack(root/'auto',root/'unused',arc.name,data)
            for name in ['../escape','/absolute']:
                with self.assertRaises(ValueError):
                    unpack(root,root/'unused',arc.name,dict(files={name:'a'*64}))

    def test_score_handoff(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            files={}
            hashes=[]
            for i in range(4):
                for name in ['receipt.json','pq.json','spectral.json','embeddings.npz']:
                    path=root/(f'arm{i}_'+name.replace('.','_')+'.bin')
                    path.write_bytes(f'fixture-{i}-{name}'.encode())
                    files[path.name]=dict(file=name,sha256=digest(path),part=i)
                    if name=='receipt.json':
                        hashes.append(digest(path))
            index=root/'index.json'
            index.write_text(json.dumps(dict(files=files,manifest='m')))
            lock=dict(manifest_sha256=digest(index),render='m',scores=hashes)
            self.assertEqual([digest(p) for p in restore(index,lock,root/'ok')],hashes)
            for field,value in [('render','wrong'),('scores',['bad']*4),('manifest_sha256','bad')]:
                with self.assertRaises(ValueError):
                    restore(index,{**lock,field:value},root/field)
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                restore(index,lock,root/'changed')


if __name__=='__main__':
    unittest.main()
