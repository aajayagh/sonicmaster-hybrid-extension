"""Create fresh job names for private pool execution without changing any booked script."""
from .build_val import build, R
from .pool_contract import READER,CODEC_READER,CODEC_ONLY,JOBS,digest,validate_package
from .remote import OWNER,CACHE,check
import ast
import base64
import json
import zlib
import sys


def inspect(folder):
    code=folder/'kernel.py'
    meta=folder/'kernel-metadata.json'
    slug=folder.name
    settings=json.loads(meta.read_bytes())
    validate_package(slug,settings,OWNER)
    strings=[node.value for node in ast.walk(ast.parse(code.read_bytes()))
             if isinstance(node,ast.Constant) and isinstance(node.value,str)]
    packed=json.loads(zlib.decompress(base64.b64decode(max(strings,key=len))))
    assert {'pool.json','original_refs.json','scripts/v37/pool_mount.py','scripts/v37/worker.py'}<=set(packed)
    assert not any(p.lower().endswith(('.pt','.npz','.zip','.wav','.flac')) for p in packed)
    for name,payload in packed.items():
        if name.endswith('.py'):
            compile(base64.b64decode(payload),name,'exec')
    return dict(sha256=digest(code),metadata_sha256=digest(meta),gpu=settings['enable_gpu'],
                inputs=settings['dataset_sources']+settings['kernel_sources'])


def main():
    check()
    assert OWNER in (READER,CODEC_READER)
    index=json.loads((CACHE/'val560-transfer/intent.json').read_bytes())
    plan=[('pool_mount',0,1), ('mix',0,3), ('oracle',0,2), ('codec',0,2)]
    plan.extend(('arm_score',i,2) for i in range(4))
    if OWNER==CODEC_READER:
        plan=[('codec',0,3)]
    index['reader']=OWNER
    index['jobs']={}
    for stage,i,version in plan:
        folder=build(stage,i,version)
        index['jobs'][folder.name]=inspect(folder)
    assert set(index['jobs'])==({CODEC_ONLY} if OWNER==CODEC_READER else JOBS)
    path=R/('codec_pool_package.json' if OWNER==CODEC_READER else 'val_pool_packages.json')
    if not path.exists():
        with path.open('x') as stream:
            json.dump(index,stream,indent=2)
            stream.write('\n')
    assert json.loads(path.read_bytes())==index


def tail():
    from .pool_contract import TAIL,package_file
    check()
    assert OWNER==READER
    manifest=R/'mix0/m1_manifest.json'
    baseline=R/'m2tail0/m2_tail.json'
    assert json.loads(manifest.read_bytes())['ids']==[r['sample_id'] for r in json.loads(baseline.read_bytes())['cases']]
    folder=build('m1tail',0,1)
    assert folder.name==TAIL
    package=dict(reader=OWNER,manifest_sha256=digest(CACHE/'val560-transfer/sc203-v37-val560-r1/pool_val560.json'),
                 jobs={TAIL:inspect(folder)},inputs=dict(manifest=digest(manifest),baseline=digest(baseline)))
    with (R/package_file(TAIL)).open('x') as out:
        json.dump(package,out,indent=2)


if __name__=='__main__':
    if sys.argv[1:]==['tail']:
        tail()
    else:
        main()
