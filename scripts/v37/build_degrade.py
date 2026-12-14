from pathlib import Path
import hashlib,json,sys,subprocess
from .inputs import registered,receipt
from .package import pack
from .remote import BASE,CACHE
from scripts.extension.v5_c3_jobs import SPLIT,VAL
from .build_val import R

def main(version):
    repo=BASE.parent/'sc203-ag-v26/ext/SonicMaster'
    commit='ab32b2d456e461b6bbc188d666caf2eabefa2f31'
    files={name+'.py':subprocess.check_output(['git','show',commit+':dataset_scripts/'+name+'.py'],cwd=repo)
           for name in ('compressor','deg_functions','degrade_final_chunks','prompt_functions')}
    stage=R/'external'
    lock={'manifest':hashlib.sha256((stage/'maestro_manifest.json').read_bytes()).hexdigest(),
          'ir':hashlib.sha256((stage/'ir_receipt.json').read_bytes()).hexdigest(),
          'commit':commit,'generator':{name:hashlib.sha256(data).hexdigest() for name,data in files.items()}}
    data={'stage.json':json.dumps(lock).encode(),'split.json':Path(SPLIT).read_bytes(),'refs.json':receipt(),
          'val.json':registered()[VAL+'/c3b_registered.json'],'protocol_external.json':(R/'protocol_external.json').read_bytes(),
          **{'upstream/'+k:v for k,v in files.items()}}
    pack('sc203-v37-degrade-r'+version,'scripts.v37.degrade',['scripts/v37/external.py','scripts/v37/degrade.py'],data,
         kernels=['sc203-v37-maestro-r1','sc203-v37-irstage-r2'],internet=True)
if __name__=='__main__':main(sys.argv[1])
