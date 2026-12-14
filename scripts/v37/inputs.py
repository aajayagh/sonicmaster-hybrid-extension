"""Recover only validation metadata from private notebooks. Never execute pulled code."""
import ast,base64,json,zlib,hashlib
from pathlib import Path
from .remote import CACHE,check
from .package import pack
from scripts.extension.v5_c3_jobs import SPLIT,VAL,SPLIT_SHA,VAL_SHA,A0_SHA
from scripts.extension.v5_c3_release import unpack_notebook

def template(slug):
    d=CACHE/'templates'/slug
    return (d/json.loads((d/'kernel-metadata.json').read_text())['code_file']).read_text(encoding='utf-8-sig')

def registered():
    t=ast.parse(template('sc203-v5-c3-references-r2'))
    payload,=(n.args[0].value for n in ast.walk(t) if isinstance(n,ast.Call) and getattr(n.func,'attr',None)=='b64decode' and isinstance(n.args[0],ast.Constant))
    files=json.loads(zlib.decompress(base64.b64decode(payload)))
    assert hashlib.sha256(files[SPLIT].encode()).hexdigest()==SPLIT_SHA
    valid=set(json.loads(files[SPLIT])['val_sources'])
    assert len(valid)==80
    ids={f'{s}_deg{i}' for s in valid for i in range(1,8)}
    r=json.loads(files[VAL+'/c3b_registered.json'])
    assert r==json.loads((CACHE/'registry.json').read_bytes())
    for tag,sha in [('val_manifest.csv',VAL_SHA),('gt_a0_manifest.csv',A0_SHA)]:
        assert r[tag]['registry_sha256']==sha and {x['sample_id'] for x in r[tag]['rows']}==ids
    assert set(json.loads(files[VAL+'/locations.json'])['rows'])==ids
    assert set(json.loads(files[VAL+'/clean_targets_80.json']))==valid
    return {k:v.encode() for k,v in files.items() if k in [VAL+'/'+n+'.json' for n in ('c3b_registered','locations','clean_targets_80')]}

def receipt():
    f=unpack_notebook(template('sc203-v5-c3c-r04-b-v1'))
    key='artifacts/10_extension/v5/clean_retrain/references/c3b_references/c3b_references.json'
    raw=f[key]
    assert json.loads(raw)['split_sha256']==SPLIT_SHA
    return raw

if __name__=='__main__':
    check()
    files=[SPLIT,*['scripts/extension/'+m+'.py' for m in ('v5_c3_jobs','v5_b6_jobs','v5_c3_validation')],
           *['scripts/v36/'+m+'.py' for m in ('inference','val_catalog','val_manifest','val_parquet_stage')]]
    pack('sc203-v37-ref-r1','scripts.extension.v5_c3_jobs',files,registered(),internet=True,args=['run','references'])
    pack('sc203-v37-assets-r1','scripts.v37.assets',['scripts/v37/assets.py','scripts/v36/scorer_assets.py',
         'scripts/v36/inference.py','artifacts/10_extension/v5/clean_retrain/public_release.json'],internet=True)
