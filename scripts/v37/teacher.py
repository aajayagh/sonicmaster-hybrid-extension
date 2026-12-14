"""One private V36 A0 pass on independent research audio."""
import json,sys,io,time
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from scripts.v36 import inference as inf,dev_infer
IN=Path('/kaggle/input')
OUT=Path('/kaggle/working')
def run():
    device='cuda'
    assert torch.cuda.is_available()
    parity=json.loads(Path('result.json').read_text())
    assert parity['passed'] and len(parity['rows'])==10 and all(r['byte_equal'] for r in parity['rows'])
    assert parity['config']['teacher_commit']==inf.TEACHER
    dev_infer.setup()
    torch.set_num_threads(2)
    teacher=inf.load_teacher()
    cohort,=IN.rglob('corruptions.json')
    c5=cohort.with_name('c5.json')
    pin=json.loads(Path('input_hashes.json').read_text())
    summary=[]
    for file,total,kind in [(cohort,420,'inputs'),(c5,50,'c5')]:
        assert inf.sha(file)==pin[file.name]
        rows=json.loads(file.read_text())['rows']
        assert total==len(rows)==len({r['sample_id'] for r in rows})
        for i,row in enumerate(rows):
            sid=row['sample_id']
            path=file.parent/kind/(sid+'.flac')
            assert inf.sha(path)==row['input_sha256']
            x=inf.array(path,1323000)
            f=io.BytesIO()
            sf.write(f,x,44100,format='WAV',subtype='PCM_16')
            f.seek(0)
            model_in=inf.array(f)
            t=time.monotonic()
            s=inf.a0(teacher,model_in,row['prompt'])
            assert s.shape==(1320960,2)
            result=inf.write_audio(OUT/'teacher'/(sid+'.flac'),s)
            summary.append(dict(sample_id=sid,input_sha256=row['input_sha256'],kind=kind,seconds=time.monotonic()-t,**result))
            if i%20==0:print('Teacher',kind,i+1,total,flush=True)
    (OUT/'teacher/receipt.json').write_text(json.dumps(dict(rows=summary,config=dev_infer.provenance(torch),
        code_sha256=inf.sha(Path(__file__)),runner_sha256=inf.sha(Path(inf.__file__)),inputs=pin),indent=2))
if __name__=='__main__':run()
