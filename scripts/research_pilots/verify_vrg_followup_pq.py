import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
import numpy as np
R=Path('D:/SonicMaster_Reproducing');V=R/'artifacts/10_vrg_pilot';O=R/'artifacts/12_vrg_followup_checks';P=O/'pq';D=P/'download/vrg_followup_pq'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def main():
    lock=read(P/'pq_lock.json');assert lock==read(D/'protocol.json')
    assert lock['level_lock_sha256']==sha(O/'level_lock.json') and lock['protocol_sha256']==sha(O/'PROTOCOL.md')
    assert read(D/'status.json')['status']=='complete'
    environment=read(D/'environment.json');assert environment['packages']['audiobox-aesthetics']=='0.0.4'
    assert environment['model_assets_sha256']['model.safetensors']==lock['model']['model_safetensors_sha256']
    old_env=read(V/'confirmation_pq/download/vrg_confirmation_pq/environment.json')
    assert environment['model_precision']==old_env['model_precision'] and environment['model_autocast']==old_env['model_autocast']
    rows=read(D/'per_sample.json');expected={(sid,b) for sid in lock['samples'] for b in lock['branches']}
    assert len(rows)==len(expected)==280 and {(r['sample_id'],r['branch']) for r in rows}==expected
    new={};old={}
    for r in rows:
        item=lock['samples'][r['sample_id']];b=r['branch'];control=item['branches'][b]
        assert r['pcm_sha256']==control['pcm_sha256'] and r['original_pcm_sha256']==control['original_pcm_sha256']
        assert r['gain']==control['gain'] and r['source_id']==item['source_id'] and r['frames']==item['frames']
        assert set(r['scores'])=={'PQ','PC','CU','CE'} and all(np.isfinite(v) for v in r['scores'].values())
        new[(r['sample_id'],b)]=r['scores']['PQ']
    for r in read(V/'confirmation_pq/download/vrg_confirmation_pq/per_sample.json'):
        if r['branch'] in lock['branches']:
            assert r['pcm_sha256']==lock['samples'][r['sample_id']]['branches'][r['branch']]['original_pcm_sha256']
            old[(r['sample_id'],r['branch'])]=r['scores']['PQ']
    assert set(new)==set(old)==expected
    per_source=[];sources=sorted({r['source_id'] for r in rows})
    for source in sources:
        ids=[s for s,r in lock['samples'].items() if r['source_id']==source];assert len(ids)==7
        record=dict(source_id=source)
        for stage,values in [('original',old),('matched',new)]:
            for b in lock['branches']:record[stage+'_'+b]=float(np.mean([values[(s,b)] for s in ids]))
            record[stage+'_delta']=record[stage+'_blend']-record[stage+'_sonicmaster']
        record['difference_of_differences']=record['matched_delta']-record['original_delta'];per_source.append(record)
    ix=np.random.default_rng(20261108).integers(0,20,size=(2000,20));summary={}
    for key in [k for k in per_source[0] if k!='source_id']:
        a=np.array([r[key] for r in per_source]);summary[key]=dict(mean=float(a.mean()),CI95=np.quantile(a[ix].mean(1),[.025,.975]).tolist(),positive_sources=int((a>0).sum()))
    original_result=read(V/'confirmation_analysis/confirmation_result.json')
    assert abs(summary['original_delta']['mean']-original_result['delta_PQ'])<1e-12
    assert np.allclose(summary['original_delta']['CI95'],original_result['delta_PQ_CI95'],atol=1e-12,rtol=0)
    result=dict(status='complete_verified',recorded_utc=datetime.now(timezone.utc).isoformat(),rows=280,samples=140,sources=20,
        all_pcm_hashes_matched=True,all_original_pcm_hashes_matched=True,pinned_model_verified=True,
        pq_lock_sha256=sha(P/'pq_lock.json'),level_lock_sha256=sha(O/'level_lock.json'),remote_rows_sha256=sha(D/'per_sample.json'),
        summary=summary,per_source=per_source,retuning=False,interpretation='post-observation level control; not a new independent confirmation; additional PCM16 roundtrip retained')
    final=O/'pq_analysis.json'
    if final.exists():
        prior=read(final);assert {k:v for k,v in prior.items() if k!='recorded_utc'}=={k:v for k,v in result.items() if k!='recorded_utc'}
    else:save(final,result)
    save(P/'status.json',dict(status='complete_verified',updated_utc=datetime.now(timezone.utc).isoformat()))
    print('LEVEL PQ VERIFIED',json.dumps(summary),flush=True)
if __name__=='__main__':main()
