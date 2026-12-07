import json,zlib,base64,sys
from pathlib import Path
b=Path(__file__).resolve().parent
wrapper=(b/'run_audit.py').read_text(encoding='utf-8').replace('== len(entries) == 28','== len(entries) == 70').replace('/28','/70').replace('all_28','all_70')
# Input is already validated against the frozen full test manifest by staging;
# the scorer's repeated manifest is a staging-consistency check only.
wrapper=wrapper.replace('pilot_exact_test_manifest_match','stage_manifest_consistency').replace('pilot_exact','stage_exact')
bundle={n:(b/n).read_text(encoding='utf-8') for n in ['evaluate_control_multiple_degs_mass.py','extract_kl_ssim_mass.py']}
bundle['run_audit.py']=wrapper
enc=base64.b64encode(zlib.compress(json.dumps(bundle).encode())).decode()
preflight='--gpu' not in sys.argv
code=f'PREFLIGHT_ONLY={preflight!r}\nSCORER_BUNDLE={enc!r}\n'+(b/'infer_next70.py').read_text(encoding='utf-8')
compile(code,'inference70','exec')
payload=dict(slug='aajayagh/sonicmaster-infer-discovery70-v1',newTitle='SonicMaster Infer Discovery70 V1',text=code,language='python',kernelType='script',isPrivate=True,enableGpu=not preflight,enableInternet=True,datasetDataSources=[],kernelDataSources=['aajayagh/sonicmaster-stage-discovery-70-v2'])
payload['datasetDataSources']=['aajayagh/sonicmaster-private-vae-f21265c1']
payload['id']=142989588
if not preflight:payload['machineShape']='NvidiaTeslaT4'
(b/'infer70_push.json').write_text(json.dumps(payload),encoding='utf-8')
print('Built', 'CPU preflight' if preflight else 'GPU inference',len(code),'bytes')
