from pathlib import Path
import tempfile,sys,zipfile,json,hashlib
import numpy as np,pandas as pd,torch
import trace_b as b, merge_b as m
Q=Path(sys.argv[1]); reports=sorted(Q.glob('TRACE_B_SYNTHETIC_J*_reports.zip'))
assert len(reports)==5
for p in reports:
    marker,identity,plan,d,t=m.read_bundle(p);assert len(d)==312
    models=Path(str(p).replace('_reports.zip','_models.zip'))
    assert b.sha(models)==marker['model_zip_sha256']
    with zipfile.ZipFile(models) as z:
        mm=json.loads(z.read('model_manifest.json'));assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in mm['files'].items())
print('PASS five report and portable-weight archives, 1560 metric rows')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for name,paths in [('missing',reports[:-1]),('duplicate',reports+[reports[0]])]:
        try:m.merge(paths,root/name,'SYNTHETIC')
        except AssertionError:print('PASS merge rejects',name)
        else:raise AssertionError(name)
    ident=json.loads((Q/next(p.name[:-12] for p in reports if '_J0_' in p.name)/'run_identity.json').read_text()) if False else None
    marker,ident,_,_,_=m.read_bundle(reports[0]);folder=Path(str(reports[0]).replace('_reports.zip',''));snap=sorted((folder/'snapshots').glob('*.zip'))[-1]
    restored=root/'restored';restored.mkdir();b.restore_snapshot(snap,restored,b.digest(ident))
    for meth in b.METHODS[1:]:
        checkpoint=torch.load(restored/f'{meth}.pt',map_location='cpu',weights_only=True)
        assert checkpoint['step']==100 and checkpoint['method']==meth
        model=b.Shared(8,16,meth);model.load_state_dict(checkpoint['model'],strict=True)
    print('PASS restore all three completed variants and strict model load')
    try:b.restore_snapshot(snap,restored,'incorrect_identity')
    except AssertionError:print('PASS restore rejects identity mismatch')
    else:raise AssertionError('bad identity accepted')
    bad=root/'bad.zip'
    with zipfile.ZipFile(reports[0]) as src,zipfile.ZipFile(bad,'w') as dst:
        for name in src.namelist():dst.writestr(name,src.read(name)+(b'\n' if name=='case_metrics.csv' else b''))
    try:m.read_bundle(bad)
    except AssertionError:print('PASS rejects altered metrics hash')
    else:raise AssertionError('altered metrics accepted')
    contract=b.readj(Path(__file__).parent/'reference_contract.json')
    try:b.load_data({'INPUT_ROOT':str(root/'nonexistent')},contract,16000)
    except RuntimeError:print('PASS missing dataset fails before any training')
    else:raise AssertionError('missing dataset accepted')
# Real-sized patch, actual FULL channel width and actual batch size; one forward/backward update.
torch.set_num_threads(2);torch.manual_seed(99)
x=torch.randn(8,2,32768)*.1;g=x*.8;y=x*.6
model=b.Shared(24,32,'TRANSFER');p,z=model.restore(y);q=model.forward_model(g,z);loss=b.loss(p,g)+.5*b.loss(q,y);loss.backward();assert p.shape==x.shape and torch.isfinite(loss).item()
print('PASS FULL-shape 8 x 2 x 32768, shared transfer forward/backward CPU')
tracks,split,_=b.synthetic_data(16000);plan=b.make_eval(tracks,list(tracks)[-12:],32768,16000,'FULL');assert len(plan)==444
assert all(r['donor']!=r['track'] for r in plan)
print('PASS FULL plan cardinality 444 and donor independence')
print('NOTE actual Restoration64 and CUDA runtime unavailable here; HF network backup not exercised')
