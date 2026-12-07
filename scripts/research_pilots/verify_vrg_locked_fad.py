"""Independently verify exports/crops/embeddings and recompute global FAD."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,hashlib
import numpy as np
from scipy.linalg import sqrtm
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('partition',choices=['selection','confirmation']);args=parser.parse_args()
    P=O/(args.partition+'_fad');D=P/'download'/('vrg_'+args.partition+'_fad')
    lock=read(P/'fad_lock.json');assert read(D/'protocol.json')==lock
    assert lock['selected_coefficients_lock_sha256']==sha(O/'selection_analysis/selected_coefficients_lock.json')
    assert read(D/'status.json')['status']=='complete'
    assert read(D/'environment.json')['model_weights_sha256']==lock['model']['sha256']
    rows=read(D/'export_receipts.json');crops=read(D/'crop_receipts.json');remote=read(D/'fad_summary.json')
    expected={(sid,b,k) for sid in lock['samples'] for b,k in lock['branches']}
    assert len(rows)==len(expected) and {(r['sample_id'],r['branch'],r['coefficient']) for r in rows}==expected
    with np.load(D/'embeddings.npz') as archive:emb={k:archive[k] for k in archive.files}
    assert {r['embedding_key'] for r in rows}==set(emb)=={r['embedding_key'] for r in crops}
    assert len(crops)==len(emb)
    lookup={}
    for r in rows:
        item=lock['samples'][r['sample_id']]
        assert r['source_id']==item['source_id'] and r['frames']==item['common_frames']
        assert r['pcm_sha256']==item['expected_pcm'][r['branch']+':'+str(r['coefficient'])]
        assert r['seed']==int(hashlib.sha256(('vrg-fad-20261108:'+r['source_id']).encode()).hexdigest()[:8],16)
        vector=emb[r['embedding_key']];assert vector.shape==(512,) and np.isfinite(vector).all()
        assert abs(np.linalg.norm(vector)-1)<1e-5
        lookup[(r['sample_id'],r['branch'],r['coefficient'])]=vector
    by_source={}
    for c in crops:
        seed=int(hashlib.sha256(('vrg-fad-20261108:'+c['source_id']).encode()).hexdigest()[:8],16)
        assert c['seed']==seed and c['crop_frames_48k']==480000
        assert c['crop_start_48k']==int(np.random.RandomState(seed).randint(0,c['resampled_frames']-480000+1))
        pair=(c['resampled_frames'],c['crop_start_48k'])
        assert c['source_id'] not in by_source or by_source[c['source_id']]==pair
        by_source[c['source_id']]=pair
    groups={'single':[s for s,r in lock['samples'].items() if r['num_degradations']==1],
        'double_triple':[s for s,r in lock['samples'].items() if r['num_degradations'] in [2,3]],'all':list(lock['samples'])}
    result=[]
    for row in remote:
        ids=groups[row['group']];b=row['branch'];k=row['coefficient']
        assert row['samples']==len(ids) and row['sources']==len({lock['samples'][s]['source_id'] for s in ids})
        a=np.stack([lookup[(s,'clean',None)] for s in ids]);v=np.stack([lookup[(s,b,k)] for s in ids])
        m1=a.mean(0);m2=v.mean(0);aa=(a-m1)/np.sqrt(len(a)-1);bb=(v-m2)/np.sqrt(len(v)-1)
        stable=float((m1-m2)@(m1-m2)+(aa*aa).sum()+(bb*bb).sum()-2*np.linalg.svd(aa@bb.T,compute_uv=False).sum())
        assert abs(stable-row['fad_clap'])<1e-5 and abs(stable-row['stable_crosscheck'])<1e-8
        result.append(dict(**row,independent_stable_fad=stable))
    assert len(result)==12
    verification=dict(status='complete_verified',recorded_utc=datetime.now(timezone.utc).isoformat(),
        rows=len(rows),samples=len(lock['samples']),sources=len(by_source),embeddings=len(emb),
        every_pcm_hash_matched=True,paired_crop_per_source_verified=True,global_FAD_recomputed=True,
        embeddings_sha256=sha(D/'embeddings.npz'),fad_lock_sha256=sha(P/'fad_lock.json'),results=result,
        limitations='10s CLAP crop, not full support or full song; small-sample FAD; not used to select/tune coefficients')
    (P/'verification.json').write_text(json.dumps(verification,indent=2))
    (P/'status.json').write_text(json.dumps(dict(status='complete_verified',updated_utc=datetime.now(timezone.utc).isoformat()),indent=2))
    if args.partition=='confirmation':
        analysis=O/'confirmation_analysis'
        state=read(analysis/'status.json')
        state.update(status='complete_quantitative_listening_pending',FAD='complete_verified',listening='pending')
        (analysis/'status.json').write_text(json.dumps(state,indent=2))
    print('VERIFIED FAD',args.partition,len(rows),'PCM hashes',len(emb),'embeddings')
    for r in result:
        if r['group']=='all':print(r['branch'],r['coefficient'],r['fad_clap'])
if __name__=='__main__':main()
