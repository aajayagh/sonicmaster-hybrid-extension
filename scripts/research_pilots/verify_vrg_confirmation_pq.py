"""Verify the held-out PQ measurements, then report the fixed confirmation result."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
import io,json,hashlib
import numpy as np,soundfile as sf
from summarize_vrg_selection import paired_ci
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'confirmation_analysis';P=O/'confirmation_pq';D=P/'download/vrg_confirmation_pq'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def main():
    lock=read(P/'pq_lock.json')
    assert lock['selected_coefficients_lock_sha256']==sha(O/'selection_analysis/selected_coefficients_lock.json')
    assert lock['confirmation_lock_sha256']==sha(O/'confirmation_cache/confirmation_lock.json')
    assert lock['cpu_scores_sha256']==sha(A/'scores.json')
    assert read(D/'protocol.json')==lock and read(D/'status.json')['status']=='complete'
    environment=read(D/'environment.json')
    assert environment['packages']['audiobox-aesthetics']=='0.0.4'
    assert environment['model_assets_sha256']['model.safetensors']==lock['model']['model_safetensors_sha256']
    rows=read(D/'per_sample.json');index=read(A/'cache_index.json')
    keys={(sid,b,k) for sid in lock['samples'] for b,k in lock['branches']}
    assert len(rows)==len(keys)==700 and {(r['sample_id'],r['branch'],r['coefficient']) for r in rows}==keys
    clean={};memo={};groups=defaultdict(dict)
    for r in rows:
        item=lock['samples'][r['sample_id']]
        assert r['source_id']==item['source_id'] and r['frames']==item['common_frames']
        assert abs(r['seconds']-r['frames']/44100)<1e-10
        assert set(r['scores'])=={'CE','CU','PC','PQ'} and all(np.isfinite(v) for v in r['scores'].values())
        if r['branch']=='clean':
            key=(r['source_id'],r['frames'])
            if key not in clean:
                y,sr=sf.read(Path(index[r['sample_id']]['root'])/'audio'/f"{r['sample_id']}_clean.wav",
                    frames=r['frames'],always_2d=True,dtype='float32')
                assert sr==44100 and y.shape==(r['frames'],2)
                f=io.BytesIO();sf.write(f,np.clip(y,-1,1),44100,format='WAV',subtype='PCM_16')
                clean[key]=hashlib.sha256(f.getvalue()).hexdigest()
            expected=clean[key]
        else:expected=item['expected_pcm'][r['branch']+':'+str(r['coefficient'])]
        assert r['pcm_sha256']==expected
        if expected in memo:assert memo[expected]==r['scores']
        memo[expected]=r['scores']
        groups[(r['branch'],r['coefficient'])][r['sample_id']]=r
    verification=dict(status='complete_verified',recorded_utc=datetime.now(timezone.utc).isoformat(),
        samples=140,sources=20,rows=700,all_pcm_hashes_matched=True,unique_clean_PCM_recomputed=len(clean),
        model_revision=lock['model']['revision'],model_weights_sha256=environment['model_assets_sha256']['model.safetensors'],
        remote_rows_sha256=sha(D/'per_sample.json'),pq_lock_sha256=sha(P/'pq_lock.json'))
    save(A/'pq_verification.json',verification)
    baseline=groups[('sonicmaster',0)];sources=sorted({r['source_id'] for r in rows});summaries=[]
    for (b,k),sub in groups.items():
        sr=[]
        for source in sources:
            chosen=[r for r in sub.values() if r['source_id']==source];assert len(chosen)==7
            sr.append(dict(source_id=source,PQ=float(np.mean([r['scores']['PQ'] for r in chosen])),
                delta_PQ=float(np.mean([r['scores']['PQ']-baseline[r['sample_id']]['scores']['PQ'] for r in chosen]))))
        delta=[r['delta_PQ'] for r in sr]
        summaries.append(dict(branch=b,coefficient=k,n=140,sources=20,PQ=float(np.mean([r['PQ'] for r in sr])),
            delta_PQ=float(np.mean(delta)),delta_PQ_CI95_source=paired_ci(delta),
            positive_sources=sum(v>0 for v in delta),per_source=sr))
    save(A/'pq_summary.json',summaries)
    candidate=next(r for r in summaries if r['branch']=='blend')
    cpu=read(A/'target_guards.json')[0]
    stats=next(r for r in read(A/'summary.json') if r['branch']=='blend')
    pq_pass=candidate['delta_PQ']>=-.05
    points=cpu['cpu_pass'] and pq_pass
    ssim_positive=stats['delta_ssim_CI95_source'][0]>0
    pq_supported=candidate['delta_PQ_CI95_source'][0]>=-.05
    result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        status=('consistent_with_locked_pilot_criteria' if ssim_positive and pq_supported else 'inconclusive_intervals') if points else 'does_not_replicate_locked_criteria',
        branch='blend',coefficient=.1,all_point_guards_met=points,cpu_pass=cpu['cpu_pass'],cpu_flags=cpu['flags'],
        pq_pass=pq_pass,ssim_gain=stats['delta_ssim'],ssim_gain_CI95=stats['delta_ssim_CI95_source'],
        delta_PQ=candidate['delta_PQ'],delta_PQ_CI95=candidate['delta_PQ_CI95_source'],
        mean_target_deterioration=cpu['average_nonclip_deterioration'],
        failed_represented_attributes=cpu['failed_represented_attributes'],
        underrepresented_attributes=cpu['underrepresented_attributes'],
        absent_attributes=[r['attribute'] for r in cpu['attributes'] if r['n']==0],
        timing_gate_passed=read(A/'cache_audit.json')['original_fullband_timing_gate_passed'],
        timing_uncovered_samples=read(A/'cache_audit.json')['uncovered_samples'],
        selection_lock_sha256=sha(O/'selection_analysis/selected_coefficients_lock.json'),
        confirmation_lock_sha256=sha(O/'confirmation_cache/confirmation_lock.json'),
        cpu_verification_sha256=sha(A/'cpu_verification.json'),pq_verification_sha256=sha(A/'pq_verification.json'),
        FAD_at_decision='pending_secondary',listening_at_decision='pending',retuning=False,
        limitations='exploratory pilot; external exposure independence provisional; no perceptual superiority without listening; no accepted residual VRG coefficient')
    final=A/'confirmation_result.json'
    if final.exists():
        old=read(final)
        assert {k:v for k,v in old.items() if k!='recorded_utc'}=={k:v for k,v in result.items() if k!='recorded_utc'},'Do not replace confirmation outcome'
    else:save(final,result)
    save(P/'status.json',dict(status='complete_verified',updated_utc=datetime.now(timezone.utc).isoformat()))
    state=read(A/'status.json');state.update(status='quantitative_complete_FAD_listening_pending',PQ='complete_verified',confirmation_result=result['status'])
    save(A/'status.json',state)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
