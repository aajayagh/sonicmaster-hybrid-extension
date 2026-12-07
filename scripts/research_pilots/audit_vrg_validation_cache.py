"""Integrity and clock diagnostics for the full frozen selection cache; no candidate scoring."""
import os
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ProcessPoolExecutor
import json,hashlib,io,argparse
import numpy as np,soundfile as sf
from scipy.signal import correlate,correlation_lags
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';V=O/'validation_cache';A=O/'selection_analysis'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def pcm(y):
    f=io.BytesIO();sf.write(f,np.clip(y,-1,1),44100,format='WAV',subtype='PCM_16');f.seek(0)
    return sf.read(f,always_2d=True)[0]
def audit(item):
    sid=item['sample_id'];root=Path(item['root']);rec=item['receipt'];dest=A/'cache_receipts'/f'{sid}.json'
    if dest.exists():
        old=json.loads(dest.read_text())
        if old.get('float_sha256')==rec['float_cache_sha256']:return old
    cache=root/'float_cache'/f'{sid}.npz';assert sha(cache)==rec['float_cache_sha256']
    with np.load(cache) as archive:
        z={k:archive[k] for k in ['input','clean','vae','sonicmaster']}
    n=rec['frames']['common'];assert n==min(rec['frames'].values())
    for b,h in rec['wav_hashes'].items():
        p=root/'audio'/f'{sid}_{b}.wav';assert sha(p)==h
        y,sr=sf.read(p,always_2d=True);assert sr==44100 and y.shape[1]==2
        assert z[b].shape==(n,2) and z[b].dtype==np.float32 and np.isfinite(z[b]).all()
        if b in ['input','clean']:assert np.array_equal(z[b],y[:n].astype('float32'))
        else:assert np.array_equal(pcm(z[b]),y[:n])
    assert np.array_equal(pcm(z['sonicmaster']+0*(z['input']-z['vae'])),pcm(z['sonicmaster']))
    assert np.array_equal(pcm(0*z['sonicmaster']+1*z['input']),pcm(z['input']))
    x=z['input'].mean(1).astype('float64');y=z['vae'].mean(1).astype('float64');windows=[]
    for offset in range(27):
        sl=slice(offset*44100,(offset+3)*44100);u=x[sl].copy();v=y[sl].copy()
        assert len(u)==3*44100
        u-=u.mean();v-=v.mean();cc=correlate(v,u,method='fft');ls=correlation_lags(len(v),len(u));valid=np.flatnonzero(abs(ls)<=4410);k=valid[np.argmax(cc[valid])]
        rho=float(cc[k]/(np.sqrt(np.sum(u*u)*np.sum(v*v))+1e-30));rms=float(np.sqrt(np.mean(u*u)))
        windows.append(dict(offset_seconds=offset,lag_samples=int(ls[k]),correlation=rho,input_rms=rms,reliable=bool(rho>=.5 and rms>1e-4)))
    good=[r for r in windows if r['reliable']]
    row=dict(sample_id=sid,source_id=rec['source_id'],root=str(root),cache_path=str(cache),float_sha256=rec['float_cache_sha256'],wav_hashes_verified=4,frames=n,zero_coefficient_identity=True,blend_endpoint_identity=True,reliable_windows=len(good),windows=windows,offclock_reliable_windows=[r for r in good if abs(r['lag_samples'])>10],original_rule_covered=bool(good),seconds_inference=rec['seconds'])
    dest.write_text(json.dumps(row,indent=2));return row
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--available',action='store_true');args=parser.parse_args()
    (A/'cache_receipts').mkdir(parents=True,exist_ok=True)
    selection=[r for r in json.loads((O/'manifest.json').read_text(encoding='utf-8')) if r['partition']=='selection'];expected={r['id']:r for r in selection};assert len(expected)==280
    roots=[O/'download_cache_smoke/vrg_cache_smoke']+[V/f'download_b{i}/vrg_cache_selection_b{i}' for i in [1,2,3]]
    if args.available:
        roots=[root for root in roots if (root/'status.json').exists() and (root.parent/'download_receipt.json').exists()]
    assert roots
    reference_lock=json.loads((roots[0]/'run_lock.json').read_text())
    assets=json.loads((O/'download_selection_metadata/vrg_stage_selection/audio_provenance.json').read_text())
    asset_hash={(r['sample_id'],r['branch']):r['wav_sha256'] for r in assets}
    items=[];seen=set()
    for root in roots:
        assert json.loads((root/'status.json').read_text())['status']=='complete'
        run=json.loads((root/'run_lock.json').read_text())
        for key in ['code_commit','weights_sha256','vae_revision','text_revision','seed','solver','steps','guidance','precision','vae_mode']:
            assert run[key]==reference_lock[key],key
        manifest=json.loads((root/'manifest.json').read_text())
        recs=json.loads((root/'receipts.json').read_text())
        assert {r['id'] for r in manifest}=={r['sample_id'] for r in recs}
        for r in manifest:assert r==expected[r['id']]
        for rec in recs:
            sid=rec['sample_id'];assert sid in expected and sid not in seen;seen.add(sid)
            for b in ['clean','input']:assert rec['wav_hashes'][b]==asset_hash[(sid,b)]
            items.append(dict(sample_id=sid,root=str(root),receipt=rec))
    complete=seen==set(expected)
    assert complete or args.available
    by_clean={}
    for item in items:by_clean.setdefault(item['receipt']['wav_hashes']['clean'],set()).add(item['receipt']['source_id'])
    duplicate_sources=[sorted(v) for v in by_clean.values() if len(v)>1]
    assert not duplicate_sources,'Cross-source duplicate clean audio needs review'
    rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row in pool.map(audit,items):
            rows.append(row);print('AUDITED',len(rows),row['sample_id'],'covered',row['original_rule_covered'],'large_lags',len(row['offclock_reliable_windows']),flush=True)
    missing=[r['sample_id'] for r in rows if not r['original_rule_covered']]
    off=[dict(sample_id=r['sample_id'],**w) for r in rows for w in r['offclock_reliable_windows']]
    lags=[w['lag_samples'] for r in rows for w in r['windows'] if w['reliable']]
    result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),status='integrity_verified_timing_review_pending' if complete else 'partial_integrity_verified_timing_review_pending',samples=len(rows),sources=len({r['source_id'] for r in rows}),wav_hashes_verified=4*len(rows),float_hashes_verified=len(rows),total_windows=27*len(rows),reliable_windows=sum(r['reliable_windows'] for r in rows),reliable_lag_range_samples=[min(lags),max(lags)] if lags else None,uncovered_samples=missing,offclock_reliable_windows=off,original_fullband_timing_gate_passed=complete and not missing and not off,zero_coefficient_identity_all=True,blend_endpoint_identity_all=True,cross_source_duplicate_clean_hashes=duplicate_sources,candidate_scoring='not_run',confirmation='not_run',not_yet_audited=sorted(set(expected)-seen))
    suffix='' if complete else '_partial'
    (A/f'cache_audit{suffix}.json').write_text(json.dumps(result,indent=2))
    (A/f'cache_index{suffix}.json').write_text(json.dumps({r['sample_id']:dict(cache_path=r['cache_path'],root=r['root'],float_sha256=r['float_sha256'],source_id=r['source_id']) for r in rows},indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in ['offclock_reliable_windows','not_yet_audited']},indent=2))
    print('OFFCLOCK WINDOWS',len(off),'NOT YET AUDITED',len(result['not_yet_audited']))
if __name__=='__main__':main()
