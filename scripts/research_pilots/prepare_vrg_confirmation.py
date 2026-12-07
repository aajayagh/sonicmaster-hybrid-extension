"""Lock one-shot confirmation before accessing its audio; prepare CPU staging."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import argparse
import ast
import hashlib
import json
import time
import requests

R=Path('D:/SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'
C=O/'confirmation_cache'
S=Path(__file__).parent

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x): p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')

def lock_confirmation():
    C.mkdir(exist_ok=True)
    frozen=read(A/'selected_coefficients_lock.json')
    assert frozen['validation_decision_sha256']==sha(A/'validation_decision.json')
    assert frozen['input_manifest_sha256']==sha(O/'manifest.json')
    assert frozen['selected']==[{'branch':'blend','coefficient':.1}]
    decision=read(A/'validation_decision.json')
    assert decision['status']=='selected_for_confirmation'
    assert read(A/'pq_verification.json')['status']=='complete_verified'
    all_records=read(O/'manifest.json')
    records=[r for r in all_records if r['partition']=='confirmation']
    assert len(records)==140 and len({r['source_id'] for r in records})==20
    assert set(Counter(r['source_id'] for r in records).values())=={7}
    assert all(r['split']=='test' and not r['smoke'] for r in records)
    exposure=read(A/'metadata_exposure_audit.json')
    assert not exposure['known_exposure_confirmation_overlap']
    assert not exposure['selection_confirmation_source_overlap']
    assert not exposure['confirmation_audio_accessed']
    # Metadata-only listening selection: cover labels with at most one variant/source.
    pool=list(records);chosen=[];seen=set();sources=set()
    while len(chosen)<12:
        candidates=[r for r in pool if r['source_id'] not in sources]
        candidates.sort(key=lambda r:(-len(set(r['degradations_specifics'])-seen),
            hashlib.sha256(('vrg-confirm-listen-20261108:'+r['id']).encode()).hexdigest()))
        r=candidates[0];chosen.append(r['id']);sources.add(r['source_id']);seen.update(r['degradations_specifics'])
    denominators={a['attribute']:a['input_mean_error'] for a in read(A/'target_guards.json')[0]['attributes'] if a['n']>0}
    scientific=dict(selected_coefficients_lock_sha256=sha(A/'selected_coefficients_lock.json'),
        manifest_sha256=sha(O/'manifest.json'),records=records,
        branches=[['input',None],['vae',None],['sonicmaster',0],['blend',.1]],
        PQ_branches=[['clean',None],['input',None],['vae',None],['sonicmaster',0],['blend',.1]],
        validation_denominators=denominators,thresholds=read(A/'cpu_shortlist.json')['thresholds'],
        aggregate='seven variants averaged per source; then 20 source means; 2000 source bootstrap, seed20261108',
        attribute_guards='sample-weighted labeled means; frozen validation input-error denominators; positive deterioration cannot cancel; clip excluded; N>=10 and sources>=5 for individual guard',
        timing='common unshifted prefix; same inference/config; retain all samples; original VAE coverage gates reported. Stop before scoring on integrity failure, duplicate clean across splits, or reliable offclock lag >10 samples. Low-correlation coverage alone remains exploratory, never relabeled as passed.',
        metrics='same released metric functions, PCM16 clamp; no timing/gain fit; no coefficient search',
        evaluation='report locked point-estimate guards and descriptive source CIs. SSIM CI crossing zero or PQ CI crossing -0.05 implies uncertainty, not a confirmed improvement. No tuning or repeat test after outcomes.',
        FAD='after coefficient lock only; descriptive global CLAP FAD per whole cohort, no shard averaging; small-cohort bias disclosed; not a selection criterion',
        listening_sample_ids=chosen,listening_selection='greedy metadata attribute coverage, one sample/source, SHA256 ties; before audio/outcomes',
        listening='blind SM versus selected blend; clean/input/VAE references separate; 12 fixed samples; no unselected residual; pending until ratings',
        independence='source-disjoint and exact-clean-hash checked; external exposure history incomplete, so provisional',
        authorization='user: xác nhận chạy tiếp vrg; tiếp đi; PLAN_CLIP_JOINS_VRG C4/C05')
    path=C/'confirmation_lock.json'
    if path.exists():
        prior=read(path)
        assert {k:v for k,v in prior.items() if k!='created_utc'}==scientific
    else:
        assert not (C/'stage_submission.json').exists()
        save(path,dict(created_utc=datetime.now(timezone.utc).isoformat(),**scientific))
    amendment=O/'AMENDMENT_06_CONFIRMATION.md'
    if not amendment.exists():
        amendment.write_text('''# One-shot confirmation after the coefficient lock

Recorded before confirmation audio or outcomes are opened. Verified validation selected only blend alpha=0.1. No residual coefficient passed, so residual is not carried to confirmation as an accepted method.

Use the original frozen 20 test sources / 140 variants once. The sole candidate is 90% SonicMaster + 10% input, with input/VAE/SonicMaster controls and clean reference. Preserve validation denominators and thresholds; no coefficient search, sample exclusion, clean-dependent lag/gain fitting or retraining. Source means and 2,000 source bootstrap replicates use seed 20261108. Small attribute groups remain visible but cannot pass an ineligible subgroup check.

The known clock/provenance evidence permits exploratory unshifted evaluation if only the original waveform-correlation coverage gate fails. Record that gate as false, retain the sample, report its subgroup. Integrity failures, duplicate clean across splits or reliable lags beyond +/-10 samples require review before scoring. This does not assert phase identity. Earlier amendments did not themselves authorize confirmation; the verified coefficient lock plus this record now scope the next stage.

Report point-estimate guard results alongside source confidence intervals. If the SSIM-gain interval crosses zero or the PQ-change interval crosses -0.05, describe uncertainty; do not infer a confirmed improvement from the point estimate alone. Confirmation cannot be used to retune. External exposure independence remains provisional.

The JSON lock includes 12 listening sample IDs chosen using only metadata coverage and hashed ties, with one sample per source. No ratings have been assigned. FAD is secondary and computed only after the coefficient lock; no coefficient is selected by FAD.
''',encoding='utf-8')
    return records

def resolve(records):
    cache=O/'metadata_cache'
    base='https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/04cc0dd51ff748b41373308d9ee152796c840233/'
    last=max(int(Path(x['parquet']).stem) for x in read(R/'artifacts/06_discovery70/stage_result/test_audio_shard_index.json'))
    memo={}
    def get(n):
        if n in memo:return memo[n]
        p=cache/f'{n:05d}.json'
        if not p.exists():
            for attempt in range(5):
                response=requests.get(base+f'{n:05d}.json',timeout=40)
                if response.status_code==429:
                    time.sleep(min(float(response.headers.get('Retry-After','10')),45));continue
                response.raise_for_status();p.write_text(response.text,encoding='utf-8');break
            else:raise RuntimeError('Metadata connection retry limit')
        data=[json.loads(line) for line in p.read_text(encoding='utf-8').splitlines()]
        assert [x['id'] for x in data]==sorted(x['id'] for x in data)
        memo[n]=data;return data
    found=[]
    for rec in records:
        sid=rec['id'];lo,hi=1,last
        while lo<=hi:
            mid=(lo+hi)//2;data=get(mid)
            if sid<data[0]['id']:hi=mid-1
            elif sid>data[-1]['id']:lo=mid+1
            else:
                row=next(x for x in data if x['id']==sid)
                assert row['meta']['split']=='test'
                found.append(dict(sample_id=sid,parquet=f'data/{mid:05d}.parquet'));break
        else:raise RuntimeError('Missing confirmation metadata '+sid)
    save(C/'audio_index.json',found)
    return found

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--submit',action='store_true');args=parser.parse_args()
    records=lock_confirmation()
    index=read(C/'audio_index.json') if (C/'audio_index.json').exists() else resolve(records)
    assert {r['id'] for r in records}=={r['sample_id'] for r in index}
    source=(O/'stage_smoke.py').read_text(encoding='utf-8');lines=source.splitlines(True)
    replacements={'RECORDS':records,'INDEX':index}
    nodes=[n for n in ast.parse(source).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in replacements]
    assert len(nodes)==2
    for node in sorted(nodes,key=lambda n:n.lineno,reverse=True):
        lines[node.lineno-1:node.end_lineno]=[node.targets[0].id+'='+repr(replacements[node.targets[0].id])+'\n']
    source=''.join(lines).replace('/kaggle/working/vrg_stage','/kaggle/working/vrg_stage_confirmation')
    source=source.replace("purpose='VRG validation smoke staging only',split='val'","purpose='frozen one-shot confirmation staging',split='test'")
    compile(source,'stage_confirmation.py','exec')
    save(C/'stage_manifest_expected.json',records)
    (C/'stage_confirmation.py').write_text(source,encoding='utf-8')
    payload=dict(slug='aajayagh/sonicmaster-vrg-stage-confirmation',newTitle='SonicMaster VRG Stage Confirmation',text=source,
        language='python',kernelType='script',isPrivate=True,enableGpu=False,enableInternet=True,datasetDataSources=[],kernelDataSources=[])
    if (C/'stage_submission.json').exists():
        print('CONFIRMATION STAGE ALREADY SUBMITTED; no duplicate push');return
    save(C/'stage_payload.json',payload)
    print('CONFIRMATION LOCKED',len(records),'samples;',len({r['parquet'] for r in index}),'parquet shards',flush=True)
    if not args.submit:return
    headers={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
    response=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=payload,timeout=60)
    response.raise_for_status();receipt=response.json();save(C/'stage_submission.json',receipt)
    assert not receipt.get('hasError') and not receipt.get('error')
    save(C/'status.json',dict(status='staging_submitted',updated_utc=datetime.now(timezone.utc).isoformat(),
        kernel=payload['slug'],samples=140,sources=20,coefficient=.1,residual='no_passing_validation_candidate',
        confirmation_lock_sha256=sha(C/'confirmation_lock.json')))
    print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
