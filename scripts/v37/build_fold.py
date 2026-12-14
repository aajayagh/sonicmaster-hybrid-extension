"""Use unmodified trainer generators in a staging directory. No Mac-side model work."""
import sys,subprocess,shutil,tempfile
from pathlib import Path
from .remote import CACHE,check
from .package import pack
from scripts.extension.v5_c3_jobs import SPLIT,MODELS,CROPS

def trainers(seed,fold):
    assert (fold and seed==20261201) or (not fold and seed in (20261202,20261203))
    name='c3e_stage2' if fold else 'c4_v3_learned'
    base=['--dry-run','--ds-slug',CROPS,'--seed',str(seed)]
    out={}
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        folder=Path(tmp)/'scripts/extension'
        folder.mkdir(parents=True)
        for p in [*MODELS,'scripts/extension/v5_kaggle_train_stage1_u.py','scripts/extension/v5_kaggle_train_blind_route.py']:
            shutil.copyfile(p,Path(tmp)/p)
        def gen(script,variant,file,args):
            subprocess.run([sys.executable,str(folder/('v5_kaggle_train_'+script+'.py')),*base,*args],
                cwd=tmp,check=True,capture_output=True)
            txt=(Path(tmp)/'artifacts/10_extension/v5'/('kaggle_kernel_'+variant)/file).read_text()
            assert txt.count('r["degradation_types"]')==1
            return txt.replace('r["degradation_types"]','""')
        if fold:out['radar.py']=gen('stage1_u','v5_stage1_u','train_stage1_u.py',[]).encode()
        train=gen('blind_route',name,'train_v5_blind_route.py',['--out-name',name,'--mounted-clean-radar',
            '--epochs','20','--stage2-epoch','6','--batch-size','12','--lr','0.0005','--lambda-ms','0.75',
            '--lambda-g','0.002','--local-comp-eta','0.8','--gamma-init-hi','1.2657','--gamma-lr-mult','5.0'])
        assert train.count('(2940, 560, 560)')==1 and train.count('Path("/kaggle/input").rglob("clean_radar.json")')==1
        if fold:train=train.replace('(2940, 560, 560)','(2016, 336, 336)')
        train=train.replace('Path("/kaggle/input").rglob("clean_radar.json")','Path("/kaggle/working/out").rglob("clean_radar.json")')
        out['stage2.py']=train.encode()
    return out

def build(k):
    assert k in (0,1,2,3,4,20261202,20261203)
    fold=k<5
    tag='fold' if fold else 'seed'
    ext=['v5_c3e_folds','v5_c3c_harm','v5_c3c_probe','v5_c3e_worker']
    files=[SPLIT,*MODELS,*['scripts/extension/'+m+'.py' for m in ext],
           'scripts/neural_codec_bypass/fallback_attributes.py','scripts/v37/fold.py']
    data=trainers(20261201 if fold else k,fold)
    data['a1.json']=Path('artifacts/10_extension/v5/post_c3b/r05/protocol_A1.json').read_bytes()
    data['diagnostics.json']=Path('artifacts/10_extension/v5/post_c3b/r05/protocol_diagnostics.json').read_bytes()
    pack('sc203-v37-'+tag+str(k)+'-r1','scripts.v37.fold',files,data,[] if fold else ['sc203-v37-assets-r1'],
         ['sc203-v5-c3-clean-5s'],gpu=True,args=[str(k)])
if __name__=='__main__':
    check()
    for k in sys.argv[1:]:build(int(k))
