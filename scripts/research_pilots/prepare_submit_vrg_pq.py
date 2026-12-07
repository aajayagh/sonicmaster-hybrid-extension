"""Prepare a reviewable private PQ notebook from the full CPU shortlist; submit once."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, json, math
import requests
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'
P=O/'selection_pq'
S=R/'scripts/research_pilots'

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--submit',action='store_true')
    args=parser.parse_args()
    export_check=read(O/'pq_preparation/export_compatibility.json')
    assert export_check['status']=='passed'
    assert export_check['remote_script_sha256']==sha(S/'vrg_selection_pq.py')
    decision=read(A/'cpu_shortlist.json')
    verification=read(A/'cpu_verification.json')
    assert verification['status']=='passed'
    assert verification['grid_sha256']==sha(A/'grid_scores.json')
    assert verification['shortlist_sha256']==sha(A/'cpu_shortlist.json')
    assert decision['status']=='pq_required' and decision['shortlist']
    assert not decision['coefficient_selected'] and not decision['accepted']
    assert decision['scoring_sha256']==sha(A/'grid_scores.json')
    assert read(A/'timing_resolution.json')['allow_selection_scoring']
    records=[r for r in read(O/'manifest.json') if r['partition']=='selection']
    index=read(A/'cache_index.json')
    scores=read(A/'grid_scores.json')
    branches=[['clean',None],['input',None],['vae',None],['sonicmaster',0]]+[
        [q['branch'],q['coefficient']] for q in decision['shortlist']]
    lookup={(r['sample_id'],r['branch'],r['coefficient']):r for r in scores}
    samples={}
    for r in records:
        sid=r['id']
        samples[sid]=dict(source_id=r['source_id'],float_sha256=index[sid]['float_sha256'],
            common_frames=lookup[(sid,'sonicmaster',0)]['common_frames'],
            expected_pcm={b+':'+str(k):lookup[(sid,b,k)]['pcm_sha256'] for b,k in branches if b!='clean'})
    assert len(samples)==280
    P.mkdir(exist_ok=True)
    estimated=634/816*(280*(len(branches)-1)+40)*1.3+300
    cap=max(3600,int(math.ceil(estimated/1800)*1800))
    assert cap<=7200
    lock=dict(created_utc=datetime.now(timezone.utc).isoformat(),cohort='frozen selection40, all7 variants',
        cpu_shortlist_sha256=sha(A/'cpu_shortlist.json'),cpu_scores_sha256=sha(A/'grid_scores.json'),
        timing_resolution_sha256=sha(A/'timing_resolution.json'),branches=branches,samples=samples,
        export_compatibility_sha256=sha(O/'pq_preparation/export_compatibility.json'),
        package=read(O/'pq_preparation/package_lock.json'),model=read(O/'pq_preparation/model_lock.json'),
        script_cap_seconds=cap,estimated_seconds=estimated,
        recipe='float32 cached formulas, clamp then PCM16 common support, no external padding/gain, released predictor forward',
        confirmation='not_run',coefficient_selected=False)
    if (P/'submission.json').exists():
        raise RuntimeError('A submission receipt already exists; inspect status, do not resubmit')
    (P/'pq_lock.json').write_text(json.dumps(lock,indent=2))
    script='PQ_LOCK='+repr(lock)+'\n'+(S/'vrg_selection_pq.py').read_text()
    compile(script,'vrg_selection_pq.py','exec')
    old=read(R/'artifacts/11_level_export_controls/payload.json')
    payload={key:value for key,value in old.items() if key!='text'}
    payload.update(slug='aajayagh/sonicmaster-vrg-selection-pq',newTitle='SonicMaster VRG Selection PQ',
        text=script,kernelDataSources=['aajayagh/sonicmaster-vrg-cache-smoke']+
            [f'aajayagh/sonicmaster-vrg-validation-b{i}' for i in [1,2,3]])
    assert payload.get('isPrivate') is True
    (P/'payload.json').write_text(json.dumps(payload))
    print('PREPARED PQ',len(branches),'branches',len(branches)*280,'rows', 'estimated_seconds',round(estimated))
    if not args.submit:
        return
    headers={'Authorization':'Bearer '+Path(r'C:\\Users\\ADMIN\\.kaggle\\access_token.txt').read_text().strip()}
    for i in [1,2,3]:
        response=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=headers,
            params={'userName':'aajayagh','kernelSlug':f'sonicmaster-vrg-validation-b{i}'},timeout=30)
        response.raise_for_status()
        assert response.json()['status']=='complete'
    response=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=headers,timeout=30)
    response.raise_for_status()
    quota=response.json()['gpuQuota']
    available=quota['totalTimeAllowed']['seconds']-quota['timeUsed']['seconds']-quota.get('timeReserved',{}).get('seconds',0)
    assert available>=cap and estimated<.7*available
    (P/'budget.json').write_text(json.dumps(dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        quota=quota,available_seconds=available,estimated_seconds=estimated,cap_seconds=cap),indent=2))
    response=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=payload,timeout=90)
    response.raise_for_status()
    receipt=response.json()
    (P/'submission.json').write_text(json.dumps(receipt,indent=2))
    assert not receipt.get('hasError') and not receipt.get('error')
    print(json.dumps(receipt))

if __name__=='__main__':
    main()
