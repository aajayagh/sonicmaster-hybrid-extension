"""Independently verify scored audio identity and apply the already frozen PQ rule."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
import hashlib,io,json
import numpy as np
import soundfile as sf
from summarize_vrg_selection import paired_ci
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'
P=O/'selection_pq'
D=P/'download/vrg_selection_pq'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')

def main():
    frozen_path=A/'selected_coefficients_lock.json'
    if frozen_path.exists():
        frozen=read(frozen_path)
        assert frozen['validation_decision_sha256']==sha(A/'validation_decision.json')
        assert frozen['input_manifest_sha256']==sha(O/'manifest.json')
        assert frozen['scoring_lock_sha256']==sha(A/'scoring_lock.json')
        assert frozen['pq_lock_sha256']==sha(P/'pq_lock.json')
        prior=read(A/'pq_verification.json')
        assert prior['status']=='complete_verified' and prior['remote_rows_sha256']==sha(D/'per_sample.json')
        print('EXISTING VERIFIED COEFFICIENT LOCK PRESERVED',json.dumps(frozen['selected']))
        return
    lock=read(P/'pq_lock.json')
    assert read(D/'protocol.json')==lock
    assert read(D/'status.json')['status']=='complete'
    assert lock['cpu_scores_sha256']==sha(A/'grid_scores.json')
    assert lock['cpu_shortlist_sha256']==sha(A/'cpu_shortlist.json')
    env=read(D/'environment.json')
    assert env['packages']['audiobox-aesthetics']=='0.0.4'
    assert env['model_assets_sha256']['model.safetensors']==lock['model']['model_safetensors_sha256']
    index=read(A/'cache_index.json')
    rows=read(D/'per_sample.json')
    keys={(sid,branch,k) for sid in lock['samples'] for branch,k in lock['branches']}
    assert len(rows)==len(keys)==280*len(lock['branches'])
    assert {(r['sample_id'],r['branch'],r['coefficient']) for r in rows}==keys
    clean_memo={}
    all_hashes={}
    for row in rows:
        sid=row['sample_id'];sample=lock['samples'][sid];branch=row['branch'];k=row['coefficient']
        assert row['source_id']==sample['source_id'] and row['frames']==sample['common_frames']
        assert np.isclose(row['seconds'],row['frames']/44100,rtol=0,atol=1e-10)
        assert set(row['scores'])=={'CE','CU','PC','PQ'} and all(np.isfinite(v) for v in row['scores'].values())
        if branch=='clean':
            # Read the original local PCM clean, take the audited common support.
            cache_key=(row['source_id'],row['frames'])
            if cache_key not in clean_memo:
                y,sr=sf.read(Path(index[sid]['root'])/'audio'/f'{sid}_clean.wav',
                             frames=row['frames'],always_2d=True,dtype='float32')
                assert sr==44100 and y.shape==(row['frames'],2)
                buffer=io.BytesIO()
                sf.write(buffer,np.clip(y,-1,1),44100,format='WAV',subtype='PCM_16')
                clean_memo[cache_key]=hashlib.sha256(buffer.getvalue()).hexdigest()
            expected=clean_memo[cache_key]
        else:
            expected=sample['expected_pcm'][branch+':'+str(k)]
        assert row['pcm_sha256']==expected,(sid,branch,k)
        if expected in all_hashes:
            assert all_hashes[expected]==row['scores'],'Identical PCM has different cached scores'
        all_hashes[expected]=row['scores']
    verification=dict(status='complete_verified',recorded_utc=datetime.now(timezone.utc).isoformat(),
        samples=280,sources=40,rows=len(rows),all_pcm_hashes_matched=True,
        unique_clean_PCM_recomputed=len(clean_memo),model_revision=lock['model']['revision'],
        model_weights_sha256=env['model_assets_sha256']['model.safetensors'],
        remote_rows_sha256=sha(D/'per_sample.json'),pq_lock_sha256=sha(P/'pq_lock.json'))
    save(A/'pq_verification.json',verification)
    bybranch=defaultdict(dict)
    for row in rows:
        bybranch[(row['branch'],row['coefficient'])][row['sample_id']]=row
    baseline=bybranch[('sonicmaster',0)]
    sources=sorted({r['source_id'] for r in rows})
    summaries=[]
    for (branch,k),samples in bybranch.items():
        source_scores=[]
        for source in sources:
            rs=[r for r in samples.values() if r['source_id']==source]
            assert len(rs)==7
            source_scores.append(dict(source_id=source,
                PQ=float(np.mean([r['scores']['PQ'] for r in rs])),
                delta_PQ=float(np.mean([r['scores']['PQ']-baseline[r['sample_id']]['scores']['PQ'] for r in rs]))))
        delta=[r['delta_PQ'] for r in source_scores]
        summaries.append(dict(branch=branch,coefficient=k,n=280,sources=40,
            PQ=float(np.mean([r['PQ'] for r in source_scores])),delta_PQ=float(np.mean(delta)),
            delta_PQ_CI95_source=paired_ci(delta),positive_sources=sum(v>0 for v in delta),
            per_source=source_scores))
    save(A/'pq_summary.json',summaries)
    cpu=read(A/'cpu_shortlist.json')
    guards=read(A/'target_guards.json')
    grid=read(A/'grid_summary.json')
    evaluated=[]
    for candidate in cpu['shortlist']:
        branch,k=candidate['branch'],candidate['coefficient']
        guard=next(g for g in guards if (g['branch'],g['coefficient'])==(branch,k))
        summary=next(r for r in summaries if (r['branch'],r['coefficient'])==(branch,k))
        stats=next(r for r in grid if (r['branch'],r['coefficient'])==(branch,k))
        assert guard['cpu_pass']
        evaluated.append(dict(branch=branch,coefficient=k,cpu_pass=True,
            delta_ssim=stats['delta_ssim'],delta_PQ=summary['delta_PQ'],
            delta_PQ_CI95_source=summary['delta_PQ_CI95_source'],
            pq_pass=summary['delta_PQ']>=-.05,all_validation_guards_pass=summary['delta_PQ']>=-.05))
    chosen=[]
    for family in ['blend','residual']:
        eligible=[r for r in evaluated if r['branch']==family and r['all_validation_guards_pass']]
        if eligible:
            chosen.append(sorted(eligible,key=lambda r:(-r['delta_ssim'],r['coefficient']))[0])
    result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        status='selected_for_confirmation' if chosen else 'no_candidate_passes_validation',
        candidates=evaluated,selected=chosen,confirmation='not_run',FAD='not_run',
        listening='not_rated',cohort='40 selection sources; not independent confirmation',
        cpu_shortlist_sha256=sha(A/'cpu_shortlist.json'),pq_verification_sha256=sha(A/'pq_verification.json'),
        rule='all locked guards, maximize mean SSIM gain per family, exact ties smaller coefficient',
        limitations='exploratory timing resolution; attribute coverage limited; PQ is not listener preference; confirmation independence provisional')
    save(A/'validation_decision.json',result)
    if chosen:
        frozen=A/'selected_coefficients_lock.json'
        immutable=dict(selected=[dict(branch=r['branch'],coefficient=r['coefficient']) for r in chosen],
            validation_decision_sha256=sha(A/'validation_decision.json'),
            input_manifest_sha256=sha(O/'manifest.json'),
            scoring_lock_sha256=sha(A/'scoring_lock.json'),pq_lock_sha256=sha(P/'pq_lock.json'),
            rule='No retuning on confirmation; locked global coefficients only')
        if frozen.exists():
            assert read(frozen)==immutable,'Do not replace a coefficient lock'
        else:
            save(frozen,immutable)
    print(json.dumps(verification,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
