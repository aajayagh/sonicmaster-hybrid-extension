"""Freeze CLAP inputs after selection; no candidate choice from FAD."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,hashlib,requests
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def main():
    p=argparse.ArgumentParser();p.add_argument('--submit',action='store_true');p.add_argument('--partition',choices=['selection','confirmation'],default='selection');args=p.parse_args()
    frozen=read(O/'selection_analysis/selected_coefficients_lock.json')
    assert frozen['validation_decision_sha256']==sha(O/'selection_analysis/validation_decision.json')
    assert frozen['selected']==[{'branch':'blend','coefficient':.1}]
    P=O/(args.partition+'_fad');P.mkdir(exist_ok=True)
    if (P/'submission.json').exists():print('FAD ALREADY SUBMITTED');return
    Q=O/(args.partition+'_pq');pq=read(Q/'pq_lock.json')
    pq_rows=Q/('download/vrg_'+args.partition+'_pq/per_sample.json')
    if args.partition=='selection' or (O/(args.partition+'_analysis/pq_verification.json')).exists():
        rows=read(pq_rows)
        assert read(O/(args.partition+'_analysis/pq_verification.json'))['status']=='complete_verified'
        clean_hashes={r['sample_id']:r['pcm_sha256'] for r in rows if r['branch']=='clean'}
        clean_hash_origin='independently verified PQ PCM receipts'
    else:
        # Confirmation has only one already frozen candidate. FAD and PQ need
        # identical PCM, but neither metric needs the other metric's outcomes.
        import io,numpy as np,soundfile as sf
        ca=O/'confirmation_analysis'
        assert read(ca/'independent_cpu_audit.json')['status']=='passed'
        assert read(ca/'cache_audit.json')['samples']==140
        index=read(ca/'cache_index.json');clean_hashes={}
        for sid,item in pq['samples'].items():
            wav=Path(index[sid]['root'])/'audio'/f'{sid}_clean.wav'
            y,sr=sf.read(wav,frames=item['common_frames'],always_2d=True,dtype='float32')
            assert sr==44100 and y.shape==(item['common_frames'],2)
            buffer=io.BytesIO();sf.write(buffer,np.clip(y,-1,1),44100,format='WAV',subtype='PCM_16')
            clean_hashes[sid]=hashlib.sha256(buffer.getvalue()).hexdigest()
        clean_hash_origin='original local audited clean WAV, fixed common prefix; PQ verification will check same PCM independently'
    samples=pq['samples'];records={r['id']:r for r in read(O/'manifest.json') if r['partition']==args.partition}
    for sid,sample in samples.items():
        sample['expected_pcm']['clean:None']=clean_hashes[sid]
        sample['num_degradations']=len(records[sid]['degradations_specifics'])
    lock=dict(created_utc=datetime.now(timezone.utc).isoformat(),partition=args.partition,samples=samples,branches=pq['branches'],
        selected_coefficients_lock_sha256=sha(O/'selection_analysis/selected_coefficients_lock.json'),
        model=read(O/'fad_preparation/model_lock.json'),package=read(O/'fad_preparation/package_lock.json'),
        output_name='vrg_'+args.partition+'_fad',cap_seconds=3600,
        clean_hash_origin=clean_hash_origin,
        recipe='LAION-CLAP1.1.7 nonfusion default630k-audioset checkpoint, PCM16 common prefix, released mono48k requantization and rand_trunc10s. Set NumPy seed from SHA256(vrg-fad-20261108:sourceID) before each feature call; same crop across all branches/variants of source.',
        comparison='all branches recomputed under identical deterministic crop; earlier1400 FAD not overwritten/not directly compared',
        statistic='global Gaussian Frechet per single/double_triple/all group; paired clean repeated per variant; scipy sqrtm plus SVD identity cross-check; no shard averaging or coefficient selection')
    source='FAD_LOCK='+repr(lock)+'\n'+(S/'vrg_locked_fad.py').read_text(encoding='utf-8');compile(source,'locked_fad.py','exec')
    payload={k:v for k,v in read(Q/'payload.json').items() if k!='text'}
    payload.update(slug='aajayagh/sonicmaster-vrg-'+args.partition+'-fad',newTitle='SonicMaster VRG '+args.partition.title()+' FAD',text=source)
    save(P/'fad_lock.json',lock);save(P/'payload.json',payload)
    print('PREPARED FAD',args.partition,len(samples),'samples',flush=True)
    if not args.submit:return
    headers={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
    r=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=headers,timeout=30);r.raise_for_status();quota=r.json()['gpuQuota']
    available=quota['totalTimeAllowed']['seconds']-quota['timeUsed']['seconds']-quota.get('timeReserved',{}).get('seconds',0)
    assert 3600<.7*available
    save(P/'budget.json',dict(quota=quota,available_seconds=available,conservative_estimate_seconds=1800,cap_seconds=3600,
        estimate_basis='1160 unique predictions at up to1.3s each plus setup; not a measured CLAP RTF'))
    r=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=payload,timeout=60);r.raise_for_status();receipt=r.json();save(P/'submission.json',receipt)
    assert not receipt.get('hasError') and not receipt.get('error')
    save(P/'status.json',dict(status='submitted',kernel=payload['slug'],updated_utc=datetime.now(timezone.utc).isoformat()))
    print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
